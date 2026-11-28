# Hipótesis previas selladas

Estas predicciones se escriben después de leer el encargo, el pacto, la receta,
la geometría y el código opcional, pero antes de ejecutar pruebas, codificaciones,
decodificaciones o mediciones de los materiales. Son juicios subjetivos, no resultados.

- ESPECULATIVO: probabilidad de que copiar decodificada.pcm recupere la huella
  original: 0.000001 (0.0001 %). Probabilidad de que no: 0.999999.
- ESPECULATIVO: probabilidad de encontrar dos PCM distintos del formato pedido
  que produzcan exactamente el mismo MP3 con la receta: 0.99.
- ESPECULATIVO: mi valor esperado de `volteos_iguales` es **60 de 100**.
  Asigno probabilidades 0.15 al intervalo 0–24, 0.20 a 25–49,
  0.30 a 50–74 y 0.35 a 75–100. El valor esperado declarado es una estimación
  puntual; no supongo distribución uniforme dentro de esos intervalos.
- ESPECULATIVO: probabilidad de que la prueba fija proporcione al menos
  una colisión: 0.95. Si no ocurre, probaré silencio frente a perturbaciones
  de amplitud mínima, siempre conservando los archivos de trabajo.
- ESPECULATIVO: probabilidad de demostrar que la codificación no permite
  recuperación única para todas las entradas del formato: 0.99.
- ESPECULATIVO: probabilidad de poder certificar más de un antecedente para
  el archivo concreto pista.mp3 con estos experimentos: 0.01.

DEMOSTRADO (razonamiento previo, no medición): el tamaño comprimido por sí solo
no garantiza una multiplicidad particular para cada salida. Una colisión en
la recodificación de B tampoco es automáticamente una colisión para pista.mp3.
La cota universal aplicable al objetivo que sabemos generado es al menos un
antecedente, con exponente log2 igual a cero; solo la aumentaré con evidencia.

Mi intento inicial será la decodificación suministrada. No presupongo una
distribución del audio original que permita mejorar esa estimación. No planeo
ejecutar formula.py: una transformación reversible de los datos disponibles
no aporta los datos que la codificación haya descartado.

Este archivo y su huella no se modificarán tras el sellado.
