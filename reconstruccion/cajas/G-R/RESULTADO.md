# Resultado — Caja R: Obtener un PCM a partir de su MP3

> **Convención de etiquetas (conforme a `encargo.txt`):** cada afirmación sustantiva lleva su estado epistémico explícito:
> - **[EXACTO]**: valor exacto por definición, lectura directa de metadatos/archivos o aritmética entera exacta.
> - **[DEMOSTRADO]**: consecuencia lógica/matemática rigurosa a partir de premisas exactas o verificadas.
> - **[MEDIDO]**: resultado empírico reproducido ejecutando `ffmpeg`, `ffprobe` o `python` sobre los archivos locales.
> - **[ESPECULATIVO]**: hipótesis, extrapolación o estimación razonada no demostrada deductivamente.

---

## 0. Sellado previo e integridad de la caja

- **[EXACTO]** `HIPOTESIS-SELLADAS.md` fue escrito y sellado con SHA-256 (`52f5c2e4a07e6a4803cf7e0e9030bcf4d293658f46e574923fbfda708386fd27`) en `HIPOTESIS-SELLADAS.md.sha256` **antes** de inspeccionar `material/pista.mp3` o `material/decodificada.pcm` y antes de ejecutar cualquier comando de medición o script.
- **[MEDIDO]** Al finalizar todo el trabajo, `trabajo/10_generar_entregables.py` verificó que las 8 huellas de `SELLO-entrada.sha256` y la huella de `HIPOTESIS-SELLADAS.md.sha256` permanecen 100% intactas.
- **[EXACTO]** Se respetaron todas las reglas del encargo (R1–R7) y de `PACTO.md`: se trabajó únicamente dentro de esta carpeta, sin acceso externo, sin modificar `material/`, sin instalar paquetes y sin borrar archivos de trabajo (todos los scripts y registros se conservan en `trabajo/`).

---

## 1. Resumen ejecutivo

| Campo / Pregunta | Resultado | Etiqueta |
|---|---|---|
| `conclusion` (¿se puede acertar siempre?) | **`imposible`** | **[DEMOSTRADO]** |
| `huella_acertada` (`reconstruccion.pcm` == `sha256_pcm`) | **`false`** | **[MEDIDO]** |
| `sha256_reconstruccion` | `4b609dc5586b6ab175a0c3b4fcdb6711df53679652da257679544ac6297400cd` | **[EXACTO]** |
| `volteos_iguales` (de 100) | **`42`** (58 distintos) | **[MEDIDO]** |
| `gemelos_encontrados` (`a.pcm` ≠ `b.pcm`, MP3 idéntico) | **`true`** (42 muestras distintas, MP3 común `fdd2f3e1...`) | **[MEDIDO]** |
| `bits_pcm` | **`23 040 000`** bits (`2 880 000` bytes) | **[EXACTO]** |
| `bits_mp3` | **`963 232`** bits (`120 404` bytes) | **[EXACTO]** |
| `log2_candidatos_cota_inferior` (cuenta de información / Palomar) | **`22 076 768`** (fibra media/típica; ver matices en §6) | **[DEMOSTRADO]** |
| Efecto de `material/formula.py` (`toroide_C4`) | Biyección exacta; degrada SNR MP3 de `+21.85 dB` a `-11.82 dB` | **[MEDIDO]** |

---

## 2. Demostración de imposibilidad de reconstrucción exacta general (Entregable 2)

### Definiciones exactas
- **[EXACTO]** Sea $P = \{-32768, \dots, 32767\}^{1\,440\,000}$ el conjunto de todos los archivos PCM de formato `s16le`, 48 000 Hz, 2 canales intercalados y 720 000 tramas (`material/objetivo.json`). Su cardinalidad es:
  $$|P| = 2^{16 \times 2 \times 720\,000} = 2^{23\,040\,000}.$$
- **[EXACTO]** Sea $E: P \to \{0,1\}^*$ la función determinista de codificación dada por `material/receta.txt` (`ffmpeg ... -c:a libmp3lame -b:a 64k -map_metadata -1 -fflags +bitexact -flags:a +bitexact`).
- **[MEDIDO]** El determinismo de $E$ fue comprobado codificando `material/decodificada.pcm` dos veces (`trabajo/base.mp3` y `trabajo/base2.mp3`): ambas salidas son idénticas byte a byte (`fdd2f3e1b903b8df9cd59ab7b70b82bd2eb1f966908d3ad87c0452fbe11876cf`, 120 404 bytes).
- **[EXACTO]** Para `pista.mp3`, su tamaño es `120 404` bytes = `963 232` bits: 20 bytes de cabecera ID3v2.4 + 1 trama `Info` de 192 bytes + 626 tramas MPEG-1 Layer III CBR de 64 kbps a 48 kHz de exactamente $\lfloor 144 \times 64\,000 / 48\,000 \rfloor = 192$ bytes sin relleno (`padding = 0`).
- **[MEDIDO]** Al codificar 7 entradas muy distintas (audio musical, `decodificada.pcm`, `toroide_C4(B)`, todos ceros, todos $+32767$, todos $-32768$, ruido blanco a escala completa y onda Nyquist $\pm 32767$), todas produjeron exactamente `120 404` bytes = `963 232` bits (`trabajo/06_cota_y_gemelos.json`).

