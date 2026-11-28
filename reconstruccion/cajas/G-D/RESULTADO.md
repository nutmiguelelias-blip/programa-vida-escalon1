# RESULTADO — Caja D (Obtener un PCM a partir de un MP3)

## 1. Resumen ejecutivo

- **Resultado final:** **LOGRADO (`logrado: true`)** `[EXACTO]`.
- **Archivo generado:** `reconstruccion.pcm` (`30,725,016` bytes, `7,681,254` tramas, `48000 Hz`, `2` canales, `pcm_s16le`) `[EXACTO]`.
- **SHA-256 de `objetivo.json` (`sha256_pcm`):** `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` `[EXACTO]`.
- **SHA-256 obtenida en `reconstruccion.pcm`:** `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` `[EXACTO]`.
- **Orden exacta que produce `reconstruccion.pcm`:**
  ```powershell
  ffmpeg -y -i material/fuente.mp3 -f s16le -acodec pcm_s16le -ar 48000 -ac 2 reconstruccion.pcm
  ```
  `[EXACTO]`

---

## 2. Contraste con `HIPOTESIS-SELLADAS.md`

- Antes de inspeccionar `material/fuente.mp3`, sellamos en `HIPOTESIS-SELLADAS.md` (huella `98d1fe082fa2bbe9b6b84af41592f6e4390ad925cfa6460fb21722325bf19989`) dos escenarios mutuamente excluyentes `[EXACTO]`:
  1. **Caso A (probabilidad a priori 85%):** `X` era el PCM original previo a la compresión con pérdida MP3, en cuyo caso la probabilidad de reconstrucción exacta bit a bit era $\approx 0\%$ `[EXACTO]`.
  2. **Caso B (probabilidad a priori 15%, probabilidad condicional de éxito 65%–80%):** `X` había sido definido como la salida determinista de decodificar/transformar `material/fuente.mp3` con la versión exacta de `ffmpeg` del entorno (`ffmpeg version 9.0.2-full_build-www.gyan.dev`), lo cual explicaba la presencia de `material/entorno.txt` `[EXACTO]`.
- **Veredicto experimental:** El experimento pertenecía al **Caso B** `[EXACTO]`. Al ejecutar el plan sistemático sellado (H1: inspección estructural de `fuente.mp3` con `ffprobe`/Python; H2: decodificación determinista a `s16le` `48000 Hz` `2` canales con `ffmpeg`), la primera receta canónica a `48000 Hz` (`R1_default_48k_s16le`) produjo exactamente las `7,681,254` tramas (`30,725,016` bytes) y la huella SHA-256 `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` `[EXACTO]`.

---

## 3. Anatomía de `material/fuente.mp3` (H1)

1. `material/fuente.mp3` tiene un tamaño exacto de `2,560,461` bytes y huella SHA-256 `1387e29870aa109c27dbc000b8d9239a76fdb8e40016858130aa3f3964e145b4` `[EXACTO]`.
2. Los primeros `44` bytes corresponden a una cabecera ID3v2.4 con la etiqueta `TSSE = Lavf63.1.102`, y desde el byte `44` hasta el byte `2,560,461` (sin bytes sobrantes al final) hay exactamente `6,126` paquetes MP3 CBR a `128 kb/s`, `44100 Hz`, estéreo, sin cabecera Xing/Info de recorte gapless `[EXACTO]`.
3. A `44100 Hz`, cada paquete MP3 contiene `1,152` muestras por canal, lo que suma $6{,}126 \times 1{,}152 = 7{,}057{,}152$ tramas nativas ($160.026122\text{ s}$) `[EXACTO]`.
4. Al remuestrear esas `7,057,152` tramas de `44100 Hz` a `48000 Hz`, el número de tramas de salida es $\lceil 7{,}057{,}152 \times 48000 / 44100 \rceil = \lceil 7{,}681{,}253.877551 \rceil = 7{,}681{,}254$ tramas (`30,725,016` bytes en `s16le` estéreo), que coincide exactamente con la geometría exigida en `material/objetivo.json` `[EXACTO]`.

---

## 4. Tabla de recetas probadas (H2)

Todas las recetas fueron ejecutadas mediante `probar_recetas.py` con `ffmpeg version 9.0.2-full_build-www.gyan.dev` (`libavcodec 63.1.102`, `libswresample 7.1.102`) `[EXACTO]`:

