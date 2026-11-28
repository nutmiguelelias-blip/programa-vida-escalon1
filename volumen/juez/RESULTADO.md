# Resultado final — Caja G-JUEZ (`JUEZ-VOLUMEN`)

**Encargo:** Juzgar la Postura A («El códec FLOW también funciona para subir (incrementar) el volumen de forma limpia») en unos y ceros, reconstruir el códec en `codec_nuevo/` conforme al fallo y entregar audios de escucha medidos en `audios/`.  
**Fallo sobre Postura A:** **`depende`** (detallado en `DICTAMEN.md` y `resultado.json`).  
**Sellado de hipótesis previo:** `HIPOTESIS-SELLADAS.md` (`SHA-256`: `71a2aa129e9556f19ba3bebf37e6b97ae6af5292e3b12c12c7713155386afa5b`, intacto en `HIPOTESIS-SELLADAS.md.sha256`).

---

## 1. Resumen epistémico (`DEMOSTRADO` / `EXACTO` / `MEDIDO` / `ESPECULATIVO`)

### `DEMOSTRADO` (Lean 4.36.0 — `pruebas/TeoremasVolumen.lean`, 0 `sorry`, solo `[propext, Classical.choice, Quot.sound]`)
- **V1 (`1`) — $g \ge 1$ sin recorte no tiene gemelos y es reversible exacto:** Para todo $g = p/q \ge 1$ ($0 < q \le p$), `redondear p q x = Int.ediv (2*p*x + q) (2*q)` tiene inversa izquierda exacta `redondear q p` (`deshace_redondear_g_ge_1`, `sin_gemelos_g_ge_1`). Para $g > 1$, la misma inversa deshace **cualquier** regla de redondeo al entero más cercano (`deshace_cualquier_redondeo_g_gt_1`).
- **V2 (`1`) — $0 \le g < 1$ siempre tiene gemelos y es irreversible:** Para todo $0 \le p/q < 1$ ($p < q$), el principio del palomar (T3) garantiza gemelos en `{0, ..., q}` (`gemelos_g_lt_1`) y T1 demuestra que ninguna función `R` lo deshace sin ficha (`irreversible_g_lt_1`).
- **V3 (`0`) — Recorte en 16 bits crea gemelos que ninguna biyección elimina:** Sobre el dominio completo de 16 bits `[-32768, 32767]`, toda ganancia $g \ge 65533/65532$ (`+0.00013 dB`) colapsa `32766` y `32767` en el techo (`gemelos_16bits_dominio_completo`). Por T1+T2 (`flujo_reversible_no_salva_gemelos`), interponer FLOW, lifting/bandas, `F_{2c+1,c}` o `Toroide C-4` antes o después no elimina esos gemelos.
- **V4 (`1`) — Dentro del margen libre con $g \ge 1$, `recortar ∘ redondear` es reversible exacto:** Demostrado para toda señal de $N$ muestras (`recupera_senal_completa_en_margen`) e instanciado en `original.pcm` (`[-28249, 30081]`) con $g = 32767/30081$ (`original_cabe_en_0_dbfs`).
- **V5 (`0`) — `original.pcm` no admite ninguna ganancia lineal $g \ge 1$ bajo `-1.0 dBFS`:** Como la muestra pico `30081 > 29204`, toda $g \ge 1$ deja `redondear p q 30081 > 29204` (`original_supera_menos1_dbfs`).
- **V8 (`1`) — Metadato de ganancia en códec sin pérdida es siempre reversible:** `metadato_ganancia_reversible` (0 axiomas).
- **Cota de ficha en saturación:** Si $k$ valores distintos colapsan al mismo valor recortado, cualquier ficha de recuperación exige al menos $k$ estados (`ficha_minima_saturacion`, vía T4).

### `EXACTO` (cálculo entero reproducible — `pruebas/analizar_audio.py`, `pruebas/experimentos_parte1.py`)
- **V6 (`1`) — Margen libre de `material/audio/original.pcm`:**
  - Geometría verificada: `720 000` tramas, `1 440 000` muestras `s16le`, `2 880 000 B`, SHA-256 `d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05`.
  - Extremos exactos: mínimo `-28 249`, máximo `+30 081` (pico `-0.743153 dBFS` rel. `32768`).
  - **Margen hasta `0 dBFS` en 16 bits:** **`+0.742888 dB`** ($g = 32767/30081$; supremo con redondeo `+0.743021 dB`, rel. `32768` `+0.743153 dB`).
  - **Margen hasta `-1.0 dBFS` (`±29 204`):** **`-0.256999 dB`** (negativo; 8 muestras ya exceden `29 204`).
