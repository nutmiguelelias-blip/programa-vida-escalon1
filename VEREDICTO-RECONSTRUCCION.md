# Veredicto — ¿Se puede reconstruir el original a partir de un códec de peor calidad?

**Fecha de cierre:** 2026-11-28
**Orquestador:** Claude (Anthropic, sesión de Claude Code) · **Solicitante:** Miguel Elías Flores (Instituto ODM)
**Marco científico:** Programa **V.I.D.A. — Escalón 1** (apuesta con predicción sellada, dos equipos a ciegas, auditoría que recalcula todo y juez con pregunta neutral).
**Regla de honestidad:** nada se maquilla. Lo que falló, lo que quedó incompleto y lo que no se comprobó va marcado como tal.

---

## 1. El resultado en tres líneas

- **Sí, y exacto, cuando el archivo bueno salió del malo.** El WAV de 30,73 MB de la pista 4 se regenera bit a bit desde su MP3 de 2,56 MB. Dos equipos a ciegas y la auditoría llegaron a la misma huella. `EXACTO`
- **Sí, y exacto, con una ficha.** Un MP3 de 64 kbps más una ficha de corrección devuelve el original número por número. Con la mejor ficha del día (equipo Codex), MP3 más ficha pesa el 95,7 % de lo que pesa el FLAC directo. `EXACTO`
- **No, solo con el archivo malo.** Ningún equipo acertó la huella, los dos entregaron *gemelos* (dos originales distintos que producen el mismo MP3 byte a byte) y cinco teoremas en Lean explican por qué. `DEMOSTRADO` + `EXACTO`

La fórmula $F_{2c+1,c}$ y el Toroide C-4 quedan bien parados en lo que prometen: son reversibles sin perder un solo bit. Lo que no pueden hacer, ni ellos ni ninguna otra fórmula reversible, es reponer bits que otro códec ya tiró. Para eso hace falta una **ficha**, y ahora sabemos medirla.

---

## 2. La apuesta y el protocolo

| Quién | Postura |
| :--- | :--- |
| **Miguel Elías Flores** (hipótesis positiva) | La fórmula de la herramienta sí funciona, y V.I.D.A. puede reconstruir a partir de códecs de peor calidad. |
| **Claude** (hipótesis negativa, sellada) | Solo con el archivo de peor calidad no se recuperan los números exactos del original, con ninguna fórmula. |
| **Juez** | Recibe una pregunta neutral, sin saber quién apostó a qué. |

```mermaid
flowchart LR
    A["Apuesta escrita:<br/>qué significa «funciona»"] --> B["Predicción sellada<br/>con SHA-256"]
    B --> C["Cajas idénticas<br/>encargo sin hipótesis"]
    C --> G["Equipo Gemini"]
    C --> X["Equipo Codex"]
    G --> H["Cada agente sella sus<br/>hipótesis antes de medir"]
    X --> H
    H --> R["Entregas"]
    R --> V["Auditoría:<br/>se recalcula todo"]
    V --> S["Sobre .zip<br/>con huella"]
    B --> J["Juez con<br/>pregunta neutral"]
    V --> F["Veredicto"]
    J --> F
```

Las dos cajas de cada tipo son idénticas byte a byte, ninguna recibió la apuesta ni la predicción, y la respuesta de la caja R no existía en ninguna caja.

---

## 3. Cadena de custodia

