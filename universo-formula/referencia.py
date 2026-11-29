# -*- coding: utf-8 -*-
"""Números de referencia para la página 3D «El universo de la fórmula».

La página calcula todo en el navegador. Este programa calcula lo mismo aquí, con la fórmula
original (formula.py), y deja las cifras en referencia.json. Así se puede comprobar que la
página dibuja la fórmula de verdad y no algo parecido.

Uso:  python referencia.py
"""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "flor-que-regresa"))
import formula  # noqa: E402  la fórmula original, la misma de la flor

CONSTANTES = (1, 36, 221, 250)
todas = np.arange(65536, dtype=np.uint64)


def ruedas(tabla):
    """Largos de las ruedas (ciclos) de una regla que no repite salidas, de mayor a menor."""
    visto = np.zeros(len(tabla), dtype=bool)
    largos = []
    for inicio in range(len(tabla)):
        if not visto[inicio]:
            n, h = 0, inicio
            while not visto[h]:
                visto[h] = True
                h = int(tabla[h])
                n += 1
            largos.append(n)
    return sorted(largos, reverse=True)


def huella(tabla) -> int:
    """Un número que resume toda la tabla: suma de (posición + 1) x valor, recortada a 32 bits."""
    return int(sum((i + 1) * int(v) for i, v in enumerate(tabla)) % (1 << 32))


def rondas(h, cuantas):
    """Las primeras `cuantas` rondas del Toroide C-4: la fórmula y luego voltear el orden de los bits."""
    h = np.asarray(h, dtype=np.uint64)
    for c in CONSTANTES[:cuantas]:
        h = formula.invertir_bits(formula.F_familia(h, c=c, bits=16), bits=16)
    return h


T = formula.toroide_C4(todas).astype(np.int64)
F1 = formula.F_familia(todas, c=1, bits=16).astype(np.int64)
ref = {
    "toroide": {"de_0": int(T[0]), "de_1": int(T[1]), "de_4242": int(T[4242]), "salidas_distintas": int(len(set(T.tolist()))),
                "ruedas": ruedas(T), "huella": huella(T)},
    "un_paso_c1": {"de_0": int(F1[0]), "de_1": int(F1[1]), "de_4242": int(F1[4242]), "salidas_distintas": int(len(set(F1.tolist()))),
                   "ruedas": ruedas(F1)[:12], "cuantas_ruedas": len(ruedas(F1)), "huella": huella(F1)},
}

# Quién mueve a quién: al voltear el bit j de la entrada, ¿en cuántas de las 65 536 palabras cambia el bit i de la salida?
avalancha = {}
for r in (1, 2, 3, 4):
    base = rondas(todas, r)
    cuenta = np.zeros((16, 16), dtype=np.int64)                    # cuenta[j][i]
    for j in range(16):
        cambio = base ^ rondas(todas ^ np.uint64(1 << j), r)
        for i in range(16):
            cuenta[j, i] = int(np.count_nonzero((cambio >> np.uint64(i)) & np.uint64(1)))
    avalancha[str(r)] = {"suma": int(cuenta.sum()), "minimo": int(cuenta.min()), "maximo": int(cuenta.max()),
                         "casillas_en_cero": int(np.count_nonzero(cuenta == 0)), "casillas_siempre": int(np.count_nonzero(cuenta == 65536)),
                         "huella": int(sum((j * 16 + i + 1) * int(cuenta[j, i]) for j in range(16) for i in range(16)) % (1 << 32)),
                         "fila_bit_0": cuenta[0].tolist(), "fila_bit_15": cuenta[15].tolist()}
ref["avalancha"] = avalancha

# El cubo: la fórmula con palabras de 3 y de 4 bits, para cada c posible.
cubo = {}
for k in (3, 4):
    filas = {}
    for c in range(1 << (k - 1)):
        tabla = [((((2 * c + 1) * h + c) % (1 << k)) ^ (h >> 1)) for h in range(1 << k)]
        filas[str(c)] = {"tabla": tabla, "sin_choques": len(set(tabla)) == (1 << k),
                         "ruedas": ruedas(tabla) if len(set(tabla)) == (1 << k) else None}
    cubo[str(k)] = filas
ref["cubo"] = cubo

(AQUI / "referencia.json").write_text(json.dumps(ref, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({k: v for k, v in ref.items() if k != "cubo"}, ensure_ascii=False)[:1800])
print("cubo de 3 bits:", {c: (f["sin_choques"], f["ruedas"]) for c, f in cubo["3"].items()})
print("cubo de 4 bits:", {c: (f["sin_choques"], f["ruedas"]) for c, f in cubo["4"].items()})
