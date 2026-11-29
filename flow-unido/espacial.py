"""Mejora ESPACIAL de FLOW: un WAV estéreo normal + una «ficha» que juntos devuelven 4 canales exactos.

Formato JZ4D001. Está escrito siguiendo al pie de la letra la especificación del juez de la
apuesta 4D (`sonido-4d/juez/mejora_juez/ESPECIFICACION.md`): misma transformación, misma
cabecera de 104 bytes, mismas huellas SHA-256, mismas comprobaciones y mismos rechazos.

La idea, en corto
-----------------
Un campo de sonido de 4 canales (W, X, Y, Z) se reparte en dos piezas:

  - la BASE: un WAV estéreo (L, R) corriente, que suena en cualquier equipo;
  - la FICHA (`.jz4d`): los canales X y Z tal cual, detrás de una cabecera de 104 bytes.

Con las dos piezas regresan los 4 canales, muestra por muestra. Con la base sola, no.

Solo se usan sumas, restas y divisiones de números enteros, y cada paso se deshace en orden
inverso, como quien desanda un camino («lifting»). Cuando una suma no cabe en 16 bits NO se
recorta: da la vuelta, igual que el cuentakilómetros de un coche al pasar de 99999 a 00000
(aritmética módulo 65 536). Por eso no se pierde información.

Ojo: que los 4 canales regresen exactos no dice nada de cómo suena la base ni de si se percibe
«espacio». Eso no se ha escuchado ni medido.
"""
from __future__ import annotations

import hashlib
import struct

import numpy as np


MAGIC = b"JZ4D001\x00"                          # 8 bytes: el texto «JZ4D001» y un byte cero
HEADER = struct.Struct("<8sHHIIQHHII32s32s")    # cabecera de la ficha: 104 bytes, sin relleno
VERSION = 1
TRANSFORM_ID = 1                                # la única transformación definida hasta hoy
HEADROOM = 29204                                # ±29 204 ≈ -1 dBFS: margen de reproducción de la base
WAV_HEADER_BYTES = 44                           # cabecera de un WAV «canónico»
MAX_RATE = 192000


def signed16(values: np.ndarray) -> np.ndarray:
    """Deja cada número dentro de 16 bits dando la vuelta: s(v) = ((v + 32768) mod 65536) - 32768."""
    values = np.asarray(values, dtype=np.int64)
    return (values + 32768) % 65536 - 32768


def validate_pcm(values: np.ndarray, channels: int) -> np.ndarray:
    """Comprueba que sea una tabla (tramas x canales) de enteros de 16 bits y la devuelve en int64."""
    values = np.asarray(values)
    if values.ndim != 2 or values.shape[1] != channels:
        raise ValueError("Número de canales o forma incorrectos")
    if not np.issubdtype(values.dtype, np.integer):
        raise ValueError("Las muestras deben ser enteros")
    if np.any(values < -32768) or np.any(values > 32767):
        raise ValueError("Muestra fuera del dominio PCM16")
    return values.astype(np.int64)


