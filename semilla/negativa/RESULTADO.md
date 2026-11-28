# RESULTADO — NEGATIVA

**Veredicto:** la negación absoluta de «una semilla puede reconstruir todo» no se sostiene. **A gana** si se refiere a reconstruir un objeto concreto con suficiente información, y también gana para este audio con una semilla comprimida más corta que el original. **B gana** frente a la promesa universal de reconstruir cualquier archivo mediante una semilla siempre más corta, con decodificador fijo y sin información oculta.

**MEDIDO — semilla más corta encontrada: 1 325 629 bytes**, en [semilla-mas-corta-encontrada.flac](pruebas/semilla-mas-corta-encontrada.flac). Reconstruye exactamente los **2 880 000 bytes** originales. Ahorra **1 554 371 bytes (53.971215 %)**. Es el mínimo entre las 67 representaciones completas válidas ensayadas, **no un mínimo absoluto demostrado**.

**Definiciones.** Semilla es la cadena completa de bytes que recibe un decodificador determinista declarado, con parámetros, cabeceras, longitud, método y residuos necesarios. Reconstruir es igualdad de todos los bytes PCM, en orden, con ambos canales intactos. «Todo» se separa en: todo un archivo; cada archivo de longitud n, con semillas posiblemente diferentes; todas las cadenas finitas; los objetos de una familia generadora; y una enumeración. El universo físico no se modeló. «Corta» significa aquí menos bytes que el original; «unos pocos parámetros» exige algo adicional.

El código genérico de Python, NumPy, FFmpeg, FLOW y los decodificadores se comparte y no se suma al tamaño de la semilla, igual para todos los candidatos. Las cifras no son tamaños de programas autónomos. Ningún código particular incluye el audio, y el decodificador ganador se ejecuta aparte con el acceso a `material/audio/` bloqueado. Si una supuesta semilla depende de una tabla que contiene el audio, esa tabla es información particular y también debe contarse.

**DEMOSTRADO — límite universal.** Para n bytes hay 256^n objetos. Las semillas de todas las longitudes menores, incluida la vacía, son

`S(n) = 1 + 256 + ... + 256^(n-1) = (256^n - 1)/255 < 256^n`.

Lean prueba `255*S(n)+1 = 256^n` y que ningún decodificador desde esas S(n) posibilidades cubre todos los objetos. Un decodificador que rechaza algunas semillas tiene todavía menos salidas. Para este tamaño de audio, n = 2880000 y los objetos posibles son 2^23040000; esto no implica que el audio particular sea incomprimible. Una sola semilla fija tampoco produce dos salidas distintas sin otra entrada. Las colisiones impiden una inversa exacta; una transformación reversible no añade las distinciones perdidas; una ficha auxiliar de f bits cuenta en la cota a <= b+f.

**DEMOSTRADO — soporte formal.** Hay 27 declaraciones auditadas en [Negativa.lean](pruebas/Negativa.lean), incluida la copia de los teoremas entregados y las pruebas nuevas. Compilaron en Lean 4; la unión de axiomas usados es exclusivamente `propext`, `Classical.choice`, `Quot.sound`. No hay `sorry`, admisiones, axiomas propios ni `native_decide`. También se prueba por diagonalización que ningún catálogo numerado contiene todas las secuencias binarias infinitas. Esto no impide describir algunas secuencias infinitas concretas, como todos ceros, posición por posición.

**EXACTO — herramientas reversibles.** Se comprobaron todas las 65 536 palabras para F con c = 1, 36, 221, 250 y para Toroide C-4. Cada transformación dio 65 536 salidas diferentes, con cero errores en ambas composiciones con su inversa. El alcance comprobado es 16 bits y esas constantes; no se extrapola a otros anchos o a todas las constantes. Permutar palabras conserva sus posibilidades; su utilidad para comprimir datos estructurados es una cuestión adicional.

