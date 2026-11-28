# Mejora construida: estéreo compatible y ficha modular exacta

**EXACTO.** Se conserva una entrada de cuatro canales PCM16 mediante una pareja: un WAV estéreo reproducible y una ficha binaria de dos canales. La recuperación vuelve a las muestras originales. El caso entregado contiene 720 000 tramas a 48 000 Hz: 15 segundos. Se han generado `base_estereo.wav`, `ficha_exacta.jz4d` y `campo_recuperado.wav` usando únicamente el WAV suministrado en `material/oculta/prototipo/campo_foa_4d.wav`, leído sin modificarlo.

La mejora concreta frente al lifting de C es fijar el dominio finito y normalizar las restas módulo 65 536 antes de dividir. Así los extremos de PCM16 también se recuperan en la implementación. “Lifting” significa encadenar sumas que se pueden deshacer, como movimientos de una cerradura que se recorren en orden inverso. No se afirma que esta transformación comprima por sí sola ni que añada una dimensión espacial física.

## Entrada, salida y coste exacto

La entrada del constructor es un WAV RIFF canónico con cabecera de 44 bytes, PCM entero con signo de 16 bits, orden little-endian, canales intercalados W,X,Y,Z, y frecuencia entera entre 1 y 192 000 Hz. El ejemplo emplea 48 000 Hz. Las funciones matemáticas admiten N=0; el constructor de demostración requiere la entrada no vacía suministrada. El perfil rechaza WAV con metadatos adicionales, RF64, otros tipos PCM y longitudes incongruentes: no los interpreta silenciosamente. El papel acústico de los canales se hereda del material; la recuperación exacta no certifica que constituyan una captura física FOA.

| Pieza entregada | Datos de audio | Cabecera fija | Total exacto |
|---|---:|---:|---:|
| `base_estereo.wav` | L,R: 32N bits | 44 bytes = 352 bits | 4N+44 bytes |
| `ficha_exacta.jz4d` | X,Z: 32N bits | 104 bytes = 832 bits | 4N+104 bytes |
| Pareja necesaria para recuperar | 64N bits | 148 bytes = 1 184 bits | 8N+148 bytes |
| `campo_recuperado.wav`, exportación opcional | W,X,Y,Z: 64N bits | 44 bytes | 8N+44 bytes |

En este ejemplo, la base mide 2 880 044 bytes; la ficha 2 880 104 bytes; la pareja 5 760 148 bytes, es decir, 46 081 184 bits. A 48 kHz el flujo PCM de la base exige 1 536 000 bits/s y el de la ficha otros 1 536 000 bits/s. No se cuenta el WAV reconstruido como parte necesaria de la pareja: es una exportación de verificación. Los scripts, los informes y la copia del decodificador son documentación y herramientas adicionales, no bits de la representación PCM. La ficha de 32 bits/trama alcanza el presupuesto de datos, pero sus campos de control y validación también ocupan los 832 bits declarados.

## Transformación finita

Todas las operaciones intermedias se hacen en enteros de 64 bits; los rangos de este perfil no se acercan a su límite. Sea

`s(v) = ((v + 32768) mod 65536) - 32768`.

Cada entrada y cada salida PCM está en [-32768,32767]. `//` significa división entera hacia menos infinito, también para números negativos; no se redondea hacia cero. Se toma Z[-1]=Z[-2]=Z[-3]=0. Para cada n:

```text
H[n]  = Z[n] - Z[n-2]
gL[n] = X[n] // 4 + H[n] // 8
gR[n] = X[n] // 4 + H[n-1] // 8   (H[-1] = 0)
R0    = W - Y // 2
L     = s(R0 + Y + gL)
R     = s(R0 + gR)
F0    = X
F1    = Z
```

El decodificador no necesita los canales originales; toma X=F0, Z=F1, calcula los mismos filtros y hace:

```text
L0 = s(L - gL)
R0 = s(R - gR)
Y  = s(L0 - R0)
W  = s(R0 + Y // 2)
```

El orden es parte del formato: **primero** se normaliza Y mediante `s`, **después** se calcula `Y // 2`. No basta copiar la inversión sobre enteros sin límite y convertir el resultado a PCM16 al final.

