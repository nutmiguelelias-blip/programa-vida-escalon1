"""Módulo de volumen limpio y verificable para FLOW (codec_nuevo).

Implementa las reglas derivadas del dictamen formal (TeoremasVolumen.lean):
  1. Multiplicar por g = p/q >= 1 y redondear sin saturación es reversible exacto bit a bit
     mediante redondear(q, p, y) (Teoremas V1a, V4a, V4b).
  2. Multiplicar por 0 <= g < 1 o saturar (recortar) crea gemelos y es irreversible sin ficha
     (Teoremas V2a, V2b, V3a, V3b, V3c).
  3. Guardar la ganancia como metadato junto al archivo FLOW intacto es siempre reversible exacto
     para el original, con solo 24 bytes de cabecera adicional (Teorema V5).
  4. Todo audio de salida con volumen aplicado respeta un techo de pico de -1.0 dBFS por defecto,
     salvo que el usuario pase explícitamente `allow_above_minus1db=True`.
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
# Margen de seguridad interno para que el limitador mantenga tanto Sample Peak como True Peak <= techo.
LIMITER_TRUE_PEAK_MARGIN_DB = 0.08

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
    """Convierte ganancia en dB a razón racional exacta reducida (p, q) con p > 0, q > 0."""
    if not math.isfinite(gain_db) or gain_db < -120.0 or gain_db > 60.0:
        raise ValueError("Ganancia en dB fuera del rango permitido [-120, +60] dB")
    linear = 10.0 ** (gain_db / 20.0)
    num = max(1, int(round(linear * denominator)))
    g = math.gcd(num, denominator)
    return num // g, denominator // g


def parse_gain_ratio(text: str) -> tuple[int, int]:
    """Analiza una razón exacta 'p/q' o número positivo en (p, q) reducidos."""
    frac = Fraction(text.strip())
    if frac <= 0:
        raise ValueError("La razón de ganancia debe ser estrictamente positiva")
    if frac.numerator > 0xFFFFFFFF or frac.denominator > 0xFFFFFFFF:
        frac = frac.limit_denominator(1_000_000)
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
) -> tuple[np.ndarray, dict]:
    """Aplica escalado lineal exacto redondear(p, q, x) con comprobación estricta de gemelos y techo."""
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

    if p < q and not allow_irreversible:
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

    if not reversible:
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

    Aumenta la sonoridad percibida (LUFS) respetando estrictamente `ceiling_dbfs`
    (con margen de seguridad adicional para evitar picos entre muestras > techo).
    Es NO reversible en el PCM de salida por sí solo.
    """
    eff_ceiling = validate_ceiling_policy(ceiling_dbfs, allow_above_minus1db)
    lo_ceil, hi_ceil = peak_bounds_for_ceiling(bits, eff_ceiling)
    full_scale = float(1 << (bits - 1))
    # Margen de seguridad interno para mantener True Peak <= eff_ceiling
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
    env_peak = _rolling_forward_max(frame_peak, lookahead)
    g_req = np.minimum(1.0, internal_cap_lin / np.maximum(env_peak, 1e-12))

    # Suavizado de liberación (release) y ataque suave con garantía de nunca exceder g_req
    alpha_rel = math.exp(-1.0 / max(1.0, rate * release_ms / 1000.0))
    g_rel = _smooth_release(g_req, alpha_rel)

    # Ventana de ataque suave (media móvil causal + lookahead) sin rebasar nunca g_req instantáneo
    if lookahead > 1 and len(g_rel) > lookahead:
        kernel = np.hanning(lookahead + 2)[1:-1]
        kernel /= kernel.sum()
        g_smooth = np.convolve(np.pad(g_rel, (lookahead // 2, lookahead - 1 - lookahead // 2), mode="edge"),
                               kernel, mode="valid")[:len(g_rel)]
        g_final = np.minimum(g_rel, g_smooth)
        # Asegurar techo estricto en cada muestra individual
        g_inst = np.minimum(1.0, internal_cap_lin / np.maximum(frame_peak, 1e-12))
        g_final = np.minimum(g_final, g_inst)
    else:
        g_final = g_rel

    y_float = x_g * g_final[:, None] * full_scale
    y_int = np.clip(np.rint(y_float).astype(np.int64), lo_ceil, hi_ceil)
    if squeeze:
        y_int = y_int[:, 0]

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