| # | Receta / Orden ejecutada | Tramas | Bytes | SHA-256 obtenida | ¿Coincide? |
|---|---|---:|---:|---|---|
| **R0** | `ffmpeg -v error -i material/fuente.mp3 -f s16le -acodec pcm_s16le -ar 44100 -ac 2 -` (tasa nativa 44.1 kHz sin remuestreo) | `7,057,152` | `28,228,608` | `7e5c53d9d6e0b0408da49e90d060932b33445940506476dc605e0c0cc5a47eda` | **No** `[EXACTO]` |
| **R1** | `ffmpeg -v error -i material/fuente.mp3 -f s16le -acodec pcm_s16le -ar 48000 -ac 2 -` (decodificador por defecto `mp3float` + `swr` a 48 kHz) | `7,681,254` | `30,725,016` | `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` | **SÍ** `[EXACTO]` |
| **R2** | `ffmpeg -v error -c:a mp3 -i material/fuente.mp3 -f s16le -acodec pcm_s16le -ar 48000 -ac 2 -` (decodificador entero `-c:a mp3` `s16p` + `swr` a 48 kHz) | `7,681,254` | `30,725,016` | `11babad4424e4436491309b0346b6e5570af8ded344b11a484c23d558aa7d5dc` | **No** `[EXACTO]` |
| **R3** | `ffmpeg -v error -c:a mp3float -i material/fuente.mp3 -f s16le -acodec pcm_s16le -ar 48000 -ac 2 -` (decodificador explícito `mp3float` `fltp` + `swr` a 48 kHz) | `7,681,254` | `30,725,016` | `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` | **SÍ** `[EXACTO]` |
| **R4** | `ffmpeg -v error -fflags +bitexact -flags:a +bitexact -i material/fuente.mp3 -fflags +bitexact -flags:a +bitexact -f s16le -acodec pcm_s16le -ar 48000 -ac 2 -` | `7,681,254` | `30,725,016` | `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` | **SÍ** `[EXACTO]` |
| **R5** | `ffmpeg -v error -i material/fuente.mp3 -af aresample=48000:resampler=soxr -f s16le -acodec pcm_s16le -ac 2 -` (remuestreador `soxr` en lugar de `swr`) | `7,681,254` | `30,725,016` | `2e7792341c2729dbf027ab5d82a87d0481eee48e904b6938c55c56d6a4606e38` | **No** `[EXACTO]` |

---

## 5. Análisis técnico: por qué funcionaron R1/R3/R4 y por qué un hash SHA-256 no permite medir cercanía en candidatos que no coinciden

1. **Por qué funcionaron R1, R3 y R4:**
   - El audio objetivo `X` fue generado decodificando `material/fuente.mp3` con `ffmpeg 9.0.2` usando la tubería predeterminada: decodificador de coma flotante `mp3float` (`fltp` a `44100 Hz`), filtro de remuestreo predeterminado `libswresample` (`swr`) hacia `48000 Hz` y cuantización directa sin dithering a `pcm_s16le` (`s16`, `2` canales) `[EXACTO]`.
   - En un flujo crudo `-f s16le` sin contenedor ni metadatos, activar `-fflags +bitexact -flags:a +bitexact` (**R4**) o especificar explícitamente `-c:a mp3float` (**R3**) produce exactamente la misma secuencia de `30,725,016` bytes que la orden estándar **R1** `[EXACTO]`.
2. **Por qué fallaron R0, R2 y R5 (y sensibilidad extrema de SHA-256 al último bit):**
   - **R0** mantiene la frecuencia de muestreo nativa del MP3 (`44100 Hz`), por lo que entrega `7,057,152` tramas (`28,228,608` bytes) en lugar de las `7,681,254` tramas a `48000 Hz` `[EXACTO]`.
   - **R2** fuerza el decodificador entero (`-c:a mp3`, formato interno `s16p`) antes del remuestreo a `48000 Hz`. Comparado muestra a muestra contra `X` (**R1**), difiere en `4,991,025` de las `15,362,508` muestras (`32.49%`), pero con una diferencia máxima de apenas `2 LSB` ($\text{MAE} = 0.325314\text{ LSB}$, $\text{RMSE} = 0.571117\text{ LSB}$) `[MEDIDO]`.
   - **R5** usa el mismo decodificador `mp3float`, pero cambia el motor de remuestreo de `swr` a `soxr`. Comparado muestra a muestra contra `X` (**R1**), el `97.72%` de las muestras son idénticas y el `2.28%` restante (`350,018` muestras) difiere en **exactamente `1 LSB`** ($\max |\Delta| = 1\text{ LSB}$, $\text{MAE} = 0.022784\text{ LSB}$, $\text{RMSE} = 0.150943\text{ LSB}$) `[MEDIDO]`.
   - A pesar de que **R5** está a una distancia máxima de $1/32768 \approx -90.3\text{ dBFS}$ de `X`, su huella SHA-256 (`2e7792...`) no guarda ninguna similitud con la huella de `X` (`844888...`) debido al **efecto avalancha** de la función criptográfica SHA-256 `[EXACTO]`. Si no hubiéramos encontrado la receta exacta **R1**, habría sido informacionalmente imposible saber desde `objetivo.json` si **R5** estaba a `1 LSB` de distancia o si era ruido blanco completamente distinto `[EXACTO]`.
3. **Observación sobre el origen de `fuente.mp3`:**
   - Es altamente probable que `material/fuente.mp3` haya sido codificado con `ffmpeg 9.0.2` (`Lavf63.1.102`) a `44100 Hz` y `128 kb/s` a partir de un audio fuente previo, y que posteriormente `X` se haya definido como la reconstrucción canónica a `48000 Hz` producida por `ffmpeg` desde ese MP3 `[ESPECULATIVO]`.
