# -*- coding: utf-8 -*-
"""Fabrica los recursos de la grabación sintética (se corre UNA vez; las cajas reciben el resultado).

No captura la pantalla de nadie: todo sale de un generador de números con semilla fija y de texto inventado.
Salida: material-comun/grabacion/recursos.npz  (imágenes en sRGB de 8 bits).
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "material-comun" / "grabacion"
ANCHO, ALTO = 1366, 768
rng = np.random.Generator(np.random.PCG64(20261128))


def fuente(tam: int, negrita: bool = False):
    for nombre in (("segoeuib.ttf" if negrita else "segoeui.ttf"), "arial.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def ruido_suave(alto: int, ancho: int, octavas=(4, 8, 16, 32, 64), pesos=(1.0, 0.6, 0.4, 0.25, 0.15)) -> np.ndarray:
    """Ruido de «nubes»: varias rejillas al azar agrandadas con suavizado y sumadas. Devuelve valores 0..1."""
    total = np.zeros((alto, ancho), dtype=np.float64)
    for celdas, peso in zip(octavas, pesos):
        chico = rng.integers(0, 256, size=(max(2, celdas * alto // ancho + 1), celdas + 1), dtype=np.uint8)
        grande = Image.fromarray(chico, "L").resize((ancho, alto), Image.BICUBIC)
        total += peso * np.asarray(grande, dtype=np.float64)
    total -= total.min()
    return total / total.max()


def pagina() -> np.ndarray:
    """Una página de documento: fondo blanco, texto gris oscuro, títulos, enlaces azules y una foto."""
    alto = 3200
    img = Image.new("RGB", (ANCHO, alto), (255, 255, 255))
    d = ImageDraw.Draw(img)
    palabras = ("la pantalla muestra una imagen formada por puntos de luz que cambian de brillo muchas veces por segundo "
                "cuando el contenido esta quieto casi nada cambia entre un cuadro y el siguiente y por eso se puede ahorrar "
                "energia sin que el ojo lo note el ojo percibe el brillo de forma parecida a una escala logaritmica y no "
                "distingue pasos muy pequenos de luz esta pagina es texto inventado para una prueba y no contiene datos reales").split()
    y, k = 40, 0
    while y < alto - 60:
        tipo = rng.integers(0, 12)
        if tipo == 0:                                      # título
            d.text((120, y), " ".join(palabras[(k + j) % len(palabras)] for j in range(5)).capitalize(),
                   font=fuente(28, True), fill=(20, 20, 20))
            y += 52
            k += 5
        elif tipo == 1 and y < alto - 320:                  # foto: degradado con textura
            foto = (ruido_suave(240, 420) * 200 + 30).astype(np.uint8)
            rgb = np.stack([foto, (foto * 0.85).astype(np.uint8), (255 - foto // 2)], axis=2).astype(np.uint8)
            img.paste(Image.fromarray(rgb, "RGB"), (120, y))
            y += 264
        else:                                              # párrafo de 2 a 6 renglones
            for _ in range(int(rng.integers(2, 7))):
                n = int(rng.integers(12, 19))
                renglon = " ".join(palabras[(k + j) % len(palabras)] for j in range(n))
                color = (0, 90, 200) if rng.integers(0, 14) == 0 else (32, 32, 32)   # a veces, un enlace azul
                d.text((120, y), renglon, font=fuente(16), fill=color)
                y += 26
                k += n
            y += 18
    return np.asarray(img, dtype=np.uint8)


def barra_superior() -> np.ndarray:
    img = Image.new("RGB", (ANCHO, 48), (243, 243, 243))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((180, 9, 1000, 39), radius=14, fill=(255, 255, 255), outline=(210, 210, 210))
    d.text((200, 14), "documento-de-prueba.txt", font=fuente(14), fill=(60, 60, 60))
    for x in (24, 64, 104):
        d.ellipse((x, 14, x + 20, 34), fill=(200, 200, 200))
    return np.asarray(img, dtype=np.uint8)


def barra_tareas(hora: str) -> np.ndarray:
    img = Image.new("RGB", (ANCHO, 40), (31, 31, 31))
    d = ImageDraw.Draw(img)
    for j, color in enumerate(((0, 120, 215), (255, 185, 0), (16, 124, 16), (232, 17, 35), (180, 180, 180))):
        d.rounded_rectangle((500 + 44 * j, 8, 524 + 44 * j, 32), radius=5, fill=color)
    d.text((1296, 11), hora, font=fuente(14), fill=(255, 255, 255))
    return np.asarray(img, dtype=np.uint8)


def escena_video(media: int, tope: int, tinte) -> np.ndarray:
    """Fondo de «película» de 1600×576: nubes suaves con el brillo medio y el tope pedidos."""
    base = ruido_suave(576, 1600)
    luz = np.clip((base ** 1.6) * (tope - 8) + 8 + (media - 60) * 0.5, 0, 255)
    return np.stack([np.clip(luz * t, 0, 255) for t in tinte], axis=2).astype(np.uint8)


def destello() -> np.ndarray:
    """Mancha de luz redonda (se suma al video): 160×160, tope 150."""
    y, x = np.mgrid[-80:80, -80:80]
    return (150 * np.exp(-(x * x + y * y) / (2 * 30.0 ** 2))).astype(np.uint8)


def mundo_juego() -> np.ndarray:
    """Terreno de 2048×1280 con color, brillo medio y una cuadrícula."""
    r, g, b = ruido_suave(1280, 2048), ruido_suave(1280, 2048), ruido_suave(1280, 2048)
    tex = np.stack([60 + 150 * r, 80 + 140 * g, 40 + 120 * b], axis=2)
    tex[::64, :, :] *= 0.6
    tex[:, ::64, :] *= 0.6
    return np.clip(tex, 0, 255).astype(np.uint8)


def hud():
    """Indicadores fijos del juego: barra de vida, minimapa y marcador. Devuelve (imagen, máscara)."""
    img = Image.new("RGB", (ANCHO, ALTO), (0, 0, 0))
    mas = Image.new("L", (ANCHO, ALTO), 0)
    for lienzo, lleno in ((ImageDraw.Draw(img), None), (ImageDraw.Draw(mas), 255)):
        lienzo.rounded_rectangle((30, 30, 330, 54), radius=6, fill=lleno or (40, 40, 40))
        lienzo.rounded_rectangle((34, 34, 250, 50), radius=4, fill=lleno or (220, 40, 40))
        lienzo.rectangle((1166, 30, 1336, 200), fill=lleno or (20, 30, 20))
        lienzo.rectangle((1166, 30, 1336, 200), outline=lleno or (255, 255, 255), width=2)
        lienzo.text((600, 28), "PUNTOS 004210", font=fuente(22, True), fill=lleno or (255, 255, 255))
        lienzo.text((40, 716), "MUNICION 24 / 120", font=fuente(18, True), fill=lleno or (255, 255, 255))
    return np.asarray(img, dtype=np.uint8), (np.asarray(mas, dtype=np.uint8) > 127)


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    hud_img, hud_mascara = hud()
    recursos = {
        "pagina": pagina(), "barra_superior": barra_superior(),
        "barra_tareas_a": barra_tareas("18:41"), "barra_tareas_b": barra_tareas("18:42"),
        "video_oscuro": escena_video(media=40, tope=170, tinte=(1.0, 0.92, 0.8)),
        "video_claro": escena_video(media=150, tope=255, tinte=(0.95, 1.0, 1.0)),
        "destello": destello(),
        "grano": rng.integers(-6, 7, size=(256, 256), dtype=np.int8),
        "mundo": mundo_juego(), "hud": hud_img, "hud_mascara": hud_mascara,
    }
    np.savez_compressed(SALIDA / "recursos.npz", **recursos)
    for nombre, a in recursos.items():
        print(f"{nombre:16s} {str(a.shape):18s} {a.dtype} media={a.mean():.1f}")
    print("guardado:", SALIDA / "recursos.npz", (SALIDA / "recursos.npz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
