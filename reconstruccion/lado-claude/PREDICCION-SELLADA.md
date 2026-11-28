# Predicción sellada de Claude (hipótesis negativa)

Sellada el 28 de noviembre de 2026, antes de armar las cajas, de correr cualquier prueba propia y de preguntar al juez.

Lo único que sabía al sellar: los formatos y tamaños de los archivos (ffprobe), el código de la fórmula (`codec_core.py`) y que el WAV «Original» de la pista 04 se hizo a partir de `04_Regalo_VIDA_Humanidad_fuente.mp3` (44,1 kHz, 128 kbps, 2 560 461 bytes).

Material del reto: tramos de 15 segundos de la pista 04 (48 kHz, 16 bits, estéreo, 720 000 tramas). Copia de peor calidad: MP3 a 64 kbps hecho con el ffmpeg de esta laptop.

## Donde digo que SÍ (ahí gana la hipótesis positiva)

**P1. Caso derivado.** El WAV «Original» completo de la pista 04 se puede regenerar a partir de su MP3 fuente y nada más. Con `ffmpeg -i fuente.mp3 -ar 48000 -c:a pcm_s16le` en esta laptop, la huella del PCM saldrá idéntica (8448882648c1…2399a1). Si no sale idéntica, más del 99,9 % de las muestras serán iguales y el resto diferirá en ±1. Confianza: 65 %.

**P2. Con ficha.** A partir del MP3 de 64 kbps más una ficha de corrección, el tramo se recupera exacto al bit (misma huella). Confianza: 99 %.

**P3. La fórmula se deshace.** F_{2c+1,c} y el Toroide C-4 regresan siempre al valor de partida, con 0 errores. Confianza: 99 %.

## Donde digo que NO (ahí gana la hipótesis negativa)

**P4. Solo con el archivo malo.** Ninguna caja entregará un PCM con la huella objetivo del tramo usando únicamente el MP3 de 64 kbps y la fórmula. Confianza: 99,9 %.

**P5. Gemelos.** Existen originales distintos que dan exactamente el mismo MP3. En la prueba fija de 100 volteos (cambiar el bit menos significativo de una sola muestra), al menos 50 de los 100 darán un MP3 idéntico byte a byte. Confianza: 70 % para «al menos 50» y 97 % para «al menos 1».

**P6. La ficha no es gratis.** Ninguna caja logrará que MP3 + ficha pese menos del 90 % de lo que pesa el FLAC directo del tramo, y la ficha sola pesará más del 75 % de ese FLAC. Confianza: 90 % y 85 %.

**P7. La fórmula no trae de vuelta lo perdido.** Aplicar F_{2c+1,c}, el Toroide C-4 o sus inversas a las muestras decodificadas no aumenta el número de muestras iguales al original ni reduce el error. Confianza: 99 %.

**P8. Mejorar sin ver el original.** La mejor aproximación que entreguen las cajas R no bajará el error (RMS frente al original) más de 1 dB respecto a decodificar y corregir el volumen. Confianza: 80 %.

**P9. Coincidencias de partida.** Menos del 2 % de las muestras del MP3 decodificado son idénticas a las del original. Confianza: 85 %.

## Juez y matemáticas

**P10.** El juez dirá que «recuperar el original exacto solo con el archivo de peor calidad» es falso en general y verdadero cuando el archivo bueno se obtuvo del malo. Confianza: 95 %.

**P11.** Los cinco teoremas del embudo y la ficha quedarán demostrados en Lean por los dos equipos, solo con los axiomas estándar. Confianza: 90 %.

## Cómo pierdo

Pierdo la apuesta si falla P4 (alguna caja acierta la huella usando solo el MP3 y la fórmula, y al abrir su sobre se confirma que no usó nada más), o si el juez contradice P10 con una demostración válida.

Si falla P1, pierdo la parte que yo mismo le concedía a la hipótesis positiva. Lo diré igual.
