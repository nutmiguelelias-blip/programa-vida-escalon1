# -*- coding: utf-8 -*-
"""Una flor hecha de bits, pasada por la fórmula de Miguel (Toroide C-4) y reconstruida.

Tres pruebas:
  1. Flor -> fórmula -> deshacer la fórmula. ¿Regresa perfecta?
  2. Flor -> se tira la mitad de los bits -> fórmula y su inversa. ¿Regresa perfecta?
  3. La flor nace de una semilla de 3 números. ¿La semilla la regenera perfecta?
"""
import hashlib
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import formula  # noqa: E402  F_{2c+1,c} y Toroide C-4, copiados tal cual de FLOW (formula.py, en esta misma carpeta)

ANCHO, ALTO = 48, 24          # 48 columnas = 3 palabras de 16 bits por renglón


def flor(petalos=5, radio=10.5, centro=2.6):
    """La semilla son estos tres números. Dibuja una flor: 1 = pixel encendido, 0 = apagado."""
    m = np.zeros((ALTO, ANCHO), dtype=np.uint8)
    for y in range(ALTO):
        for x in range(ANCHO):
            dx, dy = (x - ANCHO / 2 + 0.5) / 2.0, (y - 10.5)      # las letras son el doble de altas que anchas
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            if r <= centro or r <= radio * abs(math.cos(petalos * a / 2)) ** 0.7:
                m[y, x] = 1
            if 14 <= y and abs(x - ANCHO / 2 + 0.5) < 1.2:           # el tallo
                m[y, x] = 1
    return m


def dibujo(m):
    return "\n".join("".join("#" if b else "." for b in fila) for fila in m)


def a_palabras(m):
    """Cada 16 pixeles seguidos forman un número de 16 bits."""
    pesos = 1 << np.arange(15, -1, -1, dtype=np.uint64)
    return (m.reshape(-1, 16).astype(np.uint64) * pesos).sum(axis=1)


def a_pixeles(p):
    bits = ((p[:, None] >> np.arange(15, -1, -1, dtype=np.uint64)) & np.uint64(1)).astype(np.uint8)
    return bits.reshape(ALTO, ANCHO)


def huella(m):
    return hashlib.sha256(m.tobytes()).hexdigest()[:16]


original = flor()
print("LA FLOR ORIGINAL  (", int(original.sum()), "pixeles encendidos de", original.size, ")  huella", huella(original))
print(dibujo(original))

# ---- Prueba 1: fórmula y vuelta ------------------------------------------------
revuelta = a_pixeles(formula.toroide_C4(a_palabras(original), 16))
vuelta = a_pixeles(formula.deshacer_toroide_C4(a_palabras(revuelta), 16))
print("\nPRUEBA 1a. LA FLOR DESPUÉS DE LA FÓRMULA (Toroide C-4)   huella", huella(revuelta))
print(dibujo(revuelta))
print("\nPRUEBA 1b. DESHACIENDO LA FÓRMULA   huella", huella(vuelta))
print(dibujo(vuelta))
print("  pixeles distintos del original:", int((vuelta != original).sum()))

# ---- Prueba 2: se pierde la mitad y se intenta volver --------------------------
media = original.copy()
media[:, 1::2] = 0                                   # se apaga una columna sí y una no: se tira la mitad de los bits
intento_a = a_pixeles(formula.deshacer_toroide_C4(a_palabras(media), 16))
intento_b = a_pixeles(formula.toroide_C4(a_palabras(media), 16))
print("\nPRUEBA 2. A LA FLOR SE LE TIRA LA MITAD DE LOS PIXELES")
print(dibujo(media))
print("  pixeles distintos del original, sin hacer nada:        ", int((media != original).sum()))
print("  pixeles distintos después de deshacer la fórmula:      ", int((intento_a != original).sum()))
print("  pixeles distintos después de aplicar la fórmula:       ", int((intento_b != original).sum()))
gemela = original.copy()
gemela[5, 23] ^= 1                                   # otra flor, distinta en un pixel de una columna que se tira
gemela_media = gemela.copy()
gemela_media[:, 1::2] = 0
print("  una flor distinta (un pixel cambiado) deja la misma media flor:", bool((gemela_media == media).all()),
      "| y son distintas entre sí:", bool((gemela != original).any()))

# ---- Prueba 3: la semilla ------------------------------------------------------
regenerada = flor(5, 10.5, 2.6)
print("\nPRUEBA 3. LA FLOR REGENERADA DESDE SU SEMILLA (3 números: 5 pétalos, radio 10,5, centro 2,6)")
print("  pixeles distintos del original:", int((regenerada != original).sum()),
      "| la flor ocupa", original.size // 8, "bytes y la semilla unos 3")
otra = flor(7, 9.0, 2.0)
print("  con otra semilla (7, 9, 2) sale otra flor distinta:", bool((otra != original).any()))