La identidad algebraica propuesta para todo PCM16 es sencilla: L0-R0 es congruente con el Y original módulo 65 536; como el Y original ya está en el intervalo canónico, `s(L0-R0)` lo recupera. Entonces R0+Y//2 es congruente con W y la normalización lo recupera. X y Z se copian. Este argumento explica el diseño, pero **no se presenta como demostración Lean**. El resultado con valor 1 de `mejora_roundtrip.py` certifica los conjuntos finitos efectivamente ejecutados: el WAV completo, los 2 401 productos cartesianos de siete valores extremos, una secuencia con los 65 536 valores posibles de Y, dos casos de desbordamiento y la secuencia vacía. No enumera las 2^64 posibles tramas, ni todos los historiales de señal.

## Cabeceras y lectura exacta

La base usa esta cabecera WAV de 44 bytes. Los enteros son sin signo y little-endian salvo las muestras PCM, que tienen signo en complemento a dos.

| Desplazamiento en bytes | Longitud | Campo |
|---:|---:|---|
| 0 | 4 | ASCII `RIFF` |
| 4 | 4 | 36+4N |
| 8 | 4 | ASCII `WAVE` |
| 12 | 4 | ASCII `fmt ` |
| 16 | 4 | Tamaño fmt = 16 |
| 20 | 2 | Formato PCM = 1 |
| 22 | 2 | Canales = 2 |
| 24 | 4 | Frecuencia de muestra |
| 28 | 4 | Frecuencia × 4 bytes/s |
| 32 | 2 | Alineación de trama = 4 |
| 34 | 2 | Bits por muestra = 16 |
| 36 | 4 | ASCII `data` |
| 40 | 4 | 4N |
| 44 | 4N | L0,R0,L1,R1,…, cada muestra signed16 little-endian |

La ficha usa el formato Python `struct.Struct("<8sHHIIQHHII32s32s")`, exactamente 104 bytes. No hay separadores, rellenos implícitos ni datos JSON dentro de ella.

| Desplazamiento en bytes | Longitud | Campo y valor |
|---:|---:|---|
| 0 | 8 | Magic hexadecimal `4a 5a 34 44 30 30 31 00`, ASCII `JZ4D001` + cero |
| 8 | 2 | Versión = 1 |
| 10 | 2 | Tamaño cabecera = 104 |
| 12 | 4 | Flags = 0 |
| 16 | 4 | Frecuencia de muestra |
| 20 | 8 | N, número de tramas |
| 28 | 2 | Bits por muestra = 16 |
| 30 | 2 | Canales de ficha = 2 |
| 32 | 4 | Identificador de transformación = 1 |
| 36 | 4 | Reservado = 0 |
| 40 | 32 | SHA-256 binario del WAV base completo |
| 72 | 32 | SHA-256 binario de las muestras PCM W,X,Y,Z originales, sin cabecera |
| 104 | 4N | X0,Z0,X1,Z1,…, cada muestra signed16 little-endian |

El lector exige versión, flags, reservado y transformación conocidos; igual número de tramas y frecuencia en ambas piezas; tamaños exactos, sin bytes sobrantes; hash correcto de base; y hash correcto del PCM reconstruido. La ficha no se debe reproducir como sonido. SHA-256 detecta las alteraciones ensayadas y vincula las piezas; no ofrece una garantía matemática de ausencia universal de colisiones ni autentica la procedencia. La prueba compara además arrays y bytes completos, sin descansar solamente en el hash.

## Límite de reproducción y saturación

**EXACTO para el archivo entregado.** El constructor calcula también L y R sin aplicar el módulo. Requiere que todas sus muestras estén entre -29 204 y +29 204. El ejemplo da pico absoluto 28 484, cero muestras fuera de ese margen y cero wraps. Por tanto la base entregada coincide con la mezcla entera prevista. Es un WAV estéreo PCM16 normal; FFprobe verifica 48 kHz, dos canales y 15 s, y FFmpeg lo decodifica con código 0 hacia una salida nula. No se ha emitido sonido ni se ha tomado el control del escritorio.