def spatial_terms(x: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Lo que X (frente-atrás) y Z (arriba-abajo) aportan a cada oído.

        H[n]  = Z[n] - Z[n-2]                 (antes del inicio todo vale 0)
        gL[n] = X[n] // 4 + H[n] // 8
        gR[n] = X[n] // 4 + H[n-1] // 8

    `//` es la división entera que redondea hacia abajo, también con números negativos.
    """
    high = z.copy()
    high[2:] -= z[:-2]                 # H[n] = Z[n] - Z[n-2]
    high_before = np.zeros_like(high)
    high_before[1:] = high[:-1]        # H[n-1]
    return x // 4 + high // 8, x // 4 + high_before // 8


def encode(values: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Separa el campo (W, X, Y, Z) en base (L, R) y ficha (X, Z).

    Devuelve (base, ficha, base_sin_vuelta). La tercera es la mezcla ANTES de dar la vuelta a
    16 bits; sirve para saber si la base cabe en el margen de reproducción.
    """
    values = validate_pcm(values, 4)
    w, x, y, z = values.T
    g_left, g_right = spatial_terms(x, z)
    right0 = w - y // 2
    raw_base = np.column_stack((right0 + y + g_left, right0 + g_right))
    return signed16(raw_base), values[:, [1, 3]].copy(), raw_base


def decode(base: np.ndarray, ficha: np.ndarray) -> np.ndarray:
    """Con la base (L, R) y la ficha (X, Z) devuelve el campo (W, X, Y, Z) exacto."""
    base = validate_pcm(base, 2)
    ficha = validate_pcm(ficha, 2)
    if base.shape != ficha.shape:
        raise ValueError("Base y ficha deben contener las mismas tramas")
    x, z = ficha.T
    g_left, g_right = spatial_terms(x, z)
    left0 = signed16(base[:, 0] - g_left)
    right0 = signed16(base[:, 1] - g_right)
    # El orden es parte del formato: PRIMERO se acomoda Y en 16 bits y DESPUÉS se divide entre 2.
    y = signed16(left0 - right0)
    w = signed16(right0 + y // 2)
    return np.column_stack((w, x, y, z))


def pcm_bytes(values: np.ndarray) -> bytes:
    """Las muestras como bytes: 16 bits con signo, little-endian, canales intercalados."""
    return np.ascontiguousarray(values, dtype="<i2").tobytes()


def wav_bytes(values: np.ndarray, rate: int) -> bytes:
    """Arma un WAV canónico: cabecera de 44 bytes y, detrás, las muestras PCM de 16 bits."""
    values = validate_pcm(values, values.shape[1])
    channels = values.shape[1]
    if not 1 <= rate <= MAX_RATE:
        raise ValueError("Frecuencia fuera del perfil (debe estar entre 1 y 192 000 Hz)")
    data = pcm_bytes(values)
    if len(data) > 0xFFFFFFFF - 36:
        raise ValueError("Este perfil no implementa RF64 (el WAV pasaría de 4 GiB)")
    return (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt "
            + struct.pack("<IHHIIHH", 16, 1, channels, rate, rate * channels * 2, channels * 2, 16)
            + b"data" + struct.pack("<I", len(data)) + data)


def read_wav_bytes(blob: bytes, channels: int) -> tuple[np.ndarray, int]:
    """Lee un WAV canónico (cabecera de 44 bytes + PCM16). Cualquier otra variante se rechaza.

    El perfil es pequeño a propósito: no admite metadatos extra, RF64, otros tipos de PCM ni
    longitudes que no cuadren. Es preferible negarse a interpretar algo en silencio.
    """
    if len(blob) < WAV_HEADER_BYTES or blob[:4] != b"RIFF" or blob[8:16] != b"WAVEfmt ":
        raise ValueError("Se requiere WAV RIFF canónico (cabecera de 44 bytes, PCM de 16 bits)")
    riff_size, = struct.unpack_from("<I", blob, 4)
    fmt_size, fmt, found_channels, rate, byte_rate, align, bits = struct.unpack_from("<IHHIIHH", blob, 16)
    data_size, = struct.unpack_from("<I", blob, 40)
    if fmt_size == 16 and fmt == 1 and bits == 16 and found_channels != channels:
        raise ValueError(f"Cabecera WAV no válida: se esperaban {channels} canales y el archivo tiene {found_channels}")
    if (riff_size != len(blob) - 8 or fmt_size != 16 or fmt != 1
            or found_channels != channels or not 1 <= rate <= MAX_RATE or bits != 16
            or byte_rate != rate * channels * 2 or align != channels * 2
            or blob[36:40] != b"data" or data_size != len(blob) - WAV_HEADER_BYTES
            or data_size % align):
        raise ValueError("Cabecera o longitud WAV no válidas (se requiere WAV canónico de 44 bytes, "
                         "PCM entero de 16 bits, sin metadatos extra)")
    samples = np.frombuffer(blob[WAV_HEADER_BYTES:], dtype="<i2").reshape(-1, channels)
    return samples.astype(np.int64), rate


def _pack_pair(values: np.ndarray, base: np.ndarray, ficha: np.ndarray, rate: int) -> tuple[bytes, bytes]:
    """Escribe las dos piezas: el WAV base y la ficha con su cabecera de 104 bytes."""
    base_blob = wav_bytes(base, rate)
    header = HEADER.pack(
        MAGIC,                                         #  0: firma «JZ4D001» + cero
        VERSION,                                       #  8: versión = 1
        HEADER.size,                                   # 10: tamaño de la cabecera = 104
        0,                                             # 12: banderas = 0
        rate,                                          # 16: frecuencia de muestreo
        len(values),                                   # 20: número de tramas
        16,                                            # 28: bits por muestra
        2,                                             # 30: canales de la ficha
        TRANSFORM_ID,                                  # 32: identificador de transformación = 1
        0,                                             # 36: reservado = 0
        hashlib.sha256(base_blob).digest(),            # 40: huella del WAV base completo
        hashlib.sha256(pcm_bytes(values)).digest(),    # 72: huella del PCM original W,X,Y,Z
    )
    return base_blob, header + pcm_bytes(ficha)        # 104: X0,Z0,X1,Z1,...


def serialize_pair(values: np.ndarray, rate: int) -> tuple[bytes, bytes]:
    """Campo de 4 canales -> (bytes del WAV base, bytes de la ficha)."""
    base, ficha, _ = encode(values)
    return _pack_pair(validate_pcm(values, 4), base, ficha, rate)


def deserialize_pair(base_blob: bytes, ficha_blob: bytes) -> tuple[np.ndarray, int]:
    """(WAV base, ficha) -> (campo de 4 canales, frecuencia). Rechaza cualquier cosa que no cuadre."""
    if len(ficha_blob) < HEADER.size:
        raise ValueError("Ficha truncada")
    (magic, version, size, flags, rate, frames, bits, channels, transform,
     reserved, base_sha, source_sha) = HEADER.unpack_from(ficha_blob)
    # Solo se aceptan los valores conocidos, y la longitud debe ser exacta (ni un byte de más).
    if (magic != MAGIC or version != VERSION or size != HEADER.size or flags != 0
            or bits != 16 or channels != 2 or transform != TRANSFORM_ID or reserved != 0
            or len(ficha_blob) != HEADER.size + 4 * frames):
        raise ValueError("Formato, campos o longitud de ficha incorrectos")
    # La huella ata la ficha a SU base: no se pueden mezclar piezas de parejas distintas.
    if hashlib.sha256(base_blob).digest() != base_sha:
        raise ValueError("La ficha no corresponde a esta base")
    base, wav_rate = read_wav_bytes(base_blob, 2)
    if wav_rate != rate or len(base) != frames:
        raise ValueError("Frecuencia o longitud de pareja incoherente")
    ficha = np.frombuffer(ficha_blob[HEADER.size:], dtype="<i2").reshape(-1, 2)
    values = decode(base, ficha)
    # Última comprobación: lo reconstruido debe tener la huella del original.
    if hashlib.sha256(pcm_bytes(values)).digest() != source_sha:
        raise ValueError("La reconstrucción no coincide con la huella de origen")
    return values, rate


def encode_spatial(field_wav: bytes, *, allow_wrap: bool = False) -> tuple[bytes, bytes, dict]:
    """Lo que hace `flow.py encode-spatial`: de un WAV de 4 canales saca (base, ficha, resumen).

    Igual que el constructor del juez, se niega si la base no cabe en el margen de reproducción
    (±29 204): no recorta ni cambia el volumen por su cuenta. Con `allow_wrap=True` se escribe de
    todos modos: los 4 canales siguen regresando exactos, pero la base puede sonar con saltos.
    """
    values, rate = read_wav_bytes(field_wav, 4)
    base, ficha, raw_base = encode(values)
    outside = int(np.count_nonzero(np.abs(raw_base) > HEADROOM))
    wrapped = int(np.count_nonzero(base != raw_base))
    if outside and not allow_wrap:
        raise ValueError(
            f"La base estéreo no cumple el margen de reproducción: {outside} muestras pasan de ±{HEADROOM} "
            f"({wrapped} ni siquiera caben en 16 bits). No se recorta. Baja el volumen del campo de 4 canales "
            f"y vuelve a intentarlo, o usa --allow-wrap si solo te importa recuperar los 4 canales exactos "
            f"(la base podría sonar con saltos)."
        )
    base_blob, ficha_blob = _pack_pair(values, base, ficha, rate)
    # Antes de entregar se comprueba la vuelta completa, leyendo los mismos bytes que se van a escribir.
    restored, _ = deserialize_pair(base_blob, ficha_blob)
    if not np.array_equal(restored, values):
        raise ValueError("Verificación interna fallida: la pareja no devolvió los 4 canales exactos")
    warnings = []
    if outside:
        warnings.append(
            f"AVISO: {outside} muestras de la base pasan del margen de reproducción (±{HEADROOM}) y {wrapped} "
            f"dieron la vuelta a 16 bits. La recuperación de los 4 canales es exacta, pero la base puede "
            f"sonar con saltos."
        )
    summary = {
        "format": "JZ4D001", "frames": len(values), "sample_rate": rate, "bits": 16,
        "base_channels": 2, "token_channels": 2,
        "base_bytes": len(base_blob), "token_bytes": len(ficha_blob),
        "pair_bytes": len(base_blob) + len(ficha_blob),
        "base_sha256": hashlib.sha256(base_blob).hexdigest(),
        "source_pcm_sha256": hashlib.sha256(pcm_bytes(values)).hexdigest(),
        "base_peak": int(np.max(np.abs(base))) if base.size else 0,
        "headroom_limit": HEADROOM,
        "base_samples_outside_headroom": outside,
        "base_samples_wrapped": wrapped,
        "exact_roundtrip_checked": True,
        "warnings": warnings,
    }
    return base_blob, ficha_blob, summary


def decode_spatial(base_wav: bytes, ficha_blob: bytes) -> tuple[bytes, dict]:
    """Lo que hace `flow.py decode-spatial`: de (base, ficha) saca (WAV de 4 canales, resumen)."""
    values, rate = deserialize_pair(base_wav, ficha_blob)
    field_wav = wav_bytes(values, rate)
    summary = {
        "format": "JZ4D001", "frames": len(values), "sample_rate": rate, "bits": 16,
        "field_channels": 4, "field_bytes": len(field_wav),
        "field_sha256": hashlib.sha256(field_wav).hexdigest(),
        "source_pcm_sha256": hashlib.sha256(pcm_bytes(values)).hexdigest(),
        "base_sha256": hashlib.sha256(base_wav).hexdigest(),
        "hashes_verified": True,
    }
    return field_wav, summary
