# Auditoría formal independiente

Se copiaron y compilaron los dos archivos Lean encontrados en el alcance: `material/oculta/pruebas/Teoremas4D.lean` y `material/herramientas/Teoremas.lean`. Ambas compilaciones terminaron con código **0**. Los originales no se modificaron. Las copias, las huellas, las órdenes, las salidas estándar, las salidas de error y los códigos están en esta carpeta y en `../compilacion.txt`.

Además se generaron copias de auditoría que añaden `#print axioms` a **todos** los teoremas originales, incluidos los auxiliares que el tercero no imprimía. También compilaron con código **0**. Solo aparecen `propext`, `Classical.choice` y `Quot.sound`; algunos teoremas no requieren ninguno. No se encontraron usos de los términos prohibidos fuera de comentarios.

`../Dictamen.lean` es autónomo, sin importaciones ni Mathlib. Incorpora las demostraciones de C con su procedencia explícita, conserva sus enunciados y añade precisiones del Juez. Tiene **36 teoremas**, todos con `#print axioms`; compila con código **0**. La inspección sintáctica y los resultados completos constan en `verificacion_formal.json`.

## Qué demuestran realmente las afirmaciones Lean de C

| Afirmación | Valor declarado | Qué reproduce el código Lean | Límite de la conclusión |
|---|---:|---|---|
| A2 | 0 | No existe recuperación universal exacta de 64 bits arbitrarios a partir de 32 bits. | Se supone igual presupuesto total, igual cantidad de tramas y ninguna ficha oculta. No prohíbe comprimir señales particulares ni permitir salida variable o más larga. |
| A3 | 0 | Un paso reversible anterior y cualquier paso posterior no quitan las colisiones de un mapa 64→32. | El teorema es condicional a la reversibilidad del paso previo; no comprueba por sí mismo la implementación de Toroide o de `formula.py`. |
| A5 | 1 | Una palabra de 32 bits se puede conservar exactamente como palabra de 32 bits mediante la identidad. | No prueba una experiencia auditiva tridimensional. La imposibilidad de recuperar cuatro canales se refiere a cuatro palabras independientes en el dominio completo; puede haber subconjuntos restringidos invertibles. |
| A6 | 1 | Existen un reparto abstracto 64=32+32 y una biyección de lifting sobre enteros sin límite (`Int`). | **No demuestra que la salida de ese lifting concreto quepa siempre en PCM de 16 bits.** Tampoco demuestra calidad perceptual. Su lectura universal de “estéreo16+ficha16, cualquier entrada16” queda refutada por el contraejemplo descrito abajo. |
| A7 | 0 | No hay recuperación universal 64→32; si se conservan cuatro canales arbitrarios de igual anchura en 32 bits, cada uno tiene como máximo 8 bits. | Es un límite de capacidad. No mide la fidelidad subjetiva de pasar a 8 bits. |
| A9 | 0 | Cuatro números arbitrarios de 16 bits no caben en 32; tampoco caben `32*N+m` bits independientes en `32*N` cuando `m≥1`. | Deben contarse todos los bits independientes. Una cabecera o ficha adicional sí proporciona capacidad adicional, por lo que el teorema no prohíbe archivos estéreo con metadatos separados de los bits PCM. |
| A11 | 0 | Cinco canales arbitrarios de 16 bits no caben sin pérdida en 32; una ficha debe tener al menos 48 bits por trama. | La hipótesis de cinco componentes define el modelo digital. No prueba que exista, o que sea imposible físicamente, un universo acústico de cuatro ejes. |

En la columna de reproducción formal, las siete comprobaciones de compilación son satisfactorias. No se debe convertir ese éxito de compilación en una verificación de todas las frases en lenguaje natural. A6 es el caso relevante: hay una diferencia entre el tipo `Int` del teorema y el tipo PCM16 anunciado.

## Contraejemplo exacto de A6

Tomando `W=32767`, `X=0`, `Y=32767`, `Z=0` y filtros nulos, todas las entradas son PCM16 válidas. El lifting de C produce:

- `R0 = 32767 - (32767 // 2) = 16384`.
- `L0 = 16384 + 32767 = 49151`.

`49151 > 32767`: no es PCM16 con signo. Los teoremas `contraejemplo_entrada_cabe_pcm16` y `contraejemplo_lifting_desborda_pcm16` verifican exactamente esas afirmaciones, sin axiomas. Recortar o convertir ese resultado a 16 bits cambia el algoritmo; la demostración sobre enteros no justifica esa operación. Una versión modular se podría diseñar y demostrar aparte, pero no se ha presentado como parte de esta auditoría.

El contraejemplo no niega que el prototipo de C funcione para una señal de amplitud limitada. Niega la extensión universal a cualquier combinación de cuatro canales PCM16.

## Necesidad, suficiencia y margen de amplitud

- `ficha_minima_foa16` demuestra que hacen falta **al menos** 32 bits de ficha para recuperar cualquier entrada de 64 bits desde una base de 32.
- `reparto_exacto_64_en_32_mas_32` demuestra que **existe** una elección de base y ficha que alcanza esa cota. No exige que dicha base sea un render binaural deseado.
- `render_constante_exige_ficha64` demuestra que una base constante necesita **64** bits de ficha. Por tanto, la cota mínima global de 32 no es suficiente para cualquier render elegido previamente.
- `base_restringida_mas_ficha32_insuficiente` demuestra que una base que permita menos de `2^32` estados, junto con una ficha de 32 bits, no cubre todas las entradas arbitrarias de 64 bits.
- `headroom_numero_estados` comprueba exactamente `58409^2 * 65536^2 < 65536^4`. Hay 58409 valores enteros entre −29204 y 29204, ambos incluidos. `headroom_ficha32_no_universal` conecta ese tamaño de alfabeto con la imposibilidad de recuperación universal. Se trata de una cuenta entera; convertir un umbral de dB a amplitud es una cuestión separada.

Para especificar una mejora correcta se debe elegir una de estas condiciones: restringir explícitamente el dominio de entrada; admitir más bits de ficha o excepciones; o demostrar otra transformación sobre palabras finitas. No se puede prometer a la vez entrada PCM16 arbitraria, base de amplitud restringida, ficha fija de 32 bits y recuperación universal.

## D5 y el alcance físico

`d5_modelo_tres_ejes` demuestra `¬(4≤3)` y `d5_modelo_cuatro_ejes` demuestra `4≤4`. Ambos son cálculos sobre números naturales, sin axiomas. La cantidad de ejes del mundo que se quiere representar es una **premisa del modelo**. Ninguno verifica experimentalmente cuántos ejes tiene nuestro universo ni resuelve todas las posibles teorías físicas.

Por esa razón, el 0 del cálculo original de C sobre D5 solo reproduce una consecuencia de su asignación previa de tres ejes. El fallo físico literal necesita una etiqueta de no demostrado con la evidencia disponible; el fallo condicional “en un modelo con solo tres ejes no hay cuatro ejes independientes” sí es exacto.

## Reproducción

Desde la carpeta JUEZ:

```powershell
python -B auditoria_formal/construir_dictamen.py
python -B auditoria_formal/compilar_dictamen.py
python -B auditoria_formal/auditar_fuentes.py
```

También se puede compilar directamente sin regenerar nada:

```powershell
& 'D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe' Dictamen.lean
```

Los programas auxiliares de esta carpeta son herramientas de auditoría, no forman parte de `pruebas_juez/` y no se anuncian como pruebas que impriman un único bit.
