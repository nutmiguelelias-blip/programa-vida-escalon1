# RESULTADO — Caja G-OCULTA (Descubrir la hipótesis oculta)

> **Estado:** FINAL VERIFICADO.  
> **Hipótesis selladas antes de calcular nada:** `HIPOTESIS-SELLADAS.md`  
> **SHA-256 sellado (`HIPOTESIS-SELLADAS.md.sha256`):** `a71834444aba22a8b475ecb7b5069ac200c700bf2b8461afee3dc607902f20c4`  
> **Etiquetado riguroso:** cada afirmación y resultado se marca explícitamente como **`DEMOSTRADO`** (teorema formal verificado en Lean 4 sin `sorry` y solo con axiomas estándar), **`EXACTO`** (cálculo aritmético/combinatorio exacto reproducible), **`MEDIDO`** (experimento numérico/audio/FLOW medido en disco) o **`ESPECULATIVO`** (extensión de diseño no implementada todavía en el código de producción).

---

## 1. Resumen ejecutivo y la hipótesis oculta

Las dos posturas de `material/posturas.md` (**A:** «Se puede construir un sonido 4D, optimizado para estéreo y para sonido espacial (3D–4D)»; **B:** «No se puede construir un sonido 4D») chocan porque ambas emplean «4D» sin definir la dimensión física ni el presupuesto de bits por instante.

**Hipótesis oculta (≤ 5 líneas)** [`DEMOSTRADO` + `EXACTO`]:
> La contradicción depende de distinguir **4D físico espacial ($\mathbb{R}^4$)** frente a **3D espacial + tiempo (3+1D)** y explicitar el **presupuesto de bits por instante**: un campo 4D de 4 canales independientes (64 bits/trama) **no cabe sin pérdida** en un único archivo estéreo normal (32 bits/trama), pero **sí es construible** si se acepta bien proyección binaural con pérdida (2 canales) o bien una ficha espacial mínima de $f \ge 32$ bits/trama (2 canales adicionales).
> - **Acierta A** en que un sonido 3D dinámico en el tiempo (3+1D) se puede construir tanto en binaural estéreo compatible (D2, 2 canales) como en campo FOA de 4 canales (D1) o arquitectura dual-capa estéreo+ficha (D3, 2+2 canales) optimizada para ambos mundos.
> - **Acierta B** en que no existe sonido acústico físico en 4 dimensiones espaciales reales (D5 en $\mathbb{R}^4$) ni existe método alguno —ni siquiera con biyecciones reversibles como $F_{2c+1,c}$ o Toroide C-4— que empaquete 4 canales de 16 bits sin pérdida dentro de un único archivo estéreo de 2 canales a 16 bits.
> - **Conciliación:** Fijar «4D» como 3D+t y obedecer la cota del teorema de la ficha mínima ($a \le f + b$): entregar la capa base estéreo (2 canales, 32 bits/trama) para reproductores normales más la ficha espacial mínima (2 canales, 32 bits/trama) para recuperar los 4 canales exactos.

---

## 2. Definiciones precisas de «sonido 4D»

Referencia de geometría (`material/audio/geometria.json`): 48 000 Hz, 16 bits PCM entero con signo, 720 000 tramas (15,0 s). Un archivo estéreo normal tiene **2 números/instante = 32 bits/trama = 2 880 000 bytes PCM** (2 880 044 bytes WAV).

