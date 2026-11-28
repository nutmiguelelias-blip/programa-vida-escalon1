# Resultado del juez

**DEMOSTRADO / EXACTO. La parte central de C es correcta sobre información digital, pero no prueba todas sus interpretaciones físicas, perceptivas o universales.** Se pueden construir cuatro canales, una escena con trayectoria y una salida estéreo. No se pueden recuperar todas las combinaciones de 64 bits a partir de solo 32 bits, sin información adicional. La entrega incluye el fallo por definición, sus pruebas y un prototipo corregido.

`DICTAMEN.md` contiene la tabla completa de **17 proposiciones**, sus valores y pruebas, y la especificación de la mejora. `resultado.json` contiene exactamente las claves solicitadas. `Dictamen.lean` reúne **36 teoremas**; `pruebas_juez/` contiene **7 programas** que imprimen un único bit.

## Fallo entre A y B

| Significado de «4D» | Fallo y alcance probado | Clasificación |
|---|---|---|
| D1: cuatro componentes digitales W,X,Y,Z que cambian con el tiempo | **A** para construirlos; **B** si se exige recuperar cualquier entrada de 64 bits desde estéreo de solo 32 bits. Existen los archivos y cumplen sus condiciones digitales; la reducción universal sin pérdida es imposible | EXACTO / DEMOSTRADO |
| D2: salida estéreo calculada desde una escena temporal | **A** para generar y guardar esa salida. Se repitieron los dos renders desde el campo entregado, con igualdad de muestras; dos canales de 16 bits caben en 32 bits por trama | EXACTO / DEMOSTRADO |
| D3: base estéreo y ficha adicional | **A** con ambas piezas; **B** frente a conservar cualquier entrada completa usando solamente el estéreo. Existe reparto exacto 32+32; la garantía del lifting original sobre enteros no se extiende automáticamente a PCM16 | DEMOSTRADO / EXACTO |
| D4: fuente y trayectoria x,y,z | **A** para la representación; **B** si se añaden metadatos independientes sin añadir capacidad. Se construye y recupera un paquete s,x,y,z; 32N+m bits no caben universalmente en 32N cuando m≥1 | EXACTO / DEMOSTRADO |
| D5: cuatro ejes dentro de un modelo que admite solo tres | **B**, exclusivamente bajo esa premisa. Se verifica ¬(4≤3) | DEMOSTRADO, condicional |
| D5: afirmación física literal sobre nuestro universo | **Ninguna acreditada por estas pruebas**. A10 fija la dimensión en su propio código; no la descubre ni la mide | EXACTO sobre el programa; física ESPECULATIVA |
| D5: cinco componentes digitales de primer orden | **B** para guardarlos íntegros en solo 32 bits. 80→32 no tiene inversa universal; hacen falta al menos 48 bits auxiliares | DEMOSTRADO |

**ESPECULATIVO.** «Optimizado», «alta fidelidad», percepción de altura, externalización y una cuarta dimensión percibida no quedan acreditados. No hubo escucha, ensayo con personas ni experimento físico. Cuatro canales no equivalen a cuatro ejes espaciales físicos; la existencia de señal en Z tampoco demuestra que un oyente perciba altura. «Ninguna acreditada» no significa que ambas posturas sean falsas.

## Auditoría de las 14 afirmaciones de C

Se ejecutaron los **seis comandos distintos** citados por C: cinco programas Python y una compilación Lean. Los comandos compartidos se ejecutaron una vez por escenario y su resultado se aplicó a cada afirmación correspondiente. También se recompiló el archivo Lean de herramientas y se imprimieron los axiomas de todos los teoremas, incluidos los auxiliares.

**Convención de `resultado.json`:** `declarado` conserva el valor 0/1 que C asigna a su enunciado. `reproducido` es un indicador: **1 = la comprobación reprodujo su salida declarada, con el alcance de `nota`; 0 = no consiguió producirla**. No es otro valor de verdad. Por eso A2 tiene `declarado: 0` y `reproducido: 1` sin contradicción. Reproducir una salida tampoco valida interpretaciones que el programa no comprueba.

