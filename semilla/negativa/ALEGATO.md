# ALEGATO — defensa honesta de la postura B

La postura original dice solamente «Una semilla (seed) puede reconstruir todo». No exige brevedad, no fija decodificador y no especifica el significado de todo. Su negación absoluta es falsa bajo la interpretación normal de una descripción suficiente de un objeto finito. Mi defensa se limita a una proposición fuerte que sí es falsa: que todo archivo puede describirse con menos bytes, usando una regla de lectura fija y sin transferir la información faltante a otro sitio.

**1. Cuantificadores y coste.** Sea D una regla determinista de lectura. La afirmación `para cada x existe s con D(s)=x` es compatible con la identidad s=x. La afirmación `existe s tal que para cada x, D(s)=x` obliga a que todos los x sean iguales y falla ante dos archivos diferentes. La afirmación `para cada archivo x de n bytes existe s con |s|<n y D(s)=x` falla por conteo. Un generador diferente elegido para cada x no salva esta última promesa: si su código o tabla contienen información particular de x, deben incorporarse al coste. Todos estos casos permiten trabajo y tiempo de cómputo; más tiempo no crea nuevas semillas posibles para el mismo decodificador.

Un archivo de n bytes es una secuencia ordenada; se identifica con un entero de `Fin (256^n)` mediante base 256, conservando su longitud y los ceros iniciales. La concatenación de los espacios de semillas de longitud 0, 1, ..., n-1 tiene la cuenta recursiva `S(0)=0`, `S(n+1)=S(n)+256^n`. En Lean se demuestra para todo n `255*S(n)+1=256^n`, luego `S(n)<256^n`. Es insuficiente incluso usando semillas de longitud variable; contar únicamente semillas de una longitud fija habría sido una prueba más débil.

**2. Información perdida y transformaciones.** Si E(x)=E(y) con x distinto de y, D(E(x)) y D(E(y)) son el mismo resultado. No pueden ser a la vez x e y. Los teoremas entregados y las pruebas nuevas comprueban esta contradicción, la persistencia de colisiones al componer los pasos indicados y la cota de información auxiliar `a <= b+f`. La operación reversible puede hacer más fácil que otro códec aproveche una regularidad del archivo, pero no demuestra que todas las entradas se vuelvan más pequeñas.

Las cinco comprobaciones exhaustivas de 16 bits confirman reversibilidad de las herramientas en su alcance indicado. No afirmo que una biyección pierda información: precisamente conserva las 65 536 posibilidades. Tampoco niego que una transformación concreta pueda ayudar en otro archivo. En esta búsqueda no superó al mejor formato sin transformación.

**3. Intento falsable sobre el audio.** `buscar_generadores.py` no prueba semillas al azar sin criterio. Para la recurrencia `y = F_c(x)` resuelve

`c = ((y XOR (x >> 1)) - x) * inversa_modular(2*x+1, 65536) mod 65536`.

Como `2*x+1` es impar, existe una única solución módulo 65 536 para el primer par. Así se cubren todos los c posibles de ese modelo sin enumerar combinaciones redundantes. El primer estado queda fijado por la primera muestra. Para una observación biyectiva conocida se aplica antes su inversa. Después se verifican todas las transiciones; un incumplimiento refuta la receta completa. La recurrencia inversa se verifica intercambiando el par. Las congruencias lineales se resuelven con el máximo común divisor y se conservan todas las pendientes compatibles antes de comprobar el prefijo. Las hipótesis de memoria y observación son esenciales.

Las cuatro semillas BGS1 de 19 bytes son archivos reales con firma, geometría, modo, estado inicial y parámetro. Ejecutarlas demuestra su fracaso sobre el original. Los seis controles positivos demuestran reconstrucción correcta en una familia de señales donde A sí gana. Las semillas fallidas y sus salidas se conservan. No se utiliza la coincidencia de unas primeras muestras como criterio de éxito.

El certificado de sucesores distintos tiene un alcance más fuerte que esos cuatro ensayos: el mismo estado 0 no puede ir unas veces a 373 y otras a 516 mediante una función fija del estado. Una biyección de observación no evita el problema. Esto excluye ese modelo de estado, no todas las máquinas con 16 bits visibles: una máquina con contador, más memoria o estados ocultos diferentes puede emitir la misma muestra y después resultados diferentes.

**4. Residuos, controles y comparación.** BSE1 conserva la información que no explica la predicción. Tiene 23 bytes de cabecera; las diferencias se calculan módulo 65 536, y sumarlas repetidamente invierte el proceso sin redondear. Se guardan condiciones iniciales en el propio flujo. Cada candidato completo se decodifica y compara con el PCM. La criba considera 990 configuraciones en 65 536 bytes distribuidos en cuatro segmentos. Se eligen las 24 mejores del cribado, la mejor de cada pareja transformación/compresor y tres controles simples; tras eliminar duplicados quedan 57 candidatos completos. La regla está en el código y no se vende como optimización exhaustiva del audio entero.