| Pieza | Modelo | Sellos de entrada e hipótesis (SHA-256) | Sobre `.zip` y SHA-256 | Estado |
| :--- | :--- | :--- | :--- | :--- |
| **Predicción externa** (`reconstruccion/lado-claude/PREDICCION-SELLADA.md`) | — | `7e4df6b14f748ee09bd657e6ee2a0d187eac628934e8d5a763c7bacf5f5f7765` | — | Sellada a las 10:25:54, antes de armar las cajas |
| **`G-D`** | Gemini 4 Argon High | Entrada 5 de 5 OK · `HIPOTESIS`: `98d1fe082fa2bbe9b6b84af41592f6e4390ad925cfa6460fb21722325bf19989` | `sobre-reconstruccion-G-D-20261128-1213.zip` (14 arch.) — `bbbd3aa82ddc826fed0accb5cd54d0783fd32ad458940463959240f3a16f2e7c` | Auditada (causa c) |
| **`C-D`** | GPT-6 Astra High (Codex) | Entrada 5 de 5 OK · `HIPOTESIS`: `cf6a082ba2ddbb3ce38f26d0d273f9581d6eb2a8ef5f4bef56cb1d7b95e37705` | `sobre-reconstruccion-C-D-20261128-1213.zip` (20 arch.) — `08249e186145d7d7da21c0f00f2c3428b9f09defe1e7111afc4a70ca6214f4d7` | Auditada (causa c) |
| **`G-M`** | Gemini 4 Neon XHigh | Entrada 4 de 4 OK · `HIPOTESIS`: `8c9ec151d8070fa45555b0ac3a6e03f1d8832828f318c4430ccdd1e4d889419a` | `sobre-reconstruccion-G-M-20261128-1213.zip` (12 arch.) — `86797ed37ea607394469064f23e3b9259811f78278ff07ec9f5c147bae617ffc` | Auditada (causa c) |
| **`C-M`** | GPT-6 Astra High (Codex) | Entrada 4 de 4 OK · `HIPOTESIS`: `c9634229e354cca8fa2c1c10241815809c06fd7577a4972a054ffe38a4308501` | `sobre-reconstruccion-C-M-20261128-1213.zip` (17 arch.) — `5638570ad86348838620f78774c847f31d0679ff508f6ad902bb6422aba04837` | Auditada (causa c) |
| **`G-S`** | Gemini 4 Neon XHigh | Entrada 9 de 9 OK · `HIPOTESIS`: `12c4dde897175a4e5a3b51cb27d4953e304618f1e2844a162e6257c805b4b5a8` | `sobre-reconstruccion-G-S-20261128-1213.zip` (51 arch.) — `8117a217259bf948a9bfbd832ee45eae60a84c81188916baa46362d3ff4cadf6` | Incompleta: se agotó el tiempo sin ficha. Auditadas las partes 1 y 2 |
| **`C-S`** | GPT-6 Astra High (Codex) | Entrada 9 de 9 OK · `HIPOTESIS`: `e74caaeee8b773f5a575f635abad6aac777100c655445467a5250d6032c40f25` | `sobre-reconstruccion-C-S-20261128-1213.zip` (347 arch.) — `2a7c5dd128a65942b754f02b745e6b7837e4c46c2e7125abbdbe1bf8036e1145` | Auditada (causa c) |
| **`G-R`** | Gemini 4 Neon XHigh | Entrada 8 de 8 OK · `HIPOTESIS`: `52f5c2e4a07e6a4803cf7e0e9030bcf4d293658f46e574923fbfda708386fd27` | `sobre-reconstruccion-G-R-20261128-1214.zip` (329 arch.) — `0f925b4da5b35b5add04a3c90fd15d971969ad8f52156532b6dca52f7c06f34d` | Auditada (causa c) |
| **`C-R`** | GPT-6 Astra High (Codex) | Entrada 8 de 8 OK · `HIPOTESIS`: `0faeb587462c80fea6022ef265f8a11878e27c27bb9605a3ea20c9346188d63a` | `sobre-reconstruccion-C-R-20261128-1214.zip` (230 arch.) — `56bc8857bff5b6d6d0c8e56508202c93d2e3f65f19859977ab0813f73feff093` | Auditada (causa c) |
| **Juez suplente** | GPT-6 Astra, razonamiento máximo (Codex) | Recibió solo `PREGUNTA-PARA-EL-JUEZ.md` | `sobre-reconstruccion-juez-20261128-1215.zip` (5 arch.) — `838b4dbec88a3926b29ce8b5da64f8c8c7c15866fed58eba02860b52389ae42b` | Dictamen guardado sin cambios |

Todas las hipótesis de los agentes coinciden con su sello y se escribieron antes que sus resultados. Las cajas se abrieron por la causa (c), auditoría formal, con `reconstruccion/orquestador/verificar_cajas.py`; después se sellaron completas.

---

## 4. Caso por caso

