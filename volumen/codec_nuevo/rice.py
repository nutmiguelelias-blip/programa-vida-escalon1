"""Lossless block prediction and split Golomb–Rice codes for integer PCM."""

import struct

import numpy as np

from words import PCM_BITS


BLOCK_SIZE = 512
MAX_ORDER = 4
# Order and Rice parameter share a byte. The bit count locates the unary section.
HEADER = struct.Struct("<BH")


def pack_block(samples, bits):
    count = len(samples)
    midpoint = 1 << (bits - 1)
    residual = samples
    best = None
    for order in range(min(count, MAX_ORDER + 1)):
        wrapped = ((residual + midpoint) & ((1 << bits) - 1)) - midpoint
        codes = (wrapped << 1) ^ (wrapped >> 63)
        # The Rice minimum lies near log2(mean code). Compare actual byte counts.
        center = int(codes.sum() // len(codes) + 1).bit_length() - 1
        for k in range(max(0, center - 2), min(bits - 1, center + 1) + 1):
            unary_bits = len(codes) + int((codes >> k).sum())
            if unary_bits > 65535:
                continue
            size = 4 * order + (unary_bits + 7) // 8 + (len(codes) * k + 7) // 8
            if best is None or size < best[0]:
                best = size, order, k, unary_bits, codes
        residual = np.diff(residual)

    _, order, k, unary_bits, codes = best
    unary = np.zeros(unary_bits, dtype=np.uint8)
    unary[np.cumsum((codes >> k) + 1) - 1] = 1
    shifts = np.arange(k - 1, -1, -1, dtype=np.int64)
    lower = (codes[:, None] >> shifts) & 1
    return b"".join((HEADER.pack((order << 5) | k, unary_bits),
                     samples[:order].astype("<i4").tobytes(),
                     np.packbits(unary).tobytes(), np.packbits(lower).tobytes()))


def encode_rice(samples, bits, max_size):
    """Return the coding only when it beats an already available channel payload."""
    if bits not in PCM_BITS or samples.ndim != 1 or not len(samples):
        raise ValueError("Invalid block prediction input")
    samples = samples.astype(np.int64, copy=False)
    blocks = (len(samples) + BLOCK_SIZE - 1) // BLOCK_SIZE
    if blocks * HEADER.size >= max_size:
        return None
    packed = bytearray()
    for start in range(0, len(samples), BLOCK_SIZE):
        packed.extend(pack_block(samples[start:start + BLOCK_SIZE], bits))
        if len(packed) >= max_size:
            return None
    return bytes(packed)


def unpack_block(payload, cursor, count, bits):
    if cursor + HEADER.size > len(payload):
        raise ValueError("Truncated Rice block header")
    descriptor, unary_bits = HEADER.unpack_from(payload, cursor)
    order, k = descriptor >> 5, descriptor & 31
    coded = count - order
    if order > MAX_ORDER or coded < 1 or k >= bits or unary_bits < coded:
        raise ValueError("Invalid Rice block geometry")
    cursor += HEADER.size
    unary_start = cursor + 4 * order
    lower_start = unary_start + (unary_bits + 7) // 8
    end = lower_start + (coded * k + 7) // 8
    if end > len(payload):
        raise ValueError("Truncated Rice block")

    midpoint = 1 << (bits - 1)
    mask = (1 << bits) - 1
    warm = np.frombuffer(payload[cursor:unary_start], dtype="<i4").astype(np.int64)
    if np.any((warm < -midpoint) | (warm >= midpoint)):
        raise ValueError("Rice warm-up sample outside PCM range")
    unary = np.unpackbits(np.frombuffer(payload[unary_start:lower_start], dtype=np.uint8))
    positions = np.flatnonzero(unary[:unary_bits])
    if len(positions) != coded or positions[-1] != unary_bits - 1 or unary[unary_bits:].any():
        raise ValueError("Invalid Rice quotient bits")
    quotient = np.diff(positions, prepend=-1) - 1
    codes = quotient << k
    if k:
        lower = np.unpackbits(np.frombuffer(payload[lower_start:end], dtype=np.uint8))
        if lower[coded * k:].any():
            raise ValueError("Invalid Rice remainder padding")
        weights = 1 << np.arange(k - 1, -1, -1, dtype=np.int64)
        codes |= lower[:coded * k].reshape(coded, k) @ weights
    if np.any(codes > mask):
        raise ValueError("Rice residual outside PCM range")
    values = (codes >> 1) ^ -(codes & 1)

    # Initial values of each finite difference allow exact modular integration.
    initials = []
    for _ in range(order):
        initials.append(warm[0])
        warm = np.diff(warm)
    for initial in reversed(initials):
        values = np.cumsum(np.concatenate(([initial], values))) & mask
    return ((values + midpoint) & mask) - midpoint, end


def decode_rice(payload, count, bits):
    if bits not in PCM_BITS or count < 1:
        raise ValueError("Invalid block prediction output")
    blocks = (count + BLOCK_SIZE - 1) // BLOCK_SIZE
    if len(payload) < blocks * HEADER.size:
        raise ValueError("Truncated Rice block headers")
    restored = np.empty(count, dtype=np.int64)
    cursor = 0
    for start in range(0, count, BLOCK_SIZE):
        end = min(count, start + BLOCK_SIZE)
        restored[start:end], cursor = unpack_block(payload, cursor, end - start, bits)
    if cursor != len(payload):
        raise ValueError("Trailing bytes after Rice blocks")
    return restored
