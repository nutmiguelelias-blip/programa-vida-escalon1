# FLOW unido

## En corto

- **Qué es.** Un solo programa (`flow.py`) que guarda audio **sin pérdida**: lo que sale al abrir es idéntico, byte a byte, a lo que entró. Lo comprueba él mismo con una huella SHA-256.
- **Qué reúne.** El FLOW original y tres mejoras que vivían en tres copias separadas: **volumen** (subir el volumen de forma limpia), **semilla** (dos modos nuevos de guardado) y **espacial** (4 canales repartidos en un WAV estéreo normal más una «ficha»).
- **Qué se corrigió.** Tres defectos conocidos del códec de volumen: el techo del limitador, las recetas que bajan el volumen y las ganancias muy bajas.
- **Qué no cambia.** Sin opciones nuevas escribe exactamente los mismos archivos que el FLOW original, y abre todo lo que escribieron las tres copias.
- **Lo que falta.** Nadie lo ha escuchado ni lo ha revisado una persona. Las comprobaciones son automáticas (`tests/`).

## Tabla de equivalencias

| Palabra | Qué quiere decir aquí |
| :--- | :--- |
| Muestra | Un número que dice la altura de la onda en un instante. A 48 kHz hay 48 000 por segundo y por canal. |
| Trama | Las muestras de todos los canales en el mismo instante (en estéreo, dos números). |
| Sin pérdida | Lo que se recupera es idéntico a lo que se guardó, bit por bit. Como un `.zip`, pero pensado para audio. |
| Huella SHA-256 | Un número largo que cambia entero si cambia un solo bit. Dos archivos con la misma huella son iguales. |
| dBFS | Altura medida hacia abajo desde el tope: 0 dBFS es lo máximo que cabe; −1 dBFS es un 11 % menos. |
| Techo | La altura que no se quiere pasar. Por defecto, −1 dBFS. |
| Pico de muestra | La muestra más alta del audio. |
| Pico real | Lo más alto que llega la onda contando lo que pasa **entre** muestra y muestra. Puede ser mayor que el pico de muestra. |
| Receta | La ganancia anotada junto al audio, que se guarda intacto. Pesa 24 bytes. |
| Limitador | Baja el volumen solo en los instantes que se pasarían del techo. |
| Ficha | El archivo `.jz4d` que, junto al WAV estéreo, devuelve los 4 canales. |

## Qué hay en la carpeta

| Archivo | Para qué sirve | De dónde viene |
| :--- | :--- | :--- |
| `flow.py` | El programa: todas las órdenes | Fusión de las tres versiones, más lo nuevo |
| `bands.py`, `rice.py`, `tone.py`, `words.py` | Formas de comprimir cada canal | FLOW original, sin tocar |
| `verbatim_flac.py` | Usa `ffmpeg` para probar si FLAC ocupa menos | Copia de semilla, con un cambio pequeño |
| `volume.py` | Volumen: receta, subida exacta, limitador y medidor de pico real | Copia de volumen, con los tres defectos corregidos |
| `semilla_param.py`, `semilla_lpc.py`, `formula.py` | Modos `semilla` y `semilla-nativa` | Copia de semilla, sin tocar |
| `espacial.py` | Formato espacial `JZ4D001` | Nuevo, escrito desde la especificación del juez |
| `tests/` | Pruebas automáticas | Las de volumen y semilla adaptadas, más las nuevas |
| `LICENSE` | Licencia MIT | FLOW original |

Hace falta Python 3.11 con `numpy`. `ffmpeg` solo se usa en los modos `enigma`, `enigma-pareja` y `semilla` (para probar FLAC) y para abrir los archivos que esos modos hayan guardado con FLAC.

## Cómo se usa

Todas las órdenes se escriben en PowerShell, dentro de esta carpeta. La `-B` evita que Python deje carpetas `__pycache__`. Cada orden imprime un resumen con los datos de lo que hizo.

