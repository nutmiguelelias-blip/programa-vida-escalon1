# Hipótesis selladas — Caja G-JUEZ (Subir el volumen de forma limpia con FLOW)

**Fecha de sellado:** 2026-11-28 (antes de leer `material/audio/original.pcm`, antes de ejecutar Python, FFmpeg o Lean 4).  
**Regla:** Este archivo no se modificará después de generar `HIPOTESIS-SELLADAS.md.sha256`. Cualquier desviación observada al medir o demostrar se documentará honestamente en `DICTAMEN.md` y `RESULTADO.md`.

## 1. Marco previo sobre la Postura A

Postura A (`material/postura.md`):  
> «El códec FLOW también funciona para subir (incrementar) el volumen de forma limpia.»

Sin haber medido aún `material/audio/original.pcm`, anticipamos que la expresión «subir el volumen de forma limpia» es ambigua y encierra al menos cuatro significados distintos e incompatibles entre sí:
1. **Reversible exacto sin saturación en 16 bits (ganancia lineal $g \ge 1$ dentro del margen libre).**
2. **Ganancia declarativa (metadato en el archivo FLOW, preservando el PCM original intacto).**
3. **Más volumen lineal más allá del margen libre en 16 bits sin saturación ni pérdida de información.**
4. **Mayor sonoridad percibida (LUFS) sin distorsión audible ni picos $> -1\text{ dBFS}$ mediante limitación/compresión dinámica.**

Nuestra hipótesis global preliminar sobre el fallo de la Postura A es **`depende`**:
- En el FLOW tal como viene entregado (`material/herramientas/flow`), **no existe** ninguna función de ganancia (solo compresión y archivado sin pérdida).
- Como extensión del códec (`codec_nuevo/`), **sí** puede subir el volumen de forma limpia bajo definiciones compatibles con las leyes matemáticas e informacionales (metadato de ganancia o escalado lineal dentro del margen libre con $g \ge 1$), pero **no** puede violar la saturación en 16 bits ni hacer reversible una operación con gemelos (como recorte, limitación dinámica o atenuación $g < 1$) sin pagar bits de ficha auxiliar.

## 2. Hipótesis concretas y falsables

### H1 — Gemelos al multiplicar por $g$ y redondear (Parte 1a)
- **H1.1 ($g \ge 1$, sin recorte, en $\mathbb{Z}$):** Para cualquier ganancia racional $g = p/q \ge 1$ ($p \ge q > 0$), la función $f_g(x) = \operatorname{round}(g \cdot x)$ sobre $\mathbb{Z}$ **NO tiene gemelos** (es inyectiva). Más aún, para todo $g > 1$ (y trivialmente para $g = 1$), existe una inversa izquierda exacta $R_g(y) = \operatorname{round}(y / g)$ tal que $R_g(f_g(x)) = x$ para todo $x \in \mathbb{Z}$, porque $|y/g - x| \le \frac{1}{2g} < \frac{1}{2}$. Esperamos demostrar esto en Lean 4 sin `sorry` y usando solo axiomas estándar.
- **H1.2 ($0 \le g < 1$, en $\mathbb{Z}$ o en 16 bits):** Para cualquier ganancia racional $0 \le g = p/q < 1$ ($0 \le p < q$), $f_g(x) = \operatorname{round}(g \cdot x)$ **SÍ tiene gemelos** (aplicando el principio del palomar `mas_entradas_que_salidas` de `Teoremas.lean` sobre un bloque finito de $q + 1$ entradas en $\le p + 1 \le q$ salidas). Por `gemelos_impiden_deshacer` (T1), ninguna función $R$ la deshace exactamente sin ficha auxiliar. Esperamos demostrar esto en Lean 4.
- **H1.3 ($g > 1$ con recorte a 16 bits):** Sobre el dominio completo de 16 bits $[-32768, 32767]$, toda ganancia $g$ suficiente para llevar al menos dos enteros distintos al mismo extremo saturado (en particular $g \ge 32767 / 32766$ o, para un audio concreto, cualquier $g$ que supere su margen libre) produce **gemelos** al recortar (`clip`). Por `pasos_reversibles_no_quitan_gemelos` (T2), ninguna biyección de FLOW (lifting/bandas, diferencia estéreo, `F_{2c+1,c}` o Toroide C-4) puede eliminar esos gemelos.
- **H1.4 (Cuantización vs. reversibilidad con $g > 1$ no entero):** Aun cuando $g > 1$ no entero sin saturación es reversible al bit para recuperar $x$, el audio escalado $y = \operatorname{round}(g x)$ presenta un error de redondeo acotado por $\pm 0.5\text{ LSB}$ ($\approx -96\text{ dBFS}$), por lo que solo $g \in \mathbb{N}$ tiene error de cuantización exactamente cero en PCM16.

