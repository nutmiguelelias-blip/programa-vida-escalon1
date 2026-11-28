# La flor que regresa

Demostración con una flor de 1 152 bits (48 por 24 pixeles) y la fórmula F₂c₊₁,c del Toroide C-4.

La idea en una línea: la fórmula no pierde ningún bit, solo los cambia de lugar. Por eso una flor que entra a la fórmula vuelve perfecta al deshacerla, y también vuelve sola si la fórmula se aplica una y otra vez.

## Qué hay en esta carpeta

| Archivo | Qué es |
|---|---|
| `la-flor-que-regresa.html` | La pieza interactiva. Se abre con doble clic; no necesita internet (sin internet usa otra letra, nada más). |
| `flor.py` | Las tres pruebas: ida y vuelta por la fórmula, intento de recuperar una flor a la que se le tiró la mitad, y regenerarla desde su semilla. |
| `regreso.py` | El juego: aplicar la fórmula sin deshacerla y contar cuándo vuelve la flor. |
| `formula.py` | La fórmula y el Toroide C-4 con sus inversas, copiados tal cual de FLOW. |
| `resultado.txt` | La salida de `flor.py`. |
| `PREDICCION-SELLADA.md` y su `.sha256` | Lo que se predijo antes de correr `flor.py`. |
| `pieza/` y `armar_pagina.py` | La pieza tal como se publica y el programa que arma la versión de doble clic. |
| `capturas/` | Imágenes de la pieza. |

## Cómo repetirlo

```powershell
python flor.py
python regreso.py
```

Hace falta Python con NumPy.

## Lo que se midió

| Hecho | Valor |
|---|---|
| Flor → fórmula → deshacer la fórmula | 0 pixeles distintos, misma huella |
| Flor regenerada desde su semilla (5 pétalos, radio 10,5, centro 2,6) | 0 pixeles distintos |
| Flor a la que se le tiró la mitad, después de aplicar la fórmula o su inversa | No regresa: 549 a 568 pixeles distintos (sin hacer nada eran 209) |
| Ruedas en que la fórmula reparte los 65 536 números de 16 bits | 10: de 61 711, 3 242, 272, 261, 22, 22 y 3 pasos, más 3 números fijos |
| Vuelta en que la flor regresa sola | 200 067 062 = 61 711 × 3 242 |
| Pixeles fuera de lugar una vuelta antes | 588 |
| Pixeles fuera de lugar a media vuelta (100 033 531) | 80 |
| Toroides que forman las ruedas de dos en dos | 21 |
| Vuelta en que cualquier dibujo regresa, a más tardar | 78 117 384 760 272 |
| Ruedas si la fórmula se aplica de dos en dos vueltas | 14 |

La página vuelve a hacer estas cuentas en el dispositivo de quien la abre y dice al pie si coinciden.

## Lo que esto demuestra y lo que no

- **Sí:** la fórmula es reversible sin perder un solo bit, y por eso todo lo que entra completo puede volver completo.
- **Sí:** lo que nació de una semilla se regenera desde esa semilla.
- **No:** la fórmula no repone bits que ya se tiraron. Dos flores distintas pueden dejar la misma media flor, y desde ahí no se puede saber cuál era.
- **Ojo para usarla como generador de azar:** encadenada, la fórmula se repite. La rueda más grande tiene 61 711 números, no los 65 536.

## Créditos

Fórmula F₂c₊₁,c y Toroide C-4: Programa V.I.D.A.
Pieza, programas y cuentas: Claude, 28 de noviembre de 2026.