### 1. Guardar y abrir (lo de siempre)

| Quiero… | Orden |
| :--- | :--- |
| Guardar un WAV | `python -B flow.py encode cancion.wav cancion.flow` |
| Recuperarlo | `python -B flow.py decode cancion.flow copia.wav` |
| Comprobar que el archivo está sano | `python -B flow.py verify cancion.flow` |
| Ver qué hay dentro | `python -B flow.py inspect cancion.flow` |
| Leer una muestra suelta | `python -B flow.py sample cancion.flow --frame 0 --channel 0` |
| Guardar eligiendo el modo | `python -B flow.py encode-music cancion.wav cancion.flow --mode enigma` |
| Recuperar exigiendo una huella | `python -B flow.py decode-music cancion.flow copia.wav --expect-sha256 HUELLA` |
| Guardar audio «crudo» (sin cabecera) | `python -B flow.py encode-pcm audio.pcm audio.flow --format s16le --rate 48000 --channels 2` |
| Recuperar el audio crudo | `python -B flow.py decode-pcm audio.flow audio.pcm` |

`HUELLA` son las 64 letras y números de la huella SHA-256 del archivo original; si lo recuperado no la tiene, la orden falla. `encode-music` también guarda archivos que no son WAV (un MP3, por ejemplo): los conserva enteros, sin intentar entenderlos.

Los modos (`--mode`) son distintas formas de buscar el archivo más pequeño. Todos devuelven lo mismo al abrir; solo cambia lo que pesan y lo que tardan. La tabla de pesos está al final.

| Modo | Qué hace |
| :--- | :--- |
| `auto` | El modo normal (lo mismo que `encode`). |
| `store` | Guarda tal cual, sin comprimir. |
| `enigma-native` | Prueba además un método por bandas. No necesita `ffmpeg`. |
| `enigma` | Como el anterior y, si FLAC ocupa menos, guarda FLAC por dentro. |
| `enigma-pareja` | Como `enigma`, probando también guardar un canal como diferencia del otro. |
| `semilla-nativa` | **Nuevo.** Añade un predictor propio hecho solo con Python y `numpy`. No necesita `ffmpeg`. |
| `semilla` | **Nuevo.** Añade FLAC con ajustes más finos. Si el audio sale de una fórmula conocida, guarda solo la «semilla» (unos pocos bytes). |

### 2. Semilla

```powershell
python -B flow.py encode-pcm audio.pcm audio.flow --format s16le --rate 48000 --channels 2 --mode semilla
python -B flow.py encode-music cancion.wav cancion.flow --mode semilla-nativa
```

Se abren con las mismas órdenes de siempre (`decode`, `decode-pcm`, `decode-music`).

### 3. Volumen

Subir el volumen es multiplicar cada muestra por un número. El problema llega cuando el resultado ya no cabe. Pasa como con un vaso casi lleno: un poco más de agua cabe; mucha más, se derrama. El códec ofrece tres formas de subir el volumen, según lo que se quiera conservar.

| Forma | Qué guarda | ¿Regresa al original? | Orden de ejemplo |
| :--- | :--- | :--- | :--- |
| **Receta** (`metadata`) | El audio intacto y la ganancia anotada (+24 bytes) | Siempre | `python -B flow.py encode cancion.wav receta.flow --gain-db -3` |
| **Subida exacta** (`linear-exact`) | El audio ya multiplicado. Solo si cabe sin saturar | Sí, número por número | `python -B flow.py encode cancion.wav exacta.flow --gain-ratio 32767/30081 --volume-mode linear-exact --allow-above-minus1db` |
| **Limitador** con el original guardado | El audio intacto y la receta (+24 bytes) | Sí | `python -B flow.py encode cancion.wav limitada.flow --gain-db 3 --volume-mode limiter --keep-original` |
| **Limitador** sin vuelta atrás | El audio ya limitado | No | `python -B flow.py encode cancion.wav sin-vuelta.flow --gain-db 3 --volume-mode limiter --allow-irreversible` |

