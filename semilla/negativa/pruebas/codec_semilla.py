"""Formato BSE1: parámetros generales y residuos reversibles, sin acceder al original."""
from pathlib import Path
import argparse
import bz2
from functools import lru_cache
import lzma
import struct
import sys
import zlib

import numpy as np

sys.dont_write_bytecode = True
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'material/herramientas'))
import formula

# Firma, frecuencia, canales, bits, tramas, transformación, disposición,
# orden de diferencias, separación de bytes, compresor. Todo se cuenta.
CABECERA = struct.Struct('<4sIBBQBBBBB')
NOMBRES = ['identidad', 'F1', 'iF1', 'F36', 'iF36', 'F221', 'iF221', 'F250', 'iF250', 'C4', 'iC4']
COMPRESORES = ['zlib-9', 'bz2-9', 'lzma-6']


@lru_cache(maxsize=1)
def tablas():
    u = np.arange(65536, dtype=np.uint64)
    resultado = [u]
    for c in formula.CONSTANTES_C4:
        resultado.extend([formula.F_familia(u, c, 16), formula.deshacer_F_familia(u, c, 16)])
    resultado.extend([formula.toroide_C4(u, 16), formula.deshacer_toroide_C4(u, 16)])
    return [t.astype(np.int64) for t in resultado]


def representar(pcm, transformacion, disposicion, orden, separar):
    audio = np.frombuffer(pcm, dtype='<u2').reshape(-1, 2)
    x = tablas()[transformacion][audio]
    if disposicion == 0:
        x = x.reshape(-1, 1)
    elif disposicion == 2:
        x[:, 1] = (x[:, 1] - x[:, 0]) & 65535
    # Guardamos las condiciones iniciales en el mismo flujo de diferencias.
    for _ in range(orden):
        x = np.diff(x, axis=0, prepend=np.zeros((1, x.shape[1]), dtype=np.int64)) & 65535
    crudo = x.T.astype('<u2').tobytes()
    if separar:
        crudo = np.frombuffer(crudo, dtype=np.uint8).reshape(-1, 2).T.tobytes()
    return crudo


def comprimir(datos, compresor):
    return (lambda: zlib.compress(datos, 9), lambda: bz2.compress(datos, 9),
            lambda: lzma.compress(datos, preset=6))[compresor]()


def codificar(pcm, transformacion, disposicion, orden, separar, compresor):
    cabecera = CABECERA.pack(b'BSE1', 48000, 2, 16, len(pcm)//4,
                            transformacion, disposicion, orden, separar, compresor)
    return cabecera + comprimir(representar(pcm, transformacion, disposicion, orden, separar), compresor)


def decodificar(semilla):
    firma, frecuencia, canales, bits, tramas, t, d, o, s, c = CABECERA.unpack_from(semilla)
    if not (firma == b'BSE1' and frecuencia > 0 and canales == 2 and bits == 16
            and 0 <= t < len(NOMBRES) and d in (0, 1, 2) and 0 <= o <= 4 and s in (0, 1) and c in (0, 1, 2)):
        raise ValueError('Cabecera BSE1 inválida')
    contenido = semilla[CABECERA.size:]
    crudo = (zlib.decompress, bz2.decompress, lzma.decompress)[c](contenido)
    if len(crudo) != tramas*4:
        raise ValueError('Longitud de residuos incorrecta')
    if s:
        crudo = np.frombuffer(crudo, dtype=np.uint8).reshape(2, -1).T.tobytes()
    columnas = 1 if d == 0 else 2
    x = np.frombuffer(crudo, dtype='<u2').reshape(columnas, -1).T.astype(np.int64)
    # Sumar las diferencias deshace cada paso; el módulo conserva los 16 bits.
    for _ in range(o):
        x = np.cumsum(x, axis=0) & 65535
    x = x.reshape(-1, 2)
    if d == 2:
        x[:, 1] = (x[:, 1] + x[:, 0]) & 65535
    inversa = np.empty(65536, dtype=np.int64)
    inversa[tablas()[t]] = np.arange(65536)
    return inversa[x].astype('<u2').tobytes()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('semilla', type=Path)
    parser.add_argument('salida', type=Path)
    args = parser.parse_args()
    # Este camino de decodificación solo lee la semilla y el código genérico.
    args.salida.write_bytes(decodificar(args.semilla.read_bytes()))
