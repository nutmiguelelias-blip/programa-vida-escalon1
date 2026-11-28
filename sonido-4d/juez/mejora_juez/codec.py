"""Base estéreo + ficha exacta: lifting PCM16 módulo 65536, sin saturación."""
from __future__ import annotations

import hashlib
import struct
from pathlib import Path

import numpy as np

MAGIC = b"JZ4D001\x00"
HEADER = struct.Struct("<8sHHIIQHHII32s32s")
HEADROOM = 29204


def signed16(values: np.ndarray) -> np.ndarray:
    """Representante canónico: el contador vuelve al inicio al pasar de 32767."""
    values = np.asarray(values, dtype=np.int64)
    return (values + 32768) % 65536 - 32768


def validate_pcm(values: np.ndarray, channels: int) -> np.ndarray:
    values = np.asarray(values)
    if values.ndim != 2 or values.shape[1] != channels:
        raise ValueError("Número de canales o forma incorrectos")
    if not np.issubdtype(values.dtype, np.integer):
        raise ValueError("Las muestras deben ser enteros")
    if np.any(values < -32768) or np.any(values > 32767):
        raise ValueError("Muestra fuera del dominio PCM16")
    return values.astype(np.int64)


def spatial_terms(x: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Filtros enteros de C, con estado inicial cero y división hacia -infinito."""
    previous_z = np.zeros_like(z)
    previous_z[2:] = z[:-2]
    high_z = z - previous_z
    delayed_high_z = np.zeros_like(z)
    delayed_high_z[1:] = high_z[:-1]
    return x // 4 + high_z // 8, x // 4 + delayed_high_z // 8


def encode(values: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    values = validate_pcm(values, 4)
    w, x, y, z = values.T
    gl, gr = spatial_terms(x, z)
    right0 = w - y // 2
    raw_base = np.column_stack((right0 + y + gl, right0 + gr))
    return signed16(raw_base), values[:, [1, 3]].copy(), raw_base


def decode(base: np.ndarray, ficha: np.ndarray) -> np.ndarray:
    base = validate_pcm(base, 2)
    ficha = validate_pcm(ficha, 2)
    if base.shape != ficha.shape:
        raise ValueError("Base y ficha deben contener las mismas tramas")
    x, z = ficha.T
    gl, gr = spatial_terms(x, z)
    left0 = signed16(base[:, 0] - gl)
    right0 = signed16(base[:, 1] - gr)
    # Normalizar Y ANTES de dividir evita el fallo del lifting entero de C.
    y = signed16(left0 - right0)
    w = signed16(right0 + y // 2)
    return np.column_stack((w, x, y, z))


def pcm_bytes(values: np.ndarray) -> bytes:
    return np.ascontiguousarray(values, dtype="<i2").tobytes()


def wav_bytes(values: np.ndarray, rate: int) -> bytes:
    values = validate_pcm(values, values.shape[1])
    channels = values.shape[1]
    if not 1 <= rate <= 192000:
        raise ValueError("Frecuencia fuera del perfil")
    data = pcm_bytes(values)
    if len(data) > 0xFFFFFFFF - 36:
        raise ValueError("Este perfil no implementa RF64")
    return (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt "
            + struct.pack("<IHHIIHH", 16, 1, channels, rate,
                          rate * channels * 2, channels * 2, 16)
            + b"data" + struct.pack("<I", len(data)) + data)


def read_wav_bytes(blob: bytes, channels: int) -> tuple[np.ndarray, int]:
    """Perfil deliberadamente pequeño: WAV canónico de 44 bytes + PCM16."""
    if len(blob) < 44 or blob[:4] != b"RIFF" or blob[8:16] != b"WAVEfmt ":
        raise ValueError("Se requiere WAV RIFF canónico")
    riff_size, = struct.unpack_from("<I", blob, 4)
    fmt_size, fmt, ch, rate, byte_rate, align, bits = struct.unpack_from("<IHHIIHH", blob, 16)
    data_size, = struct.unpack_from("<I", blob, 40)
    if (riff_size != len(blob) - 8 or fmt_size != 16 or fmt != 1
            or ch != channels or not 1 <= rate <= 192000 or bits != 16
            or byte_rate != rate * channels * 2 or align != channels * 2
            or blob[36:40] != b"data" or data_size != len(blob) - 44
            or data_size % align):
        raise ValueError("Cabecera o longitud WAV no válidas")
    return np.frombuffer(blob[44:], dtype="<i2").reshape(-1, channels).astype(np.int64), rate


def read_wav(path: Path, channels: int) -> tuple[np.ndarray, int]:
    return read_wav_bytes(path.read_bytes(), channels)


def serialize_pair(values: np.ndarray, rate: int) -> tuple[bytes, bytes]:
    base, ficha, _ = encode(values)
    base_blob = wav_bytes(base, rate)
    ficha_blob = HEADER.pack(MAGIC, 1, HEADER.size, 0, rate, len(values), 16, 2,
                             1, 0, hashlib.sha256(base_blob).digest(),
                             hashlib.sha256(pcm_bytes(values)).digest()) + pcm_bytes(ficha)
    return base_blob, ficha_blob


def deserialize_pair(base_blob: bytes, ficha_blob: bytes) -> tuple[np.ndarray, int]:
    if len(ficha_blob) < HEADER.size:
        raise ValueError("Ficha truncada")
    (magic, version, size, flags, rate, frames, bits, channels, transform,
     reserved, base_sha, source_sha) = HEADER.unpack_from(ficha_blob)
    if (magic != MAGIC or version != 1 or size != HEADER.size or flags != 0
            or bits != 16 or channels != 2 or transform != 1 or reserved != 0
            or len(ficha_blob) != HEADER.size + 4 * frames):
        raise ValueError("Formato, campos o longitud de ficha incorrectos")
    if hashlib.sha256(base_blob).digest() != base_sha:
        raise ValueError("La ficha no corresponde a esta base")
    base, wav_rate = read_wav_bytes(base_blob, 2)
    if wav_rate != rate or len(base) != frames:
        raise ValueError("Frecuencia o longitud de pareja incoherente")
    ficha = np.frombuffer(ficha_blob[HEADER.size:], dtype="<i2").reshape(-1, 2)
    values = decode(base, ficha)
    if hashlib.sha256(pcm_bytes(values)).digest() != source_sha:
        raise ValueError("La reconstrucción no coincide con la huella de origen")
    return values, rate
