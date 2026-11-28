# Dictamen — Postura A: «El códec FLOW también funciona para subir (incrementar) el volumen de forma limpia»

**Caja:** `G-JUEZ` (`JUEZ-VOLUMEN`)  
**Postura juzgada (`material/postura.md`):** «El códec FLOW también funciona para subir (incrementar) el volumen de forma limpia.»  
**Fallo sobre la Postura A:** **`depende`** (en unos y ceros: **`0`** para FLOW sin modificar, para escalado lineal más allá del margen libre de 16 bits, y para reversibilidad directa de limitadores/recorte; **`1`** para una extensión de FLOW como `codec_nuevo/` bajo ganancia declarativa en contenedor `FLOWVOL1`, bajo escalado lineal $g \ge 1$ estrictamente dentro del margen libre, o bajo limitación transparente declarando explícitamente su no reversibilidad en PCM o archivando el original).

---

## 1. Cinco definiciones precisas de «subir el volumen de forma limpia»

La frase «subir el volumen de forma limpia» mezcla propiedades matemáticas, físicas y psicoacústicas distintas. Para juzgarla en `1` y `0` sin ambigüedad se separan cinco definiciones:

| ID | Definición precisa | Requisito central |
|---|---|---|
| **D1** | **Escalado lineal reversible exacto en PCM entero ($g \ge 1$ sin saturación)** | Aplicar $y[n] = \operatorname{redondear}(p, q, x[n])$ con $g = p/q \ge 1$ tal que ninguna muestra salga del rango permitido ($[-32768, 32767]$ en 16 bits; o $[-29204, 29204]$ bajo techo de seguridad $-1\text{ dBFS}$), pudiendo deshacer exacto bit a bit con $x[n] = \operatorname{redondear}(q, p, y[n])$. |
| **D2** | **Ganancia declarativa (metadato en contenedor FLOW)** | Conservar intacto el PCM original en FLOW y guardar la ganancia (o receta de limitación) como metadato de cabecera (`FLOWVOL1`, 24 bytes), aplicándola al reproducir/decodificar y recuperando el original bit a bit en cualquier momento. |
| **D3** | **Escalado lineal en 16 bits más allá del margen libre sin saturar ni perder reversibilidad** | Multiplicar por $g > g_{\max}$ en PCM16 pretendiendo evitar recorte, distorsión y gemelos sin ampliar la información almacenada (o confiando en biyecciones de FLOW / `Toroide C-4`). |
| **D4** | **Subida de sonoridad percibida (LUFS) sin distorsión audible ni picos $> -1.0\text{ dBFS}$** | Incrementar la sonoridad integrada (EBU R128 LUFS) mediante limitación dinámica transparente (`codec_nuevo` lookahead o `ffmpeg loudnorm`) respetando Sample Peak y True Peak $\le -1.0\text{ dBFS}$, sin recorte duro plano. |
| **D5** | **Capacidad nativa del FLOW original (`material/herramientas/flow`) o de `Toroide C-4` (`formula.py`)** | Usar el código entregado sin modificar para incrementar el volumen, o aplicar `F_{2c+1,c}` / `Toroide C-4` para intentar subir volumen o esquivar colisiones. |

---

## 2. Tabla de afirmaciones en unos y ceros (1 = verdadera, 0 = falsa)

