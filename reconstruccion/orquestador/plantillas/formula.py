"""Herramienta opcional: familia reversible F_{2c+1,c} y Toroide C-4, con sus inversas.

Las funciones están copiadas tal cual de flow_audio_engine/codec_core.py (FLOW Audio Engine).
Trabajan sobre palabras sin signo de k bits (k = 8, 16, 24 o 32). Para muestras int16 con signo,
pásalas primero a sin signo: u = x.astype(numpy.uint16).

    F_{2c+1,c}(h) = (((2c+1)·h + c) mod 2^k) XOR (h >> 1)
    Toroide C-4   = cuatro rondas (c = 1, 36, 221, 250): F_{2c+1,c} y luego inversión del orden de los bits.

Uso rápido:  python formula.py     (corre una autoprueba de ida y vuelta)
"""
from __future__ import annotations

import numpy as np

CONSTANTES_C4 = (1, 36, 221, 250)

_REV8_LUT = np.array([int(f"{i:08b}"[::-1], 2) for i in range(256)], dtype=np.uint64)
_REV16_LUT = None


def _get_rev16_lut() -> np.ndarray:
    global _REV16_LUT
    if _REV16_LUT is None:
        _REV16_LUT = np.array([int(f"{i:016b}"[::-1], 2) for i in range(65536)], dtype=np.uint64)
    return _REV16_LUT


def F_familia(valores, c: int = 1, bits: int = 16) -> np.ndarray:
    """Evaluación vectorizada exacta de F_{2c+1, c}(h) = (((2c+1)h + c) mod 2^k) xor (h >> 1)."""
    if bits not in (8, 16, 24, 32):
        raise ValueError("bits debe ser 8, 16, 24 o 32")
    mask = np.uint64((1 << bits) - 1)
    h = np.asarray(valores, dtype=np.uint64) & mask
    a = np.uint64(2 * int(c) + 1)
    cu = np.uint64(int(c))
    return ((a * h + cu) & mask) ^ (h >> np.uint64(1))


def deshacer_F_familia(salidas, c: int = 1, bits: int = 16) -> np.ndarray:
    """Inversa constructiva exacta (deshacerFFamilia de ReversibleAffineXor.lean) sin bit auxiliar."""
    if bits not in (8, 16, 24, 32):
        raise ValueError("bits debe ser 8, 16, 24 o 32")
    mask = np.uint64((1 << bits) - 1)
    y = np.asarray(salidas, dtype=np.uint64) & mask
    a = np.uint64(2 * int(c) + 1)
    cu = np.uint64(int(c))
    h0 = np.zeros_like(y)
    one = np.uint64(1)
    for i in range(bits - 1):
        shift = np.uint64(i)
        next_bit = ((y >> shift) ^ ((a * h0 + cu) >> shift)) & one
        h0 = h0 | (next_bit << np.uint64(i + 1))
    y_check = F_familia(h0, c=c, bits=bits)
    top_shift = np.uint64(bits - 1)
    same_top = ((y_check >> top_shift) & one) == ((y >> top_shift) & one)
    return np.where(same_top, h0, mask - h0)


def invertir_bits(valores, bits: int = 16) -> np.ndarray:
    """Permutación R_k de inversión de bits sobre palabras de ancho k en {8, 16, 24, 32}."""
    arr = np.asarray(valores, dtype=np.uint64)
    u255 = np.uint64(0xFF)
    if bits == 8:
        return _REV8_LUT[arr & u255]
    if bits == 16:
        return _get_rev16_lut()[arr & np.uint64(0xFFFF)]
    if bits == 24:
        b0 = _REV8_LUT[arr & u255] << np.uint64(16)
        b1 = _REV8_LUT[(arr >> np.uint64(8)) & u255] << np.uint64(8)
        b2 = _REV8_LUT[(arr >> np.uint64(16)) & u255]
        return b0 | b1 | b2
    if bits == 32:
        rev16 = _get_rev16_lut()
        lo = rev16[arr & np.uint64(0xFFFF)] << np.uint64(16)
        hi = rev16[(arr >> np.uint64(16)) & np.uint64(0xFFFF)]
        return lo | hi
    raise ValueError("bits debe ser 8, 16, 24 o 32")


def toroide_C4(valores, bits: int = 16, constantes: tuple[int, ...] = CONSTANTES_C4) -> np.ndarray:
    """Mecanismo Toroide C-4: composición de 4 rondas (R_k o F_{2c+1,c})."""
    h = np.asarray(valores, dtype=np.uint64)
    for c in constantes:
        h = F_familia(h, c=c, bits=bits)
        h = invertir_bits(h, bits=bits)
    return h


def deshacer_toroide_C4(salidas, bits: int = 16, constantes: tuple[int, ...] = CONSTANTES_C4) -> np.ndarray:
    """Inversa exacta de 4 rondas Toroide C-4: (deshacerFFamilia o R_k) en orden inverso."""
    x = np.asarray(salidas, dtype=np.uint64)
    for c in reversed(constantes):
        x = invertir_bits(x, bits=bits)
        x = deshacer_F_familia(x, c=c, bits=bits)
    return x


if __name__ == "__main__":
    # Autoprueba: todas las palabras de 16 bits van y vuelven sin un solo error.
    todas = np.arange(65536, dtype=np.uint64)
    errores = 0
    for c in CONSTANTES_C4:
        errores += int(np.count_nonzero(deshacer_F_familia(F_familia(todas, c, 16), c, 16) != todas))
    errores += int(np.count_nonzero(deshacer_toroide_C4(toroide_C4(todas, 16), 16) != todas))
    distintas = len(np.unique(toroide_C4(todas, 16)))
    print(f"errores de ida y vuelta: {errores}; salidas distintas del Toroide sobre 65536 entradas: {distintas}")
