# El universo de la fórmula

Página interactiva en 3D para **ver la forma** de la fórmula F₂c₊₁,c y del Toroide C-4 a nivel de bits: con puntos, anillos, un cubo y barras.

![Seis momentos de la página: la caja revuelta, las flechas de una fila de vecinos, las ruedas, el cubo y la escalera de bits](capturas/mosaico.jpg)

La idea en una línea: aquí todo lo que existe son las 65 536 palabras de 16 bits, y la fórmula las cambia de lugar sin perder ninguna. No es el universo físico; es un universo de juguete, finito y exacto. Nada de lo que se mueve está dibujado a mano: la página calcula la fórmula en el navegador de quien la abre.

## Qué hay en esta carpeta

| Archivo | Qué es |
|---|---|
| `index.html` | La página. Se abre con doble clic; no necesita internet (sin internet usa otra letra, nada más). |
| `universo.html` y `armar_pagina.py` | La página tal como se publica como artefacto y el programa que arma la versión de doble clic. |
| `referencia.py` | Calcula aparte, con la fórmula original (`formula.py`, la de la carpeta de la flor), los números contra los que la página se revisa. |
| `referencia.json` | La salida de `referencia.py`. |
| `capturas/` | Imagen de la página. |

## Las cuatro vistas

| Vista | Qué enseña | Qué probar |
|---|---|---|
| El universo | Los 65 536 puntos en una caja de 64 × 32 × 32 cajones | «Aplicar la fórmula», «Deshacer» y «Ver flechas» |
| Las ruedas | Las 10 ruedas cerradas en que el Toroide C-4 reparte las palabras | «Echar a andar» y subir el ritmo |
| El cubo | La misma regla con palabras de 3 bits (un cubo) y de 4 bits (un hipercubo) | Mover la constante c |
| Los bits | Al voltear un bit de la entrada, cuántas veces cambia cada bit de la salida | Pasar de 1 ronda a 4 rondas |

## Lo que se midió

| Hecho | Valor |
|---|---|
| Comprobaciones que la página se hace sola al abrir | 7 de 7 |
| Choques al aplicar la fórmula (dos puntos en un mismo cajón) | 0: siempre 65 536 cajones ocupados |
| Palabras que el Toroide C-4 nunca mueve | 3: la 41 184, la 43 547 y la 45 861 |
| Palabras que la fórmula sola (c = 1) nunca mueve | 1: la 43 690 |
| Filas en que cae una fila de 64 vecinos, con la fórmula sola | 3 (y una sola capa de fondo) |
| Filas en que cae esa misma fila, con el Toroide C-4 completo | 63 distintas |
| Casillas «bit de entrada → bit de salida» que nunca cambian, con 1 ronda | 106 de 256 (otras 33 cambian siempre) |
| Promedio de esas casillas con 4 rondas | 49,8 % (lo ideal sería 50 %); la más baja 24,1 %, la más alta 60,4 % |
| Ruedas del cubo de 3 bits con c = 1 | 2: una de 7 esquinas y una esquina fija |
| Ruedas donde vive la flor (21 palabras distintas) | Solo las dos más grandes: 19 palabras en la de 61 711 y 2 en la de 3 242 |

Las cifras de la tabla salen de `referencia.py` o de cuentas hechas aparte en Python con la misma `formula.py`; la página las vuelve a calcular y dice al pie si coinciden.

## Cómo repetirlo

```powershell
python referencia.py
```

Hace falta Python con NumPy y tener al lado la carpeta de la flor, que trae `formula.py`.

## Lo que esto enseña y lo que no

- **Sí:** la regla no pierde información. Por eso se puede deshacer y por eso se forman ruedas cerradas.
- **Sí:** una sola pasada de la fórmula deja juntos a los vecinos; las cuatro rondas del Toroide los separan.
- **No:** no es una prueba de seguridad ni de «azar perfecto». Las barras no quedan parejas del todo, y la rueda más grande tiene 61 711 palabras, no las 65 536.
- **No:** no dice nada del mundo físico. Es geometría de 0 y 1.
- **Ojo:** se probó en un solo tipo de navegador (Chromium), en tamaño de escritorio y de teléfono. De cada animación se revisó el inicio, la mitad y el final, no el movimiento completo.

Para revisarla desde la consola del navegador: `__universo.pruebas` (las comprobaciones), `__universo.fijos`, `__universo.mira(giro, alza)` (fijar la cámara) y `__universo.salta()` (llevar una animación a su final).

## Créditos

- Fórmula F₂c₊₁,c y Toroide C-4: Programa V.I.D.A.
- Idea de verla en 3D, con vectores y geometría: Miguel Elías Flores.
- Página, programas y cuentas: Claude, 28 de noviembre de 2026.
