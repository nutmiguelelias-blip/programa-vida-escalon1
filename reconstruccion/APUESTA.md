# La apuesta: ¿se puede reconstruir el original a partir de un códec de peor calidad?

Fecha: 28 de noviembre de 2026.
Protocolo: pacto, encargo ciego, hipótesis selladas, avalancha y sobre con huella.

## Quién sostiene qué

- **Miguel (hipótesis positiva):** la fórmula de la herramienta (F_{2c+1,c} con el Toroide C-4) sí funciona, y V.I.D.A. puede reconstruir a partir de códecs de peor calidad.
- **Claude (hipótesis negativa):** solo con el archivo de peor calidad no se recuperan los números exactos del original, con ninguna fórmula.
- **Juez:** Astra 6.2 Max. Recibe la pregunta sin saber quién apostó a qué: `juez/PREGUNTA-PARA-EL-JUEZ.md`.

## La idea partida en casos

Cada caso se decide con una huella SHA-256 o con un compilador, no con opiniones.

| Caso | Qué se intenta | Cómo se decide | Si sale «sí», gana |
|---|---|---|---|
| D. Derivado | Regenerar el WAV de la pista 04 a partir del MP3 del que salió | La huella del PCM coincide o no | Miguel |
| R. Solo el archivo malo | Sacar un tramo original de 15 s a partir de su MP3 de 64 kbps, con la fórmula si ayuda | La huella coincide o no | Miguel |
| S. Con ficha | Sacar el tramo exacto a partir del MP3 más una ficha de corrección | La huella coincide, y cuánto pesa la ficha | Los dos: es la versión que sí se puede construir |
| M. Matemática | Cinco teoremas del embudo y la ficha, en Lean | Compila sin trampas o no | Explica el porqué de lo que salga en R |

## Reglas

1. La predicción de Claude queda sellada antes de armar las cajas: `lado-claude/PREDICCION-SELLADA.md.sha256`.
2. Dos equipos a ciegas, Gemini y Codex, reciben cajas idénticas. No ven la apuesta, ni la predicción, ni al otro equipo.
3. Cada agente sella sus propias hipótesis antes de medir.
4. Si una caja R acierta la huella, se abre su sobre para confirmar que solo usó el MP3 y la fórmula. Si usó otra fuente, no cuenta.
5. Nadie borra ni retoca evidencia. Lo que falle se cuenta tal cual.

## Cómo gana cada quien

- **Gana Miguel en la versión fuerte** si alguna caja R acierta la huella de forma limpia.
- **Gana Miguel en la versión derivada** si el caso D acierta la huella.
- **Gana Claude** si ninguna caja R acierta, los dos equipos entregan gemelos comprobados (dos originales distintos que dan el mismo MP3 byte a byte) y el juez dictamina que R es imposible en general.
- Puede pasar que cada uno gane una parte. Eso también es un resultado.

## Límite de la laptop

Cien agentes a la vez no caben: son 16 GB de memoria y ya hubo un pantallazo azul con 13. La avalancha corre de dos en dos, con freno si la memoria libre baja de 3,5 GB. Primera ola: 8 cajas, 4 por equipo. Con lo que cueste esta ola se decide si se sigue hasta 100.

## Dónde está cada cosa

- Cajas y evidencia: `D:\antigravity-trabajo\apuesta-reconstruccion\`
- Lado de Claude (predicción sellada y secretos del orquestador): `lado-claude\`
- Cómo se armaron las cajas: `orquestador\armar_cajas.py`