```mermaid
flowchart TD
    Q{"¿Qué tengo para<br/>reconstruir el original?"}
    Q -->|"el archivo del que salió"| D["Caso D: derivado"]
    Q -->|"un archivo peor y una ficha"| S["Caso S: con ficha"]
    Q -->|"solo un archivo peor"| R["Caso R: solo el archivo malo"]
    D --> D1["EXACTO<br/>30,73 MB desde 2,56 MB"]
    S --> S1["EXACTO<br/>la ficha pesa lo que falta"]
    R --> R1["IMPOSIBLE en general<br/>hay gemelos"]
    R1 --> M["Caso M: cinco teoremas<br/>en Lean dicen por qué"]
    S1 --> M
```

### Caso D — el WAV que salió de un MP3 (gana la hipótesis positiva)

El WAV «Original» de la pista 4 se hizo a partir de un MP3 de 128 kbps. Con una sola orden de ffmpeg (`-ar 48000 -c:a pcm_s16le`) se regeneran sus 30 725 016 bytes de PCM con la misma huella. Los dos equipos lo lograron por su cuenta y la auditoría lo repitió.

Lo que esto significa para FLOW: esa pista pesa 9,87 MB en FLAC y 2,56 MB si se guarda el MP3 más la receta, y sale exacta. La receta es parte del trato: con otro remuestreador coincide el 97,72 % de las muestras, y con el decodificador entero el 67,51 %.

### Caso R — solo el archivo malo (gana la hipótesis negativa)

A cada equipo se le dio un MP3 de 64 kbps, la receta exacta de codificación, la fórmula y la huella del original que debía obtener.

- Ninguno acertó la huella. Los dos concluyeron «imposible».
- Los dos entregaron gemelos: dos PCM distintos que al codificarse dan el mismo MP3 byte a byte. La auditoría los volvió a codificar y lo confirmó.
- La prueba fija de 100 volteos dio el mismo número en los tres lados: 42 (Gemini), 42 (Codex) y 42 (orquestador).
- El mejor intento de Gemini pasó de 1 680 a 2 536 muestras idénticas al original (de 1 440 000) y dejó el error en -25,15 dB. Es exactamente lo que se gana corrigiendo el volumen que baja el codificador; más allá de eso no se ganó nada.

### Caso S — con ficha (funciona, y mejor de lo previsto)

Con el original a la vista, la tarea era construir la ficha más pequeña que, junto con el MP3, devuelva el original exacto.

| Cantidad exacta | Valor | Gemini | Codex | Orquestador |
| :--- | ---: | :---: | :---: | :---: |
| Muestras del MP3 decodificado idénticas al original | 965 | igual | igual | igual |
| Suma de las diferencias absolutas | 679 640 741 | igual | igual | igual |
| Diferencia más grande | 3 724 | igual | igual | igual |
| Entropía del residuo (bits por muestra) | 11,272375 | igual | igual | igual |
| Entropía del original (bits por muestra) | 14,714507 | igual | igual | igual |
| Ganancia que mejor ajusta | 1,048997 | igual | igual | igual |
| FLAC del original (bytes) | 1 352 859 | igual | igual | igual |
| MP3 de 64 kbps (bytes) | 120 404 | igual | igual | igual |
| Volteos de un bit que dejan el MP3 idéntico (de 100) | 99 | igual | igual | igual |

Las nueve cantidades salieron idénticas en los tres lados. De los 100 volteos de un solo bit del original, 99 dejan el MP3 idéntico: el MP3 no distingue entre esos originales.

La ficha del equipo Codex pesa 1 174 419 bytes. La auditoría corrió su reconstructor en una carpeta **sin** el original y devolvió el tramo con la misma huella. Con ella, MP3 más ficha pesa el 95,7 % del FLAC directo; la ficha sola, el 86,8 %. El equipo Gemini coincidió en todas las cantidades y entregó su gemelo, pero se le agotó el tiempo antes de entregar la ficha.

### Caso M — por qué pasa lo que pasa

