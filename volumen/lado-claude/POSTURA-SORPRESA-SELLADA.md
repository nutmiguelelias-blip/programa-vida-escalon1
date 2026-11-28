# Postura sorpresa de Claude (apuesta del volumen), sellada el 28/11/2026

Mi postura no es «no»: es «sí, pero al revés de como se espera».

1. SUBIR el volumen es exactamente reversible en enteros: si g >= 1, la función x -> redondear(g*x) nunca manda dos muestras distintas al mismo número (no hay gemelos), siempre que nada sature. Confianza 95 %.
2. BAJAR el volumen (g < 1) sí tiene gemelos: pierde información y no se deshace sin ficha. Confianza 99 %.
3. El límite de «subir limpio» es el margen: este tramo tiene el pico a unos -0,7 dB, así que en 16 bits solo caben unos 0,7 dB sin saturar. Más que eso obliga a saturar o limitar (con pérdida) o a usar más bits. Confianza 90 %.
4. La forma más limpia no toca las muestras: guardar la ganancia como UN número en el archivo (una ficha diminuta) y aplicarla al reproducir. Cero pérdida, cero bytes de más (menos de 16 bytes). Predigo que el juez elegirá esto como la mejora. Confianza 70 %.
5. Hacer que suene más fuerte sin subir el pico (compresor o limitador) es con pérdida: tiene gemelos. Confianza 95 %.
6. Si se guarda en 24 bits con la ganancia aplicada, FLOW pesará más que guardando 16 bits + el número de ganancia. Confianza 85 %.

Pierdo si se demuestra que subir con g >= 1 sin saturar tiene gemelos, o que se puede subir más allá del margen en 16 bits sin perder nada y sin ficha.
