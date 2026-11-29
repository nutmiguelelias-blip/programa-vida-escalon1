"""Reversible integer subbands with independent, exact residual coding.

A channel contains three detail bands and the final approximation. Each band
begins with a one-byte method and a little-endian uint32 compressed length.
The lifting arithmetic uses int64, including the interpolation and rounding.
"""

import bz2
import struct
import zlib

import numpy as np

from words import PCM_BITS


LEVELS = 3
FRAME = 1024
TAPS = 8
SHIFT = 10
BAND_HEADER = struct.Struct("<BI")
# Multipliers for extrapolating one sample from its predecessors, newest first.
FIXED = ((), (1,), (2, -1), (3, -3, 1), (4, -6, 4, -1))
ADAPTIVE = len(FIXED)
METHODS = ("direct_bwt", "predictive_rice")


def _prediction(even):
    neighbors = np.pad(even, (1, 2), mode="edge")
    return (9 * (neighbors[1:-2] + neighbors[2:-1])
            - neighbors[:-3] - neighbors[3:] + 8) // 16


def _update(detail, count):
    extended = np.pad(detail, (1, count - len(detail)), mode="edge")
    return (extended[:-1] + extended[1:] + 2) // 4


def split_level(samples):
    values = np.asarray(samples, dtype=np.int64)
    if values.ndim != 1 or len(values) < 2:
        raise ValueError("A lifting level needs at least two samples")
    even, odd = values[::2], values[1::2]
    detail = odd - _prediction(even)[:len(odd)]
    return even + _update(detail, len(even)), detail


def join_level(low, detail):
    low, detail = np.asarray(low, dtype=np.int64), np.asarray(detail, dtype=np.int64)
    if (low.ndim != 1 or detail.ndim != 1 or not len(detail)
            or len(low) - len(detail) not in (0, 1)):
        raise ValueError("Invalid lifting geometry")
    even = low - _update(detail, len(low))
    values = np.empty(len(low) + len(detail), dtype=np.int64)
    values[::2] = even
    values[1::2] = detail + _prediction(even)[:len(detail)]
    return values


def band_analysis(samples):
    low = np.asarray(samples, dtype=np.int64)
    if low.ndim != 1 or not len(low):
        raise ValueError("Expected a nonempty PCM channel")
    details = []
    for _ in range(LEVELS):
        if len(low) < 2:
            break
        low, detail = split_level(low)
        details.append(detail)
    return (low, *reversed(details))


def band_synthesis(bands):
    low, *details = bands
    for detail in details:
        low = join_level(low, detail)
    return low