La mejor representación propia pesa 1 658 191 bytes. Los cuatro perfiles FLOW son auto, enigma-native, enigma y enigma-pareja. Los seis perfiles FLAC son niveles 0, 5, 8, 12, nivel 12 con Rice exacto y el perfil Cholesky de las herramientas. El resultado más pequeño es 1 325 629 bytes. FLOW con FLAC queda a 131 bytes del FLAC directo; los métodos nativos se muestran aparte. No se compara un payload sin cabecera contra un contenedor entero ni se oculta que el mejor FLOW utiliza FLAC.

Se guardan el PCM, los candidatos y las reconstrucciones de referencia; otros candidatos se validan en memoria. La auditoría conjunta vuelve a decodificar las 67 representaciones completas. La huella SHA-256 identifica los datos, pero el éxito se decide comparando las cadenas completas. El decodificador de la semilla ganadora no lee el archivo original ni la geometría externa.

**5. Qué concede B.**

1. Sin requisito de brevedad: para cada archivo finito x, la semilla x y el decodificador identidad lo reconstruyen.
2. Para todo el PCM concreto entregado: una semilla FLAC de 1325629 bytes reconstruye exactamente sus 2880000 bytes; también es más corta.
3. Para señales de una familia generadora conocida: los seis controles F de 8192 bytes se reconstruyen con 19 bytes de parámetros y cabecera.
4. Para x perteneciente a la imagen de un generador ejecutable fijo G, al proporcionar la semilla s correspondiente y ejecutar G(s) hasta terminar.
5. Con información lateral suficiente: si la pareja (salida, ficha) distingue las entradas y se dispone de un decodificador ejecutable correcto. La ficha y cualquier tabla específica deben contarse.
6. Para una secuencia infinita computable concreta, como todos ceros, al pedir un prefijo finito o el valor de una posición. Emitir toda la secuencia no termina.
7. Si todo significa enumerar las cadenas finitas: un algoritmo puede listarlas por longitud y orden de bytes. Seleccionar una en particular vuelve a exigir su índice o una descripción equivalente.

La enumeración de cadenas finitas, citada como caso posible, es un cambio de objeto de salida: se puede recorrer n=0,1,2,... y, para cada n, los enteros de 0 a 256^n-1 escritos con n bytes. Cada cadena aparece a una altura finita del recorrido. No se ha reconstruido por ello una cadena elegida sin aportar su índice. En cambio, todas las secuencias infinitas ni siquiera admiten un catálogo numerado: dada cualquier D, la secuencia cuyo bit n es la negación de D(n)(n) queda fuera del catálogo. Lean verifica esa diagonalización. Una secuencia computable concreta sigue siendo accesible posición por posición.

La inversa de una codificación inyectiva existe matemáticamente sobre su imagen; la prueba general usa elección clásica y no promete algoritmo ni eficiencia. Para un códec práctico exigimos además un decodificador ejecutable. Los códecs ensayados sí se ejecutaron; una mera existencia formal no sustituye ese experimento.

**6. Afirmaciones con valor y comprobación.** Valor 1 significa verdadera en el alcance expresado. Valor 0 significa que se demuestra la negación; no se asigna 0 a las preguntas que siguen abiertas.