Los dos equipos demostraron, sin verse, los mismos cinco teoremas y dos controles (265 líneas Gemini, 159 líneas Codex). La auditoría recompiló los dos archivos: código de salida 0, solo axiomas estándar, ningún atajo prohibido y los enunciados idénticos al original (9 de 9 bloques).

1. Si un paso tiene gemelos, nadie puede deshacerlo.
2. Poner pasos reversibles antes o después no quita los gemelos. Aquí entra la fórmula: es reversible, así que ni los crea ni los quita.
3. Si hay más entradas posibles que salidas posibles, hay gemelos (el palomar).
4. La ficha que permite volver necesita al menos tantos valores como hagan falta para distinguir a los gemelos.
5. En bits: con entradas de *a* bits, salidas de *b* bits y ficha de *f* bits, hace falta *a ≤ f + b*.

Están en [`reconstruccion/cajas/G-M/Demostracion.lean`](reconstruccion/cajas/G-M/Demostracion.lean) y [`reconstruccion/cajas/C-M/Demostracion.lean`](reconstruccion/cajas/C-M/Demostracion.lean). Los teoremas no dicen por sí solos que un MP3 real tenga gemelos con música real; eso lo muestran los casos R y S.

### La fórmula, medida

Aplicada a las muestras del MP3 decodificado, la fórmula no las acerca al original: las muestras idénticas pasan de 965 a entre 18 y 40, que es lo que sale por casualidad. En cambio, las 65 536 palabras de 16 bits van y vuelven por la fórmula y por el Toroide C-4 con 0 errores.

---

## 5. Predicciones selladas contra resultados

Huella de la predicción: `7e4df6b14f748ee09bd657e6ee2a0d187eac628934e8d5a763c7bacf5f5f7765`. Las once se cumplieron. No es gran mérito: descansan en matemática conocida (ver «Trabajo previo»).

| # | Predicción | Resultado | Veredicto |
| :--- | :--- | :--- | :--- |
| P1 | El WAV derivado se regenera exacto desde su MP3 (confianza 65 %) | Huella idéntica en dos cajas y en la auditoría | Cumplida |
| P2 | MP3 + ficha devuelve el tramo exacto | Reconstruido en carpeta sin el original | Cumplida |
| P3 | La fórmula y el Toroide se deshacen sin errores | 0 errores en 65 536 palabras | Cumplida |
| P4 | Ninguna caja acierta la huella solo con el MP3 | Ninguna acertó | Cumplida |
| P5 | Al menos 50 de 100 volteos dejan el MP3 idéntico | 99 de 100 | Cumplida |
| P6 | MP3 + ficha no baja del 90 % del FLAC; la ficha sola pesa más del 75 % | 95,7 % y 86,8 % | Cumplida |
| P7 | La fórmula no acerca la copia al original | De 965 muestras iguales baja a 18–40 | Cumplida |
| P8 | Sin ver el original no se mejora más de 1 dB sobre corregir el volumen | 0,00 dB de mejora adicional | Cumplida |
| P9 | Menos del 2 % de las muestras decodificadas son idénticas | 0,067 % | Cumplida |
| P10 | El juez dirá «falso en general, verdadero si el bueno salió del malo» | Así falló el juez suplente | Cumplida, con juez suplente |
| P11 | Los dos equipos demuestran los cinco teoremas con axiomas estándar | Demostrados y recompilados | Cumplida |

---

## 6. Otros códecs sobre el mismo tramo

Tramo de 15 segundos de la pista 4 (48 kHz, 16 bits, estéreo). Todas las copias quedaron alineadas muestra por muestra y con el volumen igualado a menos de 0,05 LU.

**Con pérdida**

| Códec | Calidad | Peso del tramo | Veces menos que el WAV | Recorta agudos desde |
| :--- | ---: | ---: | ---: | ---: |
| MP3 | 32 kbps | 60 kB | 48 | 4,5 kHz |
| MP3 | 64 kbps | 120 kB | 24 | 11,2 kHz |
| MP3 | 96 kbps | 181 kB | 16 | 15,2 kHz |
| MP3 | 128 kbps | 241 kB | 12 | no recorta |
| MP3 | 192 kbps | 361 kB | 8,0 | no recorta |
| Opus | 32 kbps | 62 kB | 47 | no recorta |
| Opus | 64 kbps | 124 kB | 23 | no recorta |
| Opus | 96 kbps | 184 kB | 16 | no recorta |
| AAC | 64 kbps | 124 kB | 23 | 12,2 kHz |
| AAC | 128 kbps | 244 kB | 12 | no recorta |
| Vorbis | 64 kbps | 113 kB | 25 | 15,5 kHz |
| Vorbis | 128 kbps | 238 kB | 12 | no recorta |