| ID | Valor de C | Resultado de la auditoría | Clasificación |
|---|---:|---|---|
| A1 | 1 | **No se reproduce el generador:** falta `material/audio/original.pcm`. Los WAV recibidos sí pasan comprobación independiente de canales, frecuencia, longitud, energía y pico de muestra | EXACTO sobre archivos; origen no reproducido |
| A2 | 0 | Reproduce la negación de recuperación universal 64→32. Lean termina con código 0 | DEMOSTRADO |
| A3 | 0 | Reproduce que un paso reversible anterior no elimina colisiones. Lean termina con código 0 | DEMOSTRADO |
| A4 | 1 | **No se reproduce el comando completo**, por el mismo original ausente. Como alternativa, los renders desde el campo WAV recibido coinciden exactamente con los entregados | EXACTO en comparación; modelo numérico MEDIDO |
| A5 | 1 | Reproduce la identidad reversible 32→32; no prueba localización auditiva | DEMOSTRADO |
| A6 | 1 | Compila y prueba el reparto abstracto 32+32 y el lifting sobre enteros. El caso limitado funciona. **La interpretación universal PCM16 falla**, con contraejemplo abajo | DEMOSTRADO / EXACTO, con límite |
| A7 | 0 | Reproduce la imposibilidad 64→32 y el límite de 8 bits por canal para cuatro canales iguales dentro de 32 bits | DEMOSTRADO |
| A8 | 1 | Imprime 1, pero `construible` es un literal; crea coordenadas en memoria sin empaquetarlas con audio mono. Nuestra prueba adicional sí serializa y recupera una fuente s,x,y,z completa | EXACTO, alcance corregido |
| A9 | 0 | Reproduce la imposibilidad de añadir m≥1 bits independientes a 32N bits sin aumentar capacidad | DEMOSTRADO |
| A10 | 0 | Devuelve 0 al evaluar 4≤3 después de asignar ambas constantes. **No prueba una ley física del universo** | EXACTO como cálculo; física ESPECULATIVA |
| A11 | 0 | Reproduce la imposibilidad 80→32 y la ficha mínima de 48 bits | DEMOSTRADO |
| A12 | 1 | Con las rutas de herramientas recuperadas: **20/20 huellas coincidentes, 5/5 restauraciones idénticas y 0 errores en 2.880.000 muestras**. Base y ficha comprimidas suman 2.516.202 B | MEDIDO / EXACTO |
| A13 | 1 | Con dependencias reubicadas: 65.536 salidas distintas, cero errores de inversión, pico −0,0003 dBFS, correlaciones −0,000167 y 0,000215, factores de tamaño 1,8061 y 2,0185 | EXACTO en biyección; MEDIDO en audio |
| A14 | 1 | Reproduce 2.690.851 B (9,491 %), ficha 1.143.392 B (19,850 %) y total FLAC propuesto 2.448.226 B (17,652 %). Son **cuentas de tamaños propuestos**, no tres nuevos contenedores FLOW completos verificados | MEDIDO, con límite |

**EXACTO.** En la ejecución literal, A12, A13 y A14 no encontraron las herramientas en la estructura de rutas esperada. Se repitieron con `formula.py` y FLOW copiados a las rutas que los scripts pedían, **sin cambiar una línea de sus fuentes**. Los cuatro JSON nuevos de medidas coincidieron campo por campo con los publicados. Se conservan ejecuciones fallidas, recuperadas, fuentes y registros en `auditoria_calculos/`. El audio original ausente no se inventó ni se sustituyó.

**MEDIDO.** En A14, los residuos se comprimen y se suman longitudes más una sobrecarga propuesta. Los ceros de errores del lifting se comprueban en memoria antes de comprimir; no se escribe y decodifica el contenedor nuevo completo. FLAC sí genera un flujo de **2.448.095 B** y recupera su PCM con FFmpeg, pero no se habilita FLAC multicanal en el lector FLOW: **2.448.226 B** es el tamaño calculado que tendría ese contenedor. Los porcentajes se limitan a este ejemplo y experimento.

## Contraejemplos y correcciones

**EXACTO / DEMOSTRADO.** Con `(W,X,Y,Z)=(32767,0,32767,0)`, el lifting de C produce `(L,R)=(49151,16384)`. `49151` excede el máximo firmado PCM16, `32767`. Al guardarlo como 16 bits pasa a `−16385`; la inversión original da `W=−1`, en lugar de `32767`. `pruebas_juez/contraejemplo_lifting_c.py` lo repite con las funciones originales copiadas y devuelve **1**. `Dictamen.lean:contraejemplo_lifting_desborda_pcm16` prueba el desbordamiento. Esto refuta la generalización universal, no la existencia de D3 ni su éxito en una señal limitada.

**DEMOSTRADO.** La ficha de 32 bits es una cota necesaria global, alcanzable por un reparto apropiado; no basta para cualquier render fijado. Una base constante exige ficha de 64 bits. Limitar la base a ±29204 reduce su alfabeto: tampoco representa todas las entradas64 con solo ficha32. Estas cuentas consideran las palabras indicadas, sin otros bits de cabecera, tiempo o canales ocultos.

**EXACTO.** La colisión de Toroide se reproduce: entradas distintas `[60948,62144,63551,57709]` y `[60948,62144,8859,8580]` terminan en `[1000,2000]` al transformar y conservar las dos primeras coordenadas. La biyección previa no recupera las coordenadas descartadas.

