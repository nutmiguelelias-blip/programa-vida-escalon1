# -*- coding: utf-8 -*-
"""Juego: aplicar la fórmula una y otra vez, sin deshacerla. ¿La flor regresa sola? ¿En cuántas vueltas?"""
import math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import flor as F   # reutiliza la flor y la fórmula (imprime sus pruebas al cargarse)

print("\n" + "=" * 60 + "\nEL JUEGO: LA FLOR QUE REGRESA SOLA\n")
tabla = F.formula.toroide_C4(np.arange(65536, dtype=np.uint64), 16).astype(np.int64)   # a dónde manda la fórmula cada número

def vueltas(n):
    """Cuántas veces hay que aplicar la fórmula para que el número n vuelva a ser n."""
    k, x = 1, tabla[n]
    while x != n:
        x = tabla[x]; k += 1
    return k

palabras = F.a_palabras(F.original).astype(np.int64)
ciclos = {int(p): vueltas(int(p)) for p in set(palabras.tolist())}
total = math.lcm(*ciclos.values())
print("números distintos dentro de la flor:", len(ciclos))
print("vueltas que tarda cada uno en volver:", sorted(set(ciclos.values())))
print("la flor completa regresa en", f"{total:,}".replace(",", " "), "vueltas")

# Los ciclos de TODOS los números de 16 bits
visto = np.zeros(65536, bool); largos = []
for n in range(65536):
    if not visto[n]:
        k, x = 0, n
        while not visto[x]:
            visto[x] = True; x = tabla[x]; k += 1
        largos.append(k)
largos.sort(reverse=True)
print("la fórmula reparte los 65 536 números en", len(largos), "ruedas; las más grandes:", largos[:6], "| números que no se mueven:", largos.count(1))

# Qué tanto se parece la flor a sí misma en el camino
x = palabras.copy(); mejor = (0, 10**9)
for paso in range(1, 20001):
    x = tabla[x]
    d = int((F.a_pixeles(x.astype(np.uint64)) != F.original).sum())
    if d < mejor[1]: mejor = (paso, d)
    if d == 0:
        print("¡regresó! en la vuelta", paso); break
print("en las primeras 20 000 vueltas, lo más cerca que estuvo: vuelta", mejor[0], "con", mejor[1], "pixeles distintos de 1152")
if mejor[1]:
    y = palabras.copy()
    for _ in range(mejor[0]): y = tabla[y]
    print(F.dibujo(F.a_pixeles(y.astype(np.uint64))))