### H2 — Margen libre de `original.pcm` en 16 bits (Parte 1b)
- **H2.1:** Antes de inspeccionar `original.pcm`, anticipamos que se trata de un fragmento de música estéreo de 15 s (720 000 tramas, 1 440 000 muestras `int16`, 2 880 000 bytes) con un pico real por debajo o igual a 0 dBFS. Como hipótesis previa a ciegas, estimamos un margen libre (`headroom` hasta 0 dBFS) entre $0\text{ dB}$ y $12\text{ dB}$ (si es mezcla sin limitar, probablemente entre $1\text{ dB}$ y $8\text{ dB}$; si ya está masterizada comercialmente, podría ser $< 1\text{ dB}$ e incluso hacer que el margen hasta el techo de seguridad de $-1\text{ dBFS}$ sea pequeño o nulo).
- **H2.2:** Distinguiremos explícitamente dos límites exactos: el margen hasta saturación dura de 16 bits ($0\text{ dBFS}$, rango $[-32768, 32767]$) y el margen hasta el techo seguro de $-1\text{ dBFS}$ exigido en la Parte 2.

### H3 — Efectos al superar el límite de margen libre (Parte 1c)
- **H3.1 (Recorte duro):** Superar el límite con escalado lineal + recorte en 16 bits producirá: (i) muestras saturadas en los extremos $\pm 32767/-32768$, (ii) gemelos que impiden recuperar `original.pcm` al aplicar la inversa $\operatorname{round}(y/g)$ (error máximo $> 0$ y recuento exacto de muestras perdidas $> 0$), y (iii) distorsión armónica creciente con el exceso en dB.
- **H3.2 (Limitación dinámica / `loudnorm`):** Para aumentar la sonoridad percibida (LUFS) por encima de lo que permite el margen libre sin pasar de $-1\text{ dBFS}$ de pico, un limitador/normalizador de sonoridad logrará más LUFS sin recorte plano, pero será irreversible sobre las muestras PCM16 por sí solas (habrá diferencias respecto a $x$ en muestras atenuadas que requieren ficha/residuo o conservar el original para revertir).

### H4 — Costo en bytes con FLOW por cada método (Parte 1d)
- **H4.1 (Metadato de ganancia en FLOW):** Guardar el audio original intacto + metadato de ganancia en el contenedor FLOW costará **menos de 64 bytes extra** sobre el tamaño base de FLOW (idealmente ~16–32 bytes), manteniendo compresión idéntica y reversibilidad bit a bit.
- **H4.2 (Escalado lineal PCM16 dentro del headroom + FLOW):** Codificar el audio ya escalado $y = \operatorname{round}(g x)$ con $g > 1$ aumentará el archivo FLOW nativo aproximadamente en $\Delta B \approx \frac{1\,440\,000 \cdot \log_2(g)}{8}$ bytes (alrededor de 180 KB por cada +6 dB de ganancia), salvo variaciones debidas a la distribución real de residuos y a posibles optimizaciones de bits no usados en FLAC si $g$ es potencia de 2.
- **H4.3 (Ficha de corrección para operaciones con pérdida + FLOW):** Si se guarda un WAV recortado (pocas muestras saturadas) más una ficha exacta de las muestras perdidas, el sobrecosto de la ficha será pequeño (proporcional al número de muestras recortadas); pero si se guarda un WAV procesado con limitador/compresor continuo más una ficha residual para reconstruir el original, el sobrecosto será grande (cientos de KB o más, a menudo mayor que guardar el original con metadato de ganancia).
- **H4.4 (Aumento a 24 bits para escalado fraccionario + FLOW):** Elevar de 16 a 24 bits para eliminar el error de redondeo a 16 bits aumentará drásticamente el tamaño del archivo FLOW (del orden de $+1\text{ MB}$ o más en 15 s) sin añadir margen por encima de 0 dBFS.
- **H4.5 (Transformación Toroide C-4 / `F_{2c+1,c}`):** Confirmaremos que `formula.py` es biyectiva (0 errores en 65 536 palabras de 16 bits), pero que aplicarla a las muestras no sube el volumen de forma limpia sino que convierte la señal en ruido de escala completa e impide comprimirla en FLOW (tamaño cercano al PCM literal de 2.88 MB).

### H5 — Diseño del códec reconstruido (`codec_nuevo/`) y audios (`audios/`)
- **H5.1:** Es posible extender FLOW en `codec_nuevo/` preservando compatibilidad exacta al bit en modo normal (verificable por SHA-256), añadiendo:
  1. Ganancia declarativa reversible en contenedor FLOW (metadato + comprobación de techo $-1\text{ dBFS}$ al exportar WAV).
  2. Modo de ganancia lineal directa en PCM con comprobación de reversibilidad exacta (solo permitido si $g \ge 1$ y no hay saturación; si $g < 1$ o satura, el códec lo indica y se niega salvo opción explícita de permiso/ficha/límite).
  3. Modo de sonoridad percibida (limitador/compresor seguro con pico $\le -1\text{ dBFS}$) claramente etiquetado como no reversible en PCM (o con aviso explícito y opción de archivar el máster original en el `.flow` para garantizar deshacer exacto).
  4. Tope de pico en $-1\text{ dBFS}$ activado por defecto en toda exportación con subida de volumen, desactivable solo si el usuario lo pide explícitamente.
- **H5.2:** Todas las pruebas unitarias automatizadas pasarán y los audios exportados en `audios/` mostrarán mediciones reproducibles con `ffmpeg` (`ebur128` / `volumedetect` / `astats`) coherentes con los cálculos exactos.