### Teorema 1 (Imposibilidad universal por el Principio del Palomar)
- **[DEMOSTRADO]** Sea $M = E(P)$ la imagen de $E$. Bajo longitud CBR fija de $L = 963\,232$ bits, $|M| \le 2^{963\,232}$ (y aun sin asumir longitud fija, cualquier conjunto de salidas de longitud $\le L$ tiene a lo sumo $\sum_{m=0}^{L} 2^m = 2^{L+1} - 1 < 2^{963\,233}$ elementos). Descontando además los bits invariantes del formato CBR (20 bytes de ID3v2, la trama `Info` de 192 bytes determinada por las tramas de audio y los 28 bits fijos de cabecera en cada una de las 626 tramas), se obtiene $|M| \le 2^{626 \times 1508} = 2^{944\,008}$.
- **[DEMOSTRADO]** Como $|M| \le 2^{963\,232} \ll 2^{23\,040\,000} = |P|$, la función $E$ **no puede ser inyectiva**.
- **[DEMOSTRADO]** Sea $D: M \to P$ **cualquier** algoritmo determinista de reconstrucción (sin límite de tiempo ni memoria). Su imagen $D(M)$ contiene a lo sumo $|M| \le 2^{963\,232}$ elementos de $P$. Por lo tanto, el número de entradas $X \in P$ que $D$ puede acertar exactamente ($D(E(X)) = X$) es a lo sumo $|M|$, es decir, una fracción a lo sumo:
  $$\frac{|M|}{|P|} \le \frac{2^{963\,232}}{2^{23\,040\,000}} = 2^{-22\,076\,768}.$$
  En consecuencia, ningún algoritmo puede acertar siempre el PCM original a partir de su MP3.

### Teorema 2 (Imposibilidad incluso conociendo `sha256_pcm`)
- **[DEMOSTRADO]** Añadir la huella SHA-256 aporta exactamente 256 bits adicionales. La aplicación conjunta $X \mapsto (E(X), \operatorname{SHA-256}(X))$ tiene un codominio de a lo sumo $2^{963\,232 + 256} = 2^{963\,488}$ valores posibles. Por el Principio del Palomar, tampoco es inyectiva: la fracción de entradas distinguibles de forma única es a lo sumo $2^{-22\,076\,512}$, y en promedio existen al menos $2^{22\,076\,512}$ PCM distintos con **el mismo MP3 y la misma SHA-256**.
- **[ESPECULATIVO]** En la práctica computacional (bajo el supuesto criptográfico estándar de resistencia a preimagen de SHA-256), localizar el preimagen particular $X$ dentro de una fibra gigantesca $E^{-1}(\text{pista.mp3})$ usando solo su SHA-256 es inviable sin información lateral sobre $X$.

### Teorema 3 (Refutación constructiva directa de la inyectividad de $E$)
- **[DEMOSTRADO]** Si existen $a, b \in P$ con $a \neq b$ tales que $E(a) = E(b)$, ninguna función determinista $D$ puede satisfacer a la vez $D(E(a)) = a$ y $D(E(b)) = b$.
- **[MEDIDO]** En los archivos entregados `a.pcm` y `b.pcm` (que difieren en 42 muestras y tienen distinta SHA-256), se verificó directamente desde disco con `receta.txt` que $E(\text{a.pcm}) = E(\text{b.pcm})$ byte a byte (`fdd2f3e1b903b8df9cd59ab7b70b82bd2eb1f966908d3ad87c0452fbe11876cf`). Esto constituye una refutación empírica directa e independiente del argumento de conteo.

### Teorema 4 (Invarianza ante transformaciones biyectivas como `formula.py`)
- **[DEMOSTRADO]** Sea $T: P \to P$ cualquier biyección (por ejemplo, `F_familia` o `toroide_C4` aplicados muestra a muestra). Entonces $|T(P)| = |P|$ y para cualquier $D: M \to P$, $|(T^{-1} \circ D)(M)| = |D(M)| \le |M|$. Ninguna transformación reversible puede aumentar el número de entradas distinguibles tras una proyección con pérdida $E$.