def _sizes(count):
    sizes = []
    for _ in range(LEVELS):
        if count < 2:
            break
        sizes.append(count // 2)
        count = (count + 1) // 2
    return (count, *reversed(sizes))


def _planes(words, width):
    data = words.astype("<i8", copy=False).reshape(-1, 1).view(np.uint8)
    return data[:, :width].T.tobytes()


def _unplanes(data, count, width):
    planes = np.frombuffer(data, dtype=np.uint8).reshape(width, count)
    words = np.zeros(count, dtype=np.int64)
    for plane in reversed(planes):
        words = (words << 8) | plane
    return words


def _zigzag(samples):
    return (samples << 1) ^ (samples >> 63)


def _unzigzag(codes):
    return (codes >> 1) ^ -(codes & 1)


def _pack_direct(samples):
    codes = _zigzag(samples)
    width = max(1, (int(codes.max()).bit_length() + 7) // 8)
    return bytes((width,)) + bz2.compress(_planes(codes, width), compresslevel=5)


def _unpack_direct(payload, count, width_limit):
    if len(payload) < 2 or not 1 <= payload[0] <= width_limit:
        raise ValueError("Invalid direct subband width")
    width = payload[0]
    decoder = bz2.BZ2Decompressor()
    try:
        raw = decoder.decompress(payload[1:], max_length=count * width + 1)
    except (OSError, EOFError) as error:
        raise ValueError("Invalid direct subband stream") from error
    if len(raw) != count * width or not decoder.eof or decoder.unused_data:
        raise ValueError("Invalid direct subband length")
    return _unzigzag(_unplanes(raw, count, width))


def _fit(blocks):
    """Fit one encoder-side autoregression per block using windowed autocorrelation."""
    weighted = blocks.astype(np.float64) * np.hanning(blocks.shape[1])
    power = np.sum(weighted * weighted, axis=1)
    correlations = [np.sum(weighted[:, k:] * weighted[:, :-k], axis=1)
                    for k in range(1, TAPS + 1)]
    error = np.maximum(power * (1.0 + 1e-10), 1e-9)
    coeff = np.zeros((len(blocks), TAPS), dtype=np.float64)
    for k, correlation in enumerate(correlations):
        value = correlation.copy()
        for j in range(k):
            value -= coeff[:, j] * correlations[k - 1 - j]
        reflection = np.clip(value / error, -0.9999, 0.9999)
        coeff[:, :k] -= reflection[:, None] * coeff[:, :k][:, ::-1]
        coeff[:, k] = reflection
        error = np.maximum(error * (1.0 - reflection * reflection), 1e-9)
    return np.clip(np.rint(coeff * (1 << SHIFT)), -32767, 32767).astype(np.int64)


def _residuals(blocks):
    width = blocks.shape[1]
    target = blocks[:, TAPS:]
    best = target.copy()
    costs = np.abs(best).sum(axis=1)
    modes = np.zeros(len(blocks), dtype=np.uint8)
    learned = _fit(blocks)
    for mode in range(1, ADAPTIVE + 1):
        pred = np.zeros_like(target)
        taps = learned.T if mode == ADAPTIVE else FIXED[mode]
        for lag, weight in enumerate(taps, 1):
            multiplier = weight[:, None] if mode == ADAPTIVE else weight
            pred += multiplier * blocks[:, TAPS-lag:width-lag]
        if mode == ADAPTIVE:
            pred >>= SHIFT
        candidate = target - pred
        new_costs = np.abs(candidate).sum(axis=1)
        better = new_costs < costs
        best[better] = candidate[better]
        costs[better] = new_costs[better]
        modes[better] = mode
    return _zigzag(best), modes, learned[modes == ADAPTIVE].astype("<i2")


def _pack_predictive(samples):
    size = min(FRAME, len(samples))
    values = np.pad(samples, (0, -len(samples) % size), mode="edge").reshape(-1, size)
    codes, modes, coeff = _residuals(values)
    means = codes.sum(axis=1) // codes.shape[1]
    params = np.fromiter((int(mean + 1).bit_length() - 1 for mean in means), dtype=np.uint8)
    quotient = (codes >> params[:, None]).ravel()
    unary_bits = len(quotient) + int(quotient.sum())
    unary = np.zeros(unary_bits, dtype=np.uint8)
    unary[np.cumsum(quotient + 1) - 1] = 1
    pieces = [modes.tobytes(), params.tobytes(), coeff.tobytes(),
              _planes(values[:, :TAPS], 8), struct.pack("<I", unary_bits), np.packbits(unary).tobytes()]
    for k in sorted(set(params)):
        if k:
            group = codes[params == k].ravel()
            shifts = np.arange(int(k) - 1, -1, -1, dtype=np.int64)
            # Bound the temporary bits matrix for a long, high-resolution file.
            for start in range(0, len(group), 32768):
                chunk = group[start:start + 32768, None]
                pieces.append(np.packbits(((chunk >> shifts) & 1).astype(np.uint8)).tobytes())
    return zlib.compress(b"".join(pieces), 5)


def _restore_blocks(heads, residuals, modes, learned):
    coeff = np.zeros((len(modes), TAPS), dtype=np.int64)
    for mode, taps in enumerate(FIXED):
        if taps:
            coeff[modes == mode, :len(taps)] = np.asarray(taps) << SHIFT
    coeff[modes == ADAPTIVE] = learned
    # Column-major layout keeps each parallel prediction step contiguous.
    values = np.empty((TAPS + residuals.shape[1], len(modes)), dtype=np.int64)
    values[:TAPS] = heads.T
    coeff = np.ascontiguousarray(coeff.T)
    residuals = np.ascontiguousarray(residuals.T)
    for i, residual in enumerate(residuals, TAPS):
        pred = coeff[0] * values[i-1]
        for lag in range(1, TAPS):
            pred += coeff[lag] * values[i-1-lag]
        values[i] = residual + (pred >> SHIFT)
    return values.T.ravel()


def _unpack_predictive(payload, count, max_code_bits):
    width = min(count, FRAME)
    if width <= TAPS:
        raise ValueError("Invalid predictive band length")
    blocks = (count + width - 1) // width
    coded = width - TAPS
    bound = blocks * (2 + TAPS * 10) + 8 + blocks * coded * (max_code_bits + 12) // 8 + 100
    decoder = zlib.decompressobj()
    raw = memoryview(decoder.decompress(payload, bound + 1))
    if len(raw) > bound or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("Invalid predictive subband stream")
    if len(raw) < blocks * 2:
        raise ValueError("Truncated predictor metadata")
    modes = np.frombuffer(raw[:blocks], np.uint8)
    params = np.frombuffer(raw[blocks:2*blocks], np.uint8)
    if np.any(modes > ADAPTIVE) or np.any(params > max_code_bits):
        raise ValueError("Invalid band predictor descriptor")
    coeff_end = 2 * blocks + int(np.count_nonzero(modes == ADAPTIVE)) * TAPS * 2
    cursor = coeff_end + blocks * TAPS * 8
    if cursor + 4 > len(raw):
        raise ValueError("Truncated predictor coefficients")
    learned = np.frombuffer(raw[2*blocks:coeff_end], "<i2").reshape(-1, TAPS)
    heads = _unplanes(raw[coeff_end:cursor], blocks * TAPS, 8).reshape(blocks, TAPS)
    unary_bits, = struct.unpack_from("<I", raw, cursor)
    cursor += 4
    total = coded * blocks
    unary_bytes = (unary_bits + 7) // 8
    if not total <= unary_bits <= 3 * total or cursor + unary_bytes > len(raw):
        raise ValueError("Invalid predictive quotient size")
    unary = np.unpackbits(np.frombuffer(raw[cursor:cursor+unary_bytes], np.uint8))
    cursor += unary_bytes
    ends = np.flatnonzero(unary[:unary_bits])
    if len(ends) != total or ends[-1] != unary_bits-1 or unary[unary_bits:].any():
        raise ValueError("Invalid predictive quotient bits")
    codes = ((np.diff(ends, prepend=-1)-1).reshape(blocks, coded) << params[:, None])
    for k in sorted(set(params)):
        if not k:
            continue
        selected = params == k
        n = int(selected.sum()) * coded
        bit_count = int(k) * n
        end = cursor + (bit_count + 7) // 8
        if end > len(raw):
            raise ValueError("Truncated predictive remainders")
        packed = raw[cursor:end]
        cursor = end
        lower = np.empty(n, dtype=np.int64)
        weights = 1 << np.arange(int(k)-1, -1, -1, dtype=np.int64)
        for start in range(0, n, 32768):
            stop = min(start+32768, n)
            section = packed[start*int(k)//8:(stop*int(k)+7)//8]
            bits = np.unpackbits(np.frombuffer(section, np.uint8))
            used = (stop-start)*int(k)
            if bits[used:].any():
                raise ValueError("Invalid predictive remainder padding")
            lower[start:stop] = bits[:used].reshape(-1, int(k)) @ weights
        codes[selected] |= lower.reshape(-1, coded)
    if cursor != len(raw):
        raise ValueError("Trailing predictive subband bytes")
    return _restore_blocks(heads, _unzigzag(codes), modes, learned)[:count]


def encode_bands(samples, bits, max_size):
    if bits not in PCM_BITS or samples.ndim != 1 or not len(samples):
        raise ValueError("Invalid subband PCM input")
    if len(samples) < 8 or max_size <= 128:
        return None
    output = bytearray()
    for band in band_analysis(samples):
        mode, packed = 0, _pack_direct(band)
        if len(band) >= 32:
            candidate = _pack_predictive(band)
            if len(candidate) < len(packed):
                mode, packed = 1, candidate
        output.extend(BAND_HEADER.pack(mode, len(packed)))
        output.extend(packed)
        if len(output) >= max_size:
            return None
    return bytes(output)


def _records(payload, count, bits):
    if bits not in PCM_BITS or count < 8:
        raise ValueError("Invalid subband format")
    cursor = 0
    for size in _sizes(count):
        if cursor + BAND_HEADER.size > len(payload):
            raise ValueError("Truncated subband header")
        mode, length = BAND_HEADER.unpack_from(payload, cursor)
        cursor += BAND_HEADER.size
        if mode >= len(METHODS) or not length or cursor + length > len(payload):
            raise ValueError("Invalid subband record")
        yield size, mode, payload[cursor:cursor + length]
        cursor += length
    if cursor != len(payload):
        raise ValueError("Trailing subband data")


def describe_bands(payload, count, bits):
    return [{"band": name, "coefficients": size, "method": METHODS[mode],
             "payload_bytes": len(data), "record_bytes": BAND_HEADER.size + len(data)}
            for name, (size, mode, data) in zip(("A3", "D3", "D2", "D1"),
                                                list(_records(payload, count, bits)), strict=True)]


def decode_bands(payload, count, bits):
    parts = []
    for size, mode, data in _records(payload, count, bits):
        if mode == 0:
            band = _unpack_direct(data, size, (bits + 6 + 7) // 8)
        else:
            band = _unpack_predictive(data, size, min(62, bits + 20))
        if np.any((band < -(1 << (bits + 6))) | (band >= (1 << (bits + 6)))):
            raise ValueError("Subband coefficients outside supported range")
        parts.append(band)
    result = band_synthesis(parts)
    midpoint = 1 << (bits - 1)
    if np.any((result < -midpoint) | (result >= midpoint)):
        raise ValueError("Restored PCM outside source width")
    return result