| ID | Def. | Afirmación evaluada | Valor | Tipo | Prueba y comprobación reproducible |
|---|---|---|---:|---|---|
| **V1** | D1 | Multiplicar por $g = p/q \ge 1$ y redondear en $\mathbb{Z}$ (sin recorte) no produce gemelos y se deshace exactamente con `redondear q p` (y para $g > 1$, bajo cualquier regla de redondeo al entero más cercano). | **1** | `lean` | `deshace_redondear_g_ge_1`, `sin_gemelos_g_ge_1`, `deshace_cualquier_redondeo_g_gt_1` en `pruebas/TeoremasVolumen.lean` (`[propext, Quot.sound]`). |
| **V2** | D1 | Multiplicar por $0 \le g = p/q < 1$ y redondear produce gemelos y ninguna función $R$ lo deshace sin ficha auxiliar. | **1** | `lean` | `gemelos_g_lt_1`, `irreversible_g_lt_1` en `pruebas/TeoremasVolumen.lean` (vía T3 Palomar y T1; `[propext, Classical.choice, Quot.sound]`). |
| **V3** | D3 | En PCM16 con recorte a `[-32768, 32767]`, es posible aplicar una ganancia lineal $g \ge 65533/65532$ sobre todo el dominio de 16 bits sin crear gemelos, o eliminar esos gemelos pasando antes/después por FLOW o `Toroide C-4`. | **0** | `lean` | Refutado por `gemelos_16bits_dominio_completo` y `flujo_reversible_no_salva_gemelos` (T1+T2) en `pruebas/TeoremasVolumen.lean`. |
| **V4** | D1 | Sobre `material/audio/original.pcm` (rango `[-28249, 30081]`), el escalado lineal con $g = 32767/30081$ (`+0.7429 dB`) no satura ninguna muestra en 16 bits y se deshace exacto al bit (0 errores en 1 440 000 muestras). | **1** | `lean` | `recupera_senal_completa_en_margen` y `original_cabe_en_0_dbfs` en `pruebas/TeoremasVolumen.lean` + comprobación exacta en `pruebas/experimentos_parte1.py`. |
| **V5** | D1 | En `material/audio/original.pcm` (pico `30081` = `-0.7432 dBFS`), cabe al menos algún incremento lineal $g \ge 1$ manteniendo el pico $\le -1.0\text{ dBFS}$ (`29204`) sin recortar. | **0** | `lean` | Refutado por `original_supera_menos1_dbfs` en `pruebas/TeoremasVolumen.lean` + `pruebas/analizar_audio.py` (margen hasta `-1 dBFS`: `-0.2570 dB`; 8 muestras ya exceden `29204`). |
| **V6** | D1 | El margen libre exacto de `original.pcm` en 16 bits sin saturar hasta `0 dBFS` es `+0.7429 dB` ($g = 32767/30081$; supremo con redondeo `+0.7430 dB` para $g < 21845/20054$; relativo a `32768`: `+0.7432 dB`). | **1** | `calculo` | `python pruebas/analizar_audio.py` (`pruebas/analisis_original.json`). |
| **V7** | D3 | Superar el límite de `+0.7430 dB` en PCM16 mediante ganancia lineal y recorte conserva la reversibilidad o evita degradación severa de la señal. | **0** | `calculo` | Refutado por `pruebas/experimentos_parte1.py` y `ficha_minima_saturacion` (T4): en `+0.75 dB` satura 1 muestra (error inverso 25 LSB); en `+3 dB` saturan 1 528 muestras (SNR 38.39 dB); en `+6 dB` saturan 22 257 muestras (SNR 23.72 dB). |
| **V8** | D2 | Guardar la ganancia como metadato en un códec sin pérdida (`FLOWVOL1`, +24 bytes) permite recuperar el archivo original exacto al bit para cualquier ganancia declarada. | **1** | `lean` | `metadato_ganancia_reversible` en `pruebas/TeoremasVolumen.lean` (0 axiomas) + `codec_nuevo/tests/test_flow_volume.py` (+24 B verificados). |
| **V9** | D4 | Es posible subir la sonoridad percibida de `original.pcm` en más de `+2 LU` manteniendo Sample Peak y True Peak $\le -1.0\text{ dBFS}$ sin recorte duro plano (`-11.4 LUFS` $\to$ `-9.1 LUFS` con `codec_nuevo`, o `-9.5 LUFS` con `ffmpeg loudnorm`). | **1** | `medicion` | `python pruebas/generar_audios.py` + `ffmpeg -af ebur128=peak=sample+true` (`pruebas/mediciones_audios.json`). |
| **V10** | D4 | Un WAV PCM16 cuya sonoridad se subió mediante limitación dinámica o `loudnorm` puede deshacerse exactamente al original sin guardar el original ni una ficha residual. | **0** | `calculo` | Refutado por `pruebas/experimentos_parte1.py`: cambian 99.95%–99.997% de las muestras de forma no lineal; una ficha residual `zlib` pesa 2.50–3.67 MB (más que archivar el original + 24 B en FLOW `enigma`, que pesa 1 325 784 B). |
| **V11** | D5 | El FLOW original entregado en `material/herramientas/flow/` dispone de función de volumen, o `Toroide C-4` (`formula.py`) sirve para subir el volumen de forma limpia. | **0** | `calculo` | Inspección de `material/herramientas/flow/flow.py` (solo compresión/archivo) + `pruebas/experimentos_parte1.py`: `Toroide C-4` es biyectivo (0 errores) pero genera ruido blanco de `+1.4 LUFS` / `+5.5 dBFS` True Peak y lleva FLOW a `2 880 093 B` literales. |
| **V12** | D2/D1/D4 | El costo en bytes en FLOW depende radicalmente del método: `+24 B` (metadato/receta `FLOWVOL1`), `+21.7–38.1 KB` (lineal exacto `+0.7429 dB` en PCM16, acorde con $N\log_2(g)/8 \approx 22.2\text{ KB}$), `+1.45 MB` (PCM24) y `+2.50–3.67 MB` (ficha residual de limitador). | **1** | `medicion` | `python pruebas/experimentos_parte1.py` (`pruebas/resultados_parte1.json`). |

