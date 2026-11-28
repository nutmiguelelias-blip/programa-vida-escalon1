# Sala de escucha

Todas las versiones del mismo tramo de 15 segundos de «Regalo V.I.D.A. para la Humanidad» (segundos 101 a 116), con nombre, para oírlas una junto a otra. Aquí nada va a ciegas. La prueba a ciegas está en la carpeta `prueba-de-oido`.

## Cómo abrirla

1. Conecta audífonos con cable y deja el volumen bajo para empezar.
2. Haz doble clic en `index.html`. Se abre en Edge o Chrome. No necesita internet.
3. Toca cualquier tecla para oír esa versión. La música no se detiene al cambiar.

El panel de vista previa de la app de Claude no reproduce sonido. Ábrela con doble clic.

## Qué hay

| Grupo | Qué es |
|---|---|
| Original y FLOW puro | El WAV de partida y lo que devuelve el modo nativo de FLOW. Son los mismos números. |
| Códecs diferentes | MP3, Opus, AAC y Vorbis a varias calidades. Cada tecla dice cuánto pesa el tramo. |
| Reconstrucciones con FLOW | El MP3 de 64 kbps más su ficha FLOW, y el tramo regenerado desde el MP3 fuente de la pista. Los dos devuelven el original exacto. |
| Subir el volumen | La subida exacta (+0,74 dB), el limitador del FLOW nuevo (+2,3 LU) y el normalizador de ffmpeg para comparar. Aquí el volumen no se iguala: es lo que cambia. Cada limitador trae además una copia «al mismo volumen». |
| Sonido espacial | La misma música colocada en el espacio: el estéreo compatible, la versión para audífonos y la misma escena con la cabeza girada. Van al mismo volumen que el original. |
| Para entender qué se pierde | Lo que tiró cada MP3, hecho sonido, y la fórmula aplicada directo a la copia (sale ruido; va bajado 24 dB). |

Las versiones exactas se comprueban dos veces: al prepararlas, con su huella, y en tu navegador, que cuenta cuántos números difieren del original. Debe decir «ninguno».

## Controles

- **Reproducir / Pausa**, o la barra espaciadora.
- **Ir al original y volver**, o la letra O. Sirve para comparar rápido.
- **Empezar aquí / Terminar aquí / Todo**: para repetir un pedazo corto.

## Cuánto pesa el tramo en FLOW

| Forma de guardarlo | Peso |
|---|---|
| WAV | 2,88 MB |
| FLOW nativo (`enigma-native`), el que suena como «FLOW puro» | 1,62 MB |
| FLOW eligiendo su mejor opción (`enigma-pareja`) | 1,33 MB |
| MP3 de 64 kbps + ficha FLOW | 0,12 MB + 1,26 MB = 1,38 MB |

La ficha casi no ahorra frente a guardar el original directo. Es lo esperado: lo que el MP3 tiró hay que guardarlo de todos modos.

## Avisos honestos

- Nadie la ha escuchado todavía. Se probó en silencio: que abre, que cambia de versión sin perder el lugar y que las versiones exactas lo son.
- La columna «Lo que cambió» no es una nota de calidad. Opus, AAC y Vorbis rellenan los agudos con sonido parecido al original; al oído funciona, pero los números cambian más que en MP3.
- El «Original» de esta pista ya venía de un MP3 de 128 kbps. Por eso las copias de 128 kbps o más cambian poco.
- En el grupo del volumen, lo más fuerte casi siempre parece mejor aunque no lo sea. Para saber si un limitador ensució el sonido, compara el original contra su tecla «al mismo volumen».
- Las versiones de sonido espacial son un efecto calculado con un modelo sencillo de cabeza. Nadie ha comprobado todavía que se perciban como espacio.

## Volver a generarla

```powershell
python preparar_sala.py
```

Tarda unos cuatro minutos y deja unos 180 MB en la carpeta `datos`. Los grupos del volumen y del sonido espacial necesitan las cajas de esas apuestas; si no las encuentra, avisa y arma lo demás.
