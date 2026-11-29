"""Módulo de volumen limpio y verificable para FLOW (versión unida, flow-unido).

Implementa las reglas derivadas del dictamen formal (TeoremasVolumen.lean):
  1. Multiplicar por g = p/q >= 1 y redondear sin saturación es reversible exacto bit a bit
     mediante redondear(q, p, y) (Teoremas V1a, V4a, V4b).
  2. Multiplicar por 0 <= g < 1 o saturar (recortar) crea gemelos y es irreversible sin ficha
     (Teoremas V2a, V2b, V3a, V3b, V3c).
  3. Guardar la ganancia como metadato junto al archivo FLOW intacto es siempre reversible exacto
     para el original, con solo 24 bytes de cabecera adicional (Teorema V5).
  4. Todo audio de salida con volumen aplicado respeta un techo de pico de -1.0 dBFS por defecto,
     salvo que el usuario pase explícitamente `allow_above_minus1db=True`.

Cambios de la versión unida (flow-unido) respecto a la copia de volumen:
  a. El limitador ya no mira solo las muestras: mide el «pico real» (la onda entre muestras,
     reconstruida 8 veces más fina con la transformada de Fourier, por bloques) y baja lo
     necesario hasta cumplir el techo. Si la salida de antes ya cumplía, sale idéntica bit a bit.
  b. Una receta (`metadata`) que BAJA el volumen ya se puede aplicar: el archivo conserva el
     original, así que no se pierde nada.
  c. `gain_db_to_ratio` usa más precisión por debajo de -80 dB en vez de recortar a -80 dB.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import math
import struct
import warnings

import numpy as np


VOLUME_MAGIC = b"FLOWVOL1"
VOLUME_VERSION = 1
# Cabecera binaria fija de 24 bytes:
#   magic (8s), version (B), mode_id (B), flags (H),
#   gain_num (I), gain_den (I), ceiling_centidb (h), gain_centidb (h)
VOLUME_HEADER = struct.Struct("<8sBBHIIhh")
DEFAULT_PEAK_CEILING_DBFS = -1.0
# Margen interno del limitador: apunta 0,08 dB por debajo del techo. Con música normal suele
# bastar; cuando no basta, lo que manda es el medidor de pico real de más abajo.
LIMITER_TRUE_PEAK_MARGIN_DB = 0.08
# Si la primera pasada no cumple el techo en el pico real, el limitador repite (como mucho
# estas veces en total) bajando un poco más cada vez. Lo normal es que basten 2 pasadas.
LIMITER_MAX_PASSES = 12

# Medidor de pico real («true peak»): reconstruye la onda entre muestras.
TRUE_PEAK_OVERSAMPLE = 8         # puntos calculados por cada muestra original (x8)
TRUE_PEAK_SEGMENT = 65536        # muestras que se transforman de una vez (debe ser par)
TRUE_PEAK_CONTEXT = 16384        # traslape: muestras de cada lado que se calculan y se descartan

# La razón de ganancia p/q se guarda en dos enteros de 32 bits sin signo.
MAX_U32 = 0xFFFFFFFF
# De -80 dB hacia arriba basta el denominador 10 000; por debajo hace falta más precisión.
LOW_GAIN_DB = -80.0

MODE_METADATA = 0
MODE_LINEAR_EXACT = 1
MODE_LIMITER = 2

VOLUME_MODES = {
    "metadata": MODE_METADATA,
    "linear-exact": MODE_LINEAR_EXACT,
    "limiter": MODE_LIMITER,
}
VOLUME_MODE_NAMES = {v: k for k, v in VOLUME_MODES.items()}

FLAG_REVERSIBLE = 1 << 0
FLAG_ALLOW_ABOVE_MINUS1 = 1 << 1
FLAG_STORES_ORIGINAL = 1 << 2
FLAG_HAS_ORIG_SHA256 = 1 << 3


@dataclass(frozen=True)
class VolumeSpec:
    mode: str
    gain_num: int
    gain_den: int
    gain_db: float
    ceiling_dbfs: float = DEFAULT_PEAK_CEILING_DBFS
    allow_above_minus1db: bool = False
    allow_irreversible: bool = False
    keep_original: bool = False


class VolumePolicyError(ValueError):
    """Error explícito cuando una operación de volumen viola reversibilidad o techo de pico."""


def redondear_int64(samples: np.ndarray, p: int, q: int) -> np.ndarray:
    """Redondeo entero exacto floor((p*x)/q + 1/2) = (2*p*x + q) // (2*q).

    Coincide exactamente con `redondear p q x = Int.ediv (2*p*x + q) (2*q)` de TeoremasVolumen.lean
    porque la división `//` de NumPy sobre int64 es división piso (igual que Int.ediv para divisor > 0).
    Usa aritmética int64 (o Python int en desbordamiento extremo) con q > 0.
    """
    if q <= 0 or p < 0:
        raise ValueError("La razón de ganancia p/q requiere p >= 0 y q > 0")
    arr = np.asarray(samples, dtype=np.int64)
    # Verificar que 2*p*max(|x|) + q no desborde int64 (~9.22e18).
    max_abs = int(np.max(np.abs(arr))) if arr.size else 0
    if 2 * p * max_abs + q < (1 << 62):
        return (2 * p * arr + q) // (2 * q)
    # Respaldo exacto en enteros de precisión arbitraria si p o bits=32 son muy grandes.
    out = np.empty_like(arr)
    flat_in = arr.ravel()
    flat_out = out.ravel()
    two_p = 2 * p
    two_q = 2 * q
    for i in range(flat_in.size):
        flat_out[i] = (two_p * int(flat_in[i]) + q) // two_q
    return out


def gain_db_to_ratio(gain_db: float, denominator: int = 10000) -> tuple[int, int]:
    """Convierte ganancia en dB a razón racional exacta reducida (p, q) con p > 0, q > 0.

    De -80 dB hacia arriba se usa el denominador de siempre (10 000), así que cada ganancia da
    exactamente la misma fracción que antes (por ejemplo, +3 dB sigue siendo 113/80).
    Por debajo de -80 dB ese denominador ya no distingue nada (antes todo salía 1/10000, o sea
    -80 dB, sin avisar). Ahí el denominador crece de 10 en 10 hasta que el numerador tenga al
    menos 4 cifras, sin pasar de lo que cabe en 32 bits. Nunca se recorta: si la fracción no se
    puede formar, se rechaza con un mensaje.
    """
    if not math.isfinite(gain_db) or gain_db < -120.0 or gain_db > 60.0:
        raise ValueError("Ganancia en dB fuera del rango permitido [-120, +60] dB")
    linear = 10.0 ** (gain_db / 20.0)
    if gain_db < LOW_GAIN_DB:
        # Más precisión SOLO cuando hace falta: 10 000 -> 100 000 -> ... -> 1 000 000 000 como mucho.
        while linear * denominator < 1000.0 and denominator * 10 <= MAX_U32:
            denominator *= 10
    num = int(round(linear * denominator))
    if num < 1 or num > MAX_U32 or denominator > MAX_U32:
        raise ValueError(
            f"La ganancia pedida ({gain_db:g} dB) no se puede guardar como fracción p/q de 32 bits "
            f"(con denominador {denominator} el numerador sería {num}). No se recorta: "
            f"pide otra ganancia o escribe la fracción tú mismo con --gain-ratio."
        )
    g = math.gcd(num, denominator)
    return num // g, denominator // g


def parse_gain_ratio(text: str) -> tuple[int, int]:
    """Analiza una razón exacta 'p/q' o número positivo en (p, q) reducidos."""
    try:
        frac = Fraction(text.strip())
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"Razón de ganancia no válida: '{text}'. Escribe p/q (por ejemplo 3/2) "
                         f"o un número positivo (por ejemplo 1.5).") from error
    if frac <= 0:
        raise ValueError("La razón de ganancia debe ser estrictamente positiva")
    if frac.numerator > MAX_U32 or frac.denominator > MAX_U32:
        frac = frac.limit_denominator(1_000_000)
    # Si ni siquiera aproximada cabe en 32 bits (o se quedó en cero), se rechaza en vez de recortar.
    if frac.numerator < 1 or frac.numerator > MAX_U32 or frac.denominator > MAX_U32:
        raise ValueError(f"La razón de ganancia '{text}' no se puede guardar como fracción p/q de 32 bits "
                         f"(es demasiado pequeña o demasiado grande).")
    return frac.numerator, frac.denominator


def int_bounds_for_bits(bits: int) -> tuple[int, int]:
    """Rango válido [-2^(bits-1), 2^(bits-1) - 1] para PCM entero centrado."""
    half = 1 << (bits - 1)
    return -half, half - 1


def peak_bounds_for_ceiling(bits: int, ceiling_dbfs: float) -> tuple[int, int]:
    """Cotas enteras [lo, hi] cuyo pico en dBFS (relativo a 2^(bits-1)) no supera ceiling_dbfs."""
    lo_full, hi_full = int_bounds_for_bits(bits)
    if ceiling_dbfs >= 0.0:
        return lo_full, hi_full
    full_scale = float(1 << (bits - 1))
    cap = min(hi_full, int(math.floor(full_scale * (10.0 ** (ceiling_dbfs / 20.0)))))
    return -cap, cap


def sample_peak_dbfs(samples: np.ndarray, bits: int) -> float:
    """Pico de muestra exacto en dBFS relativo a 2^(bits-1)."""
    if samples.size == 0:
        return float("-inf")
    max_abs = int(np.max(np.abs(samples)))
    if max_abs == 0:
        return float("-inf")
    return 20.0 * math.log10(max_abs / float(1 << (bits - 1)))


# ---------------------------------------------------------------------------------------------
# Medidor de pico real («true peak»)
#
# Un archivo de audio solo guarda puntos sueltos de la onda (las muestras). El aparato que la
# reproduce une esos puntos con una curva suave, y esa curva puede subir MÁS que cualquiera de
# los puntos. Es como medir la altura de una ola con fotos: la cresta puede caer entre dos fotos.
# Aquí se calculan 7 puntos intermedios entre cada par de muestras (con las muestras son 8 por
# cada una: «sobremuestreo x8») y se toma el más alto de todos.
#
# Cómo se calculan. La transformada de Fourier (FFT) descompone un trozo de audio en tonos puros.
# Adelantar un tono puro una fracción de muestra es solo «girarlo» un ángulo. Para saber cuánto
# vale la onda 1/8 de muestra después de cada muestra, se giran todos los tonos lo que toca y se
# vuelven a sumar. El resultado es la reconstrucción IDEAL (la curva que dicta la teoría del
# muestreo) con todas las frecuencias, hasta la más alta. Un filtro corto (64 muestras vecinas)
# no bastaba: con ruido blanco, su lectura quedaba 0,9 dB por debajo de la ideal.
#
# Por bloques. Se transforma un trozo de 65 536 muestras, pero solo se aprovechan las 32 768 del
# centro; las 16 384 de cada lado son «traslape»: están para que los bordes del trozo no
# estropeen el resultado, y se descartan. Así la memoria no depende de la duración del archivo.
#
# Entre punto y punto. La cima de una cresta puede caer entre dos de los 8 puntos; por eso cada
# cresta se afina con una parábola (`_crest_heights`).
#
# Límite conocido: un tono sostenido JUSTO en la frecuencia más alta (muestras que alternan
# +a, -a). Ahí la curva ideal depende de toda la señal, no solo del trozo, y este medidor lee de
# menos. Está medido y explicado en el LEEME.
# ---------------------------------------------------------------------------------------------
_PHASE_TURNS = {}       # tablas ya calculadas, una por tamaño de trozo


def _phase_turns(segment: int) -> np.ndarray:
    """Tabla de «giros»: fila p-1 = lo que hay que girar cada tono para adelantar la onda p/8 de muestra."""
    if segment not in _PHASE_TURNS:
        fraction = np.arange(1, TRUE_PEAK_OVERSAMPLE)[:, None] / TRUE_PEAK_OVERSAMPLE    # 1/8 ... 7/8
        tone = np.arange(segment // 2 + 1)[None, :]            # número de vueltas de cada tono en el trozo
        turns = np.exp(2j * np.pi * tone * fraction / segment)
        # El tono más agudo posible (una muestra arriba y otra abajo) es un caso especial: solo
        # cuenta la parte real de su giro. Así la curva pasa exactamente por las muestras.
        turns[:, -1] = turns[:, -1].real
        _PHASE_TURNS[segment] = turns
    return _PHASE_TURNS[segment]


def _slice_with_zeros(values: np.ndarray, start: int, stop: int) -> np.ndarray:
    """Devuelve values[start:stop] en float64; lo que cae fuera del audio cuenta como silencio (0)."""
    out = np.zeros(stop - start, dtype=np.float64)
    lo, hi = max(start, 0), min(stop, len(values))
    if hi > lo:
        out[lo - start:hi - start] = values[lo:hi]
    return out


def _crest_heights(wave: np.ndarray) -> np.ndarray:
    """Afina las crestas de una onda dada punto por punto (en valor absoluto).

    Ocho puntos por muestra son muchos, pero la cima puede caer entre dos de ellos. Donde un punto
    es más alto que sus dos vecinos se traza la parábola que pasa por los tres y se toma su cima.
    Devuelve la misma lista de alturas, con las crestas ya afinadas (nunca más bajas que antes).
    """
    left, mid, right = wave[:-2], wave[1:-1], wave[2:]
    bend = 2.0 * mid - left - right                  # cuánto se curva la onda en ese punto
    crest = (mid >= left) & (mid >= right) & (bend > 0.0)
    # Lo que la cima de la parábola sobresale por encima del punto central (0 donde no hay cresta).
    rise = np.zeros_like(mid)
    np.divide(0.125 * (right - left) ** 2, bend, out=rise, where=crest)
    heights = wave.copy()
    heights[1:-1] += rise
    return heights


def _gap_peak_blocks(samples_2d: np.ndarray):
    """Recorre el audio por bloques y entrega pares (primer_hueco, picos).

    El «hueco» i es el tramo de onda que va de la muestra i-1 a la muestra i (el hueco 0 queda
    antes de la primera muestra y el último, después de la última). `picos[k]` es lo más alto que
    llega la onda reconstruida, en valor absoluto, dentro del hueco `primer_hueco + k`, entre
    todos los canales. Fuera del audio se supone silencio.
    """
    segment, context, factor = TRUE_PEAK_SEGMENT, TRUE_PEAK_CONTEXT, TRUE_PEAK_OVERSAMPLE
    useful = segment - 2 * context                   # muestras que se aprovechan de cada trozo
    if segment % 2 or context < 1 or useful < 1:
        raise ValueError("TRUE_PEAK_SEGMENT debe ser par y mayor que el doble de TRUE_PEAK_CONTEXT (que debe ser >= 1)")
    turns = _phase_turns(segment)
    frames, channels = samples_2d.shape
    # `first` es la muestra con la que empieza la parte útil del trozo. Se arranca en -1 (una
    # muestra de silencio) para cubrir también el hueco que hay antes de la primera muestra.
    for first in range(-1, frames, useful):
        count = min(useful, frames - first)
        keep = slice(context - 1, context + count + 1)       # la parte útil y una muestra más por lado
        peaks = np.zeros(count, dtype=np.float64)
        for channel in range(channels):
            piece = _slice_with_zeros(samples_2d[:, channel], first - context, first - context + segment)
            tones = np.fft.rfft(piece)               # el trozo, descompuesto en tonos puros
            # Tabla fina: cada fila es una muestra seguida de sus 7 puntos intermedios.
            fine = np.empty((count + 2, factor), dtype=np.float64)
            fine[:, 0] = piece[keep]
            for step, turn in enumerate(turns, start=1):
                fine[:, step] = np.fft.irfft(tones * turn, segment)[keep]   # onda adelantada step/8 de muestra
            heights = _crest_heights(np.abs(fine).ravel())
            # Se sueltan las filas de más (solo estaban para que cada punto tuviera vecinos).
            np.maximum(peaks, heights[factor:-factor].reshape(count, factor).max(axis=1), out=peaks)
        # La fila de la muestra `first + k` (ella y lo que la sigue) es el hueco `first + k + 1`.
        yield first + 1, peaks


def _as_frames(samples: np.ndarray) -> np.ndarray:
    """Acomoda las muestras como matriz (tramas, canales); un arreglo plano cuenta como un canal."""
    arr = np.asarray(samples)
    return arr[:, None] if arr.ndim == 1 else arr


def true_peak_abs(samples: np.ndarray) -> float:
    """Pico real: el valor absoluto más alto entre las muestras y los puntos intermedios (x8)."""
    arr = _as_frames(samples)
    if arr.size == 0:
        return 0.0
    peak = float(np.max(np.abs(arr)))
    for _, gap_peaks in _gap_peak_blocks(arr):
        peak = max(peak, float(gap_peaks.max()))
    return peak


def true_peak_dbfs(samples: np.ndarray, bits: int) -> float:
    """Pico real en dBFS relativo a 2^(bits-1). Nunca es menor que el pico de muestra."""
    peak = true_peak_abs(samples)
    if peak <= 0.0:
        return float("-inf")
    return 20.0 * math.log10(peak / float(1 << (bits - 1)))


def true_peak_per_frame(samples: np.ndarray) -> np.ndarray:
    """Para cada trama, lo más alto que llega la onda junto a ella (la muestra y sus dos huecos).

    Lo usa el limitador como «detector» cuando mirar solo las muestras no basta.
    """
    arr = _as_frames(samples)
    frames = len(arr)
    if frames == 0:
        return np.zeros(0, dtype=np.float64)
    gaps = np.zeros(frames + 1, dtype=np.float64)
    for first, gap_peaks in _gap_peak_blocks(arr):
        gaps[first:first + len(gap_peaks)] = gap_peaks
    sample_peak = np.max(np.abs(arr), axis=1).astype(np.float64)
    return np.maximum(sample_peak, np.maximum(gaps[:-1], gaps[1:]))


def analyze_headroom(samples: np.ndarray, bits: int, ceiling_dbfs: float = DEFAULT_PEAK_CEILING_DBFS) -> dict:
    """Calcula picos y margen libre exacto hasta 0 dBFS y hasta `ceiling_dbfs`."""
    arr = np.asarray(samples, dtype=np.int64)
    lo_full, hi_full = int_bounds_for_bits(bits)
    lo_ceil, hi_ceil = peak_bounds_for_ceiling(bits, ceiling_dbfs)
    if arr.size == 0:
        return {
            "bits": bits, "samples": 0, "min_sample": 0, "max_sample": 0, "max_abs": 0,
            "peak_dbfs": float("-inf"), "headroom_0db_db": float("inf"),
            "headroom_ceiling_db": float("inf"), "ceiling_dbfs": ceiling_dbfs,
            "exceeds_ceiling_samples": 0,
        }
    max_pos = int(arr.max())
    min_neg = int(arr.min())
    max_abs = max(abs(max_pos), abs(min_neg))

    def _max_ratio(lo: int, hi: int) -> Fraction | None:
        cands = []
        if max_pos > 0:
            cands.append(Fraction(hi, max_pos))
        if min_neg < 0:
            cands.append(Fraction(-lo, -min_neg))
        return min(cands) if cands else None

    r0 = _max_ratio(lo_full, hi_full)
    rc = _max_ratio(lo_ceil, hi_ceil)
    exceeds = int(np.count_nonzero((arr < lo_ceil) | (arr > hi_ceil)))
    return {
        "bits": bits,
        "samples": int(arr.size),
        "min_sample": min_neg,
        "max_sample": max_pos,
        "max_abs": max_abs,
        "peak_dbfs": sample_peak_dbfs(arr, bits),
        "ceiling_dbfs": ceiling_dbfs,
        "ceiling_int_bounds": [lo_ceil, hi_ceil],
        "headroom_0db_db": 20.0 * math.log10(float(r0)) if r0 is not None else float("inf"),
        "max_exact_gain_0db": f"{r0.numerator}/{r0.denominator}" if r0 is not None else None,
        "headroom_ceiling_db": 20.0 * math.log10(float(rc)) if rc is not None else float("inf"),
        "max_exact_gain_ceiling": f"{rc.numerator}/{rc.denominator}" if rc is not None else None,
        "exceeds_ceiling_samples": exceeds,
    }


def validate_ceiling_policy(ceiling_dbfs: float, allow_above_minus1db: bool) -> float:
    """Impone la política obligatoria: no superar -1.0 dBFS salvo petición explícita del usuario."""
    if ceiling_dbfs > 0.0:
        raise VolumePolicyError(f"El techo de pico no puede superar 0.0 dBFS (pedido: {ceiling_dbfs:.3f} dBFS)")
    if ceiling_dbfs > DEFAULT_PEAK_CEILING_DBFS + 1e-9 and not allow_above_minus1db:
        raise VolumePolicyError(
            f"Política de seguridad: el techo solicitado ({ceiling_dbfs:.3f} dBFS) supera "
            f"{DEFAULT_PEAK_CEILING_DBFS:.1f} dBFS. Añade --allow-above-minus1db si deseas permitirlo explícitamente."
        )
    if allow_above_minus1db and ceiling_dbfs == DEFAULT_PEAK_CEILING_DBFS:
        return 0.0
    return ceiling_dbfs


def _rolling_forward_max(x: np.ndarray, window: int) -> np.ndarray:
    """Máximo deslizante hacia adelante max_{k in [0, window]} x[i + k] en O(N) con NumPy."""
    n = len(x)
    if window <= 1 or n == 0:
        return x.copy()
    w = min(window, n)
    # Algoritmo de van Herk / Gil-Werman por bloques de longitud w.
    pad = (-n) % w
    padded = np.pad(x, (0, pad), mode="constant", constant_values=0.0).reshape(-1, w)
    prefix = np.maximum.accumulate(padded, axis=1)
    suffix = np.maximum.accumulate(padded[:, ::-1], axis=1)[:, ::-1]
    # Para índice i en [0, n), la ventana [i, i + w - 1] cruza el borde de bloque:
    # max(suffix[i], prefix[i + w - 1]).
    suf_flat = suffix.ravel()[:n]
    pre_flat = prefix.ravel()
    # Extender prefix con el último valor del bloque final
    idx_end = np.minimum(np.arange(n) + (w - 1), len(pre_flat) - 1)
    # Si i y i+w-1 caen en el mismo bloque (múltiplo exacto de w), suffix[i] ya cubre el bloque.
    same_block = (np.arange(n) % w) == 0
    return np.where(same_block, suf_flat, np.maximum(suf_flat, pre_flat[idx_end]))


def _smooth_release(gain_env: np.ndarray, alpha_release: float) -> np.ndarray:
    """Suaviza la recuperación (release) de ganancia preservando reducciones instantáneas (ataque <= instante)."""
    # Recorrido causal rápido con bloques si gain_env es todo 1.0 (atajo sin bucle).
    if np.all(gain_env >= 1.0 - 1e-12):
        return gain_env.copy()
    out = gain_env.copy()
    g = 1.0
    one_minus = 1.0 - alpha_release
    for i in range(len(out)):
        target = float(out[i])
        if target < g:
            g = target
        else:
            g = alpha_release * g + one_minus * target
            if g > target:
                g = target
        out[i] = g
    return out


def apply_linear_gain(
    samples: np.ndarray,
    bits: int,
    p: int,
    q: int,
    *,
    ceiling_dbfs: float = DEFAULT_PEAK_CEILING_DBFS,
    allow_above_minus1db: bool = False,
    allow_irreversible: bool = False,
    original_kept: bool = False,
) -> tuple[np.ndarray, dict]:
    """Aplica escalado lineal exacto redondear(p, q, x) con comprobación estricta de gemelos y techo.

    `original_kept=True` se usa al APLICAR una receta cuyo archivo guarda el original intacto
    (modo `metadata`). En ese caso bajar el volumen (g < 1) está permitido: el audio rebajado se
    redondea y por sí solo no regresa, pero el original no se pierde porque sigue en el archivo.
    La saturación y el techo de pico se vigilan igual que siempre.
    """
    eff_ceiling = validate_ceiling_policy(ceiling_dbfs, allow_above_minus1db)
    lo_full, hi_full = int_bounds_for_bits(bits)
    lo_ceil, hi_ceil = peak_bounds_for_ceiling(bits, eff_ceiling)

    arr = np.asarray(samples, dtype=np.int64)
    y_unclipped = redondear_int64(arr, p, q)
    clipped_mask = (y_unclipped < lo_full) | (y_unclipped > hi_full)
    clipped_count = int(np.count_nonzero(clipped_mask))
    exceed_ceil_mask = (y_unclipped < lo_ceil) | (y_unclipped > hi_ceil)
    exceed_ceil_count = int(np.count_nonzero(exceed_ceil_mask))

    reversible = (p >= q) and (clipped_count == 0)
    warnings_list: list[str] = []

    if p < q and not allow_irreversible and not original_kept:
        raise VolumePolicyError(
            f"Operación rechazada (irreversible): la ganancia {p}/{q} ({20*math.log10(p/q):+.4f} dB) "
            f"es < 1, lo que crea gemelos al redondear (Teorema V2) e impide deshacer exacto. "
            f"Usa --volume-mode metadata para conservar el original exacto o pasa --allow-irreversible."
        )
    if clipped_count > 0 and not allow_irreversible:
        hr = analyze_headroom(arr, bits, eff_ceiling)
        raise VolumePolicyError(
            f"Operación rechazada (saturación irreversible): con ganancia {p}/{q} "
            f"({20*math.log10(p/q):+.4f} dB) saturan {clipped_count} muestras en {bits} bits "
            f"(margen libre hasta 0 dBFS: {hr['headroom_0db_db']:+.4f} dB). El recorte crea gemelos "
            f"(Teorema V3). Reduce la ganancia al margen libre, usa --volume-mode limiter, "
            f"o pasa --allow-irreversible si aceptas recorte con pérdida."
        )

    y_out = np.clip(y_unclipped, lo_full, hi_full)
    out_peak_db = sample_peak_dbfs(y_out, bits)

    if exceed_ceil_count > 0 and not allow_above_minus1db:
        hr = analyze_headroom(arr, bits, DEFAULT_PEAK_CEILING_DBFS)
        raise VolumePolicyError(
            f"Operación rechazada (techo de pico): el pico de salida ({out_peak_db:.3f} dBFS, "
            f"{exceed_ceil_count} muestras por encima de {eff_ceiling:.2f} dBFS) supera el límite de seguridad "
            f"{DEFAULT_PEAK_CEILING_DBFS:.1f} dBFS (margen hasta {DEFAULT_PEAK_CEILING_DBFS:.1f} dBFS: "
            f"{hr['headroom_ceiling_db']:+.4f} dB; margen hasta 0 dBFS: {hr['headroom_0db_db']:+.4f} dB). "
            f"Añade --allow-above-minus1db si deseas permitir picos > -1 dBFS, o usa --volume-mode limiter."
        )

    if not reversible and original_kept and clipped_count == 0:
        # No es un fallo: se está aplicando una receta y el original sigue guardado en el archivo.
        warnings_list.append(
            f"Nota: este audio con el volumen bajado (g={p}/{q}) no regresa por sí solo al original, "
            f"porque al redondear se juntan muestras. El original exacto sigue dentro del archivo "
            f".flow: se recupera con --undo-gain."
        )
    elif not reversible:
        msg = (
            f"AVISO: transformación lineal NO reversible en PCM "
            f"(g={p}/{q}, muestras recortadas={clipped_count}); no podrá deshacerse exactamente."
        )
        warnings_list.append(msg)
        warnings.warn(msg, UserWarning, stacklevel=2)
    else:
        # Comprobación constructiva obligatoria: deshacer exacto en memoria
        restored = redondear_int64(y_out, q, p)
        if not np.array_equal(restored, arr):
            raise RuntimeError("Fallo interno: la inversa exacta redondear(q, p, y) no reprodujo la entrada")

    info = {
        "mode": "linear-exact",
        "gain_num": p,
        "gain_den": q,
        "gain_db": 20.0 * math.log10(p / q),
        "reversible_exact": reversible,
        "clipped_samples": clipped_count,
        "output_peak_dbfs": out_peak_db,
        "peak_ceiling_dbfs": eff_ceiling,
        "warnings": warnings_list,
    }
    return y_out, info


def undo_linear_gain(samples: np.ndarray, p: int, q: int) -> np.ndarray:
    """Inversa exacta de redondear(p, q, x) cuando p >= q > 0 y no hubo saturación."""
    if p < q or q <= 0:
        raise VolumePolicyError("No existe inversa exacta lineal para g < 1 (crea gemelos)")
    return redondear_int64(samples, q, p)


def _limiter_gain_curve(frame_peak: np.ndarray, cap_lin: float, lookahead: int, alpha_rel: float) -> np.ndarray:
    """Curva de ganancia del limitador: cuánto hay que bajar cada trama para no pasar de `cap_lin`.

    `frame_peak` es el «detector»: lo alto que llega cada trama. Las cuentas son exactamente las
    del limitador de la copia de volumen y en el mismo orden; por eso la primera pasada da el
    mismo resultado, bit a bit, que daba antes.
    """
    env_peak = _rolling_forward_max(frame_peak, lookahead)
    g_req = np.minimum(1.0, cap_lin / np.maximum(env_peak, 1e-12))

    # Suavizado de liberación (release) y ataque suave con garantía de nunca exceder g_req
    g_rel = _smooth_release(g_req, alpha_rel)

    # Ventana de ataque suave (media móvil causal + lookahead) sin rebasar nunca g_req instantáneo
    if lookahead > 1 and len(g_rel) > lookahead:
        kernel = np.hanning(lookahead + 2)[1:-1]
        kernel /= kernel.sum()
        g_smooth = np.convolve(np.pad(g_rel, (lookahead // 2, lookahead - 1 - lookahead // 2), mode="edge"),
                               kernel, mode="valid")[:len(g_rel)]
        g_final = np.minimum(g_rel, g_smooth)
        # Asegurar techo estricto en cada muestra individual
        g_inst = np.minimum(1.0, cap_lin / np.maximum(frame_peak, 1e-12))
        g_final = np.minimum(g_final, g_inst)
    else:
        g_final = g_rel
    return g_final


def apply_clean_limiter(
    samples_2d: np.ndarray,
    rate: int,
    bits: int,
    gain_linear: float,
    *,
    ceiling_dbfs: float = DEFAULT_PEAK_CEILING_DBFS,
    allow_above_minus1db: bool = False,
    lookahead_ms: float = 5.0,
    release_ms: float = 80.0,
) -> tuple[np.ndarray, dict]:
    """Limitador de picos lookahead transparente (NumPy puro, determinista).

    Aumenta la sonoridad percibida (LUFS) respetando `ceiling_dbfs` también en el PICO REAL
    (la onda entre muestras, medida con `true_peak_dbfs`), no solo en las muestras:

      1. Primera pasada: el limitador de siempre, que mira las muestras.
      2. Se mide el pico real de lo que salió. Si cumple el techo, se entrega tal cual
         (idéntico bit a bit a lo que entregaba la copia de volumen).
      3. Si no cumple, se repite usando como detector el pico real de cada trama. Si aún sobra
         un poco (por el redondeo o el suavizado), se baja el techo interno eso mismo y se
         repite. Si tras `LIMITER_MAX_PASSES` pasadas no se logra, se rechaza: no se entrega un
         audio que incumpla el techo.

    Es NO reversible en el PCM de salida por sí solo.
    """
    eff_ceiling = validate_ceiling_policy(ceiling_dbfs, allow_above_minus1db)
    lo_ceil, hi_ceil = peak_bounds_for_ceiling(bits, eff_ceiling)
    full_scale = float(1 << (bits - 1))
    # Margen interno: el limitador apunta un poco por debajo del techo pedido.
    internal_ceiling_db = eff_ceiling - LIMITER_TRUE_PEAK_MARGIN_DB
    internal_cap_lin = min(hi_ceil / full_scale, 10.0 ** (internal_ceiling_db / 20.0))

    arr = np.asarray(samples_2d, dtype=np.int64)
    if arr.ndim == 1:
        arr_2d = arr[:, None]
        squeeze = True
    else:
        arr_2d = arr
        squeeze = False

    x_g = (arr_2d.astype(np.float64) / full_scale) * gain_linear
    frame_peak = np.max(np.abs(x_g), axis=1)

    lookahead = max(1, int(round(rate * lookahead_ms / 1000.0)))
    alpha_rel = math.exp(-1.0 / max(1.0, rate * release_ms / 1000.0))

    def limit(detector: np.ndarray, cap_lin: float) -> tuple[np.ndarray, np.ndarray]:
        """Una pasada: calcula la curva de ganancia, la aplica y redondea a enteros."""
        gain_curve = _limiter_gain_curve(detector, cap_lin, lookahead, alpha_rel)
        y_float = x_g * gain_curve[:, None] * full_scale
        return np.clip(np.rint(y_float).astype(np.int64), lo_ceil, hi_ceil), gain_curve

    # Pasada 1: la de siempre (el detector son las muestras).
    y_2d, g_final = limit(frame_peak, internal_cap_lin)
    out_true_peak_db = true_peak_dbfs(y_2d, bits)
    passes = 1

    # Pasadas de corrección: solo si la onda entre muestras se pasó del techo.
    if out_true_peak_db > eff_ceiling:
        detector = true_peak_per_frame(x_g)      # lo alto que llega la onda junto a cada trama
        cap_lin = internal_cap_lin
        step_db = 0.0
        while out_true_peak_db > eff_ceiling:
            if passes >= LIMITER_MAX_PASSES:
                raise VolumePolicyError(
                    f"Operación rechazada (techo de pico real): el limitador no consiguió dejar el pico "
                    f"real en {eff_ceiling:.2f} dBFS o menos tras {passes} pasadas "
                    f"(quedó en {out_true_peak_db:.3f} dBFS). No se entrega un audio que incumpla el techo."
                )
            y_2d, g_final = limit(detector, cap_lin)
            previous_db, out_true_peak_db = out_true_peak_db, true_peak_dbfs(y_2d, bits)
            passes += 1
            excess_db = out_true_peak_db - eff_ceiling           # lo que todavía sobra
            if excess_db > 0.0:
                # Para la siguiente pasada se le quita al techo interno lo que sobra y 0,01 dB más.
                # Pero si esta pasada bajó el pico menos de la mitad de lo que se le había quitado
                # (pasa con audio de 8 bits y techos muy bajos: bajar un poquito no cambia ningún
                # número ya redondeado), se quita el doble que la vez anterior, para no atascarse.
                if previous_db - out_true_peak_db >= 0.5 * step_db:
                    step_db = excess_db + 0.01
                else:
                    step_db = max(excess_db + 0.01, 2.0 * step_db)
                cap_lin *= 10.0 ** (-step_db / 20.0)

    y_int = y_2d[:, 0] if squeeze else y_2d

    gain_red_frames = int(np.count_nonzero(g_final < 1.0 - 1e-9))
    min_gain = float(g_final.min()) if len(g_final) else 1.0
    max_gr_db = 20.0 * math.log10(min_gain) if min_gain > 0 else float("-inf")
    out_peak_db = sample_peak_dbfs(y_int, bits)

    info = {
        "mode": "limiter",
        "gain_linear": gain_linear,
        "gain_db": 20.0 * math.log10(gain_linear),
        "reversible_exact": False,
        "peak_ceiling_dbfs": eff_ceiling,
        "output_peak_dbfs": out_peak_db,
        "output_true_peak_dbfs": out_true_peak_db,
        "true_peak_oversample": TRUE_PEAK_OVERSAMPLE,
        "limiter_passes": passes,
        "frames_with_gain_reduction": gain_red_frames,
        "frames_with_gain_reduction_pct": round(100.0 * gain_red_frames / max(1, len(g_final)), 4),
        "max_gain_reduction_db": round(max_gr_db, 4),
    }
    return y_int, info


def pack_volume_archive(
    inner_flow_archive: bytes,
    *,
    mode: str,
    gain_num: int,
    gain_den: int,
    ceiling_dbfs: float,
    gain_db: float,
    reversible_exact: bool,
    allow_above_minus1db: bool,
    stores_original: bool,
    original_sha256: bytes | None = None,
) -> bytes:
    """Empaqueta un archivo FLOW interno dentro de un contenedor FLOWVOL1."""
    if mode not in VOLUME_MODES:
        raise ValueError(f"Modo de volumen no reconocido: {mode}")
    flags = 0
    if reversible_exact:
        flags |= FLAG_REVERSIBLE
    if allow_above_minus1db:
        flags |= FLAG_ALLOW_ABOVE_MINUS1
    if stores_original:
        flags |= FLAG_STORES_ORIGINAL
    extra = b""
    if original_sha256 is not None:
        if len(original_sha256) != 32:
            raise ValueError("SHA-256 original debe tener exactamente 32 bytes")
        flags |= FLAG_HAS_ORIG_SHA256
        extra = original_sha256
    ceiling_cd = int(round(ceiling_dbfs * 100.0))
    gain_cd = int(round(gain_db * 100.0))
    header = VOLUME_HEADER.pack(
        VOLUME_MAGIC, VOLUME_VERSION, VOLUME_MODES[mode], flags,
        gain_num, gain_den, ceiling_cd, gain_cd,
    )
    return header + extra + inner_flow_archive


def unpack_volume_archive(blob: bytes) -> tuple[dict, bytes]:
    """Desempaqueta un contenedor FLOWVOL1 en (metadatos, archivo_FLOW_interno)."""
    if len(blob) < VOLUME_HEADER.size or blob[:8] != VOLUME_MAGIC:
        raise ValueError("No es un archivo FLOWVOL1 válido")
    magic, version, mode_id, flags, gain_num, gain_den, ceiling_cd, gain_cd = VOLUME_HEADER.unpack_from(blob)
    if version != VOLUME_VERSION or mode_id not in VOLUME_MODE_NAMES or gain_den == 0 or gain_num == 0:
        raise ValueError("Cabecera FLOWVOL1 corrupta o versión no soportada")
    cursor = VOLUME_HEADER.size
    orig_sha = None
    if flags & FLAG_HAS_ORIG_SHA256:
        if cursor + 32 > len(blob):
            raise ValueError("Archivo FLOWVOL1 truncado en huella original")
        orig_sha = bytes(blob[cursor:cursor + 32])
        cursor += 32
    meta = {
        "volume_format": magic.decode("ascii"),
        "volume_version": version,
        "volume_mode": VOLUME_MODE_NAMES[mode_id],
        "gain_num": gain_num,
        "gain_den": gain_den,
        "gain_ratio": f"{gain_num}/{gain_den}",
        "gain_db": round(gain_cd / 100.0, 4),
        "gain_db_exact": 20.0 * math.log10(gain_num / gain_den),
        "peak_ceiling_dbfs": round(ceiling_cd / 100.0, 2),
        "reversible_exact": bool(flags & FLAG_REVERSIBLE),
        "allow_above_minus1db": bool(flags & FLAG_ALLOW_ABOVE_MINUS1),
        "stores_original": bool(flags & FLAG_STORES_ORIGINAL),
        "original_sha256": orig_sha.hex() if orig_sha is not None else None,
        "volume_header_bytes": cursor,
    }
    return meta, bytes(blob[cursor:])