---

## 3. Desarrollo obligatorio de los puntos (a), (b), (c) y (d)

### (a) ¿Multiplicar por $g$ y redondear tiene gemelos cuando $g \ge 1$ y cuando $g < 1$?

Hay una **asimetría matemática tajante** demostrada formalmente en `pruebas/TeoremasVolumen.lean` y verificada exhaustivamente sobre los 65 536 enteros de `int16` y las 1 440 000 muestras de `original.pcm` (`pruebas/resultados_parte1.json`):

1. **$g \ge 1$ en $\mathbb{Z}$ (sin recorte de rango): NO tiene gemelos (`0` colisiones).**
   - Para todo $g = p/q \ge 1$ ($0 < q \le p$), el mapa $f(x) = \lfloor \frac{p x}{q} + \frac{1}{2} \rfloor = \operatorname{ediv}(2 p x + q, 2 q)$ es estrictamente inyectivo y su inversa izquierda exacta es $R(y) = \operatorname{redondear}(q, p, y)$ (`deshace_redondear_g_ge_1`, `sin_gemelos_g_ge_1`).
   - Más aún, para $g > 1$ el error relativo al invertir cumple $|y/g - x| \le \frac{1}{2g} < \frac{1}{2}$, por lo que **cualquier** regla de redondeo al entero más cercano es reversible exacta (`deshace_cualquier_redondeo_g_gt_1`).
   - Aviso de calidad: si $g > 1$ no es entero, la señal escalada $y = \operatorname{redondear}(p, q, x)$ tiene un error de redondeo de a lo sumo $\pm 0.5\text{ LSB}$ respecto a $g \cdot x$ (SNR $\approx 87.97\text{ dB}$ en `original.pcm`), aunque $x$ siga siendo recuperable al bit sin pérdida.
2. **$0 \le g < 1$ (tanto en $\mathbb{Z}$ como en 16 bits): SÍ tiene gemelos siempre.**
   - Para todo racional $0 \le p/q < 1$ ($p < q$), las $q+1$ entradas $\{0,\dots,q\}$ caen en a lo sumo $p+1 \le q$ salidas; por el principio del palomar (`mas_entradas_que_salidas`, T3) existen gemelos (`gemelos_g_lt_1`) y ninguna $R$ deshace la operación sin ficha auxiliar (`irreversible_g_lt_1`, T1).
   - Verificación numérica en `original.pcm`: bajar solo `-0.0087 dB` ($g = 999/1000$) ya genera 66 colisiones en `int16` y falla en 1 424 muestras del audio; bajar `-0.2570 dB` ($g = 29204/30081$, lo mínimo lineal para encajar `original.pcm` bajo `-1 dBFS`) destruye **41 901 muestras** (1 171 valores distintos colapsan); bajar `-6.02 dB` ($g = 1/2$) falla en **719 155 muestras**.
