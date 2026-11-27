"""Integer PCM prediction for FLOW."""

import zlib

import numpy as np


PCM_BITS = (8, 16, 24, 32)


def deflate_decode(payload, length):
    decoder = zlib.decompressobj()
    data = decoder.decompress(payload, length + 1)
    if len(data) != length or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("Invalid compressed stream or length")
    return data


def encode_words(samples, bits):
    """Encode a signed, centered channel as byte planes of prediction residuals."""
    if bits not in PCM_BITS or samples.ndim != 1:
        raise ValueError("Invalid PCM channel")
    samples = samples.astype(np.int64, copy=False)
    midpoint = 1 << (bits - 1)
    mask = (1 << bits) - 1
    residual = samples.copy()
    residual[1:] -= 2 * samples[:-1]
    residual[2:] += samples[:-2]
    residual = ((residual + midpoint) & mask) - midpoint
    codes = ((residual << 1) ^ (residual >> 63)).astype(np.uint32)

    planes = np.empty((bits // 8, len(samples)), dtype=np.uint8)
    for lane in range(len(planes)):
        planes[lane] = codes >> (8 * lane)
    return zlib.compress(planes.tobytes(), 6)


def decode_words(payload, count, bits):
    """Restore a single predicted PCM channel."""
    if bits not in PCM_BITS or count < 0:
        raise ValueError("Invalid channel geometry")
    width = bits // 8
    planes = np.frombuffer(deflate_decode(payload, width * count), np.uint8).reshape(width, count)
    codes = np.zeros(count, dtype=np.uint32)
    for plane in reversed(planes):
        codes <<= 8
        codes |= plane
    codes = codes.astype(np.int64)
    residual = (codes >> 1) ^ -(codes & 1)
    mask = np.uint64((1 << bits) - 1)
    delta = np.cumsum(residual, dtype=np.uint64) & mask
    restored = (np.cumsum(delta, dtype=np.uint64) & mask).astype(np.int64)
    midpoint = 1 << (bits - 1)
    return (restored ^ midpoint) - midpoint
