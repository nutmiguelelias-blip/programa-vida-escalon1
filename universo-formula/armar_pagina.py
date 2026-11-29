# -*- coding: utf-8 -*-
"""Arma `index.html`, la versión de doble clic de la página 3D.

`universo.html` es la página tal como se publica como artefacto de Claude: un trozo de HTML sin cabecera,
porque ahí la cabecera la pone Claude. Para abrirla sola en un navegador le hace falta esa cabecera
(tipo de documento, idioma, juego de caracteres y tamaño en teléfonos). Este programa se la pone.

Uso:  python armar_pagina.py
"""
from pathlib import Path

AQUI = Path(__file__).resolve().parent
trozo = (AQUI / "universo.html").read_text(encoding="utf-8")

# Estas dos líneas solo le sirven al artefacto; en la versión suelta van en la cabecera nueva o sobran.
for sobra in ('<meta name="claude:viewport-fit-sides" content="cover">\n', '<meta charset="utf-8">\n'):
    assert sobra in trozo, f"no encontré: {sobra.strip()}"
    trozo = trozo.replace(sobra, "", 1)

# Todo lo que va antes de <main> es cabecera (título, letras y estilos); lo demás es el cuerpo.
corte = trozo.index('<main class="pagina">')
cabeza, cuerpo = trozo[:corte].rstrip(), trozo[corte:].rstrip()
pagina = ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
          '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
          f'{cabeza}\n</head>\n<body>\n{cuerpo}\n</body>\n</html>\n')
(AQUI / "index.html").write_text(pagina, encoding="utf-8", newline="\n")
print("index.html listo:", len(pagina.encode("utf-8")), "bytes")