**EXACTO — intento real de semillas paramétricas.** Se realizaron 330 comprobaciones sobre la secuencia intercalada y los dos canales, con 11 observaciones biyectivas: identidad, las cuatro F, sus inversas y C-4 en ambos sentidos. Se ensayaron recurrencias F para cualquier c módulo 65 536 mediante resolución del parámetro, recurrencias C-4, polinomios modulares de grados 0 a 4 y congruencias lineales generales. Hubo cero recetas exactas. Los 33 casos lineales se descartaron al comprobar prefijos de 64 muestras; las otras 297 comprobaciones examinaron las relaciones a lo largo de la secuencia completa.

Además se escribieron y ejecutaron cuatro semillas reales **de 19 bytes** para la secuencia intercalada: F, inversa F, C-4 e inversa C-4. Las dos primeras fallan ya en la muestra de índice 2 y las otras en la de índice 1; los índices empiezan en cero. Se conservan semillas, salidas incorrectas y recuentos. **No se presentan esos 19 bytes como una reconstrucción válida.** Seis controles sintéticos de 8192 bytes sí se reconstruyen con 19 bytes, mostrando un caso positivo verificable.

Hay un certificado todavía más amplio para este modelo: en el canal izquierdo las muestras de índices 4045 y 11440 son ambas 0, pero sus sucesoras son 373 y 516. Una función determinista del mismo estado no puede dar esos dos sucesores. También hay certificados en el canal derecho y en la secuencia intercalada. Esto descarta cualquier recurrencia autónoma cuyo único estado observado sea una palabra de 16 bits, incluso tras una biyección fija. **No descarta** estados mayores, un reloj, memoria adicional, otros generadores ni programas cortos diferentes.

**MEDIDO — búsqueda de residuos.** Se cribaron 990 combinaciones sobre cuatro segmentos de 4096 tramas, 65 536 bytes en total. Se probaron 11 transformaciones, tres disposiciones de canales, cinco órdenes de diferencias, separación opcional de bytes y zlib/bz2/LZMA. Se codificaron y decodificaron por completo 57 candidatos elegidos por la regla guardada en el script. Todos recuperaron el PCM exactamente. El mejor propio ocupa 1 658 191 bytes, incluidos 23 de cabecera: canales separados, diferencias de orden 3, separación de bytes y LZMA, sin F ni C-4. La criba no certifica el mínimo de las 990 configuraciones sobre el archivo completo.

**MEDIDO — comparación de archivos completos.**

| Representación | Bytes completos | Tamaño respecto al PCM | Reconstrucción exacta |
|---|---:|---:|---|
| PCM original | 2 880 000 | 100.0000 % | Sí |
| Semilla propia BSE1: diferencias de orden 3 + LZMA | 1 658 191 | 57.5761 % | Sí |
| FLOW auto | 1 656 582 | 57.5202 % | Sí |
| FLOW enigma-native | 1 624 921 | 56.4209 % | Sí |
| FLOW enigma / enigma-pareja, incorpora FLAC | 1 325 760 | 46.0333 % | Sí |
| FLAC nivel 12, Rice exacto, metadatos mínimos; GANADOR | 1 325 629 | 46.0288 % | Sí |

Se ensayaron cuatro perfiles FLOW y seis FLAC. `flow_bytes` en el JSON es el mejor FLOW medido, **1 325 760**, con FLAC incorporado; el mejor FLOW nativo ocupa **1 624 921**. La diferencia de **131 bytes** entre el mejor FLOW y el FLAC directo corresponde a la envoltura adicional de FLOW, que también conserva el WAV artificial de 44 bytes de cabecera. No se atribuye a una mejor predicción del FLAC directo.

El mejor FLAC usa nivel 12 y cálculo exacto de parámetros Rice. La salida inicial de FFmpeg ocupa 1 325 677 bytes; la función entregada `_packed_stream` retira 48 bytes de metadatos opcionales. Se conservan los dos archivos. El ganador sigue siendo un FLAC válido, con su cabecera STREAMINFO de 42 bytes, geometría, comprobación MD5 y todas sus tramas. Se decodificó y se comparó por igualdad directa con el original; las huellas son referencias adicionales, no el único criterio de igualdad.

