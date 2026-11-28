# Modo nuevo de FLOW en `codec_nuevo/`: `--mode semilla` y `--mode semilla-nativa`

`codec_nuevo/` es una copia independiente de `material/herramientas/flow/` (sin modificar `material/`) ampliada con:
1. **`semilla_param.py`** y almacenamiento `b"S"` (`seed_parametric`): detecta órbitas exactas de generadores deterministas sobre PCM16 (`constante`, `F_{2c+1,c}`, `invF`, `Toroide C-4`, `invC4`, `LCG16`, `F16` estéreo) y las guarda como semilla diminuta (3–9 bytes de carga dentro de la envoltura `FLOWWAV1` con SHA-256).
2. **`semilla_lpc.py`** y almacenamiento `b"L"` (`seed_lpc_native`): códec sin pérdida en puro Python + NumPy (decorrelación estéreo adaptativa por bloques + predictor LPC entero + residuos Golomb-Rice, con decodificación vectorizada por bloques).
3. **`verbatim_flac.py`** con `SEED_PROFILES`: añade perfiles FLAC estándar (`cholesky`, 4–6 pasadas, `prediction_order_method search`, bloques de hasta 36 000 tramas) y decodificación por tubería en memoria sin ventanas emergentes.
4. Soporte de `--mode` en `encode-pcm` (`auto`, `enigma-native`, `enigma`, `enigma-pareja`, `semilla-nativa`, `semilla`) manteniendo compatibilidad total con archivos `FLOWWAV1` / `FLOWMUS1` existentes.

## Uso

```powershell
python -B codec_nuevo/flow.py encode-pcm material/audio/original.pcm copia.flow --format s16le --rate 48000 --channels 2 --mode semilla
python -B codec_nuevo/flow.py decode-pcm copia.flow restaurado.pcm
python -B codec_nuevo/flow.py verify copia.flow
python -B -m unittest codec_nuevo/test_codec_nuevo.py -v
```