- **V7 (`0`) — Efecto de cruzar `+0.7430 dB` con recorte duro:**
  - `+0.7429 dB` (`32767/30081`): `0` muestras saturadas, `0` errores de vuelta, SNR vs. $g x$ `87.966 dB` (piso de redondeo $\pm 0.5\text{ LSB}$).
  - `+0.7501 dB`: `1` muestra saturada, error de vuelta `25 LSB`.
  - `+1.0 dB`: `8` saturadas (8 valores colapsados), error máx. `877 LSB`, SNR `72.338 dB`.
  - `+3.0 dB`: `1 528` saturadas (`694`/`710` valores colapsados), error máx. `6 883 LSB`, SNR `38.387 dB`, True Peak `+0.1 dBFS`.
  - `+6.02 dB` ($g=2$): `22 257` saturadas (`1.55%`), error máx. `13 697 LSB`, SNR `23.723 dB`, True Peak `+0.2 dBFS`.
  - `+12.04 dB` ($g=4$): `305 005` saturadas (`21.18%`), SNR `10.210 dB`, True Peak `+0.3 dBFS`.
- **V10 (`0`) y V11 (`0`):**
  - El FLOW original en `material/herramientas/flow/` no contiene ninguna función de ganancia.
  - `Toroide C-4` (`material/herramientas/formula.py`) tiene `0` errores de ida y vuelta sobre las 65 536 palabras de 16 bits y sobre todo `original.pcm`, pero destruye la señal convirtiéndola en ruido blanco de `+1.4 LUFS` / `+5.5 dBFS` True Peak y rompe toda compresión en FLOW (`2 880 093 B`, `storage: literal`).
  - Los limitadores dinámicos (`alimiter` / `loudnorm`) alteran de forma no lineal el 99.95%–99.997% de las muestras; su ficha residual `zlib` pesa `2.50–3.67 MB`.
- **Verificación de integridad del modo normal en `codec_nuevo/`:** Codificar `original.pcm` sin opciones de volumen con `codec_nuevo/flow.py` produce un `.flow` con **SHA-256 idéntico** al de `material/herramientas/flow/flow.py` y decodifica al `original.pcm` exacto (`d7bba9bb...`).

### `MEDIDO` (FFmpeg 9.0.2 y compresión real en FLOW — `pruebas/resultados_parte1.json`, `pruebas/mediciones_audios.json`)
- **V12 (`1`) — Costo en bytes en FLOW (`enigma` / `enigma-native` / `auto`):**
  - Base sin cambio: **`1 325 760 B`** (`enigma`) / `1 624 921 B` (`enigma-native`) / `1 656 582 B` (`auto`).
  - **Metadato / receta `FLOWVOL1` (lineal o `limiter --keep-original`):** **`+24 B`** (`1 325 784 B` en `enigma`), 100% reversible exacto.
  - **Lineal exacto PCM16 al límite `0 dBFS` (`32767/30081`):** `+21 651 B` (`auto`), `+22 242 B` (`enigma-native`, frente al teórico $N\log_2(g)/8 = 22\,210.4\text{ B}$), `+38 095 B` (`enigma`) + `56 B` de cabecera `FLOWVOL1` con `original_sha256`.
  - **Lineal exacto PCM24 (`32767/30081`):** `+1 452 430 B` en `enigma` (`2 778 190 B`).
  - **Recorte duro + ficha `zlib`:** `+123 505 B` (+3 dB, ficha `4 325 B`) o `+370 793 B` (+6 dB, ficha `59 841 B`) en `enigma`.
  - **Limitador / `loudnorm` sin original:** `+67 884` a `+89 282 B` en `enigma` (irreversible); con ficha residual `zlib`: `3.90–5.08 MB` totales (mucho peor que archivar el original + 24 B).
- **V9 (`1`) — Audios entregados en `audios/` (todos WAV `pcm_s16le`, `48 000 Hz`, `2 ch`, `15.000 s`, `2 880 044 B`):**

| Archivo | Método | Pico exacto (dBFS) | `ffmpeg` SPK / TPK (dBFS) | Sonoridad (`ebur128` I) | LRA (LU) | Reversible en el WAV |
|---|---|---:|---|---:|---:|---|
| `audios/01_original_sin_cambio.wav` | Referencia sin cambio | `-0.7432` | `-0.7` / `-0.7` | `-11.4 LUFS` | `1.5` | Sí (`true`) |
| `audios/02_lineal_exacto_0dbfs.wav` | `codec_nuevo` `linear-exact` `32767/30081` (+0.74 dB, `--allow-above-minus1db`) | `-0.0003` | `-0.0` / `-0.0` | `-10.7 LUFS` | `1.5` | Sí (`true`, exacto al bit) |
| `audios/03_limitador_flow_techo_m1dbfs.wav` | `codec_nuevo` `limiter` +3.0 dB, techo `-1.0 dBFS` (con `.flow --keep-original`) | `-1.0799` | `-1.1` / `-1.0` | **`-9.1 LUFS`** | `0.8` | No (`false` en WAV; **Sí** en `.flow --keep-original`) |
| `audios/04_loudnorm_ffmpeg_techo_m1dbfs.wav` | `ffmpeg loudnorm` 2 pasadas (`I=-8.5`, `TP=-1.05`) | `-1.0476` | `-1.0` / `-1.0` | **`-9.5 LUFS`** | `0.5` | No (`false`) |