La receta del ejemplo baja 3 dB. Una receta también puede subir (`--gain-db 3`): se guarda siempre, pero al aplicarla el códec se niega si el resultado satura o pasa del techo. Para subir un audio que ya está cerca del tope está el limitador.

Para abrir un archivo con volumen:

| Quiero… | Orden |
| :--- | :--- |
| El audio con el volumen aplicado | `python -B flow.py decode limitada.flow fuerte.wav --apply-gain` |
| El original exacto | `python -B flow.py decode limitada.flow original.wav --undo-gain` |
| Lo que hay guardado, tal cual | `python -B flow.py decode limitada.flow guardado.wav` |

Con la receta es igual: `python -B flow.py decode receta.flow suave.wav --apply-gain` da el audio 3 dB más bajo.

Antes de subir conviene mirar cuánto espacio libre deja la canción:

```powershell
python -B flow.py headroom cancion.wav
```

Dice el pico de muestra, el pico real (`true_peak_dbfs`) y cuántos dB caben hasta el tope (`headroom_0db_db`) y hasta el techo (`headroom_ceiling_db`). También da la fracción más grande que cabe sin saturar (`max_exact_gain_0db`): en el tramo de prueba es `32767/30081`, la que usa el ejemplo de la subida exacta. Con otra canción será otra.

Las demás opciones de volumen:

| Opción | Para qué |
| :--- | :--- |
| `--gain-db 3` | Ganancia en decibelios. Se convierte en una fracción (+3 dB es 113/80). |
| `--gain-ratio 32767/30081` | Ganancia como fracción exacta. |
| `--peak-ceiling-dbfs -2` | Cambia el techo (por defecto −1 dBFS). |
| `--allow-above-minus1db` | Permiso explícito para pasar de −1 dBFS (hasta 0 dBFS). |
| `--keep-original` | Con el limitador: guarda el original para poder deshacer. |
| `--allow-irreversible` | Permiso explícito para guardar algo que no se puede deshacer. |
| `--apply-gain`, `--undo-gain` | Al abrir: aplicar la receta o regresar al original. |

El códec **se niega** a lo que no puede deshacer, salvo permiso explícito: bajar el volumen en `linear-exact`, saturar, o limitar sin guardar el original.

Dónde se mira el techo:

- **Limitador:** en el **pico real** (la onda entre muestras).
- **`linear-exact` y `metadata`:** solo en las **muestras**. Si el audio tiene mucho agudo, la onda entre muestras puede pasar del techo aunque las muestras no. `headroom` enseña los dos picos para que se pueda comprobar.

### 4. Espacial (4 canales en un estéreo y una ficha)

```powershell
python -B flow.py encode-spatial campo.wav base.wav ficha.jz4d
python -B flow.py decode-spatial base.wav ficha.jz4d campo-recuperado.wav
```

- `campo.wav` es un WAV de 4 canales (W, X, Y, Z) de 16 bits.
- `base.wav` es un WAV estéreo corriente: suena en cualquier equipo.
- `ficha.jz4d` no es sonido: son los canales X y Z, detrás de una cabecera de 104 bytes con dos huellas.
- Con las dos piezas regresan los 4 canales exactos. Con la base sola, no.

Si la base estéreo no cabe en el margen de reproducción (±29 204), la orden se niega y no recorta nada. Con `--allow-wrap` escribe de todos modos: los 4 canales siguen regresando exactos, pero la base puede sonar con saltos.

Las dos piezas se pueden guardar después con FLOW como cualquier archivo:

```powershell
python -B flow.py encode-music base.wav base.flow
python -B flow.py encode-music ficha.jz4d ficha.flow
```

## Qué cambió frente a las tres copias