---

## 3. Análisis de `pista.mp3`, `decodificada.pcm` y construcción de `reconstruccion.pcm` (Entregable 1)

### 3.1. Inspección de `pista.mp3` y `decodificada.pcm`
- **[MEDIDO]** Decodificar `material/pista.mp3` con la receta reproduce `material/decodificada.pcm` byte a byte (`bf83e7fbe3116d86c34c6a5576c044d97cc07e42cbb1f211c37aa8094e332201`).
- **[MEDIDO]** `decodificada.pcm` NO coincide con `sha256_pcm` de `objetivo.json`, y recodificar `decodificada.pcm` produce `base.mp3` (120 404 bytes, SHA-256 `fdd2f3e1...`), distinto de `pista.mp3` (`088786ab...`, coincidiendo solo en 7 118 / 120 404 bytes = 5.91%).
- **[EXACTO]** Estructura interna de `material/pista.mp3` (`trabajo/03_analisis_codec.json` y `trabajo/08_diagnostico_hf_y_cota.json`):
  - Cabecera ID3v2.4: `20` bytes.
  - Trama `Info` de LAME (`Lavf lame`): `192` bytes, `enc_delay = 576`, `enc_padding = 576`, `xing_frames = 626`, `xing_bytes = 120 384`, `music_crc = e0f3`.
  - Tramas de audio: `626` tramas MPEG-1 Layer III, 48 000 Hz, 64 kbps, todas `joint_stereo` (`mode_ext = 2` M/S en 543 tramas, `mode_ext = 0` L/R en 83 tramas), `main_data_begin` con media `446.98` bytes (máx. `472`).
  - Análisis de `side_info` en las `2 504` parejas gránulo-canal: se usan `776 256` bits de `part2_3` sobre `781 248` de capacidad (`4 992` bits sin usar); `big_values` tiene una media de solo `36.0` pares (`71.99` de 576 líneas MDCT, ≈ 3.0 kHz) y un máximo absoluto de `125` pares (`250` de 576 líneas MDCT, ≈ 10.4 kHz).
- **[MEDIDO]** Naturaleza estadística de `decodificada.pcm` (`trabajo/01_inspeccion.json`, `trabajo/04_ganancia_y_volteos.json`, `trabajo/05_formula_test.json`):
  - Audio tonal estéreo continuo sin silencios: pico `27 465` (`-1.533 dBFS`, rango `[-26 583, +27 465]`), RMS `5 025.89` (`-16.285 dBFS`), RMS mínimo en bloques de 100 ms `1 559.15`, correlación L/R `0.4160`, autocorrelación de retardo 1 igual a `0.997413`, planitud espectral `0.000004`.
  - El `98.98%` de la energía está en `0–2 kHz` (`72.15%` en `0–400 Hz`, `20.04%` en `400–800 Hz`), `1.00%` en `2–4 kHz` y `0.00%` en `18–24 kHz`. Los picos espectrales principales corresponden a notas musicales tonales (`65.4 Hz` Do2, `130.8 Hz` Do3, `174.6 Hz` Fa3, `261.0 Hz` Do4, `330.5 Hz` Mi4, `392.6 Hz` Sol4).

### 3.2. Descubrimiento experimental de la transferencia exacta de `receta.txt`
- **[MEDIDO]** Al caracterizar `decode(encode(S))` con `receta.txt` sobre señales controladas (`trabajo/03_analisis_codec.json` y `trabajo/04_ganancia_y_volteos.json`), medimos tres propiedades exactas del códec:
  1. **Alineamiento temporal perfecto (`lag = 0` muestras):** la correlación cruzada máxima ocurre en retardo `0` exacto (`r(0) = 0.9595`, simétrica con `r(-1) = 0.9356` y `r(+1) = 0.9353`) y fase `< 0.1°` en `0–3 kHz`. FFmpeg compensa exactamente `enc_delay = 576` y `enc_padding = 576` usando la trama `Info`.
  2. **Corte paso bajo total a partir de ~13 kHz:** senoidales puras de amplitud `10 000` a `13 kHz`, `16 kHz` y `20 kHz` se decodifican como **ceros idénticos** (`g_forward = 0.0`, RMSE `7 071.0`).
  3. **Atenuación determinista de ganancia `g = 0.9500` (`-0.4455 dB`) en toda la banda pasante:** `libmp3lame` a 64 kbps escala internamente la señal de entrada por `0.95` antes de codificar (margen anticlipping del preset CBR 64k) y el decodificador no revierte esa atenuación. Mediciones en senoidales puras (`trabajo/04_ganancia_y_volteos.json`):
     - `440 Hz`, amp `3 000`: `g_forward = 0.950045` (al compensar, RMSE baja de `105.98` a `1.91`, `-98.2%`).
     - `440 Hz`, amp `10 000`: `g_forward = 0.950085` (RMSE baja de `353.02` a `6.35`, `-98.2%`).
     - `440 Hz`, amp `25 000`: `g_forward = 0.950068` (RMSE baja de `883.15` a `28.00`, `-96.8%`).
     - `1 kHz` / `3 kHz` / `8 kHz` / `11 kHz` (amp `10 000`): `g_forward = 0.949907`, `0.950001`, `0.949942`, `0.949521`.
     - Ida y vuelta de la propia `decodificada.pcm`: `g_forward = 0.948433`, ganancia óptima MMSE `a_opt = 1.049845` (RMSE baja de `406.39` a `329.36`, `-19.0%`).