**EXACTO — identificación.** PCM SHA-256: `d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05`. Semilla ganadora SHA-256: `bbc9faed8afc269cea6305e6d53715788e4b2514dac1ecbb29c06b8f882277ef`. Tamaño relativo exacto: `1325629/2880000`. Ahorro relativo exacto: `1554371/2880000`. Los porcentajes de la tabla están redondeados.

**Casos precisos donde gana A.**

1. Sin requisito de brevedad: para cada archivo finito x, la semilla x y el decodificador identidad lo reconstruyen.
2. Para todo el PCM concreto entregado: una semilla FLAC de 1325629 bytes reconstruye exactamente sus 2880000 bytes; también es más corta.
3. Para señales de una familia generadora conocida: los seis controles F de 8192 bytes se reconstruyen con 19 bytes de parámetros y cabecera.
4. Para x perteneciente a la imagen de un generador ejecutable fijo G, al proporcionar la semilla s correspondiente y ejecutar G(s) hasta terminar.
5. Con información lateral suficiente: si la pareja (salida, ficha) distingue las entradas y se dispone de un decodificador ejecutable correcto. La ficha y cualquier tabla específica deben contarse.
6. Para una secuencia infinita computable concreta, como todos ceros, al pedir un prefijo finito o el valor de una posición. Emitir toda la secuencia no termina.
7. Si todo significa enumerar las cadenas finitas: un algoritmo puede listarlas por longitud y orden de bytes. Seleccionar una en particular vuelve a exigir su índice o una descripción equivalente.

**ESPECULATIVO / NO DETERMINADO.** No sabemos cuál es la semilla mínima absoluta del audio ni si existe una receta de unos pocos parámetros fuera de las familias ensayadas. No identificamos su proceso original de creación. No hay base para llamarlo aleatorio, incomprimible o generado por una fórmula concreta. Tampoco se afirma nada sobre reconstruir todo el universo físico. No se asignó un valor 0 a estas incógnitas.

**Afirmaciones binarias y reproducción.** Las 17 afirmaciones, sus valores 0/1, tipos, evidencia y órdenes exactas figuran en [resultado.json](resultado.json) y en [ALEGATO.md](ALEGATO.md). Una afirmación con valor 0 tiene una negación demostrada o un contraejemplo exacto; no significa simplemente que no se halló prueba.

Desde esta carpeta, la auditoría conjunta se ejecuta con:

```powershell
python -B pruebas/verificar_entrega.py
```

Reconstrucción del ganador, sin leer el original:

```powershell
python -B pruebas/reconstruir.py pruebas/semilla-mas-corta-encontrada.flac pruebas/reconstruido.pcm
```

Para repetir todas las búsquedas y mediciones: `python -B pruebas/reproducir_todo.py`. Las órdenes individuales están en el alegato y los argumentos completos de FFmpeg se conservan en sus registros JSON. No hace falta instalar nada ni conectarse a internet. Las dependencias son las entregadas en `material/entorno.txt` y las bibliotecas permitidas.

**Integridad y estado:** auditoría conjunta correcta. `HIPOTESIS-SELLADAS.md` y su huella se escribieron antes de calcular o medir y permanecen intactos. Se verificó el sello de entrada antes de trabajar y se comprueba de nuevo al finalizar. No se modificó `material/`; no se borraron archivos de trabajo. Los temporales que FLOW normalmente borraría se redirigieron y conservaron dentro de `pruebas/flow-hibrido/` mediante una adaptación de infraestructura en memoria, sin cambiar el código entregado ni los parámetros de compresión. Véase también [bitacora.md](pruebas/bitacora.md).

**Salvedad de procedimiento:** el listado y la lectura inicial usaron `rg --files` y `Get-Content`, además de los programas de cálculo de R4. Si R4 excluye también cualquier ejecutable auxiliar para listar archivos, `rg` fue una desviación de esa lectura estricta. Solo listó rutas de esta carpeta. La huella creada antes de calcular es `HIPOTESIS-SELLADAS.md.sha256`; `HIPOTESIS-SELLADAS.sha256` es una copia idéntica añadida al preparar la entrega, sin modificar el sello original.

Para practicar: decodifica la semilla ganadora con la orden anterior y compara su longitud y sus bytes con `material/audio/original.pcm`.