| Frente a… | Qué cambió |
| :--- | :--- |
| **FLOW original** | Nada en lo que ya hacía: mismos archivos, byte a byte. Se añaden órdenes y opciones. |
| **Copia de volumen** | Los tres defectos corregidos (siguiente sección). El resumen del limitador trae tres datos nuevos: `output_true_peak_dbfs`, `true_peak_oversample` y `limiter_passes`. `headroom` enseña también el pico real. `encode-pcm` admite `--mode` junto con las opciones de volumen. Si la fracción guardada se aleja más de 0,01 dB de los dB pedidos, el resumen lo avisa. Una fracción imposible (`1/0`, o demasiado pequeña para 32 bits) se rechaza con un mensaje claro. |
| **Copia de semilla** | Los archivos temporales de FLAC van a la carpeta temporal del sistema, como en el FLOW original (la copia creaba una carpeta `_tmp_flac` junto al código). Lo demás, igual. |
| **Códec espacial del juez** | Mismo formato y mismos bytes. Ahora son dos órdenes de `flow.py`. Se añade `--allow-wrap` y un mensaje más claro cuando el WAV no trae los canales esperados. |

Las dos versiones de `flow.py` se unieron con una fusión de tres vías (`git merge-file`). Marcó dos conflictos, los dos de trámite. Hubo un tercero que la herramienta no vio: al usar volumen, `encode-pcm` ignoraba `--mode`. Está corregido y probado.

## Los tres defectos y cómo se corrigieron

### (a) El techo del limitador solo miraba las muestras

**Qué pasaba.** Con el patrón `a, a, −a, −a` (un tono de 12 kHz) y +3 dB, las muestras quedaban en −1,29 dBFS, pero la onda entre muestras llegaba a +1,72 dBFS. El limitador prometía −1 dBFS.

**Qué se hizo.**

1. Un **medidor de pico real** (`true_peak_dbfs` en `volume.py`). Reconstruye la onda 8 veces más fina con la transformada de Fourier, que da la curva ideal con todas las frecuencias. Trabaja por bloques de 65 536 muestras de las que aprovecha las 32 768 del centro, así que la memoria no crece con el archivo. Cada cresta se afina con una parábola, por si la cima cae entre dos puntos.
2. El limitador trabaja así:
   - Primera pasada: la de siempre.
   - Mide el pico real de lo que salió. Si cumple el techo, lo entrega **tal cual**: idéntico bit a bit a lo de antes.
   - Si no cumple, repite usando el pico real como guía. Si aún sobra algo, baja un poco más y repite, hasta 12 pasadas.
   - Si no lo consigue, **se niega**. Nunca entrega un audio que incumpla.
3. Al abrir un archivo limitado sin original guardado, el techo también se comprueba con el medidor nuevo.

**Cómo se comprobó.** Con el mismo patrón, la salida ahora lee −1,08 dBFS de pico real (muestras en −4,09). El ejemplo 03 de la apuesta sigue dando exactamente el mismo audio. Con siete señales difíciles (ruido blanco, dos patrones agudos, tres senos altos y golpes sueltos), una reconstrucción hecha aparte de toda la señal lee entre −1,08 y −1,07 dBFS.

Un primer intento, con un filtro corto de 64 muestras vecinas, no bastaba: con ruido blanco su lectura quedaba 0,9 dB por debajo de la ideal (−1,08 contra −0,18 dBFS). Por eso se cambió a la reconstrucción por Fourier.

### (b) Una receta que baja el volumen no se podía aplicar

**Qué pasaba.** `--gain-ratio 1/2 --volume-mode metadata` se guardaba y se deshacía bien, pero `--apply-gain` se negaba.

**Qué se hizo.** Al aplicar una receta, el archivo conserva el original, así que no se pierde nada: ahora se aplica y se redondea. El techo y la saturación se siguen vigilando. En `linear-exact` bajar el volumen se sigue rechazando, porque ahí no hay original guardado.