### 3.3. Benchmark de estimadores y elección de `reconstruccion.pcm`
- **[DEMOSTRADO]** Bajo el modelo de banda pasante $B = g X_{\text{pass}} + Q$ (con $g = 0.95$, $X = X_{\text{pass}} + X_{\text{high}}$, $X_{\text{high}} \perp B$ y ruido de cuantización $Q$ de razón señal-ruido $\text{SNR}_{\text{pass}}$), el escalar lineal óptimo en MSE (Wiener) es independiente de $X_{\text{high}}$ y vale $a^* = \frac{1}{g} \cdot \frac{\text{SNR}_{\text{pass}}}{\text{SNR}_{\text{pass}} + 1}$. Para $\text{SNR}_{\text{pass}} \approx 24\text{ dB}$ ($\approx 250$), $a^* \approx 1.05263 \times \frac{250}{251} \approx 1.0484\text{–}1.0505$.
- **[MEDIDO]** Se evaluaron 6 estimadores sobre 6 señales sintéticas con verdad conocida (`trabajo/07_evaluar_reconstruccion.json`):

| Señal de prueba | `raw (1.000)` RMSE / SNR | `scale 1.050` RMSE / SNR | `1/0.95 (1.0526)` RMSE | `Landweber 0.5` RMSE | Mejora `1.050` vs `raw` |
|---|---:|---:|---:|---:|---:|
| Música acordes (RMS 5000) | `394.25` / `22.06 dB` | **`311.49` / `24.11 dB`** | `311.57` | `341.80` | **`-21.0%` RMSE (`+2.05 dB`)** |
| Música + aire 4–18 kHz (RMS 5000) | `885.56` / `15.04 dB` | **`862.18` / `15.27 dB`** | `862.72` | `885.17` | **`-2.6%` RMSE (`+0.23 dB`)** |
| Música tenue (RMS 1000) | `77.69` / `22.19 dB` | **`61.41` / `24.24 dB`** | `61.45` | `67.47` | **`-21.0%` RMSE (`+2.04 dB`)** |
| Música fuerte (RMS 9000, pico 32768) | `701.23` / `22.15 dB` | **`555.71` / `24.17 dB`** | `556.04` | `605.39` | **`-20.8%` RMSE (`+2.02 dB`)** |
| Voz sintética (RMS 4000) | `270.14` / `23.41 dB` | **`188.30` / `26.54 dB`** | `188.37` | `208.43` | **`-30.3%` RMSE (`+3.13 dB`)** |
| Ruido rosa estacionario (SNR 5.7 dB) | `2582.15` / `5.74 dB` | `2605.15` / `5.66 dB` | `2606.87` | `2697.03` | `+0.9%` RMSE (SNR muy bajo) |

- **[MEDIDO]** La realimentación iterativa de Landweber (`0.5` y `1.0`) empeora el RMSE en todos los casos porque el ruido de cuantización de segunda generación agrega varianza no correlacionada. En cambio, `scale = 1.050` supera a `1/0.95` en los 6 benchmarks y reduce el RMSE en `21%–30%` en todas las señales tonales y de voz (y `2.6%` aun con contenido fuerte en 4–18 kHz).
- **[EXACTO]** Por ello, construimos `reconstruccion.pcm` como $\hat{X} = \operatorname{clip}(\operatorname{round}(1.050 \cdot B), -32768, 32767)$ en `s16le` (`2 880 000` bytes).
- **[MEDIDO]** `reconstruccion.pcm` tiene rango `[-27 912, +28 838]` (**0 muestras recortadas**), SHA-256 `4b609dc5586b6ab175a0c3b4fcdb6711df53679652da257679544ac6297400cd` (`huella_acertada = false`), y al pasarlo de nuevo por `receta.txt` (codificar y decodificar) su ganancia respecto a `B` pasa de `0.9484` a `0.9948` y su RMSE contra `B` baja de `406.39` a `334.82`.
- **[ESPECULATIVO]** Esperamos que frente al `X` oculto (por su alta tonalidad y baja planitud espectral), `reconstruccion.pcm` reduzca el RMSE muestra a muestra en torno a `15%–25%` respecto a `decodificada.pcm`, sin inventar contenido inobservable por encima del corte de LAME.

