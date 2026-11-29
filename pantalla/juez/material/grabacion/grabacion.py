# -*- coding: utf-8 -*-
"""Grabación sintética de «uso típico» de una pantalla de 1366×768 a 60 Hz.

No es una captura de ninguna pantalla real: cada cuadro se arma con recursos.npz y aritmética entera,
así que sale idéntico cada vez (se comprueba con `python grabacion.py --verificar`).

Uso desde otro programa:
    import grabacion
    for i, cuadro in grabacion.cuadros("video"):      # cuadro: numpy uint8 de 768×1366×3, sRGB
        ...
Escenarios (10 s cada uno, 600 cuadros):
    texto           página blanca quieta; un cursor parpadea y el reloj cambia una vez
    desplazamiento  la misma página, que se mueve en tres tramos y descansa entre ellos
    video           película a 24 cuadros por segundo con franjas negras; 5 s oscura y 5 s clara
    juego           toda la pantalla cambia en cada cuadro; del segundo 4 al 7 entra a una «cueva» oscura
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
ANCHO, ALTO, HZ, SEGUNDOS = 1366, 768, 60, 10
N = HZ * SEGUNDOS
ESCENARIOS = ("texto", "desplazamiento", "video", "juego")
_R = None


def recursos():
    global _R
    if _R is None:
        with np.load(AQUI / "recursos.npz") as z:
            _R = {k: z[k] for k in z.files}
    return _R


def _escritorio(y0: int, i: int, cursor: bool) -> np.ndarray:
    """Barra superior (48) + trozo de página (680) + barra de tareas (40)."""
    r = recursos()
    c = np.empty((ALTO, ANCHO, 3), dtype=np.uint8)
    c[:48] = r["barra_superior"]
    c[48:728] = r["pagina"][y0:y0 + 680]
    c[728:] = r["barra_tareas_a"] if i < 300 else r["barra_tareas_b"]      # el reloj cambia en el segundo 5
    if cursor and (i // 32) % 2 == 0:                                      # cursor: enciende y apaga cada 32 cuadros
        c[410:428, 96:98] = 0
    return c


def _suave(t: float) -> float:
    return t * t * (3 - 2 * t)


def _posicion_pagina(i: int) -> int:
    """Desplazamiento en pixeles: tres tramos de movimiento con pausas para «leer»."""
    tramos = ((60, 150, 600), (300, 360, 900), (480, 570, 300))            # (cuadro inicial, cuadro final, pixeles)
    y = 0.0
    for a, b, px in tramos:
        if i >= b:
            y += px
        elif i > a:
            y += px * _suave((i - a) / (b - a))
    return int(round(y))


def cuadro(escenario: str, i: int) -> np.ndarray:
    r = recursos()
    if escenario == "texto":
        return _escritorio(0, i, cursor=True)
    if escenario == "desplazamiento":
        return _escritorio(_posicion_pagina(i), i, cursor=False)
    if escenario == "video":
        v = (i * 24) // HZ                                   # cuadro de la película (24 por segundo)
        fondo = r["video_oscuro"] if v < 120 else r["video_claro"]
        x0 = v // 2
        img = fondo[:, x0:x0 + ANCHO].astype(np.int16)
        bx = 200 + (v * 7) % 900                             # mancha de luz que cruza la escena
        by = 200 + int(120 * math.sin(v / 17.0))
        img[by:by + 160, bx:bx + 160] += r["destello"][:, :, None].astype(np.int16)
        g = np.roll(r["grano"], ((v * 37) % 256, (v * 91) % 256), axis=(0, 1))     # grano de película
        img += np.tile(g, (3, 6))[:576, :ANCHO, None]
        c = np.zeros((ALTO, ANCHO, 3), dtype=np.uint8)       # franjas negras arriba y abajo
        c[96:672] = np.clip(img, 0, 255).astype(np.uint8)
        return c
    if escenario == "juego":
        cx = int(340 + 330 * math.sin(2 * math.pi * i / 600))
        cy = int(256 + 250 * math.sin(2 * math.pi * i / 400 + 1.0))
        c = r["mundo"][cy:cy + ALTO, cx:cx + ANCHO]
        luz = 256                                            # 256 = brillo normal; 102 = cueva (40 %)
        if 240 <= i < 420:
            luz = 102
            if i < 252:
                luz = 256 - (154 * (i - 240)) // 12
            elif i >= 408:
                luz = 102 + (154 * (i - 408)) // 12
        c = ((c.astype(np.uint16) * luz) >> 8).astype(np.uint8)
        c[r["hud_mascara"]] = r["hud"][r["hud_mascara"]]     # indicadores fijos encima
        return c
    raise ValueError(f"escenario desconocido: {escenario}")


def cuadros(escenario: str):
    for i in range(N):
        yield i, cuadro(escenario, i)


def huellas() -> dict:
    """SHA-256 de cada escenario (los 600 cuadros seguidos) y del primer cuadro."""
    salida = {}
    for e in ESCENARIOS:
        h = hashlib.sha256()
        primero = None
        for i, c in cuadros(e):
            b = c.tobytes()
            if i == 0:
                primero = hashlib.sha256(b).hexdigest()
            h.update(b)
        salida[e] = {"cuadros": N, "sha256_todo": h.hexdigest(), "sha256_cuadro_0": primero}
    return salida


if __name__ == "__main__":
    if "--verificar" in sys.argv:
        esperado = json.loads((AQUI / "manifiesto.json").read_text(encoding="utf-8"))["escenarios"]
        ok = huellas() == esperado
        print("GRABACION IDENTICA AL MANIFIESTO" if ok else "LA GRABACION NO COINCIDE CON EL MANIFIESTO")
        sys.exit(0 if ok else 1)
    if "--manifiesto" in sys.argv:
        m = {"ancho": ANCHO, "alto": ALTO, "hz": HZ, "segundos": SEGUNDOS, "formato": "sRGB, 8 bits por canal, filas de arriba abajo",
             "escenarios": huellas()}
        (AQUI / "manifiesto.json").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(m, indent=2, ensure_ascii=False))
    else:
        print(__doc__)
