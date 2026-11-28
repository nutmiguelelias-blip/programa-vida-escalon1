> Extracto: es la sección de volumen del `README.md` que escribió el juez para `codec_nuevo/`, sin cambios. El resto de ese archivo es el manual general de FLOW. Ojo: tres cosas que promete este texto no se cumplen siempre (el techo de pico, aplicar recetas que bajan el volumen y las ganancias por debajo de −80 dB); están en «Tres defectos del códec nuevo», en [`VEREDICTO-VOLUMEN.md`](../../VEREDICTO-VOLUMEN.md).

## Extensión G-JUEZ: Volumen limpio, reversible y verificable (`FLOWVOL1`)

Esta copia reconstruida de FLOW (`codec_nuevo/`) incorpora control de volumen diseñado a partir de las demostraciones formales en Lean 4 (`pruebas/TeoremasVolumen.lean`) y el dictamen (`DICTAMEN.md`).

### Garantías del diseño
1. **Modo normal exacto al bit:** Sin opciones de volumen (`--gain-db`, `--gain-ratio`, `--volume-mode`), FLOW ejecuta exactamente el código original y produce archivos `.flow` y salidas WAV/PCM **idénticas byte a byte** (verificado mediante SHA-256).
2. **Reversibilidad explícita o negativa/aviso:**
   - En `metadata` y en `limiter --keep-original`, el máster original se conserva intacto dentro del contenedor `FLOWVOL1` (+24 bytes de cabecera), de modo que `decode --undo-gain` recupera siempre el original exacto al bit.
   - En `linear-exact`, multiplicar por $g = p/q \ge 1$ y redondear sin saturación es reversible exacto al bit mediante `redondear(q, p, y)` (Teoremas V1a y V4a/V4b); el códec verifica la recuperación antes de guardar y almacena `original_sha256` (+56 bytes totales de cabecera). Si $g < 1$ o si alguna muestra satura (creación de gemelos, Teoremas V2 y V3), el códec **se niega** salvo que el usuario pase explícitamente `--allow-irreversible` (en cuyo caso emite aviso y marca el archivo como irreversible, rechazando después `--undo-gain`).
   - En `limiter` sin `--keep-original`, el códec **se niega** por ser no reversible en PCM, salvo `--allow-irreversible` (aviso explícito).
3. **Techo de pico obligatorio de `-1.0 dBFS`:** Toda salida con volumen aplicado comprueba el techo `DEFAULT_PEAK_CEILING_DBFS = -1.0` (`±29204` en `s16le`). Ningún audio de salida supera `-1.0 dBFS` salvo que el usuario lo autorice explícitamente con `--allow-above-minus1db`.

### Nuevas variables y constantes (`volume.py`)

| Símbolo | Valor / Tipo | Función |
|---|---|---|
| `VOLUME_MAGIC` | `b"FLOWVOL1"` | Firma de 8 bytes del contenedor extendido con parámetros de volumen. |
| `VOLUME_VERSION` | `1` | Versión binaria de la cabecera `FLOWVOL1`. |
| `VOLUME_HEADER` | `struct.Struct("<8sBBHIIhh")` (24 B) | Cabecera fija: firma, versión, modo, banderas, razón exacta `p/q`, techo y ganancia en centésimas de dB. |
| `DEFAULT_PEAK_CEILING_DBFS` | `-1.0` | Techo de pico por defecto en dBFS para cualquier salida con volumen aplicado. |
| `LIMITER_TRUE_PEAK_MARGIN_DB` | `0.08` | Margen interno del limitador lookahead para mantener Sample Peak y True Peak $\le$ techo. |
| `VOLUME_MODES` | `{"metadata": 0, "linear-exact": 1, "limiter": 2}` | Modos de volumen soportados. |
| `FLAG_REVERSIBLE`, `FLAG_ALLOW_ABOVE_MINUS1`, `FLAG_STORES_ORIGINAL`, `FLAG_HAS_ORIG_SHA256` | Máscaras de bits en `flags` | Metadatos binarios verificables en `inspect` y `verify`. |

### Nuevas opciones de línea de comandos (`flow.py`)

- **Subcomando `headroom`:** mide pico exacto, muestras sobre el techo y margen libre hasta `0 dBFS` y `-1 dBFS`:
  ```sh
  python codec_nuevo/flow.py headroom entrada.wav
  python codec_nuevo/flow.py headroom original.pcm --format s16le --rate 48000 --channels 2
  ```
- **Codificación con volumen (`encode`, `encode-pcm`, `encode-music`):**
  - `--gain-db FLOAT` / `--gain-ratio P/Q`: ganancia deseada en dB o razón racional exacta.
  - `--volume-mode {metadata,linear-exact,limiter}`: estrategia de volumen (por defecto `metadata`).
  - `--peak-ceiling-dbfs FLOAT`: techo de pico en dBFS (por defecto `-1.0`).
  - `--allow-above-minus1db`: autoriza explícitamente picos de salida $> -1.0\text{ dBFS}$ (hasta `0.0 dBFS`).
  - `--keep-original`: en modo `limiter`, archiva el original intacto + receta de 24 B para permitir `--undo-gain` exacto.
  - `--allow-irreversible`: autoriza explícitamente operaciones no reversibles con aviso.
- **Decodificación (`decode`, `decode-pcm`, `decode-music`):**
  - `--apply-gain`: renderiza la salida aplicando la receta de volumen almacenada en `FLOWVOL1` (respetando `-1 dBFS` salvo autorización explícita).
  - `--undo-gain`: recupera el original exacto al bit (se niega si el archivo fue marcado irreversible).
  - `--peak-ceiling-dbfs FLOAT` / `--allow-above-minus1db`: control del techo en decodificación.

### Pruebas automáticas

```sh
python -m unittest discover -s codec_nuevo/tests -v
```
La salida verificada se guarda en `codec_nuevo/salida_unittest.txt`.
