# -*- coding: utf-8 -*-
"""Arma la versión para abrir con doble clic (y para el repo) a partir de pieza/la-flor-que-regresa.html.

La pieza se escribe sin encabezado porque así se publica; aquí se le pone el encabezado normal
de una página para que cualquier navegador la abra bien desde un archivo.
"""
from pathlib import Path

AQUI = Path(__file__).resolve().parent
pieza = (AQUI / "pieza" / "la-flor-que-regresa.html").read_text(encoding="utf-8")
cabeza = ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
          '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
          '<style>body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n')
corte = pieza.index('<div class="pagina">')
pagina = cabeza + pieza[:corte] + "</head>\n<body>\n" + pieza[corte:] + "</body>\n</html>\n"
(AQUI / "la-flor-que-regresa.html").write_text(pagina, encoding="utf-8", newline="\n")
print("lista:", AQUI / "la-flor-que-regresa.html", f"({len(pagina.encode('utf-8'))} bytes)")
