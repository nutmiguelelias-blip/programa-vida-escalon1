"""FLOW: lossless WAVE coding and byte-exact archiving of original music files.

Versión unida (flow-unido). Reúne en un solo códec:
  - el FLOW original (modos auto, store, enigma-native, enigma y enigma-pareja);
  - VOLUMEN: receta de ganancia, subida exacta y limitador (volume.py, contenedor FLOWVOL1);
  - SEMILLA: modos semilla y semilla-nativa (semilla_param.py, semilla_lpc.py, formula.py);
  - ESPACIAL: WAV estéreo normal + ficha .jz4d que juntos devuelven 4 canales exactos (espacial.py).
Sin opciones nuevas escribe archivos idénticos, byte a byte, a los del FLOW original.
"""

import argparse
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import zlib

import numpy as np

from bands import decode_bands, describe_bands, encode_bands
from espacial import decode_spatial, encode_spatial
from rice import decode_rice, encode_rice
from semilla_lpc import decode_lpc_pcm16, encode_lpc_pcm16
from semilla_param import decode_parametric, describe_parametric, detect_parametric
from tone import COEF_UNIT, HEADER as TONE_HEADER, decode_tone, encode_tone
from verbatim_flac import SEED_PROFILES, decode_flac, encode_flac
from volume import (
    DEFAULT_PEAK_CEILING_DBFS,
    TRUE_PEAK_OVERSAMPLE,
    VOLUME_MAGIC,
    VOLUME_MODES,
    VolumePolicyError,
    analyze_headroom,
    apply_clean_limiter,
    apply_linear_gain,
    gain_db_to_ratio,
    pack_volume_archive,
    parse_gain_ratio,
    peak_bounds_for_ceiling,
    sample_peak_dbfs,
    true_peak_dbfs,
    undo_linear_gain,
    unpack_volume_archive,
    validate_ceiling_policy,
)
from words import PCM_BITS, decode_words, deflate_decode, encode_words


MAGIC = b"FLOWWAV1"
MUSIC_MAGIC = b"FLOWMUS1"
READABLE_SIGNATURES = {MAGIC, b"VIDAWV01"}
ARCHIVE_HEADER = struct.Struct("<8sQ32sc")
PCM_HEADER = struct.Struct("<IHHQQQ")
CHANNEL_HEADER = struct.Struct("<BQQ")
PCM_GUID = bytes.fromhex("0100000000001000800000aa00389b71")
RAW_FORMATS = {"u8": 8, "s16le": 16, "s24le": 24, "s32le": 32}
STORAGE = {b"R": "literal", b"Z": "deflate", b"P": "pcm", b"F": "pcm_flac",
           b"J": "pcm_left_difference", b"S": "seed_parametric", b"L": "seed_lpc_native"}
MUSIC_MODES = ("auto", "store", "enigma-native", "enigma", "enigma-pareja",
               "semilla-nativa", "semilla")
PCM_MODES = ("auto", "enigma-native", "enigma", "enigma-pareja", "semilla-nativa", "semilla")
CHANNEL_METHODS = {
    0: "literal",
    1: "prediction",
    3: "period",
    4: "period_prediction",
    6: "tone",
    7: "block_rice",
    8: "enigma_bands",
}


@dataclass(frozen=True)
class Layout:
    rate: int
    channels: int
    bits: int
    start: int
    end: int
    frames: int


def is_wave(blob):
    return len(blob) >= 12 and blob[:4] in (b"RIFF", b"RIFX", b"RF64", b"BW64") and blob[8:12] == b"WAVE"