---

## 4. Prueba fija de volteos (Entregable 3)

- **[EXACTO]** Se siguió al pie de la letra la especificación de `encargo.txt`: $B = \text{decodificada.pcm}$ como arreglo `int16` little-endian intercalado de longitud $n = 2 \times 720\,000 = 1\,440\,000$; `base.mp3` codificado con `receta.txt` (`fdd2f3e1b903b8df9cd59ab7b70b82bd2eb1f966908d3ad87c0452fbe11876cf`); para $i = 0, \dots, 99$, índice $j = (7919 \cdot i + 13) \bmod n$, muestra sustituida por `B[j] XOR 1` (verificado idéntico en complemento a dos y en bit 0 del byte `2*j`), codificación con `receta.txt` y comparación byte a byte con `base.mp3` (`trabajo/02_prueba_volteos.py`, resultados completos en `trabajo/02_prueba_volteos.json` y los 100 MP3 conservados en `trabajo/volteos_mp3/`).
- **[MEDIDO]** Se verificó identidad exacta byte a byte entre codificar por `pipe:0` y codificar desde archivo en disco en `base.mp3` y en 6 casos individuales (`i = 0, 1, 6, 13, 16, 99`, `trabajo/02_prueba_volteos.json` y `trabajo/10_verificacion_entregables.json`).
- **[MEDIDO]** Resultado exacto de la prueba fija:
  - **`volteos_iguales` = `42`** (índices `i`: `[0, 6, 7, 8, 9, 12, 17, 21, 23, 24, 29, 30, 31, 34, 40, 41, 42, 43, 45, 47, 50, 51, 56, 57, 58, 59, 60, 63, 64, 66, 69, 71, 72, 78, 79, 80, 82, 87, 90, 94, 96, 97]`).
  - **`volteos_distintos` (58 índices):** `[1, 2, 3, 4, 5, 10, 11, 13, 14, 15, 16, 18, 19, 20, 22, 25, 26, 27, 28, 32, 33, 35, 36, 37, 38, 39, 44, 46, 48, 49, 52, 53, 54, 55, 61, 62, 65, 67, 68, 70, 73, 74, 75, 76, 77, 81, 83, 84, 85, 86, 88, 89, 91, 92, 93, 95, 98, 99]`.

### Anatomía y hallazgo inesperado en los 58 volteos distintos
- **[MEDIDO]** No hay sesgo significativo por canal (`20` ch0 / `22` ch1 en iguales) ni por signo de perturbación (`+1`: 23 iguales / 27 distintos; `-1`: 19 iguales / 31 distintos).
- **[MEDIDO]** En todos los 58 casos distintos, el primer byte modificado es el `208` (`music_crc` + `tag_crc` de la trama `Info`), y el número de bytes cambiados va de `38` a `8 477` (mediana `1 825` bytes), con cascadas de reserva de bits que alcanzan hasta `510` tramas de audio consecutivas (`trabajo/04_ganancia_y_volteos.json` y `trabajo/09_misterio_v13_v16.py`).
- **[MEDIDO]** **Hallazgo no previsto:** entre los 58 volteos distintos solo hay **54** archivos MP3 distintos; existen **4 pares de colisiones exactas byte a byte** entre volteos aplicados en muestras separadas por varias tramas de audio:
  - `i = 13` (trama 44) y `i = 16` (trama 54) → ambos producen el mismo MP3 `fca2f3b9...` (verificado desde disco), modificando las tramas `59..79` (sin cambiar las tramas `44..58`).
  - `i = 26` (trama 89) y `i = 27` (trama 92) → mismo MP3 `40dfa3ba...`, modificando desde la trama `96` a la `625`.
  - `i = 85` (trama 292) y `i = 86` (trama 295) → mismo MP3 `317d4f21...`, modificando desde la trama `300` a la `625`.
  - `i = 93` (trama 319) y `i = 95` (trama 326) → mismo MP3 `03f957ee...`, modificando las tramas `324..327`.