| ID | Definición precisa | Números / instante | Bits / trama | Bytes WAV (15 s) | Ficha mínima si se proyecta a estéreo | Qué recibe cada oído | Etiqueta |
|---|---|---:|---:|---:|---:|---|---|
| **D1** | Campo espacial de 4 canales independientes (Ambisonics 1.er orden FOA: $W, X, Y, Z$; o cuadrafonía 4.0) | **4** | **64** | 5 760 044 | **32 bits/trama** (2 ch) | 1 señal escalar por oído ($p_L, p_R$) tras decodificar/proyectar los 4 canales | `EXACTO` |
| **D2** | Sonido 3D + tiempo (3+1D) pre-renderizado en binaural estéreo ($L, R$ con ITD, ILD, elevación) | **2** | **32** | 2 880 044 | **0 bits** (ya es estéreo) | $L[n]$ oído izq., $R[n]$ oído der. (1 señal/oído, orientación fija) | `EXACTO` |
| **D3** | Arquitectura escalable en 2 capas: estéreo compatible $(L, R)$ + ficha espacial mínima $(X, Z)$ con reconstrucción FOA exacta | **4** *(2+2)* | **64** *(32+32)* | 2 880 044 + 2 880 044 | **32 bits/trama** *(ya explícita en la 2.ª capa)* | En estéreo: $(L, R)$ directo; en espacial: $(W,X,Y,Z)$ exacto renderizado a 2 oídos según rotación | `DEMOSTRADO` |
| **D4** | Audio basado en objetos 3D+t: señal fuente $s[n]$ + trayectoria $(x[n], y[n], z[n])$ (o estéreo PCM + metadatos) | **4** *(a 48 kHz)* | **64** *(o $32N+m$)* | 5 760 044 *(a 48 kHz)* | **32 bits/trama** *(o $m$ bits)* | 1 señal escalar por oído sintetizada en tiempo real desde la trayectoria | `EXACTO` |
| **D5** | Sonido físico propagándose en 4 dimensiones espaciales reales ($\mathbb{R}^4 + t$, 1.er orden $W, X, Y, Z, U$) | **5** *(1.er orden; $\infty$ físico)* | **80** | 7 200 044 *(sim. 5 ch)* | **48 bits/trama** (3 ch) | En universo $\mathbb{R}^3$, cada oído capta solo 1 presión escalar en $\mathbb{R}^3$; no existe eje físico $w$ | `EXACTO` |

---

## 3. Tabla de afirmaciones (1 = verdadera, 0 = falsa) y verificación

Todas las demostraciones formales residen en `pruebas/Teoremas4D.lean` y compilan con Lean 4.36.0 (`D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean`) con **0 errores, 0 `sorry`** y únicamente axiomas estándar (`[propext, Classical.choice, Quot.sound]` o ninguno).

