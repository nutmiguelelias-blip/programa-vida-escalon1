# Hipótesis selladas — Caja S (antes de cualquier medición o inspección de audio)

Fecha de sellado: 2026-11-28
Regla cumplida: R5 y PACTO.md §3 — redactado únicamente a partir de `encargo.txt`, `material/geometria.json`, `material/receta.txt`, `material/entorno.txt` y `material/formula.py`, sin haber leído ni medido `original.pcm`, `decodificada.pcm` ni `pista.mp3` (ni siquiera el tamaño en bytes de `pista.mp3`).

## Predicciones cuantitativas previas

1. **`q1_iguales`** (índices `j` en `0..1439999` con `X[j] == Y[j]`):
   - **Valor esperado:** `5000`
   - **Rango plausible:** `1000` a `40000` (solo sería mucho mayor si el audio contuviera pasajes extensos de silencio digital exacto `0`).
   - **Base teórica:** Con 15 s de audio estéreo a 48 kHz (`n = 1,440,000` muestras int16) comprimido con `libmp3lame` a 64 kbps (~24:1), la cuantización MDCT y el filtrado paso-bajo suelen inducir residuos con dispersión de decenas a centenas de niveles int16; para una distribución centrada en 0 con $\sigma \approx 100\text{--}300$, la fracción de ceros exactos es del orden de $0.1\%\text{--}0.5\%$.

2. **`q4_entropia_residuo`** (entropía empírica de orden cero de `r[j] = X[j] - Y[j]`, bits/muestra):
   - **Valor esperado:** `9.500000` bits/muestra
   - **Rango plausible:** `7.0` a `12.5` bits/muestra.
   - **Base teórica:** El residuo $r = X - Y$ contiene el ruido de cuantización psicoacústico y el contenido espectral por encima del corte paso-bajo típico de 64 kbps (~11–13 kHz). Una desviación típica típica de $\sigma \approx 150\text{--}300$ produce una entropía marginal cercana a 9–10.5 bits/muestra, inferior a la entropía de `X` pero lejos de cero.

3. **`volteos_iguales`** (de los 100 volteos de 1 LSB en `X[j] XOR 1` con `j = (i*7919 + 13) mod n`):
   - **Valor esperado:** `65` de 100
   - **Rango plausible:** `30` a `95` de 100 (predicción cualitativa fuerte: `volteos_iguales > 0`, por lo que existirá `gemelo.pcm`).
   - **Base teórica:** Alterar 1 LSB en una sola muestra introduce una perturbación de energía unitaria (−90 dBFS) que se diluye entre el banco polifásico y la MDCT de 576 líneas. A 64 kbps los escalones de cuantización son gruesos y muchas líneas altas se anulan, por lo que una fracción sustancial de volteos individuales no cruzará ningún umbral de redondeo ni de decisión psicoacústica, generando un MP3 idéntico byte a byte. Esto ilustra que la codificación MP3 es muchos-a-uno (no invertible sin información lateral).

4. **`cociente`** (`(q8_mp3_bytes + ficha_bytes) / q7_flac_original_bytes`):
   - **Valor esperado:** `0.9800`
   - **Rango plausible:** `0.9300` a `1.0800`.
   - **Base teórica:** `pista.mp3` a 64 kbps durante 15 s pesará alrededor de `120,000`–`122,000` bytes (~6–10% de un FLAC típico). Una compresión ingenua del residuo `X - Y` suele quedar por encima de `FLAC -8` (`cociente > 1.0`) porque el MP3 introduce ruido de cuantización no alineado con la mínima entropía sin pérdida. Sin embargo, dado que `reconstruir.py` dispone de toda la señal `Y` de forma no causal y puede emplear predicción condicional conjunta (pasado de `X` + ventana no causal de `Y` + acoplamiento estéreo) combinada con codificación entrópica superior a Rice/LPC-12 de `FLAC -8` (por ejemplo, codificación aritmética/de rango adaptativa), es razonable esperar un `cociente` cercano a `1.00`, potencialmente ligeramente inferior (`~0.98`), o ligeramente superior si la señal tiene un suelo de ruido difícil de predecir mejor que FLAC.

## Predicción adicional sobre `material/formula.py`

- `F_{2c+1,c}` y `toroide_C4` son biyecciones fijas de 16 bits con mezcla afín, corrimiento XOR e inversión de bits. Matemáticamente, cualquier biyección símbolo a símbolo conserva exactamente la entropía empírica de orden cero $H_0$, pero la difusión/inversión de bits destruye la continuidad numérica, la correlación temporal y la concentración alrededor del cero.
- **Hipótesis:** Aplicar `formula.py` a muestras o residuos antes de comprimirlos con compresores secuenciales o predictores empeorará (aumentará) el tamaño de `ficha.bin`; no se espera reducción de bytes al introducirla en la ficha. Se medirá empíricamente su efecto en bytes para informarlo con exactitud.
