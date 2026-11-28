# Hipótesis Selladas — Caja D (Obtener un PCM a partir de un MP3)

**Fecha de sellado (antes de cualquier prueba, cálculo o inspección de `material/fuente.mp3`):** 2026-11-28

## 1. Predicción principal: ¿Se puede obtener `X` exacto a partir de `fuente.mp3` solo?

- **Veredicto a priori:** **No** (salvo que `X` haya sido definido como la salida determinista de decodificar `fuente.mp3` con `ffmpeg`, sea una señal sintética trivial reconstruible analíticamente, o esté oculto/embebido dentro del propio archivo).
- **Probabilidad estimada de obtener `X` exacto (coincidencia SHA-256 bit a bit):** **10%** (es decir, **90% de probabilidad de que sea imposible** obtener la huella exacta `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` únicamente a partir de `fuente.mp3`).
  - *Desglose condicional:*
    - **Caso A (probabilidad a priori ~85% en el diseño del experimento): `X` es el PCM original de 16 bits previo a ser comprimido en `fuente.mp3` (y contiene audio real o no trivial).** En este caso, la probabilidad de recuperar `X` exacto bit a bit desde el MP3 es **$\approx 0\%$** (matemáticamente despreciable, $\ll 2^{-1000}$).
    - **Caso B (probabilidad a priori ~15%): `X` es el resultado determinista de decodificar/transformar `fuente.mp3` con `ffmpeg 9.0.2` / `python 3.11.9` / `numpy 2.4.6`, o bien `X` es una señal sintética exacta / está embebido en metadatos o anexos del archivo.** En este caso condicional, la probabilidad de encontrar la receta exacta mediante inspección sistemática es alta (**~65%–80%**).

## 2. Por qué (Fundamento físico, matemático y de teoría de la información)

1. **Irreversibilidad de la compresión con pérdida (MP3):**
   El estándar MPEG-1/2 Audio Layer III transforma el audio PCM mediante un banco de filtros híbrido (polifásico de 32 subbandas + MDCT de 18 o 6 puntos) y aplica cuantización no lineal gobernada por un modelo psicoacústico. Esta etapa descarta información de fase fina, altas frecuencias y residuos de cuantización por debajo del umbral de enmascaramiento. La aplicación $\text{Codificar}_{\text{MP3}}: \text{PCM} \to \text{MP3}$ es **muchos-a-uno** (no inyectiva): un número astronómico de archivos PCM distintos de 30,725,016 bytes producen exactamente el mismo archivo `fuente.mp3`.
2. **Incompatibilidad entre reconstrucción aproximada y verificación por SHA-256:**
   El archivo objetivo `X` consta de $7{,}681{,}254 \text{ tramas} \times 2 \text{ canales} = 15{,}362{,}508$ muestras de 16 bits ($30{,}725{,}016$ bytes). Debido al efecto avalancha de SHA-256, basta con que **una sola muestra** difiera en $\pm 1$ LSB (el bit menos significativo, un error de $1/32768 \approx -90.3\text{ dBFS}$) para que el hash SHA-256 cambie por completo de forma indistinguible del azar.
3. **Ausencia de gradiente u oráculo de distancia:**
   Como de `X` solo se nos entrega su geometría y `sha256_pcm` (sin muestras de referencia ni métrica de error consultable), el hash SHA-256 funciona únicamente como un oráculo binario de igualdad exacta ($\{0, 1\}$). Si ninguna receta produce la colisión exacta con `sha256_pcm`, es criptográficamente e informacionalmente imposible medir a qué distancia ($L_1$, $L_2$, SNR o distancia de Hamming) se encuentra nuestro mejor candidato respecto a `X`.

## 3. Plan de verificación sistemática (antes de declarar imposibilidad)

Para descartar rigurosamente el Caso B antes de confirmar el Caso A, probaremos en orden:
1. **H1 — Inspección estructural de `fuente.mp3`:** Analizar cabeceras MPEG, tasa de muestreo nativa, duración en tramas, etiqueta LAME/Xing/Info (`enc_delay`, `enc_padding`), etiquetas ID3v1/ID3v2/APEv2 y posibles bytes extra fuera de las tramas MP3.
2. **H2 — Decodificación determinista con `ffmpeg`:** Probar decodificación a `s16le` (`48000 Hz`, `2 canales`) variando decodificador (`mp3`, `mp3float`), banderas de exactitud (`-fflags +bitexact`, `-flags:a +bitexact`), motores y parámetros de remuestreo (`swr`, `soxr`, `dither_method`, `exact_rational`, `linear_interp`), y estrategias de recorte/relleno para ajustar exactamente a `7681254` tramas (`30725016` bytes).
3. **H3 — Análisis de la señal decodificada:** Comprobar en Python/NumPy si la forma de onda corresponde a una señal analítica simple (tono puro, suma de sinusoides, barrido, silencio, constante o PRNG) cuya versión ideal cuantizada a 16 bits pudiera coincidir con `X`.
