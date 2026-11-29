"""Fixed-point tone coding and correction streams for FLOW."""
from functools import lru_cache
from math import gcd
import struct
import zlib

import numpy as np


MAX_FRAMES = 32_000_000
MAX_PERIOD = 1 << 22  # Bound the working set for basis arrays and fitting.
TABLE_BITS = 17
TABLE_SIZE = 1 << TABLE_BITS
QUARTER = TABLE_SIZE // 4
UNIT = 1 << 48
COEF_UNIT = 1 << 26
HEADER = struct.Struct('<BBIIqqq')
REPEATED = 128
DENSE_DTYPES = {2: '<i1', 3: '<i2', 4: '<i4', 5: '<i8'}
# Fixed-point CORDIC constants shared by the encoder and decoder.
ANGLES = (576460752303423488,340304653033718298,179807632645220259,
          91273161881380487,45813697873323707,22929182573009054,
          11467389120678282,5734044481687724,2867065987018958,1433538461969102,
          716769914547871,358385042719534,179192532040472,89596267355325,
          44798133844548,22399066943135,11199533474175,5599766737413,
          2799883368747,1399941684379,699970842190,349985421095,174992710548,
          87496355274,43748177637,21874088818,10937044409,5468522205,
          2734261102,1367130551,683565276,341782638,170891319,85445659,42722830,
          21361415,10680707,5340354,2670177,1335088,667544,333772,166886,83443,
          41722,20861,10430,5215,2608,1304,652,326,163,81,41,20)


@lru_cache(maxsize=1)
def _table():
    angle = np.arange(QUARTER + 1, dtype=np.int64) << (62 - TABLE_BITS)
    x = np.full_like(angle, 700114967507363238)
    y = np.zeros_like(angle)
    for j, increment in enumerate(ANGLES):
        turn = np.where(angle >= 0, 1, -1)
        x, y = x - turn * (y >> j), y + turn * (x >> j)
        angle -= turn * increment
    quarter = (y + (1 << 11)) >> 12
    quarter[0], quarter[-1] = 0, UNIT
    table = np.concatenate((quarter[:-1], quarter[:0:-1], -quarter[:-1], -quarter[:0:-1]))
    table.flags.writeable = False
    return table


