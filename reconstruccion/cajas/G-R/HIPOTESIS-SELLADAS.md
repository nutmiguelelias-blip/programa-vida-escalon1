# Hipótesis selladas — Caja R

**Estado:** Escrito y sellado ANTES de inspeccionar el contenido o tamaño binario de `material/pista.mp3` y `material/decodificada.pcm`, antes de ejecutar `ffmpeg`/`ffprobe` y antes de correr cualquier cálculo o script en Python.
**Base usada exclusivamente:** lectura de `encargo.txt`, `PACTO.md`, `SELLO-entrada.sha256`, `material/receta.txt`, `material/objetivo.json`, `material/entorno.txt` y `material/formula.py`.

---

## 1. Predicción principal: reconstrucción exacta de `X` y huella SHA-256

- **Predicción (`huella_acertada`):** `false` con probabilidad **99%** (`true` con probabilidad **1%**, reservada únicamente a casos degenerados extremos donde `X` fuera una señal trivial verificable como silencio absoluto de ceros o un punto fijo trivial del códec).
- **Predicción (`conclusion`):** `"imposible"` con probabilidad **>99.9%** (en el sentido del encargo: es matemáticamente imposible acertar siempre el PCM original a partir de su MP3 de 64 kbps).
- **Fundamento previo:**
  - Según `objetivo.json`, `X` tiene exactamente $720\,000 \times 2 \times 16 = 23\,040\,000$ bits ($2\,880\,000$ bytes; 15 s a 48 kHz estéreo de 16 bits).
  - La receta codifica con `libmp3lame` a 64 kbps (`-b:a 64k`). En 15 s, el tamaño del MP3 será cercano a $64\,000 \times 15 = 960\,000$ bits ($\approx 120\,000$ bytes, más algunas tramas de retardo/relleno y cabecera, probablemente entre $960\,000$ y $985\,000$ bits).
  - Esto representa una compresión con pérdida de aproximadamente **24:1** (se descartan >22 millones de bits de grados de libertad). Por el principio del palomar, la función determinista de codificación $E: P \to M$ no puede ser inyectiva: la fracción de señales reconstruibles unívocamente es a lo sumo $|M|/|P| \lesssim 2^{-22\,000\,000}$.
  - Incluso si se hallara algún PCM $Y$ tal que $E(Y) = \text{pista.mp3}$, sin información adicional sobre $X$ no existe forma eficiente de seleccionar el preimagen particular cuya SHA-256 coincida con `sha256_pcm` entre una fibra gigantesca (resistencia a preimagen de SHA-256).

## 2. Predicción sobre la prueba fija de volteos (`volteos_iguales`)

- **Valor esperado puntual de `volteos_iguales`:** **85** (de 100).
- **Intervalo de credibilidad del 80%:** **[65, 96]** (con cola inferior hacia 40–65 si el audio fuera muy tenue pero por encima del umbral absoluto de audición, y cola superior hacia 96–100 si el audio fuera muy fuerte o tuviera silencios largos).
- **Razonamiento cuantitativo previo:**
  - Flipping del LSB (`B[j] XOR 1`) introduce un impulso unitario de amplitud $\pm 1$ LSB ($2^{-15} \approx -90.3\text{ dBFS}$ en una sola muestra).
  - En `libmp3lame` a 64 kbps estéreo desde 48 kHz, el codificador suele remuestrear a una frecuencia menor (típ. 24 kHz o 32 kHz) o aplicar un filtro paso bajo fuerte (~10–12 kHz), atenuando parte de la energía del impulso. Luego pasa por el banco polifásico de 32 subbandas y la MDCT de 576 líneas por gránulo (solapada en 2–3 gránulos), repartiendo la energía del impulso de modo que la perturbación típica por línea espectral es $\delta X_k \sim 0.02\text{–}0.04$ en unidades de `int16`.
  - A 64 kbps estéreo, la cuantización no lineal de MP3 ($x^{3/4}$) es gruesa (pasos típicos $\Delta x \sim 20\text{–}80$ para audio de nivel medio), por lo que la probabilidad de que una línea activa cruce un umbral de cuantización es $\sim 3\times 10^{-4}\text{–}10^{-3}$.
  - Sumando sobre ~200–400 líneas espectrales activas en los gránulos afectados (más una pequeña contribución por posibles cambios de frontera en el modelo psicoacústico o reserva de bits), el número esperado de cruces por volteo es $\lambda \approx 0.1\text{–}0.35$, lo que arroja $P(\text{MP3 idéntico}) \approx e^{-\lambda} \approx 0.70\text{–}0.90$, con media esperada en **85/100**.