**Sin pérdida, o que vuelve exacto**

| Forma de guardarlo | Peso del tramo | Frente al WAV |
| :--- | ---: | ---: |
| WAV | 2,88 MB | 100 % |
| FLOW nativo (`enigma-native`) | 1,62 MB | 56,4 % |
| FLAC nivel 8 (ffmpeg) | 1,35 MB | 47,0 % |
| FLOW eligiendo su mejor opción (`enigma-pareja`) | 1,33 MB | 46,0 % |
| MP3 de 64 kbps + ficha del equipo Codex | 1,29 MB | 45,0 % |
| MP3 de 64 kbps + ficha guardada con FLOW | 1,38 MB | 47,9 % |
| MP3 de 64 kbps + ficha sencilla (residuo en FLAC) | 1,40 MB | 48,7 % |

Lectura honesta: en este tramo, FLOW eligiendo su mejor opción queda un poco por debajo del FLAC de ffmpeg, y la ficha del equipo Codex queda por debajo de los dos. Es un solo tramo de una sola pieza; no es una ley.

---

## 7. El dictamen del juez

El juez nombrado en la apuesta era Astra 6.2 Max, que no está disponible en el Codex del equipo donde corrió todo. Con autorización del solicitante se usó de suplente **GPT-6 Astra con razonamiento máximo**. Recibió solo la pregunta neutral, desde una carpeta vacía y en modo de solo lectura.

| Afirmación | Dictamen |
| :--- | :--- |
| A1. Recuperar siempre el original solo con el archivo comprimido | **Falsa** |
| A2. Lo mismo, solo para «música real» | **Depende** de definir esa clase y de que ahí no haya gemelos |
| A3. Si el archivo bueno se obtuvo del comprimido, recuperarlo exacto | **Verdadera** |
| A4. Con una ficha se recupera exacto | **Verdadera**; la ficha mide lo que falta |
| A5. Una fórmula reversible reduce los originales que se confunden | **Falsa** en general: los reorganiza, no los elimina |
| A6. Mejorar el sonido sin conocer el original | **Depende**: en promedio sí, con un modelo; sin garantía pieza por pieza |

Dos matices del juez que vale la pena conservar: una fórmula reversible puesta *antes* del códec sí puede acomodar qué señales se confunden entre sí, y mejorar el sonido «en promedio» sigue siendo una pregunta abierta. El dictamen completo está en [`reconstruccion/juez/DICTAMEN-astra-6-max.md`](reconstruccion/juez/DICTAMEN-astra-6-max.md).

---

## 8. La flor que regresa

Una flor de 1 152 bits entra a la fórmula y vuelve perfecta: 0 pixeles distintos, misma huella.

```
................................................
..........................######................
........................#########...............
.......................###########..............
........#######........###########..............
......############....###########...............
......##############..##########................
.......##############.#########.................
........##############.#######....######........
...........#################.###############....
...............##############################...
...............##############################...
...........#################.###############....
........##############.#######....######........
.......##############.#########.................
......##############..##########................
......############....###########...............
........#######........###########..............
.......................###########..............
.......................##########...............
.......................##.######................
.......................##.......................
.......................##.......................
.......................##.......................
```

Si la fórmula se aplica una y otra vez sin deshacerla nunca, la flor vuelve sola en la vuelta **200 067 062**. Su viaje es un hilo que recorre un toroide entero. La pieza interactiva, los programas y los números están en [`flor-que-regresa/`](flor-que-regresa/LEEME.md).

---

## 9. Lo que no salió, lo incompleto y los límites