def _interpolate(indices, remainder, period):
    """Three adjacent fixed-point values specify a quadratic between them."""
    table = _table()
    center = table[indices]
    after = table[(indices + 1) & (TABLE_SIZE - 1)]
    before = table[(indices - 1) & (TABLE_SIZE - 1)]
    linear = ((after - center) * remainder + period // 2) // period
    weight = ((remainder << 20) + period // 2) // period
    second = after + before - 2 * center
    correction = (second * weight * (weight - (1 << 20)) + (1 << 40)) >> 41
    return center + linear + correction


def _basis(period, step):
    position = np.arange(period, dtype=np.int64) * step % period
    indices, remainder = np.divmod(position * TABLE_SIZE, period)
    return (_interpolate(indices, remainder, period),
            _interpolate((indices + QUARTER) & (TABLE_SIZE - 1), remainder, period))


def _fixed_multiply(coef, basis):
    # floor(coef*basis/2^48) without overflows in signed int64.
    mask = (1 << 24) - 1
    ah, al = coef >> 24, coef & mask
    bh, bl = basis >> 24, basis & mask
    return ah * bh + ((ah * bl + al * bh + ((al * bl) >> 24)) >> 24)


def _predict(basis, coefs):
    scaled = _fixed_multiply(coefs[0], basis[0]) + _fixed_multiply(coefs[1], basis[1]) + coefs[2]
    return (scaled + COEF_UNIT // 2) >> 26


def _clip(poly, a, b, bound):
    result = []
    prev = poly[-1]
    old = a * prev[0] + b * prev[1] - bound
    for point in poly:
        value = a * point[0] + b * point[1] - bound
        if (value <= 0) != (old <= 0):
            t = old / (old - value)
            result.append((prev[0] + t * (point[0] - prev[0]), prev[1] + t * (point[1] - prev[1])))
        if value <= 0:
            result.append(point)
        prev, old = point, value
    return result


def _refine(samples, basis, a, b, bias):
    """Intersect quantization strips to improve the encoder's parameter estimate."""
    s, c = (array.astype(float) / UNIT for array in basis)
    error = samples - (a * s + b * c + bias)
    near = abs(error) < .515
    if near.mean() < .998 or np.max(abs(error[near]), initial=0) < .495:
        return a, b
    idx = np.flatnonzero(near)
    if len(idx) > 300:
        idx = idx[np.argpartition(abs(error[idx]), -300)[-300:]]
    polygon = [(-.02,-.02),(.02,-.02),(.02,.02),(-.02,.02)]
    margin = .5 - 1e-7
    for _ in range(4):
        for i in idx:
            for sign in (1, -1):
                polygon = _clip(polygon, sign*s[i], sign*c[i], margin + sign*error[i])
                if not polygon:
                    return a, b
        da, db = np.mean(polygon, axis=0)
        violations = np.flatnonzero(near & (abs(error-(da*s+db*c)) > margin + 1e-11))
        if not len(violations):
            return a + float(da), b + float(db)
        idx = violations[:128]
    return a + float(da), b + float(db)


def _varint(out, value):
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)


def _residuals(residual):
    high = int(residual.max(initial=0))
    low = int(residual.min(initial=0))
    if not (high or low):
        return 0, b''
    for mode, dtype in DENSE_DTYPES.items():
        info = np.iinfo(dtype)
        if low >= info.min and high <= info.max:
            dense = zlib.compress(residual.astype(dtype).tobytes(), 6)
            break
    indices = np.flatnonzero(residual)
    if len(indices) <= len(residual) // 20:
        payload = bytearray()
        previous = -1
        for i in indices:
            _varint(payload, int(i) - previous)
            previous = int(i)
            val = int(residual[i])
            _varint(payload, (val << 1) if val >= 0 else ((-val << 1)-1))
        sparse = struct.pack('<I',len(indices)) + zlib.compress(payload, 6)
        if len(sparse) < len(dense):
            return 1, sparse
    return mode, dense


def encode_tone(x, sample_rate, bits):
    x = np.asarray(x, dtype=np.int64)
    if x.ndim != 1 or not 64 <= len(x) <= MAX_FRAMES or bits not in (8,16,24,32) or sample_rate <= 0:
        return None
    # Screening on 4k points is deliberately cheap for noise/silence/mixtures.
    excerpt = x[:min(len(x),4096)].astype(float)
    excerpt -= excerpt.mean()
    probe = abs(np.fft.rfft(excerpt * np.hanning(len(excerpt))))**2
    if probe.sum() == 0 or probe.max() < .27 * probe.sum():
        return None
    n = len(x)
    spectrum = np.fft.rfft(x)
    k = int(np.argmax(abs(spectrum[1:]))+1)
    total = float(np.sum(abs(spectrum[1:])**2))
    if k*2 >= n or abs(spectrum[k])**2 < .85*total:
        return None
    a = -2 * spectrum[k].imag / n
    b = 2 * spectrum[k].real / n
    bias = float(spectrum[0].real/n)
    del spectrum
    relative_gcd = gcd(k,n)
    period, step = n//relative_gcd, k//relative_gcd
    if period > MAX_PERIOD:
        return None
    repeated = period < n and np.array_equal(x[period:], x[:-period])
    base = x[:period] if repeated else x
    basis = _basis(period, step)
    # Integer DC is common in generated/recorded coherent tones.
    if abs(bias-round(bias)) < .001:
        bias = float(round(bias))
    a, b = _refine(base[:period], basis, a, b, bias)
    coefs = tuple(int(round(value*COEF_UNIT)) for value in (a,b,bias))
    if any(abs(q) > 1 << 58 for q in coefs):
        return None
    prediction = _predict(basis,coefs)
    residual = (base.reshape(-1,period) - prediction).reshape(-1)
    mode, contents = _residuals(residual)
    return HEADER.pack(1, mode | (REPEATED if repeated else 0), period,step,*coefs) + contents


def _inflate(data, limit):
    stream = zlib.decompressobj()
    try:
        raw = stream.decompress(data, limit+1)
    except zlib.error as err:
        raise ValueError('Invalid compressed tone residual') from err
    if len(raw)>limit or not stream.eof or stream.unused_data or stream.unconsumed_tail:
        raise ValueError('Tone residual overrun or truncated zlib stream')
    return raw


def _getvar(data, position):
    value = 0
    for shift in range(0,42,7):
        if position >= len(data):
            break
        byte = data[position]
        position += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, position
    raise ValueError('Invalid residual integer')


def decode_tone(payload, expected_count, bits):
    if bits not in (8,16,24,32) or not 1 <= expected_count <= MAX_FRAMES or len(payload) < HEADER.size:
        raise ValueError('Invalid tone shape or header')
    version, flags, period, step, *coefs = HEADER.unpack_from(payload)
    mode = flags & 127
    if version!=1 or not 1<=step < period or not 1<=period<=min(MAX_PERIOD,expected_count) or expected_count%period or gcd(step,period)!=1 or mode>5:
        raise ValueError('Invalid tone period/mode')
    if any(abs(q)>1<<58 for q in coefs):
        raise ValueError('Invalid tone coefficients')
    stored = period if flags & REPEATED else expected_count
    contents = payload[HEADER.size:]
    model = _predict(_basis(period,step),coefs)
    result = np.tile(model, stored//period) if stored>period else model
    limit = 1 << (bits-1)
    if mode in DENSE_DTYPES:
        dtype = np.dtype(DENSE_DTYPES[mode])
        raw = _inflate(contents, stored*dtype.itemsize)
        if len(raw)!=stored*dtype.itemsize:
            raise ValueError('Wrong dense residual size')
        values=np.frombuffer(raw,dtype=dtype)
        if values.min() < -(1<<36) or values.max() > (1<<36):
            raise ValueError('Residual outside supported range')
        result += values
    elif mode==1:
        if len(contents)<4:
            raise ValueError('Missing sparse residual count')
        count,=struct.unpack_from('<I',contents)
        if count > stored:
            raise ValueError('Too many sparse tone residuals')
        raw = _inflate(contents[4:], 12*count)
        pos, index = 0,-1
        for _ in range(count):
            delta, pos = _getvar(raw,pos)
            zigzag, pos = _getvar(raw,pos)
            index += delta
            if not delta or index>=stored or zigzag>(1<<37):
                raise ValueError('Invalid sparse residual')
            result[index] += (zigzag>>1)^-(zigzag&1)
        if pos!=len(raw):
            raise ValueError('Trailing sparse residual bytes')
    elif contents:
        raise ValueError('Unexpected tone data')
    if result.min() < -limit or result.max() >= limit:
        raise ValueError('Decoded sample outside declared bit depth')
    return np.tile(result, expected_count//stored) if expected_count>stored else result