**Cómo se comprobó.** Un tono con receta 1/2: al aplicar, cada muestra es la mitad redondeada; al deshacer, vuelve el original exacto. Un audio que pasa del techo sigue rechazado aunque la receta lo baje 0,009 dB.

### (c) Las ganancias por debajo de −80 dB se convertían en −80 dB

**Qué pasaba.** Pedir −120 dB daba −80 dB, sin aviso.

**Qué se hizo.** De −80 dB hacia arriba la cuenta es la de siempre, así que salen las mismas fracciones (+3 dB sigue siendo 113/80). Por debajo de −80 dB el denominador crece de 10 en 10, hasta 1 000 000 000, que cabe en 32 bits. Si una fracción no se puede formar, se rechaza: ya no se recorta.

**Cómo se comprobó.** −100 dB da 1/100000 y −120 dB da 1/1000000. Entre −120 y −80 dB el error es menor de 0,005 dB. Las 14 001 ganancias probadas entre −80 y +60 dB dan la misma fracción que antes.

## Límites

### Lo que garantiza el medidor de pico real, y lo que no

**Garantiza:**

- Que la salida del limitador no pasa del techo, medida con la reconstrucción ideal de la onda y suponiendo silencio antes y después del audio (con la excepción que se explica más abajo).
- Que esa medida coincide con una reconstrucción hecha aparte, de toda la señal de una pieza y 64 veces más fina: la mayor diferencia medida fue de 0,004 dB (siete señales difíciles antes y después del limitador, un tramo de música y una señal de signos al azar).
- Que, si el limitador no logra cumplir, rechaza la orden en vez de entregar el audio.

**No garantiza:**

- **Un tono sostenido justo en la frecuencia más alta posible** (muestras que alternan `+a, −a`; 24 000 Hz a 48 kHz). Ahí la curva ideal depende de toda la señal y no solo del bloque, y el medidor lee de menos. En una prueba de 2 segundos leyó 0,46 dB menos que la reconstrucción de una pieza, y la salida del limitador quedó en −1,00 dBFS según el medidor pero en +0,09 dBFS según esa reconstrucción. El fallo se apaga rápido al alejarse de esa frecuencia: a un 0,1 % por debajo (23 976 Hz) la diferencia fue de 0,05 dB, y a un 1 % por debajo, de 0,001 dB. La música no tiene tonos fuertes ahí, pero una señal de prueba sí puede tenerlos.
- **Lo que haga cada aparato.** El medidor calcula la curva ideal. Un convertidor, unos audífonos Bluetooth o un MP3 usan sus propios filtros y pueden sacar picos algo distintos. Por eso el techo por defecto deja 1 dB de margen.
- **Coincidir con otros medidores en los bordes del archivo.** `ffmpeg` (`ebur128`) leyó −1,0 o −1,1 dBFS en las siete salidas cuando el audio empieza y termina suave. Con señales artificiales que arrancan y acaban de golpe leyó hasta −0,6 dBFS en una. Este medidor supone silencio fuera del audio; no comprobé cómo trata `ffmpeg` esos bordes.
- **Nada sobre `linear-exact` y `metadata`.** Ahí el techo se mira solo en las muestras.
- **Nada si se da permiso explícito.** Con `--allow-above-minus1db`, abrir un archivo ya limitado no comprueba el techo.
- **Que suene bien.** No pasar del techo no dice cómo suena. Nadie lo ha escuchado.

No es un medidor certificado (norma ITU-R BS.1770).

### Otros límites