El umbral 29 204 es una cota entera conservadora para -1 dBFS si la referencia de amplitud es 32 768. Una condición suficiente sencilla es que todos los W,X,Y,Z originales tengan valor absoluto ≤14 600, incluso en los tres instantes previos: entonces cada base sin módulo tiene valor absoluto ≤14 600+7 300+3 650+3 650=29 200. El constructor utiliza la condición exacta sobre su mezcla, que acepta más entradas.

**No hay garantía de calidad ni de margen de pico para una entrada PCM16 arbitraria.** El módulo conserva información, pero puede introducir saltos audibles. La saturación `clip`, bajar ganancia después de codificar o redondear las muestras romperían la recuperación exacta con esta ficha fija. El constructor rechaza el material que rebasa su margen: para escucharlo se debe preparar otra entrada con ganancia y declarar que la exactitud se refiere a esa nueva entrada, o entregar una escucha adicional sin reemplazar la base exacta. No se aplica automáticamente un cambio con pérdida a la fuente.

Tampoco se puede exigir universalmente base dentro de ±29 204, ficha de 32 bits y recuperación de las 2^64 tramas originales: hay sólo `58409^2 × 65536^2` representaciones bajo ese límite, menos que `65536^4`. Esta cuenta considera exclusivamente las palabras PCM de cada trama, sin utilizar las cabeceras para codificar información adicional de la fuente. El formato real añade las cabeceras contadas antes, incluyendo huellas dependientes del contenido; no se deben omitir al discutir la capacidad del archivo completo. El margen es una restricción real del dominio de la demostración audible.

**NO EVALUADO / ESPECULATIVO.** No se han realizado pruebas auditivas, ni una validación HRTF, ni una medición física. Los filtros elegidos proceden del prototipo y su presencia no demuestra percepción de elevación, frente/atrás, externalización o una cuarta dimensión. Una escucha con audífonos convencionales es técnicamente posible a través de un reproductor compatible con WAV PCM16; la preferencia o calidad espacial percibida necesita ensayos aparte.

## FLOW y reproducción de las verificaciones

El constructor copia primero `material/herramientas/flow/` a `mejora_juez/flow_copia/` y ejecuta sólo esa copia. Se han archivado ambas piezas con `--mode store`, se han restaurado y se han comparado todos sus bytes. Este modo deliberadamente no comprime: permite especificar todo el consumo de bits sin depender de resultados de una heurística.

Su cabecera es `struct.Struct("<8sQ32sc")`, 49 bytes: firma de 8 bytes (`FLOWWAV1` para la base, `FLOWMUS1` para la ficha), tamaño original uint64 little-endian en offset 8, SHA-256 binario en offset 16 y modo ASCII `R` en offset 48. Desde offset 49 aparecen todos los bytes originales. La pareja archivada ocupa 8N+246 bytes, equivalentes a 64N+1 968 bits: en el ejemplo 5 760 246 bytes. Conservar tanto originales como archivos FLOW duplica deliberadamente la evidencia; no es necesario para la entrega funcional. Usar en el futuro `auto` o `enigma-native` exigiría medir el tamaño y comparar de nuevo bytes; no se promete una tasa de compresión universal.

Desde la carpeta raíz de la caja:

```powershell
python -B mejora_juez/construir.py
python -B pruebas_juez/mejora_roundtrip.py
```

El primer comando escribe solamente dentro de `mejora_juez/`, no reproduce audio y deja trazas de los comandos FLOW en `flow_ejecucion.json`, de FFmpeg/FFprobe en `validacion_audio.json` y medidas en `medidas.json`. El segundo imprime solamente `1` o `0`; resuelve sus rutas a partir de `__file__`, de modo que también se puede invocar mediante su ruta absoluta desde otro directorio. Verifica recuperación de muestras, casos límite, campos corruptos rechazados, longitud de cada archivo, artefactos entregados y decodificación FLOW. Su resultado observado es **1**.

El tamaño acotado del formato, las operaciones vectorizadas de NumPy, la cabecera `struct`, la prueba binaria y la copia sin cambios de FLOW hacen de ésta una implementación construible y revisable en una tarde. El prototipo ya está construido; no se entrega sólo una intención de construirlo.