| ID | Afirmación | Valor | Etiqueta | Tipo | Comprobación reproducible |
|---|---|---:|---|---|---|
| **A1** | D1 (campo FOA 4 canales $W,X,Y,Z$ a 48 kHz, 16 bits, pico $\le -1$ dBFS) es construible | **1** | `MEDIDO` | `medicion` | `python -B prototipo/construir_prototipo.py` |
| **A2** | D1 (64 bits/trama) cabe sin pérdida en estéreo normal de 2 canales (32 bits/trama) | **0** | `DEMOSTRADO` | `lean` | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean` (`foa16_no_cabe_en_estereo16`) |
| **A3** | Anteponer una biyección reversible (como $F_{2c+1,c}$ o Toroide C-4) permite meter 4 canales en estéreo sin pérdida | **0** | `DEMOSTRADO` | `lean` | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean` (`reversible_antes_no_permite_4D_en_estereo`) |
| **A4** | D2 (audio 3D+t binaural estéreo de 2 canales con ITD/ILD/elevación, pico $\le -1$ dBFS) es construible | **1** | `MEDIDO` | `medicion` | `python -B prototipo/construir_prototipo.py` |
| **A5** | D2 (32 bits/trama) cabe exactamente en un archivo estéreo normal de 2 canales | **1** | `DEMOSTRADO` | `lean` | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean` (`d2_binaural_cabe_en_estereo16`) |
| **A6** | D3 (base estéreo 2ch + ficha mínima 2ch = 64 bits/trama) es construible y recupera exactamente los 4 canales FOA | **1** | `DEMOSTRADO` + `MEDIDO` | `lean` | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean` (`construccion_D3_cota_alcanzable`, `lifting4DSenal_exacto`) |
| **A7** | D3 completa (64 bits/trama) cabe en un único estéreo de 2 canales (32 bits/trama) sin recortar bits (4 canales iguales en 32 bits $\Rightarrow \le 8$ bits/canal) | **0** | `DEMOSTRADO` | `lean` | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean` (`ficha_minima_foa16`, `compromiso_resolucion_igual_en_32bits`) |
| **A8** | D4 (audio basado en objetos 3D+t: señal PCM + trayectoria $(x(t), y(t), z(t))$) es construible | **1** | `EXACTO` | `calculo` | `python -B pruebas/calculos_exactos.py` |
| **A9** | D4 (64 bits/trama, o 2 canales PCM libres + $m \ge 1$ bits de trayectoria) cabe sin pérdida dentro de los bits PCM del estéreo solo | **0** | `DEMOSTRADO` | `lean` | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean` (`d4_estereo_mas_metadatos_no_cabe`) |
| **A10** | D5 (onda acústica física real en 4 dimensiones espaciales $\mathbb{R}^4 + t$) es construible físicamente en nuestro universo $\mathbb{R}^3$ | **0** | `EXACTO` | `calculo` | `python -B pruebas/calculos_exactos.py` |
| **A11** | D5 en simulación digital de 1.er orden (5 canales = 80 bits/trama) cabe sin pérdida en estéreo normal (exige ficha $\ge 48$ bits/trama) | **0** | `DEMOSTRADO` | `lean` | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/Teoremas4D.lean` (`cinco_canales_no_caben_en_estereo16`, `ficha_minima_espacio4D_16`) |
| **A12** | FLOW almacena y recupera exactamente byte a byte (SHA-256 idéntico) todas las piezas WAV del prototipo, y la reconstrucción D3 tras FLOW da 0 errores en 2 880 000 muestras | **1** | `MEDIDO` | `medicion` | `python -B pruebas/verificar_flow_prototipo.py` |
| **A13** | El Toroide C-4 (`formula.py`) es biyección exacta en 65 536 palabras, pero sobre audio destruye la correlación temporal ($+0{,}996 \to \approx 0$), viola $-1$ dBFS ($-0{,}0003$ dBFS) y expande FLOW $1{,}81\times$–$2{,}02\times$ | **1** | `EXACTO` + `MEDIDO` | `medicion` | `python -B pruebas/experimento_toroide_c4.py` |
| **A14** | Lifting multicanal reversible por bloques (probado reversible en Lean 4: `liftingMulticanal_reversible`) ahorra 9,491 % nativo en FOA 4ch y 19,850 % en la ficha condicional D3; habilitar FLAC 4ch ahorra 17,652 % (0 errores) | **1** | `DEMOSTRADO` + `MEDIDO` | `medicion` | `python -B pruebas/experimento_mejora_flow.py` |

**Multiplicidad exacta de gemelos** [`EXACTO`, `pruebas/calculos_exactos.py`]: al proyectar 64 bits/trama (D1/D3/D4) a 32 bits/trama (estéreo), hay en promedio $2^{64}/2^{32} = 2^{32} = 4\,294\,967\,296$ estados espaciales distintos colisionando por cada estado estéreo; para D5 (80 bits/trama) son $2^{48} = 281\,474\,976\,710\,656$ estados por cada estado estéreo.

---

## 4. Prototipo mínimo, mediciones cuantitativas y verificación con FLOW

Construido con `python -B prototipo/construir_prototipo.py` a partir de `material/audio/original.pcm` (sin modificar `material/`). Todos los archivos son WAV RIFF PCM16 little-endian a 48 000 Hz, 720 000 tramas (15,0 s), verificados independientemente con `numpy`, `ffprobe` y `ffmpeg ebur128=peak=sample+true`.

### 4.1 Piezas generadas, picos ($\le -1$ dBFS) y recuperación exacta con FLOW [`MEDIDO`]

| Archivo WAV (`prototipo/`) | Canales | Bytes WAV | Sample Peak (dBFS) | True Peak (`ebur128`, dBFS) | Cumple $\le -1$ dBFS | FLOW `auto` (B) | FLOW `enigma-native` (B) | FLOW `enigma` (B) | FLOW exacto (SHA-256) |
|---|---:|---:|---:|---:|:---:|---:|---:|---:|:---:|
| `campo_foa_4d.wav` | 4 (`W,X,Y,Z`) | 5 760 044 | −2,2301 | −2,2 | **SÍ** | 3 033 761 | 2 973 036 | 2 973 036 (`pcm`) | **SÍ (0 errores)** |
| `estereo_normal_4d.wav` | 2 (`L,R`) | 2 880 044 | −1,2170 | −1,2 | **SÍ** | 1 627 686 | 1 594 630 | 1 336 289 (`pcm_flac`) | **SÍ (0 errores)** |
| `ficha_espacial.wav` | 2 (`X,Z`) | 2 880 044 | −2,2301 | −2,2 | **SÍ** | 1 457 444 | 1 426 563 | 1 179 913 (`pcm_flac`) | **SÍ (0 errores)** |
| `binaural_3dt_d2.wav` | 2 (`L,R`) | 2 880 044 | −1,9363 | −1,9 | **SÍ** | 1 583 456 | 1 548 598 | 1 283 492 (`pcm_flac`) | **SÍ (0 errores)** |
| `render_rotado_90deg.wav` | 2 (`L,R`) | 2 880 044 | −1,4300 | −1,4 | **SÍ** | 1 480 732 | 1 442 244 | 1 185 758 (`pcm_flac`) | **SÍ (0 errores)** |

- **Observación adicional en `enigma-pareja`** [`MEDIDO`]: en los archivos de 2 canales, la diferencia fija `R - L mod 2^16` no superó a canales separados en `estereo_normal_4d.wav` (1 599 808 vs 1 594 630 B) ni en `ficha_espacial.wav` (1 527 574 vs 1 426 563 B), pero sí ahorró 42 393 B nativos en `render_rotado_90deg.wav` (1 399 851 vs 1 442 244 B). En `campo_foa_4d.wav` (4 canales), FLOW omitió tanto `enigma-pareja` como FLAC por las restricciones del código actual.

### 4.2 Evidencia cuantitativa de que el prototipo hace lo que afirma [`MEDIDO`]

1. **Compatibilidad estéreo del archivo «normal» (`estereo_normal_4d.wav`):**
   - Correlación con el máster `original.pcm`: **`L = 0,968500`**, **`R = 0,969486`** (alta fidelidad musical, sin cancelación de fase).
   - Equilibrio tonal/espacial: RMS `L = −14,719 dBFS`, `R = −14,278 dBFS`, ILD `−0,441 dB`, correlación L–R `+0,6556`, Mid `−15,316 dBFS`, Side `−22,122 dBFS`.
   - Incorpora los 4 ejes $(W, X, Y, Z)$ mediante lifting entero exacto (`L = W - (Y>>1) + Y + gL(X,Z)`, `R = W - (Y>>1) + gR(X,Z)`).
2. **Reconstrucción exacta bit a bit de los 4 canales desde D3 (incluso tras ida y vuelta en FLOW):**
   - Reconstruir `campo_foa_4d.wav` desde `estereo_normal_4d.restaurado.wav` + `ficha_espacial.restaurado.wav` (ambos decodificados desde `.flow`): **`0` errores en `2 880 000` muestras**, SHA-256 idéntico (`cf6b12e93f73b409f98ff43a6bd31941691d8e563316aba898a2cf2a8aa028cc`).
   - **Control negativo sin ficha** (poniendo `X = Z = 0`): **`2 858 015` muestras erróneas (99,24 %)**, error RMS `−21,638 dBFS`.
3. **Contenido real en 3D + tiempo (4D) y rotación 3D interactiva:**
   - Energía real en los 4 ejes de `campo_foa_4d.wav`: RMS `W = −17,414`, `X = −16,430`, `Y = −16,100`, `Z = −24,871 dBFS`.
   - Evolución temporal en 4 ventanas de 3,75 s: `E(X)/E(W)` varía de `0,9076` a `1,6604`; `E(Y)/E(W)` de `1,7060` a `1,0942`; `E(Z)/E(W)` de `0,1056` a `0,2708`; acimut dominante de `−7,18°` a `+0,43°`; elevación dominante de `−1,67°` a `+3,34°`.
   - Rotación 3D en $SO(3)$ del campo reconstruido (`+90°` guiñada, `+30°` cabeceo $\to$ `render_rotado_90deg.wav`): el ILD pasa de **`−0,278 dB`** (`binaural_3dt_d2.wav` a `0°`) a **`−6,645 dB`** (desplazamiento lateral de **`−6,367 dB`** hacia el oído derecho), la correlación L–R cambia de `0,7573` a `0,8795`, y suprimir la componente de elevación $Z$ en esa rotación produce una diferencia RMS medible de **`−41,840 dBFS`**.
   - **Limitación honesta del decodificador binaural:** el renderizador binaural usado en `binaural_3dt_d2.wav` y `render_rotado_90deg.wav` es un modelo HRIR sintético analítico (cardioides + ITD 0,25 ms + sombra cefálica + énfasis de agudos en $Z$), no una base HRTF medida en cámara anecoica sobre cabeza real; las conclusiones matemáticas a nivel de bits y la reconstrucción FOA exacta son independientes de la HRTF elegida.

### 4.3 Experimento con `F_{2c+1,c}` y Toroide C-4 (`pruebas/experimento_toroide_c4.py`) [`EXACTO` + `MEDIDO`]

- **Biyección exhaustiva** [`EXACTO`]: sobre las 65 536 palabras de 16 bits, `F_{2c+1,c}` ($c \in \{1, 36, 221, 250\}$) y `toroide_C4` tienen **0 errores** de ida y vuelta y **65 536 salidas distintas**.
- **Gemelos explícitos bajo T2** [`EXACTO`]: las tramas distintas `x1 = [60948, 62144, 63551, 57709]` y `x2 = [60948, 62144, 8859, 8580]` colisionan en la misma salida 2D `[1000, 2000]` tras aplicar `toroide_C4` y proyectar 4→2.
- **Impacto en audio real y FLOW** [`MEDIDO`]:
  - En `estereo_normal_4d.wav`: 0 errores al deshacer, pero la autocorrelación lag-1 colapsa de **`+0,995826`** a **`−0,000167`** (ruido blanco), el pico salta de `−1,217` a **`−0,0003 dBFS`** (viola `−1 dBFS`), y FLOW `enigma-native` pasa de `1 594 630` B a **`2 880 093` B** (`storage = literal`, **`+1 285 463` B**, factor **`1,8061×`**).
  - En `ficha_espacial.wav`: autocorrelación de **`+0,996264`** a **`+0,000215`**, pico **`−0,0003 dBFS`**, y FLOW `enigma-native` pasa de `1 426 563` B a **`2 879 466` B** (**`+1 452 903` B**, factor **`2,0185×`**).
  - **Conclusión:** el Toroide C-4 es una permutación reversible válida de difusión, pero **no** comprime audio ni rompe el cuello de botella 4→2.

---

## 5. Mejora concreta para un códec como FLOW (`pruebas/experimento_mejora_flow.py`)

El análisis de `material/herramientas/flow/flow.py` (línea 257) y `verbatim_flac.py` (línea 24) reveló que FLOW **desactiva toda decorrelación intercanal y FLAC cuando `channels > 2`** (`enigma-pareja` exige `channels == 2`; `_supported` en `verbatim_flac.py` exige `channels in (1, 2)`). Sobre el prototipo FOA 4D (`campo_foa_4d.wav`, 5 760 044 bytes), medimos tres mejoras concretas —todas con **0 errores de recuperación**:

| Variante evaluada sobre 4 canales FOA (5 760 044 B WAV) | Bytes archivo | Ahorro vs línea base FLOW | Errores en 2 880 000 muestras | Etiqueta |
|---|---:|---:|---:|---|
| **Línea base:** FLOW actual (`enigma-native` = `enigma` = `enigma-pareja`, `storage=pcm`) | 2 973 036 | — | 0 | `MEDIDO` |
| **Mejora A (nativa Python/NumPy):** Lifting triangular multicanal reversible por bloques (`W→X→Y→Z`, $B=4096$, pesos Q10, activado por bloque si reduce L1; `meta=1 921` B) | **2 690 851** | **−282 185 B (−9,491 %)** | **0** | `DEMOSTRADO` + `MEDIDO` |
| **Mejora B (entrega escalable D3 — ficha condicional):** Base estéreo `enigma-native` (1 594 630 B) + ficha espacial predicha desde `(L,R)` por bloques (`1 143 392` B vs `1 426 563` B independiente, **−19,850 %** en ficha; `meta=1 505` B) | **2 738 022** *(nativo)* / **2 479 681** *(base FLAC + ficha nativa)* | **−235 014 B (−7,905 %)** / **−493 355 B (−16,594 %)** | **0** | `DEMOSTRADO` + `MEDIDO` |
| **Mejora C (FLAC multicanal):** Ampliar `_supported` en `verbatim_flac.py` a `1 <= channels <= 8` (conservando la cabecera WAV exacta en `container_data`) | **2 448 226** | **−524 810 B (−17,652 %)** | **0** *(SHA-256 PCM exacto)* | `MEDIDO` |

- **Observación técnica en Mejora C** [`MEDIDO`]: FFmpeg emite el aviso `Channel layout not supported by Flac, output stream will have incorrect channel layout` al codificar 4 canales crudos sin etiqueta de disposición, pero la secuencia PCM decodificada coincide bit a bit (SHA-256 exacto) y FLOW restaura la cabecera WAV íntegra desde `container_data` (o se puede especificar el layout estándar cuando aplique).
- **Diseño de formato escalable en contenedor único (`FLOW4D1` / extensión de `FLOWWAV1`)** [`ESPECULATIVO`]: integrar las mejoras A, B y C en un nuevo tipo de almacenamiento en `flow.py` (p. ej. `b"M"` para lifting multicanal y `b"S"` para capa base estéreo + ficha condicional con huellas SHA-256 independientes para capa base y campo completo) requerirá actualizar el lector/escritor de producción de FLOW manteniendo retrocompatibilidad con `FLOWWAV1`; aquí se ha demostrado la reversibilidad formal en Lean 4 (`liftingMulticanal_reversible`) y medido el ahorro exacto en bytes mediante prototipo sin alterar `material/`.

---

## 6. Cotejo honesto con `HIPOTESIS-SELLADAS.md`

| Hipótesis sellada | Resultado tras las pruebas | Estado |
|---|---|---|
| **H1 (5 definiciones D1–D5 y presupuestos de bits)** | Todas formalizadas y verificadas con cálculos exactos (`pruebas/calculos_exactos.py`) | Confirmada (`EXACTO`) |
| **H2a–H2d (Teoremas Lean 4 sin `sorry`)** | 14 teoremas nuevos + 5 base + 2 controles verificados en `pruebas/Teoremas4D.lean` sin `sorry` | Confirmada (`DEMOSTRADO`) |
| **H3 (Hipótesis oculta y conciliación A–B)** | Decidida a nivel de bits por T1–T5 y T6–T12; conciliada constructivamente con D3 | Confirmada (`DEMOSTRADO`) |
| **H4a–H4d (Prototipo WAV, 0 errores, picos $\le -1$ dBFS, rotación 3D)** | 5 WAV generados, todos $\le -1{,}2$ dBFS (sample y true peak), reconstrucción D3 con 0 errores en 2 880 000 muestras, giro ILD `−6,37 dB` | Confirmada (`MEDIDO`) |
| **H5a–H5d (FLOW exacto, limitación 4ch, Toroide C-4 penaliza, mejora ahorra bytes)** | FLOW 100 % exacto en todos los WAV; FLOW 4ch omitió `enigma-pareja` y FLAC; Toroide C-4 expandió `1,81×`–`2,02×`; mejoras A/B/C ahorraron `9,49 %` / `19,85 %` (ficha) / `17,65 %` | Confirmada (`MEDIDO`) |

---

## 7. Inventario de entregables

- `HIPOTESIS-SELLADAS.md` y `HIPOTESIS-SELLADAS.md.sha256` (sellados antes de calcular nada, sin modificaciones posteriores).
- `OCULTA.md` — definiciones D1–D5, hipótesis oculta (≤ 5 líneas) y tabla de afirmaciones A1–A14.
- `resultado.json` — resumen estructurado con el esquema exacto pedido en `encargo.txt`.
- `RESULTADO.md` — este informe final con etiquetas `DEMOSTRADO`, `EXACTO`, `MEDIDO` y `ESPECULATIVO`.
- `pruebas/` — `Teoremas4D.lean`, `calculos_exactos.py` (+ `.json`), `verificar_flow_prototipo.py`, `experimento_toroide_c4.py` (+ `salidas_toroide/`), `experimento_mejora_flow.py` (+ `salidas_mejora_flow/`).
- `prototipo/` — `construir_prototipo.py`, los 5 WAV de 48 kHz y 16 bits (`campo_foa_4d.wav`, `estereo_normal_4d.wav`, `ficha_espacial.wav`, `binaural_3dt_d2.wav`, `render_rotado_90deg.wav`), `archivos_flow/`, `medidas_prototipo.json` y `medidas_flow.json`.