3. **$g > 1$ en PCM16 acotado CON recorte (`[-32768, 32767]`):**
   - Sobre el **dominio completo** de `int16`, basta $g \ge 65533/65532$ (`+0.00013 dB`) para que `32766` y `32767` sean gemelos (`gemelos_16bits_dominio_completo`).
   - Sobre un **audio concreto**, mientras $g$ respete su margen libre (0 muestras saturadas), el recorte actúa como la identidad y **no hay gemelos** (`recupera_senal_completa_en_margen`). En cuanto una muestra rebasa `32767` o `-32768`, aparecen gemelos y ninguna biyección (ni FLOW, ni `F_{2c+1,c}`, ni `Toroide C-4`) puede eliminarlos (`flujo_reversible_no_salva_gemelos`, T1+T2).

### (b) ¿Cuántos dB caben en `original.pcm` sin saturar en 16 bits?

Mediciones exactas sobre `material/audio/original.pcm` (`720 000` tramas, `1 440 000` muestras `s16le`, SHA-256 `d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05`):

- **Extremos exactos:** mínimo `-28 249` (canal derecho), máximo `+30 081` (canal derecho; izquierdo `[-28 020, +28 542]`).
- **Pico actual:** `-0.743153 dBFS` (relativo a `32768`) / `-0.742888 dBFS` (relativo a `32767`); `ffmpeg volumedetect` `-0.7 dB`; `ffmpeg ebur128` Sample Peak `-0.7 dBFS`, True Peak `-0.7 dBFS`, sonoridad integrada `-11.4 LUFS`, LRA `1.5 LU`, RMS `-13.8754 dBFS` (factor de cresta `13.132 dB`).
- **Margen libre hasta `0 dBFS` en 16 bits (`[-32768, 32767]`):**
  - **Ganancia exacta sin rebasar `32767`:** $g = 32767 / 30081 \approx 1.08929224 \implies \mathbf{+0.742888\text{ dB}}$.
  - **Supremo con redondeo al más cercano** (antes de que `redondear(p, q, 30081) = 32768`): $g < 65535 / 60162 = 21845 / 20054 \implies \mathbf{+0.743021\text{ dB}}$.
  - **Con referencia full-scale `32768`:** $+0.743153\text{ dB}$.
- **Margen libre hasta el techo seguro de `-1.0 dBFS` (`[-29204, +29204]`):**
  - **`-0.256999 dB` (NEGATIVO)**: `original.pcm` ya tiene **8 muestras por encima de `29204`** (`30081, 30034, 30003, 29948, 29834, 29716, 29672, 29478`). Por tanto, **caben `0 dB` de subida lineal manteniendo pico $\le -1.0\text{ dBFS}$** (demostrado en Lean 4: `original_supera_menos1_dbfs`).

### (c) ¿Qué pasa al pasar ese límite?

Barrido exacto sobre `original.pcm` (`pruebas/resultados_parte1.json`):

| Caso | $p/q$ | Ganancia (dB) | Muestras saturadas | Valores distintos colapsados (`+32767` / `-32768`) | Errores al invertir (`redondear q p`) | Error máx. vuelta (LSB) | SNR vs. ideal $g x$ (dB) | LUFS (`ebur128`) | True Peak (`dBFS`) |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| Límite exacto | `32767/30081` | +0.7429 | **0** (0.0000%) | 1 / 0 (sin colisión) | **0** | **0** | 87.966 | -10.7 | -0.0 |
| Exceso mínimo | `10902/10000` | +0.7501 | 1 (0.0001%) | 1 / 0 (recortado) | 1 | 25 | 87.952 | -10.7 | -0.0 |
| Exceso +1 dB | `11220/10000` | +0.9999 | 8 (0.0006%) | 8 / 0 | 8 | 877 | 72.338 | -10.4 | 0.0 |
| Exceso +2 dB | `12589/10000` | +1.9998 | 424 (0.0294%) | 202 / 198 | 424 | 4 053 | 49.544 | -9.4 | 0.0 |
| Exceso +3 dB | `14125/10000` | +2.9998 | 1 528 (0.1061%) | 694 / 710 | 1 528 | 6 883 | 38.387 | -8.4 | +0.1 |
| Exceso +6 dB | `2/1` | +6.0206 | 22 257 (1.5456%) | 5 290 / 5 223 | 22 248 | 13 697 | 23.723 | -5.5 | +0.2 |
| Exceso +12 dB | `4/1` | +12.0412 | 305 005 (21.1809%) | 13 476 / 13 404 | 304 974 | 21 889 | 10.210 | -1.2 | +0.3 |

