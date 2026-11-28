# Dictamen del juez

**DEMOSTRADO / EXACTO.** A acierta al hablar de representaciones digitales de cuatro componentes, objetos con trayectoria y audio estéreo calculado desde una escena. B acierta si exige conservar cualquier combinación de cuatro palabras de 16 bits dentro de solo dos palabras de 16 bits, con el mismo número de tramas y sin información auxiliar. No existe un ganador absoluto para la frase original, que no define «4D» ni una medida de «optimizado».

Una trama reúne las muestras de todos los canales en un instante: es como una fila con una casilla por canal. Cuatro casillas de 16 bits suman 64 bits; dos suman 32. Una ficha es información adicional necesaria para deshacer lo que la base estéreo no conserva.

## Fallo comprobable por definición

En esta tabla, **1** significa que la afirmación formal escrita es verdadera. Las imposibilidades se formulan como negaciones, por eso también llevan 1. «Ninguna acreditada» indica ausencia de demostración en esta entrega, no que ambas posturas sean falsas. En `resultado.json` las subdivisiones conservan los identificadores D1–D5 y sus condiciones explícitas.

| Definición y condición | Quién tiene razón | Afirmación formal | Valor | Prueba y categoría |
|---|---|---|---:|---|
| D1: cuatro canales digitales con variación temporal | A, para la construcción digital | Los WAV entregados tienen PCM16/48 kHz, 720000 tramas, los canales esperados, energía no nula, variación temporal y pico entero ≤29204 | 1 | `pruebas_juez/campo_y_estereo.py` — EXACTO |
| D1: recuperar cuatro canales arbitrarios desde estéreo de igual longitud y profundidad | B | Para todo L:Fin(2^64)→Fin(2^32), no existe R que deshaga L en todas las entradas | 1 | `Dictamen.lean:foa16_no_cabe_en_estereo16` — DEMOSTRADO |
| D1/D3: ficha adicional para cualquier entrada64 | B sobre el límite; compatible con A usando ficha | Si la base tiene32 bits y la recuperación es universal, la ficha tiene al menos32 bits | 1 | `Dictamen.lean:ficha_minima_foa16` — DEMOSTRADO |
| D2: render estéreo que usa el campo temporal entregado | A, para producir el archivo | Repetir el render y el giro desde el campo entregado reproduce exactamente los dos PCM publicados, distintos entre sí | 1 | `pruebas_juez/render_desde_campo.py` — EXACTO en comparación de bits; modelo numérico, sin prueba perceptual |
| D2: guardar sus dos canales | A | Existe identidad reversible de Fin(2^32) en Fin(2^32) | 1 | `Dictamen.lean:d2_binaural_cabe_en_estereo16` — DEMOSTRADO |
| D3: construcción abstracta base32+ficha32 | A | Existen L, ficha y R que separan64 bits en32+32 y recuperan toda entrada | 1 | `Dictamen.lean:reparto_exacto_64_en_32_mas_32` — DEMOSTRADO |
| D3: prototipo corregido y conjunto de casos ensayado | A en ese dominio | Las muestras, bytes, tamaños y controles de la pareja entregada coinciden; el WAV y los casos extremos recuperan la entrada exacta | 1 | `pruebas_juez/mejora_roundtrip.py` — EXACTO |
| D3: lifting original de C interpretado como universal PCM16 | B frente a esa promesa universal; no frente a la existencia de D3 | Existe entrada PCM16 válida que produce L=49151 y se reconstruye mal después de guardarse en PCM16 | 1 | `pruebas_juez/contraejemplo_lifting_c.py` — EXACTO; también `Dictamen.lean:contraejemplo_lifting_desborda_pcm16` |
| D3: base dentro de ±29204, ficha32 y recuperación de todas las entradas64, sin otros bits | B | No existe recuperación universal usando una base con58409² estados y una ficha con2^32 estados | 1 | `Dictamen.lean:headroom_ficha32_no_universal` — DEMOSTRADO |
| D3: ficha32 suficiente para cualquier render elegido previamente | B frente a esa generalización | Si la base es constante, la recuperación universal exige ficha≥64 bits | 1 | `Dictamen.lean:render_constante_exige_ficha64` — DEMOSTRADO |
| D4: objeto digital s,x,y,z | A | Se construyen48000 registros de cuatro enteros16 y se recuperan exactamente de384000 bytes | 1 | `pruebas_juez/objetos_bits.py` — EXACTO |
| D4: estéreo libre más metadatos independientes dentro de los mismos bits PCM | B | Para m≥1, no existe recuperación universal de32N+m bits desde32N bits | 1 | `Dictamen.lean:d4_estereo_mas_metadatos_no_cabe` — DEMOSTRADO |
| D5: cuatro ejes disponibles dentro del modelo que fija solo tres | B, condicional a esa definición | ¬(4≤3) | 1 | `Dictamen.lean:d5_modelo_tres_ejes` — DEMOSTRADO sobre naturales |
| D5: afirmación física literal sobre nuestro universo | Ninguna acreditada por esta comprobación | La comprobación A10 asigna3 y4 como constantes; su predicado da0 con3 y1 con4, sin medir la dimensión física | 1 | `pruebas_juez/limite_prueba_fisica.py` — EXACTO sobre el programa; la conclusión física queda ESPECULATIVA |
| D5: modelo digital de cinco componentes16 dentro de estéreo32 | B | No existe recuperación universal Fin(2^80)→Fin(2^32) | 1 | `Dictamen.lean:cinco_canales_no_caben_en_estereo16` — DEMOSTRADO |
| D5: ficha para el modelo de cinco componentes | B sobre la capacidad requerida | Recuperar80 bits con base32 requiere ficha≥48 bits | 1 | `Dictamen.lean:ficha_minima_espacio4D_16` — DEMOSTRADO |
| D1/D3: anteponer una transformación reversible para evitar la pérdida64→32 | B | Un paso reversible anterior y cualquier paso posterior no eliminan los gemelos del mapa de menor capacidad | 1 | `Dictamen.lean:reversible_antes_no_permite_4D_en_estereo` — DEMOSTRADO |