| ID | Valor | Tipo | Enunciado | Evidencia |
|---|---:|---|---|---|
| B1 | 1 | lean | Para un decodificador fijo y n positivo, las semillas de menos de n bytes no alcanzan todos los archivos de n bytes. | Negativa.cuenta_exacta; Negativa.no_cobertura_corta |
| B2 | 0 | lean | Una misma semilla, sin otra entrada, puede producir dos archivos distintos bajo el mismo decodificador determinista. | Negativa.semilla_fija_unica demuestra la negación |
| B3 | 1 | lean | Si una codificación asigna el mismo código a dos objetos distintos, carece de inversa exacta universal. | Negativa.colisiones_irrecuperables |
| B4 | 0 | lean | Anteponer una transformación con la inversa indicada y aplicar cualquier función después separa una pareja de entradas que la reducción confundía. | Negativa.transformar_no_separa conserva esa pareja de gemelos |
| B5 | 1 | lean | Recuperar todas las entradas de a bits mediante una salida de b bits y una ficha de f bits exige a <= b+f. | Negativa.bits_laterales_necesarios |
| B6 | 1 | calculo | F para c=1,36,221,250 y Toroide C-4 son permutaciones de las 65536 palabras de 16 bits; sus inversas funcionan en ambos sentidos. | pruebas/inspeccion.json: transformaciones |
| B7 | 0 | calculo | El audio completo, intercalado o cada canal por separado, puede ser la trayectoria de un único estado de 16 bits observado directamente o mediante una biyección fija, sin reloj ni otra entrada. | pruebas/generadores.json: certificados_estado_16_bits; Negativa.no_recurrencia_un_estado |
| B8 | 1 | calculo | Las 330 comprobaciones de familias/configuraciones descritas no encontraron una receta exacta para las secuencias ensayadas. | pruebas/generadores.json; alcance limitado a las familias declaradas |
| B9 | 1 | calculo | Los cuatro archivos de semilla BGS1 de 19 bytes ensayados no reconstruyen el audio original. | pruebas/parametricas.json: audio_original |
| B10 | 1 | medicion | Entre las 67 representaciones completas válidas medidas, la menor ocupa 1325629 bytes y reconstruye los 2880000 bytes del PCM. | pruebas/verificacion-final.json; no afirma un mínimo absoluto |
| B11 | 0 | lean | Existe un catálogo D: Nat -> (Nat -> Bool) que incluye todas las secuencias booleanas infinitas. | Negativa.diagonal_infinita demuestra la negación |
| A1 | 1 | lean | Cada cadena finita de bytes tiene una semilla que la reconstruye si no se exige que sea más corta: ella misma bajo el decodificador identidad. | Negativa.cada_objeto_tiene_semilla; Negativa.identidad_reconstruye |
| A2 | 1 | calculo | Seis controles sintéticos de 8192 bytes generados por F se reconstruyen exactamente con semillas BGS1 de 19 bytes. | pruebas/parametricas.json: controles_positivos_sinteticos |
| A3 | 1 | lean | Una codificación inyectiva sobre un dominio con elemento por defecto admite matemáticamente una inversa sobre su imagen. | Negativa.inyectiva_tiene_inversa; no asegura computabilidad ni rapidez |
| A4 | 1 | lean | La receta constante false define el valor de cada posición de una secuencia infinita concreta. | Negativa.ceros_infinitos; no significa terminar de emitir infinitos bits |
| A5 | 1 | lean | Pertenecer a la imagen de un generador G significa disponer de alguna semilla s con G(s)=x; bajo esa condición x es reconstruible por G. | Negativa.generado_reconstruible; condición explícita, no una garantía para objetos arbitrarios |
| A6 | 1 | lean | Existe un catálogo indexado por números naturales que contiene todas las cadenas finitas de bytes, representadas con longitud explícita. | Negativa.catalogo_finito; seleccionar una entrada exige suministrar su índice |

Las órdenes exactas por afirmación están en `resultado.json`. Para los teoremas se ejecuta `python -B pruebas/verificar_lean.py`, que concatena una copia textual de `material/herramientas/Teoremas.lean` con `pruebas/Adicionales.lean` y llama al compilador entregado. Se puede compilar directamente en PowerShell:

```powershell
& 'D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe' pruebas/Negativa.lean
```

Para reproducir los cálculos y mediciones individualmente:

```powershell
python -B pruebas/inspeccion.py
python -B pruebas/buscar_generadores.py
python -B pruebas/intentos_parametricos.py
python -B pruebas/medir_codecs.py flow
python -B pruebas/medir_codecs.py flac
python -B pruebas/medir_flow_hibrido.py
python -B pruebas/buscar_residuos.py
python -B pruebas/generar_entrega.py
python -B pruebas/verificar_entrega.py
python -B pruebas/generar_entrega.py
```

El modo `-B` evita escribir cachés Python dentro de `material/`. La alternativa de una sola orden es `python -B pruebas/reproducir_todo.py`. Las búsquedas generan y sobrescriben sus productos derivados; no cambian los datos sellados ni las hipótesis. Para una auditoría del sobre original conviene ejecutar primero solo `verificar_entrega.py`, o repetir toda la búsqueda en una copia completa de esta carpeta.

**7. Límites.** Las mediciones demuestran existencia de las representaciones obtenidas; los fallos refutan las recetas concretas y el certificado refuta su modelo de estado. Nada de esto demuestra que no exista otro programa muy corto para el audio. No se aplica una supuesta entropía empírica como cota absoluta, ni se infiere aleatoriedad de que un compresor falle. Los tamaños dependen de las versiones registradas y de los perfiles; no incluyen los ejecutables compartidos. La conclusión universal se apoya en el teorema de conteo, no en extrapolar este archivo a todos los posibles.