def pcm_layout(blob):
    """Locate one standard little-endian integer PCM data chunk."""
    if not is_wave(blob) or blob[:4] != b"RIFF":
        return None
    limit = 8 + int.from_bytes(blob[4:8], "little")
    if not 12 <= limit <= len(blob):
        return None

    cursor = 12
    format_info = None
    data_bounds = None
    while cursor + 8 <= limit:
        tag, length = struct.unpack_from("<4sI", blob, cursor)
        start = cursor + 8
        end = start + length
        if end > limit:
            return None
        if tag == b"fmt ":
            if format_info is not None or length < 16:
                return None
            fmt, channels, rate, _, align, bits = struct.unpack_from("<HHIIHH", blob, start)
            if fmt == 0xFFFE:
                if length < 40 or int.from_bytes(blob[start + 16:start + 18], "little") < 22:
                    return None
                if blob[start + 24:start + 40] != PCM_GUID:
                    return None
            elif fmt != 1:
                return None
            if not channels or not rate or bits not in PCM_BITS or align != channels * (bits // 8):
                return None
            format_info = (rate, channels, bits, align)
        elif tag == b"data":
            if data_bounds is not None:
                return None
            data_bounds = (start, end)
        cursor = min(end + (length & 1), limit)

    if cursor != limit or format_info is None or data_bounds is None:
        return None
    rate, channels, bits, align = format_info
    start, end = data_bounds
    frames, extra = divmod(end - start, align)
    if extra:
        return None
    return Layout(rate, channels, bits, start, end, frames)


def wrap_pcm(data, sample_format, rate, channels):
    """Construct an ordinary RIFF/WAVE file without changing any sample bytes."""
    bits = RAW_FORMATS.get(sample_format)
    if bits is None or rate < 1 or channels < 1:
        raise ValueError("Invalid PCM format, sample rate or channel count")
    align = channels * (bits // 8)
    byte_rate = rate * align
    if align > 0xFFFF or byte_rate > 0xFFFFFFFF:
        raise ValueError("PCM geometry exceeds RIFF/WAVE field limits")
    if len(data) % align:
        raise ValueError("PCM input ends in an incomplete interleaved frame")
    pad = len(data) % 2
    riff_size = 36 + len(data) + pad
    if riff_size > 0xFFFFFFFF:
        raise ValueError("PCM input exceeds the RIFF/WAVE size limit")
    header = (b"RIFF" + struct.pack("<I", riff_size) + b"WAVEfmt "
              + struct.pack("<IHHIIHH", 16, 1, channels, rate, byte_rate, align, bits)
              + b"data" + struct.pack("<I", len(data)))
    return b"".join((header, data, bytes(pad)))


def require_pcm(wav):
    layout = pcm_layout(wav)
    if layout is None:
        raise ValueError("Expected a RIFF/WAVE file with one interleaved integer PCM data chunk")
    return layout


def sample_info(wav, frame, channel):
    """Read one stored word without conversion to a floating-point amplitude."""
    meta = require_pcm(wav)
    if not 0 <= frame < meta.frames or not 0 <= channel < meta.channels:
        raise ValueError("PCM frame or channel index out of range (zero-based)")
    width = meta.bits // 8
    start = meta.start + (frame * meta.channels + channel) * width
    word = wav[start:start + width]
    unsigned = int.from_bytes(word, "little")
    value = int.from_bytes(word, "little", signed=meta.bits != 8)
    time = Fraction(frame, meta.rate)
    return {
        "frame": frame, "channel": channel, "sample_rate": meta.rate, "bits": meta.bits,
        "format": "u8" if meta.bits == 8 else f"s{meta.bits}le",
        "value": value, "centered_value": value - 128 if meta.bits == 8 else value,
        "bytes_hex": word.hex(), "bit_word": f"{unsigned:0{meta.bits}b}",
        "time_seconds": f"{time.numerator}/{time.denominator}",
    }


def unpack_channel(lanes, bits):
    if bits == 8:
        return lanes[:, 0].astype(np.int64) - 128
    values = np.zeros(len(lanes), dtype=np.int64)
    for lane in range(bits // 8):
        values |= lanes[:, lane].astype(np.int64) << (8 * lane)
    sign = 1 << (bits - 1)
    return (values ^ sign) - sign


def pack_channel(values, bits):
    if bits == 8:
        return (values + 128).astype(np.uint8).tobytes()
    lanes = np.empty((len(values), bits // 8), dtype=np.uint8)
    for lane in range(bits // 8):
        lanes[:, lane] = (values >> (8 * lane)) & 255
    return lanes.tobytes()


def signed_residue(values, bits):
    """Return the signed representative of each integer modulo 2**bits."""
    half = 1 << (bits - 1)
    return ((values + half) & (2 * half - 1)) - half


def prime_factors(value):
    divisor = 2
    while divisor * divisor <= value:
        if value % divisor == 0:
            yield divisor
            while value % divisor == 0:
                value //= divisor
        divisor = 3 if divisor == 2 else divisor + 2
    if value > 1:
        yield value


def exact_period(samples):
    period = len(samples)
    for factor in prime_factors(period):
        while period % factor == 0:
            shorter = period // factor
            if not np.array_equal(samples[:period - shorter], samples[shorter:period]):
                break
            period = shorter
    return period


def encode_channel(samples, rate, bits, *, try_bands=False):
    count = len(samples)
    period = exact_period(samples)
    prefix = samples[:period]
    options = [
        (0, count, pack_channel(samples, bits)),
        (1, count, encode_words(samples, bits)),
        (3, period, zlib.compress(pack_channel(prefix, bits), 6)),
    ]
    if period < count:
        options.append((4, period, encode_words(prefix, bits)))
    tone = encode_tone(samples, rate, bits)
    if tone is not None:
        options.append((6, count, tone))
    method, stored_count, payload = min(options, key=lambda option: len(option[2]))
    block_payload = encode_rice(samples, bits, len(payload))
    if block_payload is not None:
        method, stored_count, payload = 7, count, block_payload
    if try_bands:
        band_payload = encode_bands(samples, bits, len(payload))
        if band_payload is not None and len(band_payload) < len(payload):
            method, stored_count, payload = 8, count, band_payload
    descriptor = CHANNEL_HEADER.pack(method, stored_count, len(payload))
    return descriptor + payload, CHANNEL_METHODS[method]


def encode(data, *, profile=None):
    if not is_wave(data):
        raise ValueError("Expected a WAVE container")

    digest = hashlib.sha256(data).digest()
    modes = [(b"R", data), (b"Z", zlib.compress(data, 6))]
    meta = pcm_layout(data)
    if profile is not None and (meta is None or not meta.frames):
        raise ValueError("Enigma modes require nonempty little-endian integer PCM WAVE")
    methods = []
    pair_methods = []
    diagnostics = {}
    if meta is not None and meta.frames:
        source = np.frombuffer(data, dtype=np.uint8, count=meta.end - meta.start, offset=meta.start)
        source = source.reshape(meta.frames, meta.channels, meta.bits // 8)
        container_data = zlib.compress(data[:meta.start] + data[meta.end:], 6)
        pcm_header = PCM_HEADER.pack(meta.rate, meta.channels, meta.bits, meta.start,
                                     len(data) - meta.end, len(container_data))
        pcm_raw = bytes(memoryview(data)[meta.start:meta.end])

        # Modo semilla / semilla-nativa: intenta primero detección paramétrica exacta
        parametric_hit = None
        if profile in ("semilla", "semilla-nativa"):
            parametric_hit = detect_parametric(pcm_raw, meta.channels, meta.bits)
            if parametric_hit is not None:
                param_payload, param_meta = parametric_hit
                param_body = b"".join([pcm_header, container_data, param_payload])
                modes.append((b"S", param_body))
                diagnostics = {
                    "seed_parametric": param_meta,
                    "seed_parametric_payload_bytes": len(param_payload),
                    "seed_parametric_archive_bytes": ARCHIVE_HEADER.size + len(param_body),
                }

        if parametric_hit is None:
            channels = []
            for channel in range(meta.channels):
                samples = unpack_channel(source[:, channel, :], meta.bits)
                part, method = encode_channel(samples, meta.rate, meta.bits, try_bands=profile is not None)
                channels.append(part)
                methods.append(method)
            separate = b"".join([pcm_header, container_data, *channels])
            modes.append((b"P", separate))
            if profile is not None:
                if profile in ("enigma-pareja", "semilla", "semilla-nativa") and meta.channels == 2:
                    left = unpack_channel(source[:, 0, :], meta.bits)
                    right = unpack_channel(source[:, 1, :], meta.bits)
                    difference = signed_residue(right - left, meta.bits)
                    part, method = encode_channel(difference, meta.rate, meta.bits, try_bands=True)
                    pair_methods = [methods[0], method]
                    paired = b"".join([pcm_header, container_data, channels[0], part])
                    modes.append((b"J", paired))
                if profile in ("semilla", "semilla-nativa") and meta.bits == 16 and meta.channels in (1, 2):
                    lpc_blob, lpc_stats = encode_lpc_pcm16(pcm_raw, meta.channels)
                    lpc_body = b"".join([pcm_header, container_data, lpc_blob])
                    modes.append((b"L", lpc_body))
                    diagnostics["seed_lpc_native_archive_bytes"] = ARCHIVE_HEADER.size + len(lpc_body)
                    diagnostics["seed_lpc_stats"] = lpc_stats
                native_mode, native_body = min(modes, key=lambda item: len(item[1]))
                diagnostics.update({
                    "native_wav_archive_bytes": ARCHIVE_HEADER.size + len(native_body),
                    "native_channel_methods": {b"P": methods, b"J": pair_methods}.get(native_mode, []),
                    "flac_archive_bytes": None,
                })
                if pair_methods:
                    diagnostics.update(separate_bytes=ARCHIVE_HEADER.size + len(separate),
                                       left_difference_bytes=ARCHIVE_HEADER.size + len(paired))
                if profile in ("enigma", "enigma-pareja", "semilla"):
                    budget = len(native_body) - len(pcm_header) - len(container_data)
                    if budget > 256:
                        flac_profiles = SEED_PROFILES if profile == "semilla" else None
                        flac = encode_flac(pcm_raw, meta.rate, meta.channels, meta.bits, budget,
                                           profiles=flac_profiles)
                        if flac is not None and len(flac) < budget:
                            flac_body = b"".join([pcm_header, container_data, flac])
                            modes.append((b"F", flac_body))
                            diagnostics["flac_archive_bytes"] = ARCHIVE_HEADER.size + len(flac_body)

    mode, body = min(modes, key=lambda item: len(item[1]))
    archive = ARCHIVE_HEADER.pack(MAGIC, len(data), digest, mode) + body
    summary = {
        "archive_bytes": len(archive), "wav_bytes": len(data), "sha256": digest.hex(),
        "storage": STORAGE[mode], "channel_methods": {b"P": methods, b"J": pair_methods}.get(mode, []),
    }
    if diagnostics:
        summary["enigma"] = diagnostics
    return archive, summary


def encode_music(data, mode="auto"):
    """Preserve an entire source file, using PCM coding for WAVE when requested."""
    if mode not in MUSIC_MODES:
        raise ValueError("Unrecognized music mode")
    wave = is_wave(data)
    if mode in ("enigma-native", "enigma", "enigma-pareja", "semilla-nativa", "semilla"):
        archive, summary = encode(data, profile=mode)
    elif wave and mode == "auto":
        archive, summary = encode(data)
    else:
        storage, body = b"R", data
        if mode == "auto":
            compressed = zlib.compress(data, 6)
            if len(compressed) < len(data):
                storage, body = b"Z", compressed
        digest = hashlib.sha256(data).digest()
        signature = MAGIC if wave else MUSIC_MAGIC
        archive = ARCHIVE_HEADER.pack(signature, len(data), digest, storage) + body
        summary = {"archive_bytes": len(archive), "storage": STORAGE[storage], "sha256": digest.hex()}
        if wave:
            summary.update(wav_bytes=len(data), channel_methods=[])
        else:
            summary.update(type="original_file", original_bytes=len(data))
    if decode(archive, len(data), allow_music=True) != data:
        raise ValueError("Archive did not reproduce the original file")
    return archive, summary


def decode_channel(method, payload, stored_count, bits):
    if method == 0:
        raw = payload
    elif method == 3:
        raw = deflate_decode(payload, stored_count * (bits // 8))
    else:
        if method == 6:
            samples = decode_tone(payload, stored_count, bits)
        elif method == 7:
            samples = decode_rice(payload, stored_count, bits)
        elif method == 8:
            samples = decode_bands(payload, stored_count, bits)
        else:
            samples = decode_words(payload, stored_count, bits)
        raw = pack_channel(samples, bits)
    if len(raw) != stored_count * (bits // 8):
        raise ValueError("Invalid channel length")
    return np.frombuffer(raw, np.uint8).reshape(stored_count, bits // 8)


def describe_channel(channel, method, payload, rate, stored_count, bits):
    description = {
        "channel": channel + 1, "method": CHANNEL_METHODS[method], "payload_bytes": len(payload),
    }
    if method == 6:
        _, flags, period, step, sine, cosine, dc = TONE_HEADER.unpack_from(payload)
        description.update({
            "frequency_hz": rate * step / period, "period_frames": period,
            "amplitude": math.hypot(sine, cosine) / COEF_UNIT,
            "phase_degrees": math.degrees(math.atan2(cosine, sine)), "dc": dc / COEF_UNIT,
            "residuals": bool(flags & 127),
        })
    elif method == 8:
        description["bands"] = describe_bands(payload, stored_count, bits)
    return description


def restore_pcm(body, original_size, inspect, *, mode=b"P"):
    if len(body) < PCM_HEADER.size:
        raise ValueError("Truncated PCM header")
    rate, channels, bits, prefix, suffix, compressed_size = PCM_HEADER.unpack_from(body)
    cursor = PCM_HEADER.size + compressed_size
    if cursor > len(body) or not rate or not channels or bits not in PCM_BITS:
        raise ValueError("Invalid PCM geometry")
    if prefix < 12 or prefix + suffix >= original_size:
        raise ValueError("Invalid WAVE boundaries")
    width = bits // 8
    frames, remainder = divmod(original_size - prefix - suffix, channels * width)
    if not frames or remainder:
        raise ValueError("Invalid frame count")
    container_data = deflate_decode(body[PCM_HEADER.size:cursor], prefix + suffix)
    if mode == b"J" and channels != 2:
        raise ValueError("Paired PCM requires two channels")
    if mode == b"F":
        pcm = decode_flac(body[cursor:], rate, channels, bits, frames)
        if len(pcm) != frames * channels * width:
            raise ValueError("Invalid decoded FLAC length")
        descriptions = []
    elif mode == b"S":
        payload = bytes(body[cursor:])
        pcm = decode_parametric(payload, frames, channels, bits)
        if len(pcm) != frames * channels * width:
            raise ValueError("Invalid decoded parametric seed length")
        descriptions = [describe_parametric(payload)] if inspect else []
    elif mode == b"L":
        payload = bytes(body[cursor:])
        pcm = decode_lpc_pcm16(payload, frames, channels)
        if len(pcm) != frames * channels * width:
            raise ValueError("Invalid decoded native LPC length")
        descriptions = [{"method": "seed_lpc_native", "payload_bytes": len(payload)}] if inspect else []
    else:
        pcm, descriptions = restore_channels(body, cursor, rate, channels, bits, frames, inspect,
                                             paired=mode == b"J")
    result = container_data[:prefix] + pcm + container_data[prefix:]
    if pcm_layout(result) != Layout(rate, channels, bits, prefix, original_size - suffix, frames):
        raise ValueError("Restored WAVE header does not match channel geometry")
    return result, descriptions


def restore_channels(body, cursor, rate, channels, bits, frames, inspect, *, paired=False):
    if len(body) - cursor < channels * CHANNEL_HEADER.size:
        raise ValueError("Missing channel headers")
    width = bits // 8
    target = np.empty((frames, channels, width), np.uint8)
    descriptions = []
    for channel in range(channels):
        if cursor + CHANNEL_HEADER.size > len(body):
            raise ValueError("Truncated channel header")
        method, stored_count, length = CHANNEL_HEADER.unpack_from(body, cursor)
        cursor += CHANNEL_HEADER.size
        if method not in CHANNEL_METHODS:
            raise ValueError("Unsupported channel method")
        if not stored_count or frames % stored_count or cursor + length > len(body):
            raise ValueError("Invalid channel bounds")
        if method not in (3, 4) and stored_count != frames:
            raise ValueError("Invalid channel frame count")
        payload = bytes(body[cursor:cursor + length])
        cursor += length
        output = decode_channel(method, payload, stored_count, bits)
        target[:, channel, :].reshape(frames // stored_count, stored_count, width)[:] = output
        if inspect:
            descriptions.append(describe_channel(channel, method, payload, rate, stored_count, bits))
    if cursor != len(body):
        raise ValueError("Unexpected trailing archive data")
    if paired:
        left = unpack_channel(target[:, 0, :], bits)
        delta = unpack_channel(target[:, 1, :], bits)
        right = pack_channel(signed_residue(left + delta, bits), bits)
        target[:, 1, :] = np.frombuffer(right, dtype=np.uint8).reshape(frames, width)
        if inspect:
            descriptions[0]["component"] = "left"
            descriptions[1]["component"] = "right_minus_left_modulo"
    return target.tobytes(), descriptions


def decode(archive, max_bytes=512 << 20, *, info=None, allow_music=False, expected_digest=None):
    if len(archive) < ARCHIVE_HEADER.size:
        raise ValueError("Truncated archive")
    signature, original_size, digest, mode = ARCHIVE_HEADER.unpack_from(archive)
    opaque = signature == MUSIC_MAGIC
    if opaque and not allow_music:
        raise ValueError("Original-file archive: use decode-music to restore its original format")
    if (not opaque and signature not in READABLE_SIGNATURES) or mode not in STORAGE:
        raise ValueError("Unrecognized archive format")
    if opaque and mode not in (b"R", b"Z"):
        raise ValueError("Invalid PCM mode for original-file archive")
    if original_size > max_bytes or (not opaque and original_size < 12):
        raise ValueError("Invalid output size or output limit exceeded")
    body = memoryview(archive)[ARCHIVE_HEADER.size:]
    descriptions = []
    if mode == b"R":
        if len(body) != original_size:
            raise ValueError("Invalid literal length")
        result = bytes(body)
    elif mode == b"Z":
        result = deflate_decode(body, original_size)
    else:
        result, descriptions = restore_pcm(body, original_size, info is not None, mode=mode)
    actual_digest = hashlib.sha256(result).digest()
    if (not opaque and not is_wave(result)) or actual_digest != digest:
        raise ValueError("Restored file failed verification")
    if expected_digest is not None and actual_digest != expected_digest:
        raise ValueError("Restored file does not match the expected SHA-256 of the original")
    if info is not None:
        info.update(archive_bytes=len(archive), sha256=digest.hex(), storage=STORAGE[mode])
        if opaque:
            info.update(type="original_file", original_bytes=original_size)
        else:
            info.update(wav_bytes=original_size, channels=descriptions)
            meta = pcm_layout(result)
            if meta is not None:
                info["pcm"] = {"sample_rate": meta.rate, "channels": meta.channels,
                               "bits": meta.bits, "frames": meta.frames,
                               "duration_seconds": meta.frames / meta.rate}
    return result


def extract_pcm_matrix(wav):
    """Desempaqueta las muestras PCM enteras de un WAV en una matriz int64 (frames, channels)."""
    meta = require_pcm(wav)
    width = meta.bits // 8
    source = np.frombuffer(wav, dtype=np.uint8, count=meta.end - meta.start, offset=meta.start)
    source = source.reshape(meta.frames, meta.channels, width)
    matrix = np.empty((meta.frames, meta.channels), dtype=np.int64)
    for ch in range(meta.channels):
        matrix[:, ch] = unpack_channel(source[:, ch, :], meta.bits)
    return matrix, meta


def replace_pcm_matrix(wav, matrix):
    """Sustituye únicamente el bloque de muestras PCM de un WAV, conservando cabecera y cola."""
    meta = require_pcm(wav)
    if matrix.shape != (meta.frames, meta.channels):
        raise ValueError("La matriz PCM no coincide con la geometría del WAV")
    width = meta.bits // 8
    target = np.empty((meta.frames, meta.channels, width), dtype=np.uint8)
    for ch in range(meta.channels):
        packed = pack_channel(matrix[:, ch], meta.bits)
        target[:, ch, :] = np.frombuffer(packed, dtype=np.uint8).reshape(meta.frames, width)
    return wav[:meta.start] + target.tobytes() + wav[meta.end:]


def encode_with_volume(
    wav,
    *,
    music_mode=None,
    gain_db=None,
    gain_ratio=None,
    volume_mode="metadata",
    peak_ceiling_dbfs=DEFAULT_PEAK_CEILING_DBFS,
    allow_above_minus1db=False,
    allow_irreversible=False,
    keep_original=False,
):
    """Codifica un WAV PCM con volumen limpio bajo las garantías del dictamen G-JUEZ.

    Modos soportados (`volume_mode`):
      - `metadata`: conserva el original intacto en FLOW + 24 bytes de cabecera FLOWVOL1.
        Siempre reversible exacto al bit.
      - `linear-exact`: escala muestras PCM por p/q (g >= 1, sin recorte) y verifica recuperación
        exacta bit a bit; rechaza g < 1 o saturación salvo `--allow-irreversible`, y rechaza
        pico > -1 dBFS salvo `--allow-above-minus1db`.
      - `limiter`: aumenta sonoridad percibida (LUFS) manteniendo pico <= techo (-1 dBFS por defecto).
        Por ser no reversible en PCM, exige `--keep-original` (archiva original + receta de 24 B,
        reversible exacto) o `--allow-irreversible` (avisa y guarda PCM limitado sin vuelta atrás).
        Aquí el techo se comprueba en el pico real (la onda entre muestras), no solo en las muestras.

    En `metadata` y `linear-exact` el techo se comprueba mirando solo las muestras.
    """
    if volume_mode not in VOLUME_MODES:
        raise ValueError(f"Modo de volumen no reconocido: {volume_mode}")
    if gain_ratio is not None and gain_db is not None:
        raise ValueError("Especifica --gain-db o --gain-ratio, pero no ambos a la vez")
    if gain_ratio is not None:
        p, q = parse_gain_ratio(gain_ratio)
    elif gain_db is not None:
        p, q = gain_db_to_ratio(gain_db)
    else:
        raise ValueError("Debes indicar --gain-db o --gain-ratio al usar opciones de volumen")

    eff_ceiling = validate_ceiling_policy(peak_ceiling_dbfs, allow_above_minus1db)
    samples_2d, meta = extract_pcm_matrix(wav)
    hr = analyze_headroom(samples_2d, meta.bits, eff_ceiling)
    gain_db_exact = 20.0 * math.log10(p / q)

    # La fracción guardada casi nunca vale exactamente los dB pedidos. Si se aleja de forma
    # apreciable (pasa con ganancias muy bajas), se avisa en vez de callarlo.
    precision_notes = []
    if gain_db is not None and abs(gain_db_exact - gain_db) > 0.01:
        precision_notes.append(
            f"AVISO: pediste {gain_db:g} dB, pero la fracción guardada ({p}/{q}) equivale a "
            f"{gain_db_exact:.4f} dB. Para una ganancia exacta usa --gain-ratio."
        )

    def _inner_encode(blob):
        if music_mode is not None:
            return encode_music(blob, mode=music_mode)
        return encode(blob)

    warnings_list = list(precision_notes)
    if volume_mode == "metadata":
        inner_archive, inner_summary = _inner_encode(wav)
        archive = pack_volume_archive(
            inner_archive,
            mode="metadata",
            gain_num=p,
            gain_den=q,
            ceiling_dbfs=eff_ceiling,
            gain_db=gain_db_exact,
            reversible_exact=True,
            allow_above_minus1db=allow_above_minus1db,
            stores_original=True,
        )
        # Diagnóstico de aplicabilidad lineal sin rechazar el archivado exacto.
        # `original_kept=True`: el archivo guarda el original, así que una receta que BAJA
        # el volumen también se puede aplicar (antes se negaba sin motivo).
        can_linear_apply = True
        linear_note = "Aplicable linealmente sin superar el techo declarado."
        try:
            _, preview = apply_linear_gain(
                samples_2d, meta.bits, p, q,
                ceiling_dbfs=eff_ceiling,
                allow_above_minus1db=allow_above_minus1db,
                allow_irreversible=False,
                original_kept=True,
            )
            projected_peak = preview["output_peak_dbfs"]
        except VolumePolicyError as err:
            can_linear_apply = False
            linear_note = str(err)
            projected_peak = hr["peak_dbfs"] + gain_db_exact
            warnings_list.append(linear_note)

        summary = dict(inner_summary)
        summary["archive_bytes"] = len(archive)
        summary["volume"] = {
            "volume_format": "FLOWVOL1",
            "volume_mode": "metadata",
            "gain_ratio": f"{p}/{q}",
            "gain_db": round(gain_db_exact, 6),
            "peak_ceiling_dbfs": eff_ceiling,
            "allow_above_minus1db": allow_above_minus1db,
            "reversible_exact": True,
            "stores_original": True,
            "volume_header_bytes": len(archive) - len(inner_archive),
            "input_peak_dbfs": round(hr["peak_dbfs"], 6),
            "headroom_0db_db": round(hr["headroom_0db_db"], 6),
            "headroom_ceiling_db": round(hr["headroom_ceiling_db"], 6),
            "can_apply_linear_under_ceiling": can_linear_apply,
            "projected_linear_peak_dbfs": round(projected_peak, 6),
            "note": linear_note,
            "warnings": warnings_list,
        }
        return archive, summary

    if volume_mode == "linear-exact":
        scaled_2d, vinfo = apply_linear_gain(
            samples_2d, meta.bits, p, q,
            ceiling_dbfs=eff_ceiling,
            allow_above_minus1db=allow_above_minus1db,
            allow_irreversible=allow_irreversible,
        )
        scaled_wav = replace_pcm_matrix(wav, scaled_2d)
        inner_archive, inner_summary = _inner_encode(scaled_wav)
        orig_digest = hashlib.sha256(wav).digest() if vinfo["reversible_exact"] else None
        archive = pack_volume_archive(
            inner_archive,
            mode="linear-exact",
            gain_num=p,
            gain_den=q,
            ceiling_dbfs=eff_ceiling,
            gain_db=gain_db_exact,
            reversible_exact=vinfo["reversible_exact"],
            allow_above_minus1db=allow_above_minus1db,
            stores_original=False,
            original_sha256=orig_digest,
        )
        if vinfo["reversible_exact"]:
            restored = decode_with_volume(archive, len(wav), allow_music=True, undo_gain=True)
            if restored != wav:
                raise ValueError("Verificación interna fallida: --undo-gain no recuperó el WAV exacto")
        summary = dict(inner_summary)
        summary["archive_bytes"] = len(archive)
        summary["volume"] = {
            "volume_format": "FLOWVOL1",
            "volume_mode": "linear-exact",
            "gain_ratio": f"{p}/{q}",
            "gain_db": round(gain_db_exact, 6),
            "peak_ceiling_dbfs": eff_ceiling,
            "allow_above_minus1db": allow_above_minus1db,
            "reversible_exact": vinfo["reversible_exact"],
            "stores_original": False,
            "original_sha256": orig_digest.hex() if orig_digest is not None else None,
            "volume_header_bytes": len(archive) - len(inner_archive),
            "clipped_samples": vinfo["clipped_samples"],
            "output_peak_dbfs": round(vinfo["output_peak_dbfs"], 6),
            "warnings": precision_notes + vinfo["warnings"],
        }
        return archive, summary

    # volume_mode == "limiter"
    if not keep_original and not allow_irreversible:
        raise VolumePolicyError(
            "Operación rechazada (limitador no reversible en PCM): el modo 'limiter' reduce picos "
            "de forma no lineal (crea gemelos) y no puede deshacerse desde el PCM resultante. "
            "Usa --keep-original para archivar el original intacto (+24 B de receta, deshacer exacto) "
            "o añade --allow-irreversible para guardar el audio limitado aceptando la pérdida."
        )
    limited_2d, linfo = apply_clean_limiter(
        samples_2d, meta.rate, meta.bits, p / q,
        ceiling_dbfs=eff_ceiling,
        allow_above_minus1db=allow_above_minus1db,
    )
    if keep_original:
        inner_archive, inner_summary = _inner_encode(wav)
        archive = pack_volume_archive(
            inner_archive,
            mode="limiter",
            gain_num=p,
            gain_den=q,
            ceiling_dbfs=eff_ceiling,
            gain_db=gain_db_exact,
            reversible_exact=True,
            allow_above_minus1db=allow_above_minus1db,
            stores_original=True,
        )
        summary = dict(inner_summary)
        summary["archive_bytes"] = len(archive)
        summary["volume"] = {
            "volume_format": "FLOWVOL1",
            "volume_mode": "limiter",
            "gain_ratio": f"{p}/{q}",
            "gain_db": round(gain_db_exact, 6),
            "peak_ceiling_dbfs": eff_ceiling,
            "allow_above_minus1db": allow_above_minus1db,
            "reversible_exact": True,
            "stores_original": True,
            "volume_header_bytes": len(archive) - len(inner_archive),
            "output_peak_dbfs": round(linfo["output_peak_dbfs"], 6),
            "output_true_peak_dbfs": round(linfo["output_true_peak_dbfs"], 6),
            "true_peak_oversample": linfo["true_peak_oversample"],
            "limiter_passes": linfo["limiter_passes"],
            "frames_with_gain_reduction": linfo["frames_with_gain_reduction"],
            "frames_with_gain_reduction_pct": linfo["frames_with_gain_reduction_pct"],
            "max_gain_reduction_db": linfo["max_gain_reduction_db"],
            "warnings": list(precision_notes),
        }
        return archive, summary

    # keep_original == False y allow_irreversible == True
    limited_wav = replace_pcm_matrix(wav, limited_2d)
    inner_archive, inner_summary = _inner_encode(limited_wav)
    archive = pack_volume_archive(
        inner_archive,
        mode="limiter",
        gain_num=p,
        gain_den=q,
        ceiling_dbfs=eff_ceiling,
        gain_db=gain_db_exact,
        reversible_exact=False,
        allow_above_minus1db=allow_above_minus1db,
        stores_original=False,
    )
    warn_msg = (
        "AVISO: archivo codificado con limitador dinámico sin --keep-original. "
        "Esta transformación es IRREVERSIBLE; --undo-gain no podrá recuperar el original."
    )
    summary = dict(inner_summary)
    summary["archive_bytes"] = len(archive)
    summary["volume"] = {
        "volume_format": "FLOWVOL1",
        "volume_mode": "limiter",
        "gain_ratio": f"{p}/{q}",
        "gain_db": round(gain_db_exact, 6),
        "peak_ceiling_dbfs": eff_ceiling,
        "allow_above_minus1db": allow_above_minus1db,
        "reversible_exact": False,
        "stores_original": False,
        "volume_header_bytes": len(archive) - len(inner_archive),
        "output_peak_dbfs": round(linfo["output_peak_dbfs"], 6),
        "output_true_peak_dbfs": round(linfo["output_true_peak_dbfs"], 6),
        "true_peak_oversample": linfo["true_peak_oversample"],
        "limiter_passes": linfo["limiter_passes"],
        "frames_with_gain_reduction": linfo["frames_with_gain_reduction"],
        "frames_with_gain_reduction_pct": linfo["frames_with_gain_reduction_pct"],
        "max_gain_reduction_db": linfo["max_gain_reduction_db"],
        "warnings": precision_notes + [warn_msg],
    }
    return archive, summary


def _enforce_output_peak(wav, ceiling_dbfs, allow_above_minus1db, *, true_peak=False):
    """Comprueba que el WAV de salida con volumen aplicado respete el techo de pico.

    Con `true_peak=True` (archivos del modo limitador) además se mide el pico real, es decir,
    la onda entre muestras. En los modos `metadata` y `linear-exact` se miran solo las muestras.
    """
    eff_ceiling = validate_ceiling_policy(ceiling_dbfs, allow_above_minus1db)
    samples_2d, meta = extract_pcm_matrix(wav)
    lo_ceil, hi_ceil = peak_bounds_for_ceiling(meta.bits, eff_ceiling)
    exceeds = int(np.count_nonzero((samples_2d < lo_ceil) | (samples_2d > hi_ceil)))
    peak_db = sample_peak_dbfs(samples_2d, meta.bits)
    if exceeds > 0 and not allow_above_minus1db:
        raise VolumePolicyError(
            f"Salida bloqueada por techo de pico: {peak_db:.3f} dBFS ({exceeds} muestras > {eff_ceiling:.2f} dBFS). "
            f"Usa --allow-above-minus1db si deseas permitir picos por encima de -1 dBFS."
        )
    if true_peak and not allow_above_minus1db:
        true_peak_db = true_peak_dbfs(samples_2d, meta.bits)
        if true_peak_db > eff_ceiling:
            raise VolumePolicyError(
                f"Salida bloqueada por techo de pico real: las muestras llegan a {peak_db:.3f} dBFS, pero la "
                f"onda entre muestras llega a {true_peak_db:.3f} dBFS (techo: {eff_ceiling:.2f} dBFS; medido "
                f"con sobremuestreo x{TRUE_PEAK_OVERSAMPLE}). Usa --allow-above-minus1db si deseas permitirlo."
            )
    return peak_db


def decode_with_volume(
    archive,
    max_bytes=512 << 20,
    *,
    info=None,
    allow_music=False,
    expected_digest=None,
    apply_gain=False,
    undo_gain=False,
    peak_ceiling_dbfs=None,
    allow_above_minus1db=False,
    verify_mode=False,
):
    """Decodifica archivos FLOW clásicos (FLOWWAV1/FLOWMUS1) y archivos con volumen (FLOWVOL1)."""
    if not archive.startswith(VOLUME_MAGIC):
        if apply_gain or undo_gain:
            raise ValueError("El archivo no es un contenedor FLOWVOL1 con parámetros de volumen")
        return decode(archive, max_bytes, info=info, allow_music=allow_music,
                      expected_digest=expected_digest)

    if apply_gain and undo_gain:
        raise ValueError("No se pueden combinar --apply-gain y --undo-gain en la misma operación")

    vmeta, inner = unpack_volume_archive(archive)
    inner_info = {} if info is not None else None
    inner_wav = decode(inner, max_bytes, info=inner_info, allow_music=allow_music)

    eff_allow_above = bool(allow_above_minus1db or (vmeta["allow_above_minus1db"] and peak_ceiling_dbfs is None))
    if peak_ceiling_dbfs is not None:
        eff_ceiling = validate_ceiling_policy(peak_ceiling_dbfs, allow_above_minus1db)
    else:
        eff_ceiling = validate_ceiling_policy(vmeta["peak_ceiling_dbfs"], eff_allow_above)

    action_applied = "stored"
    render_info = None

    if undo_gain:
        if vmeta["stores_original"]:
            result = inner_wav
            action_applied = "undo_exact_from_original"
        elif vmeta["volume_mode"] == "linear-exact" and vmeta["reversible_exact"]:
            samples_2d, _ = extract_pcm_matrix(inner_wav)
            orig_2d = undo_linear_gain(samples_2d, vmeta["gain_num"], vmeta["gain_den"])
            result = replace_pcm_matrix(inner_wav, orig_2d)
            actual_hex = hashlib.sha256(result).hexdigest()
            if vmeta["original_sha256"] and actual_hex != vmeta["original_sha256"]:
                raise ValueError("La recuperación inversa no coincide con la huella SHA-256 original")
            action_applied = "undo_exact_linear_inverse"
        else:
            raise VolumePolicyError(
                f"Operación rechazada: este archivo FLOWVOL1 (modo '{vmeta['volume_mode']}') "
                f"fue guardado como irreversible y no puede deshacerse exactamente."
            )
    elif apply_gain:
        if vmeta["stores_original"]:
            samples_2d, meta = extract_pcm_matrix(inner_wav)
            if vmeta["volume_mode"] == "metadata":
                # El archivo guarda el original (`original_kept=True`), así que también se puede
                # aplicar una receta que BAJA el volumen: se redondea y se sigue vigilando el techo.
                out_2d, render_info = apply_linear_gain(
                    samples_2d, meta.bits, vmeta["gain_num"], vmeta["gain_den"],
                    ceiling_dbfs=eff_ceiling,
                    allow_above_minus1db=eff_allow_above,
                    allow_irreversible=False,
                    original_kept=True,
                )
                result = replace_pcm_matrix(inner_wav, out_2d)
                action_applied = "apply_linear_from_metadata"
            elif vmeta["volume_mode"] == "limiter":
                out_2d, render_info = apply_clean_limiter(
                    samples_2d, meta.rate, meta.bits, vmeta["gain_num"] / vmeta["gain_den"],
                    ceiling_dbfs=eff_ceiling,
                    allow_above_minus1db=eff_allow_above,
                )
                result = replace_pcm_matrix(inner_wav, out_2d)
                action_applied = "apply_limiter_from_original"
            else:
                raise ValueError(f"Modo de volumen no soportado al aplicar ganancia: {vmeta['volume_mode']}")
        else:
            _enforce_output_peak(inner_wav, eff_ceiling, eff_allow_above,
                                 true_peak=vmeta["volume_mode"] == "limiter")
            result = inner_wav
            action_applied = "stored_volume_wav"
    else:
        result = inner_wav
        if verify_mode and vmeta["volume_mode"] == "linear-exact" and vmeta["reversible_exact"]:
            samples_2d, _ = extract_pcm_matrix(inner_wav)
            orig_2d = undo_linear_gain(samples_2d, vmeta["gain_num"], vmeta["gain_den"])
            restored_orig = replace_pcm_matrix(inner_wav, orig_2d)
            if vmeta["original_sha256"] and hashlib.sha256(restored_orig).hexdigest() != vmeta["original_sha256"]:
                raise ValueError("La verificación de reversibilidad falló contra original_sha256")
        if not verify_mode and not vmeta["stores_original"]:
            _enforce_output_peak(result, eff_ceiling, eff_allow_above,
                                 true_peak=vmeta["volume_mode"] == "limiter")

    if expected_digest is not None:
        actual = hashlib.sha256(result).digest()
        if actual != expected_digest:
            raise ValueError("Restored file does not match the expected SHA-256")

    if info is not None:
        if inner_info is not None:
            info.update(inner_info)
        info["archive_bytes"] = len(archive)
        info["volume"] = dict(vmeta)
        info["volume"]["decode_action"] = action_applied
        if render_info is not None:
            info["volume"]["render"] = {
                k: (round(v, 6) if isinstance(v, float) else v)
                for k, v in render_info.items()
            }
    return result


def save_atomic(path, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".flow-", delete=False) as output:
            temporary = Path(output.name)
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def parse_sha256(value):
    if len(value) != 64 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise argparse.ArgumentTypeError("expected a SHA-256 digest of 64 hexadecimal characters")
    return bytes.fromhex(value)


def main():
    # La ayuda muestra solo la primera línea de la descripción, igual que el FLOW original.
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    limit_help = "maximum restored file size in MiB"
    cli.add_argument("--limit-mib", type=int, default=512, help=limit_help)
    commands = cli.add_subparsers(dest="action", required=True)
    actions = {
        "encode": "encode a WAVE file (optionally with clean volume control)",
        "decode": "restore the complete WAVE file",
        "verify": "verify the archive digest (and volume reversibility if applicable)",
        "inspect": "describe the archive",
        "encode-pcm": "encode interleaved raw integer PCM",
        "decode-pcm": "restore interleaved raw integer PCM",
        "encode-music": "archive an original music file",
        "decode-music": "restore the original file, including its container and metadata",
        "sample": "read a PCM sample from a verified archive",
        "headroom": "measure exact sample peak and headroom of a WAV, PCM, or FLOW file",
    }
    for name, help_text in actions.items():
        command = commands.add_parser(name, help=help_text)
        command.add_argument("source", type=Path)
        command.add_argument("--limit-mib", type=int, default=argparse.SUPPRESS,
                             help=limit_help)
        if name in ("encode", "decode", "encode-pcm", "decode-pcm", "encode-music", "decode-music"):
            command.add_argument("destination", type=Path)
        if name == "encode-music":
            command.add_argument("--mode", choices=MUSIC_MODES, default="auto",
                                 help="select ordinary coding, literal storage, or reversible-band coding")
        if name in ("verify", "decode-music", "decode"):
            command.add_argument("--expect-sha256", type=parse_sha256, metavar="HEX",
                                 help="require the SHA-256 of an independently identified original")
        if name in ("encode-pcm", "headroom"):
            req = name == "encode-pcm"
            command.add_argument("--format", choices=RAW_FORMATS, required=req)
            command.add_argument("--rate", type=int, required=req, help="sample rate in Hz")
            command.add_argument("--channels", type=int, required=req)
        if name == "encode-pcm":
            command.add_argument("--mode", choices=PCM_MODES, default="auto",
                                 help="select coding mode, including semilla and semilla-nativa")
        if name == "sample":
            command.add_argument("--frame", type=int, required=True, help="zero-based frame index")
            command.add_argument("--channel", type=int, required=True, help="zero-based channel index")
        if name in ("encode", "encode-pcm", "encode-music"):
            command.add_argument("--gain-db", type=float, default=None,
                                 help="gain in dB (activates FLOWVOL1 volume mode; omit for bit-exact normal mode)")
            command.add_argument("--gain-ratio", type=str, default=None,
                                 help="exact rational gain p/q (e.g. 32767/30081)")
            command.add_argument("--volume-mode", choices=tuple(VOLUME_MODES), default=None,
                                 help="metadata (default with gain), linear-exact, or limiter")
            command.add_argument("--peak-ceiling-dbfs", type=float, default=DEFAULT_PEAK_CEILING_DBFS,
                                 help="maximum allowed output peak in dBFS (default: -1.0)")
            command.add_argument("--allow-above-minus1db", action="store_true",
                                 help="explicitly allow output peak above -1.0 dBFS (up to 0.0 dBFS)")
            command.add_argument("--allow-irreversible", action="store_true",
                                 help="explicitly allow irreversible volume transforms (with warning)")
            command.add_argument("--keep-original", action="store_true",
                                 help="for limiter mode, archive the untouched original (+24 B recipe) for exact undo")
        if name in ("decode", "decode-pcm", "decode-music"):
            command.add_argument("--apply-gain", action="store_true",
                                 help="render FLOWVOL1 output with stored volume recipe applied")
            command.add_argument("--undo-gain", action="store_true",
                                 help="restore bit-exact original from a reversible FLOWVOL1 archive")
            command.add_argument("--peak-ceiling-dbfs", type=float, default=None,
                                 help="override output peak ceiling in dBFS when applying gain")
            command.add_argument("--allow-above-minus1db", action="store_true",
                                 help="explicitly allow output peak above -1.0 dBFS on decode")
        if name == "headroom":
            command.add_argument("--peak-ceiling-dbfs", type=float, default=DEFAULT_PEAK_CEILING_DBFS,
                                 help="reference ceiling in dBFS (default: -1.0)")
    # Mejora espacial (formato JZ4D001). Usan tres rutas cada una, así que van aparte del molde
    # «source [destination]» de las órdenes de arriba.
    command = commands.add_parser(
        "encode-spatial", help="split a 4-channel WAV (W,X,Y,Z) into a normal stereo WAV plus an exact .jz4d token")
    command.add_argument("field", type=Path, help="input: canonical 4-channel 16-bit PCM WAV")
    command.add_argument("base", type=Path, help="output: ordinary stereo WAV")
    command.add_argument("token", type=Path, help="output: .jz4d token holding the X and Z channels")
    command.add_argument("--allow-wrap", action="store_true",
                         help="write the pair even if the stereo base exceeds the playback margin "
                              "(recovery stays exact, but the base may have audible jumps)")
    command = commands.add_parser(
        "decode-spatial", help="rebuild the exact 4-channel WAV from the stereo WAV and its .jz4d token")
    command.add_argument("base", type=Path, help="input: stereo WAV written by encode-spatial")
    command.add_argument("token", type=Path, help="input: its .jz4d token")
    command.add_argument("field", type=Path, help="output: 4-channel WAV (W,X,Y,Z)")
    args = cli.parse_args()

    if args.action in ("encode-spatial", "decode-spatial"):
        if len({args.field.resolve(), args.base.resolve(), args.token.resolve()}) != 3:
            cli.error("the field, base and token paths must be three different files")
        if args.action == "encode-spatial":
            base_blob, token_blob, summary = encode_spatial(args.field.read_bytes(), allow_wrap=args.allow_wrap)
            save_atomic(args.base, base_blob)
            save_atomic(args.token, token_blob)
        else:
            field_blob, summary = decode_spatial(args.base.read_bytes(), args.token.read_bytes())
            save_atomic(args.field, field_blob)
        print(json.dumps(summary, indent=2))
        return

    destination = getattr(args, "destination", None)
    if destination and destination.resolve() == args.source.resolve():
        cli.error("source and destination must be different paths")
    if args.limit_mib < 1:
        cli.error("output limit must be positive")
    source = args.source.read_bytes()

    if args.action == "headroom":
        if source.startswith(VOLUME_MAGIC) or source[:8] in READABLE_SIGNATURES:
            wav = decode_with_volume(source, args.limit_mib << 20, allow_music=True, verify_mode=True)
        elif is_wave(source):
            wav = source
        elif args.format and args.rate and args.channels:
            wav = wrap_pcm(source, args.format, args.rate, args.channels)
        else:
            cli.error("headroom expects a WAV/FLOW file or raw PCM with --format, --rate and --channels")
        matrix, meta = extract_pcm_matrix(wav)
        summary = analyze_headroom(matrix, meta.bits, ceiling_dbfs=args.peak_ceiling_dbfs)
        # Además del pico de muestra, el pico real: lo alto que llega la onda entre muestras.
        summary.update(true_peak_dbfs=true_peak_dbfs(matrix, meta.bits),
                       true_peak_oversample=TRUE_PEAK_OVERSAMPLE)
        summary.update(sample_rate=meta.rate, channels=meta.channels, frames=meta.frames)
        print(json.dumps(summary, indent=2))
        return

    use_volume = (
        args.action in ("encode", "encode-pcm", "encode-music")
        and (args.gain_db is not None or args.gain_ratio is not None or args.volume_mode is not None)
    )
    if use_volume:
        vol_mode = args.volume_mode or "metadata"
        wav = source
        if args.action == "encode-pcm":
            wav = wrap_pcm(source, args.format, args.rate, args.channels)
        result, summary = encode_with_volume(
            wav,
            # `encode-pcm` también tiene --mode (semilla, enigma...): se respeta junto al volumen.
            music_mode=args.mode if args.action in ("encode-music", "encode-pcm") else None,
            gain_db=args.gain_db,
            gain_ratio=args.gain_ratio,
            volume_mode=vol_mode,
            peak_ceiling_dbfs=args.peak_ceiling_dbfs,
            allow_above_minus1db=args.allow_above_minus1db,
            allow_irreversible=args.allow_irreversible,
            keep_original=args.keep_original,
        )
        if args.action == "encode-pcm":
            summary.update(pcm_bytes=len(source), pcm_sha256=hashlib.sha256(source).hexdigest())
    elif args.action == "encode-music":
        result, summary = encode_music(source, args.mode)
    elif args.action in ("encode", "encode-pcm"):
        wav = source
        profile = None
        if args.action == "encode-pcm":
            wav = wrap_pcm(source, args.format, args.rate, args.channels)
            profile = None if args.mode == "auto" else args.mode
        result, summary = encode(wav, profile=profile)
        if decode(result, len(wav)) != wav:
            raise ValueError("Archive did not reproduce the original WAVE/PCM")
        if args.action == "encode-pcm":
            summary.update(pcm_bytes=len(source), pcm_sha256=hashlib.sha256(source).hexdigest())
    elif args.action == "inspect":
        summary = {}
        result = decode_with_volume(source, args.limit_mib << 20, info=summary,
                                    allow_music=True, verify_mode=True)
    else:
        allow_music = args.action in ("decode-music", "verify")
        is_vol = source.startswith(VOLUME_MAGIC)
        collect_info = {} if (source.startswith(MUSIC_MAGIC) or is_vol) else None
        result = decode_with_volume(
            source,
            args.limit_mib << 20,
            info=collect_info,
            allow_music=allow_music,
            expected_digest=getattr(args, "expect_sha256", None),
            apply_gain=getattr(args, "apply_gain", False),
            undo_gain=getattr(args, "undo_gain", False),
            peak_ceiling_dbfs=getattr(args, "peak_ceiling_dbfs", None),
            allow_above_minus1db=getattr(args, "allow_above_minus1db", False),
            verify_mode=(args.action == "verify"),
        )
        if args.action == "sample":
            summary = sample_info(result, args.frame, args.channel)
        elif args.action == "decode-pcm":
            meta = require_pcm(result)
            result = result[meta.start:meta.end]
            summary = {"pcm_bytes": len(result), "pcm_sha256": hashlib.sha256(result).hexdigest()}
            if collect_info is not None and "volume" in collect_info:
                summary["volume"] = collect_info["volume"]
        elif collect_info is not None:
            summary = collect_info
            if not source.startswith(MUSIC_MAGIC):
                summary.update(wav_bytes=len(result), sha256=hashlib.sha256(result).hexdigest())
        else:
            summary = {"wav_bytes": len(result), "sha256": hashlib.sha256(result).hexdigest()}
    if destination:
        save_atomic(destination, result)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, VolumePolicyError, zlib.error, struct.error) as error:
        sys.exit(str(error))