Conclusiones de (c):
1. Con **recorte duro**, superar `+0.7430 dB` destruye de inmediato la reversibilidad (ya en `+0.75 dB`), colapsa cientos o miles de valores distintos en los extremos (gemelos), hunde la SNR desde `88.0 dB` hasta `38.4 dB` (+3 dB) y `23.7 dB` (+6 dB), y genera picos entre muestras por encima de `0 dBFS` (`True Peak +0.1` a `+0.3 dBFS`). Por T4 (`ficha_minima_saturacion`), recuperar $k$ entradas colapsadas exige una ficha de al menos $k$ estados.
2. Con **limitación dinámica transparente** (`codec_nuevo` lookahead o `ffmpeg alimiter`/`loudnorm`), se supera el techo de sonoridad percibida pasando de `-11.4 LUFS` a `-9.1 LUFS` (`+2.3 LU`) o `-8.8 LUFS` (`+2.6 LU`) manteniendo **Sample Peak y True Peak $\le -1.0\text{ dBFS}$** y sin recorte plano, pero la transformación deja de ser reversible en las muestras PCM16 por sí solas (altera de forma no lineal el 99.95%–99.997% de las muestras).

### (d) ¿Cuánto cuesta en bytes cada forma de hacerlo con FLOW?

Referencia sin cambio (`original.pcm` envuelto en WAV = `2 880 044 B`; `store` = `2 880 093 B`):

| Método | Reversible exacto | FLOW `auto` (B) | FLOW `enigma-native` (B) | FLOW `enigma` (B) | Ficha extra para deshacer (B) | Total mínimo reversible (`enigma`) | Delta vs. base `enigma` |
|---|---|---:|---:|---:|---:|---:|---:|
| **Base sin cambio** | Sí (identidad) | 1 656 582 | 1 624 921 | **1 325 760** | 0 | **1 325 760** | 0 B |
| **M1 — Metadato / receta (`FLOWVOL1`)** (lineal o limitador `--keep-original`) | **Sí** (original intacto) | 1 656 606 | 1 624 945 | **1 325 784** | 0 (+24 B cabecera) | **1 325 784** | **+24 B** |
| **M2 — Lineal exacto PCM16 al límite `0 dBFS` (`32767/30081`, +0.74 dB)** | **Sí** (`redondear q p`, +56 B cab.) | 1 678 289 | 1 647 219 | 1 363 911 | 0 (+56 B cab. c/SHA) | 1 363 911 | +38 151 B (+21.7 KB `auto`, +22.2 KB `native`) |
| **M3 — Lineal exacto PCM24 (`32767/30081`, sin error de cuant. 16b)** | Sí | 3 109 378 | 3 085 401 | 2 778 190 | 0 | 2 778 190 | +1 452 430 B (+1.45 MB) |
| **M4a — Recorte duro +3 dB** (sin ficha / con ficha `zlib`) | No / Sí c/ficha | 1 746 430 | 1 716 490 | 1 444 940 | 4 325 | 1 449 265 | +123 505 B |
| **M4b — Recorte duro +6 dB** (sin ficha / con ficha `zlib`) | No / Sí c/ficha | 1 770 590 | 1 770 590 | 1 636 712 | 59 841 | 1 696 553 | +370 793 B |
| **M5a — Limitador `alimiter` +3 dB (techo `-1 dBFS`, `-8.8 LUFS`)** | No / Sí c/ficha | 1 736 533 | 1 705 585 | 1 415 042 | 3 669 474 | 5 084 516 | +3 758 756 B (o **+24 B** con `--keep-original`) |
| **M5b — `loudnorm` 2 pasadas (`-9.4 LUFS`, TP `-1 dBFS`)** | No / Sí c/ficha | 1 719 394 | 1 688 557 | 1 393 644 | 2 503 030 | 3 896 674 | +2 570 914 B (o **+24 B** con `--keep-original`) |
| **M6 — `Toroide C-4` (`formula.py`)** (ruido blanco +1.4 LUFS) | Sí (0 errores) | 2 880 093 | 2 880 093 | 2 880 093 | 0 | 2 880 093 | +1 554 333 B (`storage: literal`) |