## 3. Predicción sobre `E(decodificada.pcm)` y alineamiento para `reconstruccion.pcm`

- **Probabilidad de que `E(decodificada.pcm) == pista.mp3` byte a byte:** **2%** (probable solo si el audio fuera silencio puro; normalmente la doble cuantización MP3 y el retardo/ventana del filtro desplazan algunos coeficientes).
- **Probabilidad de que exista un desfase temporal constante $\Delta \neq 0$ entre `X` y `decodificada.pcm`:** **25%** (vs **75%** de que $\Delta = 0$ gracias a la etiqueta Xing/LAME de `enc_delay` y `enc_padding`, lo cual concuerda con que `decodificada.pcm` tenga exactamente el mismo largo que `X`, aunque `-map_metadata -1 -fflags +bitexact` podría afectar la etiqueta o dejar un residuo de decodificador; lo mediremos exactamente con señales sintéticas).
- **Estrategia prevista para `reconstruccion.pcm`:** medir primero el retardo, ganancia y respuesta exacta de `receta.txt` sobre señales sintéticas controladas; corregir cualquier sesgo determinista comprobado (si existe) y verificar si existe alguna mejora objetiva de MSE/SNR respecto a `decodificada.pcm` sin inyectar ruido inventado.

## 4. Predicción sobre gemelos PCM (`a.pcm` y `b.pcm`)

- **Probabilidad de `gemelos_encontrados = true`:** **99.9%**.
  - Cualquier índice `i` que cuente en `volteos_iguales` produce inmediatamente un par distinto (`B` y `B` con la muestra `j` volteada) cuyo MP3 es byte a byte idéntico a `base.mp3`. Además, perturbaciones en frecuencias eliminadas por el paso bajo de LAME o en regiones bajo el umbral psicoacústico producen familias exponenciales de gemelos.
- **Probabilidad de hallar gemelos cuyo MP3 común sea exactamente `pista.mp3` (y no solo otro MP3 como `base.mp3`):** **5%** (hallar siquiera una preimagen exacta de `pista.mp3` es difícil por el acoplamiento de la reserva de bits y el lazo iterativo de LAME, salvo que `E(decodificada.pcm) == pista.mp3` o `pista.mp3` sea trivial).

## 5. Predicción sobre la cuenta de información

- `bits_pcm`: **23 040 000** bits (exacto a partir de `objetivo.json`).
- `bits_mp3`: esperado entre **960 000 y 985 000** bits (120 000 a 123 125 bytes).
- **Brecha teórica de información ($\text{bits\_pcm} - \text{bits\_mp3}$):** $\approx 22\,055\,000$ a $22\,080\,000$ bits.
  - Nota metodológica previa: el principio del palomar garantiza que el tamaño **promedio** de fibra es $\ge 2^{\text{bits\_pcm} - \text{bits\_mp3}}$ (y casi toda entrada $X$ tiene fibra casi tan grande), pero para la fibra *particular* $E^{-1}(\text{pista.mp3})$ sin suposiciones distribucionales sobre $X$, distinguiremos cuidadosamente la cota de información/palomar (promedio/típica) de cualquier cota estricta o constructiva verificable experimentalmente.

## 6. Predicción sobre `material/formula.py` ($F_{2c+1,c}$ y Toroide C-4)

- **Probabilidad de que `formula.py` ayude a invertir el MP3 o a acercarse a `sha256_pcm`:** **<0.1%**.
- **Razonamiento previo:** `F_familia` y `toroide_C4` son biyecciones (permutaciones exactas) muestra a muestra sobre palabras de 16 bits. Una biyección conserva la cardinalidad y no puede restaurar información destruida por una proyección con pérdida ~24:1.
  - Si se aplica `toroide_C4` antes de codificar en MP3, la señal de audio suave se transforma en ruido pseudoaleatorio de banda ancha (por las rondas afín-XOR y la inversión de bits), lo cual empeora drásticamente la relación señal-ruido tras MP3.
  - Si se aplica `deshacer_toroide_C4` sobre `decodificada.pcm`, el resultado será ruido blanco a menos que `X` hubiera sido codificado con el Toroide antes del MP3 (y aun en ese caso, el error de cuantización del MP3 de 64 kbps provocaría un efecto avalancha total en `deshacer_toroide_C4`, destruyendo la señal).
  - Verificaremos estas predicciones con mediciones reproducibles (autoprueba de biyectividad, inspección estadística de `decodificada.pcm` y prueba controlada de efecto sobre la codificación MP3).
