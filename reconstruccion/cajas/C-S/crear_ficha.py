"""Crea una ficha autocontenida para reconstruir el PCM con ayuda del MP3.

Uso: python crear_ficha.py
Solo necesita Python, numpy y ffmpeg ya instalados.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'

import json
import struct
import subprocess
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def pack_block(values):
    """Da códigos cortos a los errores frecuentes y largos a los raros."""
    total, precision, lower = 1 << 16, 16, 1 << 23
    symbols, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    if len(symbols) >= total:
        raise ValueError('Demasiados símbolos diferentes en un bloque')
    freq = (counts*(total-len(symbols))//len(values)+1).astype(np.int64)
    for index in np.argsort(-counts)[:total-int(freq.sum())]:
        freq[index] += 1
    starts = np.cumsum(freq)-freq
    fl, sl = freq.tolist(), starts.tolist()
    state = lower
    emitted = bytearray()
    for symbol in inverse[::-1].tolist():
        f = fl[symbol]
        limit = ((lower >> precision) << 8)*f
        while state >= limit:
            emitted.append(state & 255)
            state >>= 8
        state = ((state//f) << precision)+state % f+sl[symbol]
    table = np.column_stack([symbols, freq]).astype('<i4').tobytes()
    table = zlib.compress(table, 9)
    return struct.pack('<IIII', len(values), len(symbols), len(table), state)+table+bytes(reversed(emitted))


def compress_errors(errors, blocksize):
    values = errors.ravel()
    blocks = [pack_block(values[s:s+blocksize]) for s in range(0, len(values), blocksize)]
    return struct.pack('<I', len(blocks))+b''.join(struct.pack('<I', len(b))+b for b in blocks)


def fit(x, y, order, radius):
    """Aprende coeficientes; todos se escribirán dentro de ficha.bin."""
    n = len(x)
    scale = 1 << 20
    specs = [('x', -i) for i in range(1, order+1)]
    specs += [('y', i) for i in range(-radius, radius+1)]
    # Muestreo regular para limitar la memoria al ajustar el modelo.
    indices = np.arange(max(order, radius), n-radius, 8)
    error = np.empty_like(x)
    coefficients = []
    for ch in range(2):
        matrix = np.column_stack([(x if source == 'x' else y)[indices+lag, ch]
                                  for source, lag in specs]).astype(float)
        c = np.linalg.lstsq(matrix, x[indices, ch].astype(float), rcond=1e-8)[0]
        ci = np.rint(c*scale).astype(np.int64)
        prediction = np.zeros(n, dtype=np.int64)
        for value, (source, lag) in zip(ci, specs):
            a = (x if source == 'x' else y)[:, ch]
            lo, hi = max(0, -lag), min(n, n-lag)
            prediction[lo:hi] += value*a[lo+lag:hi+lag]
        error[:, ch] = x[:, ch]-(prediction+scale//2)//scale
        coefficients.append(ci.tolist())
        print(f'Predictor ajustado: canal {ch+1}/2', flush=True)
    header = dict(base='original', order=order, radius=radius, blocksize=0,
                  coefficients=[coefficients], scale=scale, frames=n)
    return header, error


def main():
    x = np.frombuffer((ROOT / 'material/original.pcm').read_bytes(), '<i2').astype(np.int64).reshape(-1, 2)
    decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(ROOT / 'material/pista.mp3'),
                              '-f', 's16le', '-c:a', 'pcm_s16le', 'pipe:1'],
                             check=True, stdout=subprocess.PIPE).stdout
    y = np.frombuffer(decoded, '<i2').astype(np.int64).reshape(-1, 2)
    if x.shape != y.shape:
        raise ValueError('El original y la decodificación tienen distinto tamaño')
    header, errors = fit(x, y, order=256, radius=32)
    header_bytes = zlib.compress(json.dumps(header, separators=(',', ':')).encode(), 9)
    trials = []
    best = None
    for size in [131072, 262144, 524288, errors.size]:
        payload = compress_errors(errors, size)
        trials.append(dict(bloque_muestras=size, payload_bytes=len(payload)))
        if best is None or len(payload) < len(best):
            best = payload
        print(f'Bloque {size}: {len(payload)} bytes de errores', flush=True)
    ficha = b'FCH1'+struct.pack('<I', len(header_bytes))+header_bytes+best
    (ROOT / 'ficha.bin').write_bytes(ficha)
    report = dict(ficha_bytes=len(ficha), cabecera_bytes=8+len(header_bytes),
                  payload_bytes=len(best), alternativas=trials)
    (ROOT / 'creacion_ficha.json').write_text(json.dumps(report, indent=2)+'\n')
    print(f'Ficha creada: {len(ficha)} bytes', flush=True)


if __name__ == '__main__':
    main()