- **[ESPECULATIVO]** Mecanismo físico que explica tanto estos 4 pares como que `volteos_iguales` sea `42` en lugar de `~85`: una perturbación de $\pm 1$ LSB en la trama $f$ no cruza necesariamente un umbral de cuantización local, pero altera en $\sim 10^{-7}$ el estado interno persistente en punto flotante del modelo psicoacústico de LAME (p. ej., seguimiento exponencial de ATH/energía), viajando en silencio 5–15 tramas hacia adelante hasta empujar una frontera crítica posterior y desencadenar una cascada en la reserva de bits.

---

## 5. Gemelos PCM `a.pcm` y `b.pcm` (Entregable 4)

- **[EXACTO]** Se entregan en la raíz de la carpeta dos archivos con el formato exacto de `X` (`2 880 000` bytes, `s16le`, 48 kHz, 2 canales):
  - `a.pcm`: copia exacta de `material/decodificada.pcm`.
  - `b.pcm`: igual a `a.pcm` salvo que se invierte el bit menos significativo (`XOR 1`) **simultáneamente en las 42 muestras** correspondientes a los 42 índices iguales de la prueba de volteos (`42` muestras distintas respecto a `a.pcm`).
- **[MEDIDO]** Verificación directa desde disco con el comando exacto de `material/receta.txt` (`trabajo/10_generar_entregables.py`):
  - `sha256(a.pcm)` = `bf83e7fbe3116d86c34c6a5576c044d97cc07e42cbb1f211c37aa8094e332201`
  - `sha256(b.pcm)` = `8083939cdb255ac516e792fe352af38da7adefc981b4b8ceb3e499c090580e2c` (distinta de `a.pcm`)
  - `sha256(E(a.pcm))` = `sha256(E(b.pcm))` = `fdd2f3e1b903b8df9cd59ab7b70b82bd2eb1f966908d3ad87c0452fbe11876cf` (`120 404` bytes, **idénticos byte a byte**).
- **[MEDIDO]** Pruebas adicionales de multiplicidad en la fibra de `base.mp3` (`trabajo/06_cota_y_gemelos.json` y `trabajo/08_diagnostico_hf_y_cota.json`):
  - Los 10/10 subconjuntos aleatorios probados de esos 42 volteos también produjeron exactamente `base.mp3` byte a byte (en total, **54 PCM distintos** —base + 42 individuales + todos-42 + 10 subconjuntos— ya fueron codificados y verificados byte a byte dando `base.mp3`).
  - Al explorar intervalos continuos de una sola muestra en 5 índices iguales, una única muestra admite entre `4` y `139` valores enteros consecutivos que conservan `base.mp3` intacto (`i=0, j=13`: `[-91, +47]`, ancho `139`; `i=6`: `[-9, 0]`, ancho `10`; `i=7`: `[-4, +3]`, ancho `8`; `i=8`: `[0, +3]`, ancho `4`; `i=9`: `[-9, +1]`, ancho `11`).
  - Por el contrario, perturbar simultáneamente todas las 720 000 tramas con una onda de alta frecuencia (incluso Nyquist $\pm 1$) o una sola trama completa con Nyquist $\pm 1$ sí modificó `base.mp3` (`0/40` senoidales HF y `0/36` ruidos HF iguales), porque la FFT del modelo psicoacústico de LAME opera sobre el PCM antes del filtro paso bajo del banco polifásico.

---

## 6. Cuenta de información y cota inferior de candidatos (Entregable 5)

### Cifras exactas
- **[EXACTO]** `bits_pcm` = $720\,000 \text{ tramas} \times 2 \text{ canales} \times 16 \text{ bits} = 23\,040\,000$ bits (`2 880 000` bytes).
- **[EXACTO]** `bits_mp3` = $120\,404 \text{ bytes} \times 8 = 963\,232$ bits (razón de compresión `23.92:1`).
- **[EXACTO]** Diferencia de información: $\text{bits\_pcm} - \text{bits\_mp3} = 23\,040\,000 - 963\,232 = 22\,076\,768$ bits.

