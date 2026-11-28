# Reconstructor (`SEM1`)

Programa autocontenido que implementa exactamente lo que el fallo del Juez demuestra que **sí** se puede hacer:
1. **Semillas diminutas que sí reconstruyen millones de bytes exactos** cuando la señal pertenece a la imagen de un generador determinista fijo (`constante`, `F_{2c+1,c}`, `invF`, `Toroide C-4`, `invC4`, `LCG16`, `F16` estéreo).
2. **Reconstrucción exacta de audio real (`material/audio/original.pcm`) con contabilidad honesta** tanto en modo nativo Python/NumPy (`modelo LPC entero + residuos Rice exactos`, sin FFmpeg) como en modo FLAC compacto (decodificador genérico FFmpeg).
3. **Respaldo `identidad`** para datos de alta entropía sin generador registrado (donde la semilla pesa `salida_bytes + cabecera`).

## Uso

```powershell
# Codificar (elige automáticamente la opción más corta exacta)
python -B reconstructor/reconstructor.py encode material/audio/original.pcm salida.sem --mode auto --write-sha256 salida.pcm.sha256

# Verificar o decodificar (con material/audio/ bloqueado por audit hook + comprobación SHA-256)
python -B reconstructor/reconstructor.py verify salida.sem --sha256-file salida.pcm.sha256
python -B reconstructor/reconstructor.py decode salida.sem restaurado.pcm --sha256-file salida.pcm.sha256

# Ejecutar batería automática de pruebas
python -B -m unittest reconstructor/test_reconstructor.py -v
```

## Contabilidad de bytes
Cada ejecución reporta separadamente:
- `semilla_bytes`: tamaño completo en bytes del archivo `.sem`.
- `cabecera_bytes` (16 B), `parametros_modelo_bytes`, `residuos_o_carga_bytes` y `sha256_embebido_bytes` (0 o 32 B).
- `declarado_aparte`: archivos y bytes del código genérico compartido (independiente del audio) y dependencias de entorno (`Python 3.11 + NumPy`, más `FFmpeg` únicamente en el modo `flac_compacto`).