Para D1, D3 y D4 tomadas con ambas condiciones, el fallo coloquial es **las dos en parte**: construcción posible y conservación universal imposible cuando se prohíben los bits adicionales. Las filas separadas evitan confundir esas proposiciones. La garantía de «optimizado» no tiene función objetivo ni comparación auditiva definida en las posturas; no se adjudica por contar canales.

## Qué se confirma y qué se corrige de C

**DEMOSTRADO.** Sus archivos Lean compilan. Se comprobaron también los axiomas de los teoremas auxiliares que C no imprimía individualmente. Solo aparecen `propext`, `Classical.choice` y `Quot.sound`. La compilación y las órdenes completas están en `compilacion.txt`; el examen de alcance está en `auditoria_formal/informe.md`.

**EXACTO.** El contraejemplo a la extensión universal del lifting de C es:

```text
Entrada (W,X,Y,Z)       = (32767,0,32767,0)
Base calculada (L,R)    = (49151,16384)
Base guardada en PCM16  = (-16385,16384)
Reconstrucción en Int   = (-1,0,-32769,0)
Reconstrucción en PCM16 = (-1,0,32767,0)
```

Se ha ejecutado tanto el cálculo explícito como las funciones originales, copiadas literalmente antes de ejecutarlas. Esto no refuta la existencia de D3 ni el éxito de C con su señal limitada: refuta deducir una garantía universal PCM16 de una prueba sobre `Int`, que representa enteros sin límite de amplitud.

**DEMOSTRADO.** Una cota necesaria no garantiza cualquier diseño. La base constante necesita64 bits de ficha; una base apropiada sí alcanza32. Las cuentas de capacidad incluyen únicamente los bits indicados en cada proposición. Si se añaden cabeceras dependientes del contenido, más muestras, mayor profundidad o un canal oculto, esos son bits adicionales y deben contarse. La compresión de una señal concreta no contradice la imposibilidad universal.