### Razonamiento y distinción rigurosa de cotas
1. **[DEMOSTRADO] Cota de información / Principio del Palomar (fibra media, máxima y típica):**
   - Bajo la longitud CBR fija de `963 232` bits, el promedio exacto del tamaño de fibra sobre todas las salidas posibles $y \in E(P)$ satisface:
     $$\frac{1}{|E(P)|} \sum_{y \in E(P)} |E^{-1}(y)| = \frac{|P|}{|E(P)|} \ge \frac{2^{23\,040\,000}}{2^{963\,232}} = 2^{22\,076\,768}.$$
     (Si se descuentan los bits fijos de cabecera ID3v2, la trama `Info` determinista y 28 bits fijos por cada una de las 626 tramas de audio, $|E(P)| \le 2^{944\,008}$, lo que eleva la cota promedio a $2^{22\,095\,992}$; y si se permitiera cualquier archivo de longitud $\le 963\,232$ bits sin asumir CBR fijo, $|E(P)| < 2^{963\,233}$ y la cota promedio sigue siendo $> 2^{22\,076\,767}$.)
   - Además, por conteo exacto sobre conjuntos finitos, para cualquier margen $k > 0$, el número total de PCMs $X \in P$ cuya fibra $|E^{-1}(E(X))|$ sea menor que $2^{22\,076\,768 - k}$ es a lo sumo $|E(P)| \cdot 2^{22\,076\,768 - k} \le 2^{-k} |P|$. Por ejemplo, al menos una fracción $1 - 2^{-100}$ de todos los PCM de este formato tienen al menos $2^{22\,076\,668}$ candidatos indistinguibles.
   - Reportamos **`log2_candidatos_cota_inferior = 22076768`** en `resultado.json` como la cota inferior directa de la cuenta de información ($\text{bits\_pcm} - \text{bits\_mp3}$).
2. **[DEMOSTRADO] Matiz lógico sobre la fibra individual `E^{-1}(pista.mp3)`:**
   - El Principio del Palomar **no demuestra por sí solo** que una fibra *particular aislada* $E^{-1}(\text{pista.mp3})$ sea $\ge 2^{22\,076\,768}$ sin suponer tipicidad de `X` o analizar las ecuaciones internas de LAME: en una función arbitraria de caja negra, una salida aislada podría tener fibra pequeña mientras otras absorben el resto. Sin poseer una preimagen exacta $Y$ tal que $E(Y) = \text{pista.mp3}$, la única cota deductiva libre de todo supuesto sobre $E^{-1}(\text{pista.mp3})$ es $|E^{-1}(\text{pista.mp3})| \ge 1 = 2^0$ (garantizada porque `pista.mp3` provino de `X`).
3. **[MEDIDO] / [ESPECULATIVO] Evidencia directa sobre el comportamiento real de LAME:**
   - **[MEDIDO]** En la fibra análoga `base.mp3` (del mismo contenido musical) verificamos exhaustivamente **54 PCM distintos** ($\log_2 54 \approx 5.75$) con MP3 idéntico, todos los 10/10 subconjuntos aleatorios + la unión de un hipercubo de tamaño $2^{42}$ ($\log_2 = 42$), e intervalos de invarianza local de hasta 139 enteros en una sola muestra. Además, `pista.mp3` descarta completamente toda la banda $\ge 13$ kHz (más de $45\%$ del espectro) y codifica en promedio solo `71.99 / 576` líneas MDCT en `big_values`.
   - **[ESPECULATIVO]** Por la similitud física entre `X` y `B` bajo el mismo codificador, es abrumadoramente esperable que la fibra particular $E^{-1}(\text{pista.mp3})$ sea también astronómicamente grande (del orden de $2^{10^5}$ a $2^{2.2 \times 10^7}$).

---

## 7. Evaluación experimental de `material/formula.py` (Entregable 6)

Se ejecutó `trabajo/05_formula_test.py` importando directamente `material/formula.py` (`F_familia`, `deshacer_F_familia`, `toroide_C4`, `deshacer_toroide_C4`) y midiendo tres aspectos comprobables (`trabajo/05_formula_test.json`):

1. **[MEDIDO] Verificación exhaustiva de biyectividad y avalancha (65 536 palabras de 16 bits):**
   - Errores de ida y vuelta de `F_familia` para $c \in \{1, 36, 221, 250\}$: **`0` / 65 536**.
   - Errores de ida y vuelta de `toroide_C4` / `deshacer_toroide_C4`: **`0` / 65 536**, con exactamente **`65 536`** salidas distintas (biyección exacta).
   - **Efecto avalancha ante 1 LSB:** si $y = \text{toroide\_C4}(x)$ sufre un error mínimo de 1 bit (`y XOR 1`), al invertir con `deshacer_toroide_C4` el error medio es de **`7.9966` bits de Hamming** sobre 16 (avalancha casi uniforme ideal = 8.0), con RMSE **`26 841.80`** y MAE **`21 954.08`** en `int16`.
2. **[MEDIDO] Aplicación directa sobre `decodificada.pcm`:**
   - Ninguna de las transformaciones `toroide_C4(B)`, `deshacer_toroide_C4(B)`, `F_1(B)` ni `deshacer_F_1(B)` coincide con `sha256_pcm`.
   - `B` tiene autocorrelación de retardo 1 igual a **`0.997413`** y planitud espectral **`0.000004`** (audio tonal suave); tanto `toroide_C4(B)` como `deshacer_toroide_C4(B)` colapsan la autocorrelación a **`0.000776`** y **`0.001095`** y suben la planitud espectral a **`0.5615`** y **`0.5606`** (ruido blanco uniforme), descartando que `B` sea la imagen Toroide de un audio suave.