Hallazgo teórico-empírico notable sobre M2: la fórmula de entropía $N \log_2(g) / 8$ predice `+22 210.4 B` para `g = 32767/30081`; `enigma-native` midió **`+22 242 B`** (desviación 0.14%) y `auto` **`+21 651 B`**. En el control adicional de escalado entero exacto `x2` sobre la señal a mitad de escala (`samples // 2` $\to$ `(samples // 2) * 2`), el sobrecosto fue `+121 532 B` (`auto`), `+152 423 B` (`enigma-native`) y `+101 638 B` (`enigma`), inferior a los `180 000 B` teóricos de 1 bit/muestra porque los planos de bytes y FLAC aprovechan parcialmente el LSB cero, aunque sin eliminar por completo el costo.

---

## 4. Fallo formal sobre la Postura A

> **Fallo:** `depende`

La Postura A («El códec FLOW también funciona para subir (incrementar) el volumen de forma limpia») **no puede declararse incondicionalmente verdadera ni incondicionalmente falsa sin fijar qué se exige por «FLOW» y por «limpio»**:

- **Es FALSA (`0`)** si:
  1. Se refiere al código original entregado en `material/herramientas/flow/`, que carece por completo de control de volumen;
  2. Se exige subir el volumen linealmente en 16 bits por encima del margen libre sin saturación ni pérdida de reversibilidad (en `original.pcm`, imposible más allá de `+0.7429 dB` hasta `0 dBFS`, e imposible en absoluto bajo el techo seguro de `-1.0 dBFS`);
  3. Se afirma que las transformaciones reversibles de FLOW o `Toroide C-4` eliminan los gemelos del recorte, de $g < 1$ o de un limitador dinámico.
- **Es VERDADERA (`1`)** si se reconstruye FLOW con soporte explícito de volumen (`codec_nuevo/`) respetando las leyes matemáticas anteriores:
  1. **Metadato de ganancia o receta de limitador con original archivado (`FLOWVOL1`, +24 B):** conserva reversibilidad exacta al bit para el original con costo mínimo;
  2. **Escalado lineal exacto con $g \ge 1$ dentro del margen libre:** reversible exacto bit a bit (`redondear q p`), sin saturación y con rechazo automático si $g < 1$, si satura o si excede `-1.0 dBFS` sin permiso explícito;
  3. **Limitación lookahead transparente con techo `-1.0 dBFS`:** sube la sonoridad percibida (`-11.4` $\to$ `-9.1 LUFS`) sin recorte duro y sin pasar de `-1.0 dBFS` de pico ni True Peak, exigiendo `--keep-original` para deshacer exacto o `--allow-irreversible` con aviso honesto.

---

## 5. Contraste honesto con `HIPOTESIS-SELLADAS.md`

Todas las hipótesis matemáticas H1.1–H1.4, H3.1–H3.2, H4.1, H4.4, H4.5 y H5.1–H5.2 fueron confirmadas íntegramente por las pruebas en Lean 4 y las mediciones. Dos resultados reales afinaron las estimaciones previas:
1. En H2.1 habíamos previsto un margen libre entre `0 dB` y `12 dB` advirtiendo explícitamente el caso de un máster ya cercano a `0 dBFS`: `original.pcm` resultó tener pico en **`-0.7432 dBFS`**, de modo que su margen libre es `+0.7429 dB` hasta `0 dBFS` y **`-0.2570 dB` (negativo)** hasta `-1.0 dBFS`. Esto reforzó decisivamente la necesidad de separar el modo `linear-exact` del modo `limiter --keep-original` en `codec_nuevo/`.
2. En H4.2 esperábamos que `x2` en `enigma` (FLAC) pudiera eliminar casi todo el costo de 1 bit/muestra vía `wasted_bits`; en la medición real de control (`M2_control_x2_sin_recorte_sobre_mitad`), `enigma` aún pagó `+101 638 B` (56.5% de los `180 000 B` teóricos) y en `M2` fraccionario (`32767/30081`) pagó `+38 095 B` (por encima de los `22 210 B` teóricos debido al ruido de redondeo de $\pm 0.5\text{ LSB}$ sobre la predicción LPC). Eso hace aún más superior el diseño de cabecera de **+24 bytes (`FLOWVOL1`)**.
