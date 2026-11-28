"""Recupera el PCM usando únicamente ficha.bin y el MP3 (o su PCM decodificado).

Uso: python reconstruir.py [--carpeta CARPETA]
No contiene muestras, coeficientes ni huellas del audio original.
"""
import argparse
import json
import struct
import subprocess
import zlib
from pathlib import Path

import numpy as np


def unpack_block(blob):
    """Invierte un bloque rANS con operaciones enteras exactas."""
    precision, total, lower = 16, 1 << 16, 1 << 23
    count, nsymbol, nt, state = struct.unpack_from('<IIII', blob)
    table = np.frombuffer(zlib.decompress(blob[16:16+nt]), '<i4').reshape(nsymbol, 2)
    values = table[:, 0].tolist()
    freq = table[:, 1].astype(np.int64)
    if np.any(freq <= 0) or int(freq.sum()) != total:
        raise ValueError('Tabla de frecuencias incorrecta')
    starts = (np.cumsum(freq)-freq).tolist()
    lookup = np.repeat(np.arange(nsymbol, dtype=np.int32), freq).tolist()
    freq = freq.tolist()
    pos = 16+nt
    out = np.empty(count, dtype=np.int64)
    for i in range(count):
        slot = state & (total-1)
        symbol = lookup[slot]
        out[i] = values[symbol]
        state = freq[symbol]*(state >> precision)+slot-starts[symbol]
        while state < lower:
            state = (state << 8) | blob[pos]
            pos += 1
    if pos != len(blob) or state != lower:
        raise ValueError('Bloque rANS incompleto o incorrecto')
    return out


def decompress_errors(blob):
    nb, = struct.unpack_from('<I', blob)
    pos, blocks = 4, []
    for _ in range(nb):
        size, = struct.unpack_from('<I', blob, pos)
        pos += 4
        blocks.append(unpack_block(blob[pos:pos+size]))
        pos += size
    if pos != len(blob):
        raise ValueError('Sobran bytes en la ficha')
    return np.concatenate(blocks)


def read_reference(folder):
    mp3 = folder / 'material/pista.mp3'
    if mp3.is_file():
        result = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp3),
                                 '-f', 's16le', '-c:a', 'pcm_s16le', 'pipe:1'],
                                check=True, stdout=subprocess.PIPE)
        raw = result.stdout
    else:
        raw = (folder / 'material/decodificada.pcm').read_bytes()
    return np.frombuffer(raw, '<i2').astype(np.int64).reshape(-1, 2)


def restore(header, errors, y):
    """Suma los errores a las predicciones; cada muestra previa ya es exacta."""
    n = header['frames']
    order = header['order']
    radius = header['radius']
    scale = header['scale']
    blocksize = header['blocksize'] or n
    if y.shape != (n, 2) or errors.size != n*2:
        raise ValueError('El tamaño de la referencia no coincide con la ficha')
    errors = errors.reshape(n, 2)
    history = np.zeros((n+order, 2), dtype=np.int64)
    for iblock, start in enumerate(range(0, n, blocksize)):
        end = min(n, start+blocksize)
        coef = np.asarray(header['coefficients'][iblock], dtype=np.int64)
        # La parte que depende del MP3 puede calcularse por adelantado.
        known = np.zeros((end-start, 2), dtype=np.int64)
        for k, lag in enumerate(range(-radius, radius+1)):
            lo, hi = max(start, -lag), min(end, n-lag)
            if hi > lo:
                known[lo-start:hi-start] += y[lo+lag:hi+lag]*coef[:, order+k]
        backwards = coef[:, :order][:, ::-1].copy()
        for t in range(start, end):
            left = int(np.dot(history[t:t+order, 0], backwards[0]))
            right = int(np.dot(history[t:t+order, 1], backwards[1]))
            prediction = (np.array([left, right], dtype=np.int64)+known[t-start]+scale//2)//scale
            history[t+order] = prediction+errors[t]
    result = history[order:]
    if header['base'] == 'residuo':
        result = result+y
    elif header['base'] != 'original':
        raise ValueError('Tipo de predictor desconocido')
    if np.any(result < -32768) or np.any(result > 32767):
        raise ValueError('Muestras fuera del intervalo int16')
    return result.astype('<i2').tobytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--carpeta', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    folder = args.carpeta.resolve()
    blob = (folder / 'ficha.bin').read_bytes()
    if blob[:4] != b'FCH1':
        raise ValueError('Formato de ficha desconocido')
    hsize, = struct.unpack_from('<I', blob, 4)
    header = json.loads(zlib.decompress(blob[8:8+hsize]))
    errors = decompress_errors(blob[8+hsize:])
    pcm = restore(header, errors, read_reference(folder))
    target = folder / 'reconstruido.pcm'
    target.write_bytes(pcm)
    print(f'Reconstrucción terminada: {len(pcm)} bytes en {target.name}')


if __name__ == '__main__':
    main()