**EXACTO.** Los promedios de 2^32 y 2^48 estados por código estéreo no significan que cada salida tenga exactamente esa cantidad de preimágenes. Las cantidades pueden diferir, incluso ser cero. Los límites tampoco prohíben comprimir señales particulares, aumentar duración, añadir ficha o usar más profundidad: cambia el dominio o el presupuesto.

## Mejora entregada

**EXACTO.** `mejora_juez/` contiene una base estéreo estándar y una ficha de recuperación. El códec usa aritmética modular, como un contador que vuelve al inicio al superar su límite; al decodificar normaliza Y **antes** de dividirlo. Corrige la inversión de los casos extremos sin prometer que estos suenen bien.

| Pieza para N tramas | Contenido y bits | Tamaño del ejemplo |
|---|---|---:|
| `base_estereo.wav` | L,R: 32N bits + cabecera de 352 bits | 2.880.044 B |
| `ficha_exacta.jz4d` | X,Z: 32N bits + cabecera de 832 bits | 2.880.104 B |
| Pareja funcional | **64N+1.184 bits** | **5.760.148 B** |
| Pareja archivada en FLOW `store` | 98 bytes adicionales en total | **5.760.246 B** |

**EXACTO.** El ejemplo tiene 720.000 tramas, 48 kHz, pico de base **28.484**, cero envolvimientos y **0 errores en 2.880.000 muestras**. El WAV reconstruido es idéntico byte por byte al recibido. FLOW `store` recupera todos los bytes; ese modo no se anuncia como compresión. La ficha incluye versión, formato, longitudes y huellas; sus bits están contados.

**EXACTO / MEDIDO.** La prueba devuelve **1** para el archivo, 2.401 combinaciones de extremos, una secuencia con los 65.536 valores de Y, dos casos de desbordamiento, secuencia vacía y alteraciones controladas del contenedor. FFprobe confirma PCM16, dos canales, 48 kHz y 15 segundos; FFmpeg decodifica hacia salida nula con código 0. No se reprodujo sonido. La base puede abrirse en un reproductor normal y escucharse con audífonos.

**ESPECULATIVO fuera del alcance ensayado.** Estas pruebas finitas no son una enumeración de todas las entradas ni una demostración Lean del códec Python. La especificación explica su argumento algebraico. El constructor de escucha rechaza fuentes cuya mezcla exceda el margen; no recorta ni cambia silenciosamente la fuente. Los campos y fórmulas están en `mejora_juez/ESPECIFICACION.md`. El prototipo ya está construido y puede rehacerse en una tarde con las herramientas permitidas.

Desde esta carpeta, sin instalaciones ni internet:

```powershell
& 'D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe' Dictamen.lean
Get-ChildItem pruebas_juez/*.py | ForEach-Object { python -B $_.FullName }
python -B verificar_entrega.py
```

Para reconstruir el prototipo: `python -B mejora_juez/construir.py`.

## Integridad e hipótesis previas

**EXACTO.** Las hipótesis y su SHA-256 se crearon antes de abrir C, calcular, auditar o compilar; se conservan sin cambios. Las **74 entradas** de `SELLO-entrada.sha256` se comprueban al principio y al final, junto con la ausencia de archivos nuevos en `material/`. No se modificó material protegido, no se leyó fuera de la carpeta salvo la ejecución autorizada de programas, no se usó internet ni servicios externos y no se tomó el control de ventanas.

**EXACTO / DEMOSTRADO.** El pronóstico sellado acertó al separar representación, capacidad, ficha y percepción. La posible interpretación excesiva de C se concretó en el lifting `Int` frente a PCM16 y la dimensión física fijada como premisa; además falta la fuente del generador. Las pruebas formales de C sí compilan y los experimentos recuperados sí repiten sus cifras, con el alcance descrito.

**DEMOSTRADO.** La unión de axiomas de `Dictamen.lean` es `propext`, `Classical.choice` y `Quot.sound`; algunos teoremas no usan ninguno. No hay usos de `sorry`, `admit`, axiomas propios, `native_decide`, `bv_decide` ni `Lean.ofReduceBool`. `compilacion.txt` guarda órdenes, salidas y códigos. `evidencia_juez/verificacion_final.json` guarda la integridad, las siete salidas binarias y la recompilación final.

Práctica pequeña: sigue con papel los valores `49151 → −16385 → −1` de `pruebas_juez/contraejemplo_lifting_c.py`; después compara dónde `mejora_juez/codec.py` normaliza Y antes de dividir. No hace falta modificar los archivos sellados para entender la diferencia.
