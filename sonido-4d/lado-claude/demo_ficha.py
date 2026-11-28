# -*- coding: utf-8 -*-
"""Demostración sin audio del formato «estéreo normal + ficha» de la apuesta 4D.

Cuatro canales (W, X, Y, Z) se reparten en dos piezas:
  - una base estéreo (L, R), que suena en cualquier equipo, y
  - una ficha (X, Z).
Con las dos piezas regresan los cuatro canales exactos. Con la base sola, no.

Está escrita desde la especificación del juez (juez/mejora_juez/ESPECIFICACION.md), sin usar su programa.

Uso:  python demo_ficha.py
"""
import numpy as np


def s16(v):
    """Deja el número dentro de 16 bits dando la vuelta, como un contador que al pasarse vuelve a empezar."""
    return ((v + 32768) % 65536) - 32768


def filtros(X, Z):
    """Lo que X (frente-atrás) y Z (arriba-abajo) aportan a cada oído. Solo sumas y divisiones enteras."""
    H = Z - np.concatenate(([0, 0], Z[:-2]))
    Hd = np.concatenate(([0], H[:-1]))
    return X // 4 + H // 8, X // 4 + Hd // 8          # // redondea hacia abajo, también en negativos


def codificar(W, X, Y, Z):
    """Formato del juez: la base estéreo. La ficha son X y Z tal cual."""
    gL, gR = filtros(X, Z)
    R0 = W - Y // 2
    return s16(R0 + Y + gL), s16(R0 + gR)


def decodificar(L, R, X, Z):
    """Formato del juez: de la base y la ficha regresan W e Y."""
    gL, gR = filtros(X, Z)
    L0, R0 = s16(L - gL), s16(R - gR)
    Y = s16(L0 - R0)                                   # primero se acomoda Y, después se divide: ese orden es la corrección
    return s16(R0 + Y // 2), Y


def codificar_sin_vuelta(W, X, Y, Z):
    """El esquema original: las mismas sumas, pero pensadas para números sin límite."""
    gL, gR = filtros(X, Z)
    R0 = W - Y // 2
    return R0 + Y + gL, R0 + gR


def decodificar_sin_vuelta(L, R, X, Z):
    gL, gR = filtros(X, Z)
    L0, R0 = L - gL, R - gR
    Y = L0 - R0
    return R0 + Y // 2, Y


if __name__ == "__main__":
    # 1) El caso que rompía el esquema original: la base pide un 49 151, que no cabe en 16 bits.
    uno = [np.array([v], dtype=np.int64) for v in (32767, 0, 32767, 0)]
    L, R = codificar_sin_vuelta(*uno)
    W, Y = decodificar_sin_vuelta(s16(L), s16(R), uno[1], uno[3])      # guardar en 16 bits es dar la vuelta
    print("Entrada (W, X, Y, Z):            (32767, 0, 32767, 0)")
    print(f"Base que pide el esquema:        ({int(L[0])}, {int(R[0])})  <- no cabe en 16 bits")
    print(f"Lo que queda guardado:           ({int(s16(L)[0])}, {int(s16(R)[0])})")
    print(f"El esquema original devuelve:    ({int(W[0])}, 0, {int(Y[0])}, 0)  <- mal")
    W, Y = decodificar(*codificar(*uno), uno[1], uno[3])
    print(f"El formato corregido devuelve:   ({int(W[0])}, 0, {int(Y[0])}, 0)  <- bien")

    # 2) 200 000 tramas al azar, con valores de todo el rango de 16 bits.
    azar = np.random.default_rng(4).integers(-32768, 32768, size=(4, 200_000), dtype=np.int64)
    W, Y = decodificar(*codificar(*azar), azar[1], azar[3])
    bien = int(np.count_nonzero((W == azar[0]) & (Y == azar[2])))
    Ws, Ys = decodificar_sin_vuelta(*[s16(c) for c in codificar_sin_vuelta(*azar)], azar[1], azar[3])
    bien_original = int(np.count_nonzero((Ws == azar[0]) & (Ys == azar[2])))
    print(f"\nTramas al azar que regresan exactas: formato corregido {bien} de 200000, esquema original {bien_original} de 200000")

    # 3) Sin la ficha no hay regreso: dos campos distintos dan la misma base (son «gemelos»).
    a = [np.array([v], dtype=np.int64) for v in (100, 0, 50, 0)]
    b = [np.array([v], dtype=np.int64) for v in (99, 4, 50, 0)]
    base_a, base_b = codificar(*a), codificar(*b)
    print(f"\nCampo A (100, 0, 50, 0) -> base ({int(base_a[0][0])}, {int(base_a[1][0])})")
    print(f"Campo B ( 99, 4, 50, 0) -> base ({int(base_b[0][0])}, {int(base_b[1][0])})")
    print("Misma base, campos distintos: con el estéreo solo no se puede saber cuál era. Para eso está la ficha.")