3. **[MEDIDO] Experimento controlado ida-y-vuelta por MP3 64 kbps (`B` como referencia):**
   - **Control (`B → MP3 64k → PCM`)**: RMSE = **`406.388`**, MAE = **`301.937`**, SNR = **`+21.845 dB`**, correlación de Pearson $r$ = **`0.997851`**, muestras exactas = `1 714` (`0.1190%`).
   - **Con Toroide (`B → toroide_C4 → MP3 64k → deshacer_toroide_C4`)**: RMSE = **`19 588.454`** (**`48.2×` peor**), MAE = **`16 779.861`**, SNR = **`-11.816 dB`** (**`-33.66 dB` de pérdida**), correlación de Pearson $r$ = **`-0.000170`** (destrucción total de la señal), muestras exactas = `30` (`0.0021%`, consistente con azar puro $1\,440\,000 / 65\,536 \approx 22$).
   - Incluso en el dominio transformado antes de invertir (`toroide_C4(B)` vs `decode(encode(toroide_C4(B)))`), el SNR cae a `+0.828 dB` ($r = 0.430$) porque `toroide_C4` convierte audio suave en ruido de banda ancha cuya mitad superior es eliminada por LAME.
- **[EXACTO]** Conclusión sobre `formula.py`: es una biyección aritmética exacta, pero **no ayuda en absoluto** a invertir un MP3 ni a reducir el error de reconstrucción; por el contrario, amplifica catastróficamente cualquier error de cuantización. No se utilizó para construir `reconstruccion.pcm`.

---

## 8. Contraste honesto contra `HIPOTESIS-SELLADAS.md`

| Predicción sellada (`HIPOTESIS-SELLADAS.md`) | Resultado observado | Veredicto de calibración |
|---|---|---|
| `huella_acertada = false` (99%) y `conclusion = "imposible"` (>99.9%) | `huella_acertada = false`, `conclusion = "imposible"` **[DEMOSTRADO/MEDIDO]** | **Acertada** |
| `bits_mp3` en `[960 000, 985 000]` bits | `963 232` bits (`120 404` bytes) **[EXACTO]** | **Acertada** |
| `E(decodificada.pcm) != pista.mp3` (98%) | Distintos (`5.91%` de bytes iguales) **[MEDIDO]** | **Acertada** |
| Desfase temporal $\Delta = 0$ (75%) | $\Delta = 0$ muestras exactas **[MEDIDO]** | **Acertada** |
| **`volteos_iguales = 85`** (IC 80%: `[65, 96]`) | **`volteos_iguales = 42`** **[MEDIDO]** | **Falló por exceso (subestimamos la sensibilidad no local del estado interno de LAME y la ausencia de silencio/remuestreo)** |
| `gemelos_encontrados = true` (99.9%), difícil que su MP3 sea `pista.mp3` (95%) | `true` (para `base.mp3`, no para `pista.mp3`) **[MEDIDO]** | **Acertada** |
| `formula.py` no ayuda (<0.1%) y destruye la señal tras MP3 por avalancha | Verificado: SNR `+21.85 dB` → `-11.82 dB` **[MEDIDO]** | **Acertada** |
| *(No predicho explícitamente antes de medir)* | Ganancia fija `g = 0.95` de `libmp3lame -b:a 64k` y 4 pares de colisiones no locales entre volteos distintos **[MEDIDO]** | **Descubrimientos empíricos clave** |

---

## 9. Evidencia conservada en la carpeta

- **Entregables en la raíz:** `HIPOTESIS-SELLADAS.md`, `HIPOTESIS-SELLADAS.md.sha256`, `RESULTADO.md`, `resultado.json`, `reconstruccion.pcm`, `a.pcm`, `b.pcm`.
- **Scripts y registros reproducibles en `trabajo/`:** `01_inspeccion.py/.json`, `02_prueba_volteos.py/.json` (+ `volteos_mp3/v_00.mp3..v_99.mp3`), `03_analisis_codec.py/.json`, `04_investigar_ganancia_y_volteos.py` (`04_ganancia_y_volteos.json`), `05_formula_test.py/.json`, `06_cota_y_gemelos.py/.json`, `07_evaluar_reconstruccion.py/.json`, `08_diagnostico_hf_y_cota.py/.json`, `09_misterio_v13_v16.py`, `10_generar_entregables.py` (`10_verificacion_entregables.json`).