- **Pruebas automáticas de `codec_nuevo/`:** `7/7` pruebas en `OK` (`Ran 7 tests in 18.559s — OK`), salida guardada en `codec_nuevo/salida_unittest.txt`.

### `ESPECULATIVO` (criterio perceptual / práctico no formalizable en aritmética pura)
- **Umbral de audibilidad subjetiva:** Un incremento lineal de `+0.74 dB` (`02_lineal_exacto_0dbfs.wav`) suele situarse cerca del umbral mínimo de diferencia perceptible humana ($\approx 0.5\text{–}1.0\text{ dB}$), mientras que `+2.3 LU` (`03_limitador_flow_techo_m1dbfs.wav`) resulta claramente más fuerte al oído manteniendo baja coloración; no obstante, la evaluación subjetiva final requiere escucha humana en `audios/` (las métricas objetivas de LRA `0.8 LU` y pico `-1.0 dBFS` solo son indicadores, no sustituyen la escucha).
- **Generalización a otros audios:** La tasa de compresión exacta de `linear-exact` y la reducción de ganancia del limitador variarán en otras piezas musicales según su factor de cresta y margen libre; las leyes de gemelos, reversibilidad, palomar y sobrecosto de 24 B en `FLOWVOL1` sí son universales (`DEMOSTRADO`).

---

## 2. Reconstrucción del códec (`codec_nuevo/`)

- Copia limpia de FLOW sin modificar `material/`, extendida con `codec_nuevo/volume.py`, nuevas opciones en `codec_nuevo/flow.py`, documentación en `codec_nuevo/README.md` y pruebas en `codec_nuevo/tests/test_flow_volume.py`.
- **Nuevas opciones y subcomandos:** `headroom`, `--gain-db`, `--gain-ratio`, `--volume-mode {metadata,linear-exact,limiter}`, `--peak-ceiling-dbfs` (por defecto `-1.0`), `--allow-above-minus1db`, `--allow-irreversible`, `--keep-original`, `--apply-gain`, `--undo-gain`.
- **Políticas cumplidas:**
  1. Modo normal idéntico byte a byte al FLOW original (`test_01`).
  2. Reversibilidad garantizada en `metadata`, `linear-exact` ($g \ge 1$ sin saturar) y `limiter --keep-original`; rechazo explícito ante $g < 1$, saturación o `limiter` sin `--keep-original` salvo `--allow-irreversible` (con aviso y bloqueo de `--undo-gain`).
  3. Techo de pico de `-1.0 dBFS` aplicado por defecto en toda salida con volumen subido; solo se supera si el usuario pasa explícitamente `--allow-above-minus1db`.

---

## 3. Inventario de entregables y reproducción exacta

| Entregable | Ruta | Comprobación |
|---|---|---|
| Hipótesis selladas | `HIPOTESIS-SELLADAS.md` + `HIPOTESIS-SELLADAS.md.sha256` | SHA-256 verificado, sin cambios tras sellado |
| Dictamen completo | `DICTAMEN.md` | Tabla de definiciones, afirmaciones `V1–V12` y fallo `depende` |
| Demostraciones Lean 4 | `pruebas/TeoremasVolumen.lean` (`pruebas/salida_lean.txt`) | `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe pruebas/TeoremasVolumen.lean` |
| Análisis y experimentos | `pruebas/analizar_audio.py`, `pruebas/experimentos_parte1.py`, `pruebas/generar_audios.py` | `python pruebas/analizar_audio.py`, `python pruebas/experimentos_parte1.py`, `python pruebas/generar_audios.py` |
| Códec reconstruido | `codec_nuevo/` (`flow.py`, `volume.py`, `README.md`, `tests/test_flow_volume.py`, `salida_unittest.txt`) | `python -m unittest discover -s codec_nuevo/tests -v` |
| Audios WAV 48 kHz / 16 b | `audios/01_original_sin_cambio.wav`, `02_lineal_exacto_0dbfs.wav`, `03_limitador_flow_techo_m1dbfs.wav`, `04_loudnorm_ffmpeg_techo_m1dbfs.wav` | `ffprobe` + `ffmpeg -af ebur128=peak=sample+true` (`pruebas/mediciones_audios.json`) |
| Resumen estructurado | `resultado.json` y `RESULTADO.md` | JSON válido conforme al esquema de `encargo.txt` |