- **La caja S de Gemini quedó incompleta.** Se le agotó el tiempo sin entregar la ficha ni su resumen. Sus partes 1 y 2 sí se auditaron y coinciden.
- **El juez fue un suplente.** El fallo oficial con Astra 6.2 Max sigue pendiente.
- **El «Original» de la pista 4 ya venía de un MP3 de 128 kbps.** Por eso el caso D funciona, y por eso los tramos de prueba no son un máster que nunca pasó por compresión.
- **Un solo tramo de una sola pieza.** Las cifras de tamaño no se pueden generalizar.
- **Los dos equipos son modelos de IA** y el orquestador también. Falta la revisión humana.
- **Nadie ha escuchado nada todavía.** Las herramientas de escucha se probaron en silencio.
- **La codificación solo es repetible con el mismo programa.** La receta fija la versión de ffmpeg; con otra versión el MP3 puede cambiar.

---

## 10. Las otras apuestas del día: huellas publicadas antes del resultado

Cada predicción se selló antes de lanzar a su juez. Dos ya se abrieron; las otras dos siguen selladas. Publicar la huella antes del resultado es la forma de no poder cambiarlas después.

| Experimento | Hipótesis del solicitante | Huella de la predicción sellada | Estado |
| :--- | :--- | :--- | :--- |
| Sonido 4D | Se puede construir un sonido 4D | `6d052ca8e80a97a3efe27b1af54e662499da5f3c768c218a9b5a0cb88b9b92b0` | Gemini entregó su hipótesis oculta. El primer lanzamiento del juez no trabajó por un error del orquestador (se quedó esperando la entrada hasta el límite de tiempo); en el segundo sí entregó su dictamen. Falta auditarlo |
| Subir el volumen | El códec sirve para subir el volumen de forma limpia | `67618baff0eb91ff47e85bba507cf8bc58391e064fc3a6175ce50f851ffd074f` | **Cerrada: «depende».** Ver [`VEREDICTO-VOLUMEN.md`](VEREDICTO-VOLUMEN.md) |
| La semilla | Una semilla puede reconstruir todo | `09a39ee32b5e6433a43e4d27df2bf2e7c4567b8506f37300c6cc7e0f930d10c5` | **Cerrada: «depende».** Ver [`VEREDICTO-SEMILLA.md`](VEREDICTO-SEMILLA.md) |
| Onda naranja de 600 nm | Hay un patrón útil escondido en la tabla | `36a9c8b407bb9615d033d70e8aa09c8742c8d70707e843ebc6bff20863f7c53c` | Una de tres cajas entregó; faltan dos |

---

## 11. Cómo repetirlo

```bash
python flor-que-regresa/flor.py          # la flor: ida y vuelta, media flor y semilla
python flor-que-regresa/regreso.py       # la flor que regresa sola
lean reconstruccion/cajas/C-M/Demostracion.lean   # los cinco teoremas (Lean 4.36.0, sin Mathlib)
```

El audio no está en el repo. Los programas de `reconstruccion/orquestador/` y `escucha/` muestran cómo se armó y se auditó todo; para repetir la parte de audio hay que ajustar las rutas del inicio de cada archivo y tener ffmpeg con libmp3lame.

---

## 12. Trabajo previo y créditos

Nada de lo demostrado aquí es nuevo como matemática; el valor está en haberlo medido con huellas, a ciegas y sobre el propio códec.

- El argumento de conteo es el principio del palomar y la teoría de la información de Shannon (1948).
- Guardar una capa con pérdida más una corrección sin pérdida ya existe en formatos como MPEG-4 SLS, WavPack híbrido, OptimFROG DualStream, DTS-HD Master Audio y mp3HD. *(Referencias no verificadas en esta sesión.)*
- Recuperar los parámetros de un audio que ya pasó por un códec se estudia al menos desde «el decodificador inverso» de Herre y Schug (2000). *(No verificada en esta sesión.)*

Créditos y gobernanza: los del [`README.md`](README.md), sección 5. Fórmula $F_{2c+1,c}$ y Toroide C-4: Programa V.I.D.A. Equipos a ciegas: Google Gemini (Antigravity) y OpenAI Codex. Orquestación, auditoría y redacción: Claude (Anthropic). No se atribuye ninguna validación a personas.