- **Velocidad.** Es Python. Medir el pico real de 15 segundos en estéreo tarda unos 2,5 segundos en este equipo. El limitador lo mide una vez si la primera pasada ya cumple y tres veces si hace falta una pasada de corrección; en casos raros, más.
- **Memoria.** El medidor usa una cantidad fija, pero el códec carga el archivo entero, como el FLOW original. El tope por defecto son 512 MiB (`--limit-mib`).
- **Ganancias entre −80 y −40 dB.** Ahí la fracción es tosca: −79 dB sale 1/10000, que es −80 dB. Se dejó así para no cambiar ninguna fracción anterior. El resumen lo avisa, y con `--gain-ratio` se puede escribir la fracción exacta.
- **Rango de ganancia.** De −120 a +60 dB.
- **Espacial.** Solo WAV «canónico»: cabecera de 44 bytes, 16 bits, de 1 a 192 000 Hz y sin metadatos añadidos. Que los 4 canales regresen exactos no dice nada de si se percibe espacio.
- **`ffmpeg`.** Los tamaños de los modos con FLAC dependen de la versión instalada. Los de este documento son de `ffmpeg` 9.0.2.
- **Revisión.** Lo unió y lo probó una IA. Falta revisión humana.

## Pruebas

```powershell
python -B -m unittest discover -s tests -v
```

| Archivo | Qué comprueba |
| :--- | :--- |
| `test_volumen.py` | Las 7 pruebas de la copia de volumen, adaptadas. |
| `test_semilla.py` | Las 4 pruebas de la copia de semilla, adaptadas. |
| `test_defectos.py` | Los tres defectos corregidos y el medidor de pico real. |
| `test_compatibilidad.py` | Mismos bytes que el original, abrir lo de antes y los mismos tamaños. |
| `test_espacial.py` | El formato espacial contra la pareja y el programa del juez, ida y vuelta, cabecera y rechazos. |
| `test_unido.py` | Que las mejoras conviven: órdenes, volumen con semilla y la pareja espacial guardada con FLOW. |

Son 66 pruebas. En este equipo tardan unos 8 minutos: casi todo el tiempo se va en codificar varias veces el tramo de 15 segundos.

Las pruebas escriben en una carpeta temporal del sistema y la borran. El material de `D:\antigravity-trabajo\...` solo se lee. Si falta un archivo externo, la prueba que lo necesita se **salta** con un mensaje; no falla.

Una de ellas (`test_m6`) no comprueba una virtud sino un límite conocido: que el medidor lee de menos con un tono justo en la frecuencia más alta. Está para que, si algún día se corrige, la prueba avise de que hay que actualizar este documento.

## Cuánto pesa el tramo de 15 segundos

El tramo de prueba es un WAV de 2 880 044 bytes (48 kHz, estéreo, 16 bits). Medido con `encode-music`:

| Forma de guardarlo | Bytes | Frente al WAV |
| :--- | ---: | ---: |
| `store` | 2 880 093 | 100,0 % |
| `auto` (lo mismo que `encode`) | 1 656 582 | 57,5 % |
| `enigma-native` | 1 624 921 | 56,4 % |
| `enigma` | 1 325 760 | 46,0 % |
| `enigma-pareja` | 1 325 760 | 46,0 % |
| `semilla-nativa` | 1 357 580 | 47,1 % |
| `semilla` | 1 300 444 | 45,2 % |
| `enigma` + receta de volumen | 1 325 784 | 46,0 % |
| `enigma` + limitador +3 dB con el original guardado | 1 325 784 | 46,0 % |
| `enigma` + subida exacta `32767/30081` | 1 363 911 | 47,4 % |
| `enigma` + limitador +3 dB sin vuelta atrás | 1 416 891 | 49,2 % |
| `semilla` + limitador +3 dB con el original guardado | 1 300 468 | 45,2 % |

Con `encode-pcm` sobre el mismo audio sin cabecera salen los mismos tamaños (`semilla`: 1 300 444; `semilla-nativa`: 1 357 580).

Dos notas. La receta y el limitador con el original guardado pesan lo mismo porque guardan lo mismo: el audio intacto y 24 bytes. Y una señal que sale de una fórmula conocida (la de prueba ocupa 2 880 000 bytes) cabe en 136 bytes con el modo `semilla`.