**EXACTO.** Los cocientes2^32 y2^48 son promedios sobre todos los códigos de salida, incluidos los no usados, no el número exacto de gemelos de cada salida de cualquier mapa. `pruebas_juez/presupuestos_bits.py` comprueba las cuentas y un ejemplo de fibras de tamaños desiguales.

**MEDIDO / EXACTO.** La auditoría comando por comando y los fallos de rutas están en `RESULTADO.md` y `auditoria_calculos/informe.md`. Falta `original.pcm`, por lo que no se atribuye una regeneración del campo desde el original. Sí se verifican los WAV recibidos y se repiten los renders desde ese campo. El modelo usa filtros sintéticos; presencia de señal en Z no demuestra percepción humana de altura.

## Mejora que debe construirse: ya disponible como prototipo

**EXACTO.** `mejora_juez/` implementa **estéreo compatible con ficha modular exacta**. El cambio consiste en definir explícitamente las operaciones de16 bits y recuperar Y con signo antes de dividirlo entre dos. Es como un contador que vuelve al comienzo al llegar a su límite: el decodificador conoce esa vuelta y la deshace. La ficha conserva X,Z; no se recorta ni se descarta información de la entrada aceptada.

**Entrada:** WAV RIFF canónico de44 bytes, PCM16 little-endian, cuatro canales W,X,Y,Z. El ejemplo es de48 kHz y720000 tramas. El constructor exige que la mezcla estéreo, antes de envolver los valores, quede dentro de±29204; rechaza entradas que incumplan ese requisito de escucha. Las funciones de recuperación también se ensayan con valores extremos, aunque estos no garantizan calidad sonora.

**Salida y bits:** para N tramas, `base_estereo.wav` contiene32N bits PCM más352 bits de cabecera; `ficha_exacta.jz4d` contiene32N bits más832 bits de cabecera. Total: **64N+1184 bits**. La ficha contiene firma, versión, tamaño, flags, tasa, número de tramas, profundidad, canales, identificador de transformación, reservado y dos huellas de256 bits. La tabla de cada campo, sus desplazamientos y las fórmulas completas están en `mejora_juez/ESPECIFICACION.md`. La exactitud del perfil corresponde al WAV canónico aceptado, no a metadatos arbitrarios que el perfil rechaza.

**EXACTO en el ejemplo:** base2880044 bytes; ficha2880104 bytes; pareja5760148 bytes; pico28484; errores0 en2880000 muestras; `campo_recuperado.wav` idéntico al de entrada. FLOW `store` añade49 bytes por archivo: la pareja archivada ocupa5760246 bytes. Este modo conserva y verifica; no se presenta como ahorro de espacio. Los porcentajes de C pertenecen a experimentos distintos.

**Comprobación:** `python -B pruebas_juez/mejora_roundtrip.py` debe imprimir1. Verifica el WAV completo,2401 combinaciones de extremos, los65536 valores de Y dentro de una secuencia definida, dos casos de desbordamiento, la secuencia vacía, corrupción de campos y decodificación FLOW. No se afirma que enumerar esos casos equivalga a probar todas las entradas posibles. El argumento algebraico del formato está explicado; no se presenta como prueba Lean de esa implementación.

**MEDIDO.** FFprobe identifica la base como PCM16 estéreo48 kHz de15 segundos; FFmpeg la decodifica con salida0 hacia un destino nulo. Puede escucharse con audífonos normales desde un reproductor WAV, pero no se reprodujo durante este trabajo. Percepción espacial y superioridad sonora quedan **ESPECULATIVAS** hasta ensayarlas con oyentes.

**Reproducción local:** `python -B mejora_juez/construir.py` vuelve a generar el prototipo dentro de esa carpeta usando una copia de FLOW; `python -B verificar_entrega.py` comprueba todos los entregables, pruebas, Lean e integridad. No se instala nada ni se necesita internet. La implementación y el formato son suficientemente pequeños para construirse y revisarse en una tarde; no hace falta integrar un nuevo códec en FLOW para usar la pareja.
