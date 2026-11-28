# Prueba de oído a ciegas

Sirve para comprobar, con reglas justas, si de verdad distingues tu canción original de una copia comprimida (MP3), o si solo crees que sí.

## Cómo abrirla

1. Conecta audífonos con cable. Por Bluetooth todo pasa por otra compresión y la prueba pierde sentido.
2. Haz doble clic en `index.html`. Se abre en tu navegador (Edge o Chrome). No necesita internet ni instalar nada.
3. Empieza por **Calentamiento**: una copia muy comprimida, a la vista, que te dice al momento si acertaste. Sirve para aprender los controles.
4. Después abre un **sobre sellado**.

Ojo: el panel de vista previa de la app de Claude solo enseña una «foto» de la página y ahí no puede sonar. Ábrela con doble clic.

## Cómo funciona un sobre

- **A** es el original, **B** es la copia que guarda el sobre y **X** es una de las dos, elegida en secreto. En cada intento dices si X es A o es B.
- Antes de escuchar aceptas el pacto: son 16 intentos, con 12 aciertos o más cuenta como «sí la distingo», y no ves tus aciertos hasta el final.
- También dejas sellada tu predicción (si crees que la vas a distinguir o no).
- Al terminar, el sobre revela qué copia guardaba y qué tan probable era tu resultado si solo hubieras adivinado.
- Puedes descargar un acta (un archivo con todo lo que pasó) y su huella, para comprobar después que nadie la cambió.
- Uno de los sobres guarda una **copia exacta** que pasó por tu códec FLOW. Es el control: ahí no hay nada que oír, así que lo normal es acertar más o menos la mitad.

Teclado: `A`, `B` y `X` para escuchar, y la barra espaciadora para pausar. Con «Empezar aquí» y «Terminar aquí» repites un tramo corto, que es como mejor se compara.

## Cambiar de canción

Abre PowerShell en esta carpeta y corre:

```powershell
python preparar.py "D:\ruta\de\tu_cancion.wav"
```

- Tarda cerca de un minuto y elige solo el tramo de 15 segundos con más agudos.
- Para escoger tú el tramo: agrega `--inicio 85` (el segundo donde empieza) y, si quieres, `--duracion 20`.
- Al terminar debe decir «Volumen: todas las copias quedaron a 0.1 LU o menos del original». Si aparece un AVISO, esa copia quedó con un volumen distinto y la prueba no sería justa.
- Luego recarga la página. Los sobres se barajan de nuevo y los resultados anteriores dejan de mostrarse (las actas que hayas descargado se conservan).

Necesita Python con NumPy y tener ffmpeg instalado. Ya los tienes en esta computadora.

## Qué es cada archivo

| Archivo | Para qué sirve |
|---|---|
| `index.html` | La página de la prueba. |
| `preparar.py` | Recorta la canción, crea las copias MP3, las alinea con el original, les iguala el volumen y mide qué cambió. |
| `datos/` | Lo que generó el preparador: `manifiesto.js` (la ficha con las medidas) y `audio-*.js` (el audio). Pesa unos 54 MB. Se puede borrar y volver a generar. |
| `capturas/` | Dos imágenes de cómo se ve la página. |

## Aviso honesto sobre esta canción

La prueba está preparada con «Regalo V.I.D.A. para la Humanidad» (`04_Regalo_VIDA_Humanidad_Original.wav`, del segundo 101 al 116). Esa pieza se generó como MP3 y después se pasó a WAV, así que el «original» ya traía una pasada de compresión: su música llega solo hasta unos 16.3 kHz.

Por eso las copias a 128 y 192 kbps ya no le quitan nada más de agudos, y es de esperar que sean muy difíciles de distinguir. Con una canción que nunca haya pasado por MP3 (un WAV o FLAC de estudio, o sacado de un CD) la prueba es más limpia.

## Medidas de esta preparación (28 de noviembre de 2026)

| Copia | Volumen que se le devolvió | Sonoridad frente al original | Recorta agudos desde | Tamaño |
|---|---|---|---|---|
| MP3 a 32 kbps (calentamiento) | +0.50 dB | +0.05 LU | 4.5 kHz | 48 veces menor |
| MP3 a 64 kbps | +0.45 dB | +0.01 LU | 11.3 kHz | 24 veces menor |
| MP3 a 96 kbps | +0.44 dB | −0.01 LU | 15.3 kHz | 16 veces menor |
| MP3 a 128 kbps | +0.45 dB | +0.01 LU | no recorta | 12 veces menor |
| MP3 a 192 kbps | +0.26 dB | 0.00 LU | no recorta | 8 veces menor |
| Copia exacta (pasó por FLOW) | sin ajuste | 0.00 LU | no recorta | 58 % del WAV |

- **LU** es la unidad de sonoridad: 1 LU equivale a 1 dB de volumen percibido. La regla de una prueba justa es que ninguna copia se aleje más de 0.1.
- El codificador de MP3 baja un poco el volumen por su cuenta (cerca de 0.45 dB). El preparador se lo devuelve, porque si no reconocerías la copia por sonar más bajo y no por su calidad.
- Todas las copias quedaron alineadas con el original, muestra por muestra (atraso 0).

## Qué se comprobó y qué no

Comprobado, siempre en silencio (modo `?mudo=1`):

- La página abierta como archivo en Edge y en Chrome, sin errores.
- Calentamiento, un sobre completo de 16 intentos, resultado, acta con su huella, abandonar, volver a sellar, repetir un tramo y el teclado.
- Que al recargar se conserva lo que llevas.
- Que la copia exacta tiene los mismos 720,000 números por canal que el original, ya dentro del navegador.
- El diseño en ancho de teléfono.

No comprobado: **nadie ha escuchado nada todavía**. Falta que tú confirmes con audífonos que suena bien, sin chasquidos al cambiar de tecla ni al repetir el tramo.
