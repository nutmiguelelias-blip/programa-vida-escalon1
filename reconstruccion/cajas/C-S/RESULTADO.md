# Resultado de la caja S — La ficha más pequeña

**EXACTO:** Se entregan una ficha de **1,174,419 bytes** y un reconstructor que recupera los **2,880,000 bytes** originales. El MP3 más la ficha ocupan **1,294,823 bytes**, frente a **1,352,859 bytes** del FLAC exigido. El cociente es **0.9571**.

**EXACTO:** El ahorro frente a ese FLAC es de **58,036 bytes** (**4.2899%**). No se descuenta ningún encabezado de ficha.bin.

**MEDIDO:** Se ha trabajado localmente, sin internet ni servicios externos. No se han instalado programas ni utilizado interfaces visibles. Se conservaron los archivos de trabajo y las pruebas; no se borró evidencia.

**EXACTO:** Al terminar, todos los archivos enumerados en SELLO-entrada.sha256 conservan sus huellas y la huella de HIPOTESIS-SELLADAS.md coincide con su sello. El borrador de este informe y las hipótesis se escribieron antes de las mediciones. Se conservan las hipótesis originales sin cambios.

| Clasificación | Cantidad solicitada | Resultado |
|---|---|---:|
| EXACTO (con el redondeo solicitado cuando corresponde) | `q1_iguales` | 965 |
| EXACTO (con el redondeo solicitado cuando corresponde) | `q2_suma_abs` | 679640741 |
| EXACTO (con el redondeo solicitado cuando corresponde) | `q3_max_abs` | 3724 |
| EXACTO (con el redondeo solicitado cuando corresponde) | `q4_entropia_residuo` | 11.272375 |
| EXACTO (con el redondeo solicitado cuando corresponde) | `q5_entropia_original` | 14.714507 |
| EXACTO (con el redondeo solicitado cuando corresponde) | `q6_ganancia` | 1.048997 |
| EXACTO (con el redondeo solicitado cuando corresponde) | `q7_flac_original_bytes` | 1352859 |
| EXACTO (con el redondeo solicitado cuando corresponde) | `q8_mp3_bytes` | 120404 |
| EXACTO | `volteos_iguales` | 99 |
| EXACTO | `volteos_distintos` | `[35]` |
| EXACTO | `ficha_bytes` | 1174419 |
| EXACTO | `total_bytes` | 1294823 |
| EXACTO (cuatro decimales) | `cociente` | 0.9571 |
| EXACTO | `reconstruccion_exacta` | true |

**EXACTO:** Para los conteos, diferencias, sumas y productos se usaron enteros de 64 bits, sin restar directamente en int16. Las entropías se calcularon como `-sum((conteo/n)*log2(conteo/n))` sobre los 1,440,000 valores intercalados, con suma mediante math.fsum y redondeo final a seis decimales. La ganancia es `sum(X*Y)/sum(Y*Y)`. orig.flac se generó exactamente con la orden del encargo.

**MEDIDO:** Antes de los volteos, recodificar X con la receta produjo exactamente pista.mp3. Los cien ensayos se hicieron sobre copias independientes de X, con `j=(i*7919+13) mod 1440000` y `X[j] XOR 1`. El único resultado distinto fue `i=35`, `j=277178`. Se conservaron todos los PCM y MP3 en pruebas_volteos/; volteos.json contiene sus índices y huellas.

**EXACTO:** gemelo.pcm corresponde a `i=0`, `j=13`. Solo cambia el bit menos significativo de esa muestra: el byte 26 difiere por XOR 1. Su MP3 recodificado es idéntico byte por byte a pista.mp3; se conserva como gemelo_comprobado.mp3.

**DEMOSTRADO:** X y gemelo.pcm son dos entradas distintas con el mismo MP3 bajo la receta. Por ello, el MP3 por sí solo no identifica de forma única cuál de estas dos entradas se usó. El ensayo no demuestra que 99 cambios puedan combinarse independientemente ni establece un mínimo de 99 bits para una ficha.

**MEDIDO — Diseño de la ficha:** crear_ficha.py lee original.pcm y pista.mp3. Decodifica el MP3 con ffmpeg y ajusta un predictor lineal por canal: usa 256 muestras anteriores de X y las 65 muestras de Y entre los desplazamientos -32 y +32. Un predictor funciona como una estimación de la próxima muestra; guardar su error permite corregirla exactamente.

**EXACTO — Parámetros y redondeo:** El ajuste usa mínimos cuadrados sobre cada octava trama interior. Los coeficientes se redondean a enteros con escala `2^20` y todos se incluyen en ficha.bin. Para codificar y reconstruir se usa `p=(suma_productos+2^19)//2^20` y `e=X-p`; no se vuelve a ajustar el modelo en el reconstructor. Las muestras fuera de los límites se consideran cero.

**MEDIDO — Compresión:** Los errores se codifican con rANS, una codificación que asigna menos espacio a valores frecuentes. Se guardan sus tablas de frecuencias, normalizadas a 65,536 unidades. Las tablas y el encabezado JSON se comprimen con zlib. Se eligieron bloques de 524,288 muestras intercaladas porque dieron el menor archivo entre los tamaños probados.

| Clasificación | Componente de ficha.bin | Bytes |
|---|---|---:|
| EXACTO | Identificador FCH1 y longitud del encabezado | 8 |
| EXACTO | Encabezado JSON comprimido, incluidos todos los coeficientes | 2527 |
| EXACTO | Errores rANS, tablas, longitudes y estados | 1171884 |
| EXACTO | Total | 1174419 |

**DEMOSTRADO — Reversibilidad:** rANS recupera cada error entero. Para la primera muestra, el historial conocido es cero. Si las anteriores ya se recuperaron exactamente, la misma suma entera produce la misma predicción; al sumar su error se obtiene X. Esta inducción cubre todas las muestras. La prueba byte a byte confirma la implementación para este archivo.

**MEDIDO — Prueba de aceptación:** Se copió únicamente reconstruir.py, ficha.bin y material/pista.mp3 a verificacion_aislada/. Se ejecutó el programa con `python -I`, desde esa carpeta, sin original.pcm, sin decodificada.pcm y sin módulos auxiliares locales. Tanto esa salida como la reconstrucción en la carpeta principal coinciden byte a byte con el original. El programa también permite usar material/decodificada.pcm si no existe pista.mp3. La decodificación del MP3 se comprobó idéntica al PCM Y suministrado.

**EXACTO:** SHA-256 del original, reconstruido.pcm y la salida aislada:

`d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05`

**MEDIDO:** Se comprobaron además cuatro casos de ida y vuelta de rANS: un único símbolo repetido, extremos int32, un alfabeto de 2,048 enteros y una secuencia repetida no uniforme. Todos recuperaron sus entradas.

**MEDIDO — Comparaciones iniciales:** Los siguientes tamaños corresponden a los archivos comprimidos experimentales, sin encabezado externo de ficha. Los FLAC de esta tabla usan entrada s32le desplazada ocho bits para conservar exactamente enteros de hasta 24 bits; por eso el caso original_FLAC8 de esta tabla no es q7. q7 usa exclusivamente la orden de 16 bits del encargo. Para LZMA se usó preset 6; las diferencias sucesivas se guardan módulo 2^16, una operación reversible para el PCM. La variante con ganancia resta round(g*Y); sus tamaños aún no incluyen el almacenamiento de g.

| Clasificación | Alternativa | Bytes del archivo comprimido |
|---|---|---:|
| MEDIDO | original_flac8_24bits | 1357156 |
| MEDIDO | original_flac12_24bits | 1342471 |
| MEDIDO | original_delta0_intercalado_lzma | 2691500 |
| MEDIDO | original_delta0_canales_lzma | 2673892 |
| MEDIDO | original_delta0_bytes_lzma | 2001892 |
| MEDIDO | original_delta1_intercalado_lzma | 2176464 |
| MEDIDO | original_delta1_canales_lzma | 1968092 |
| MEDIDO | original_delta1_bytes_lzma | 1780368 |
| MEDIDO | original_delta2_intercalado_lzma | 1824660 |
| MEDIDO | original_delta2_canales_lzma | 1766540 |
| MEDIDO | original_delta2_bytes_lzma | 1688256 |
| MEDIDO | original_delta3_intercalado_lzma | 1747192 |
| MEDIDO | original_delta3_canales_lzma | 1723688 |
| MEDIDO | original_delta3_bytes_lzma | 1658168 |
| MEDIDO | residuo_flac8_24bits | 1286996 |
| MEDIDO | residuo_flac12_24bits | 1274690 |
| MEDIDO | residuo_delta0_intercalado_lzma | 2124588 |
| MEDIDO | residuo_delta0_canales_lzma | 1934896 |
| MEDIDO | residuo_delta0_bytes_lzma | 1761776 |
| MEDIDO | residuo_delta1_intercalado_lzma | 1790620 |
| MEDIDO | residuo_delta1_canales_lzma | 1723728 |
| MEDIDO | residuo_delta1_bytes_lzma | 1662288 |
| MEDIDO | residuo_delta2_intercalado_lzma | 1711992 |
| MEDIDO | residuo_delta2_canales_lzma | 1680256 |
| MEDIDO | residuo_delta2_bytes_lzma | 1633372 |
| MEDIDO | residuo_delta3_intercalado_lzma | 1715400 |
| MEDIDO | residuo_delta3_canales_lzma | 1691720 |
| MEDIDO | residuo_delta3_bytes_lzma | 1633884 |
| MEDIDO | residuo_ganancia_flac8_24bits | 1297176 |
| MEDIDO | residuo_ganancia_flac12_24bits | 1286211 |
| MEDIDO | residuo_ganancia_delta0_intercalado_lzma | 2097216 |
| MEDIDO | residuo_ganancia_delta0_canales_lzma | 1913540 |
| MEDIDO | residuo_ganancia_delta0_bytes_lzma | 1755184 |
| MEDIDO | residuo_ganancia_delta1_intercalado_lzma | 1789532 |
| MEDIDO | residuo_ganancia_delta1_canales_lzma | 1724180 |
| MEDIDO | residuo_ganancia_delta1_bytes_lzma | 1661284 |
| MEDIDO | residuo_ganancia_delta2_intercalado_lzma | 1713604 |
| MEDIDO | residuo_ganancia_delta2_canales_lzma | 1679584 |
| MEDIDO | residuo_ganancia_delta2_bytes_lzma | 1633480 |
| MEDIDO | residuo_ganancia_delta3_intercalado_lzma | 1718568 |
| MEDIDO | residuo_ganancia_delta3_canales_lzma | 1692584 |
| MEDIDO | residuo_ganancia_delta3_bytes_lzma | 1634332 |

**MEDIDO — Predictores iniciales:** Estos tamaños incluyen el error FLAC y los coeficientes en JSON sin comprimir. El nombre indica el número de muestras previas y el radio de Y; radio -1 excluye Y.

| Clasificación | Alternativa | FLAC + JSON (bytes) |
|---|---|---:|
| MEDIDO | predictor_residuo_16_-1 | 1258505 |
| MEDIDO | predictor_residuo_32_-1 | 1238970 |
| MEDIDO | predictor_residuo_64_-1 | 1231793 |
| MEDIDO | predictor_residuo_128_-1 | 1228590 |
| MEDIDO | predictor_residuo_32_8 | 1213951 |
| MEDIDO | predictor_residuo_64_16 | 1201474 |
| MEDIDO | predictor_original_16_-1 | 1316851 |
| MEDIDO | predictor_original_32_-1 | 1295952 |
| MEDIDO | predictor_original_64_-1 | 1285576 |
| MEDIDO | predictor_original_128_-1 | 1278655 |
| MEDIDO | predictor_original_32_8 | 1207500 |
| MEDIDO | predictor_original_64_16 | 1199469 |

**MEDIDO — Afinación:** En esta tabla, rANS usa bloques de 131,072 muestras y la ficha candidata incluye ocho bytes de formato, encabezado comprimido y errores. Los tres números del nombre son orden, radio de Y y tramas por modelo; 0 usa un único modelo global.

| Clasificación | Alternativa | Encabezado comprimido | Solo error FLAC | Solo error rANS | Ficha rANS completa |
|---|---|---:|---:|---:|---:|
| MEDIDO | afinado_64_16_0 | 882 | 1197883 | 1181950 | 1182840 |
| MEDIDO | afinado_128_32_0 | 1600 | 1193498 | 1177171 | 1178779 |
| MEDIDO | afinado_256_32_0 | 2527 | 1191414 | 1175587 | 1178122 |
| MEDIDO | afinado_64_16_65536 | 8566 | 1195772 | 1178303 | 1186877 |
| MEDIDO | afinado_64_16_16384 | 33500 | 1196997 | 1178179 | 1211687 |
| MEDIDO | afinado_128_32_65536 | 16393 | 1191689 | 1173913 | 1190314 |

**MEDIDO — Tamaño de bloque del codificador final:** Todos estos ensayos usan exactamente los mismos errores del modelo de orden 256 y radio 32. La ficha completa añade 2,535 bytes a cada carga de errores.

| Clasificación | Muestras por bloque | Errores y tablas (bytes) | Ficha completa (bytes) |
|---|---:|---:|---:|
| MEDIDO | 16384 | 1216758 | 1219293 |
| MEDIDO | 32768 | 1193292 | 1195827 |
| MEDIDO | 65536 | 1181279 | 1183814 |
| MEDIDO | 131072 | 1175587 | 1178122 |
| MEDIDO | 262144 | 1172881 | 1175416 |
| MEDIDO | 524288 | 1171884 | 1174419 |
| MEDIDO | 1440000 | 1172243 | 1174778 |

**MEDIDO — Fórmula opcional:** Se aplicó cada transformación al residuo X-Y representado como palabras de 16 bits; se verificaron las inversiones. Las tres fichas de comparación tienen exactamente cinco bytes de cabecera y FLAC nivel 12. Se conservan en pruebas_ficha/ como formula_*.bin. Sus tamaños son comparables entre sí.

| Clasificación | Transformación | Ficha experimental (bytes) | Cambio frente a no usar fórmula |
|---|---|---:|---:|
| MEDIDO | sin_formula | 1274695 | +0 |
| MEDIDO | F_c1 | 2618132 | +1343437 |
| MEDIDO | Toroide_C4 | 2960028 | +1685333 |

**MEDIDO:** La ficha entregada no usa la fórmula. Las diferencias anteriores describen esas alternativas controladas, no una modificación de la ficha final con predictor y rANS.

| Clasificación | Variable | Hipótesis previa (ESPECULATIVO) | Resultado |
|---|---|---:|---:|
| MEDIDO | q1_iguales | 1000 | 965 |
| MEDIDO | q4_entropia_residuo | 12.000000 | 11.272375 |
| MEDIDO | volteos_iguales | 50 | 99 |
| MEDIDO | cociente | 1.0800 | 0.9571 |

**ESPECULATIVO:** Puede existir una ficha más pequeña mediante otros modelos o codificadores. Se entrega la menor alternativa completa encontrada en los ensayos documentados; no se afirma un mínimo global ni que la ventaja se generalice a otros audios.

**MEDIDO — Reproducción:** Los comandos ejecutables desde esta carpeta son:

```powershell
python medir.py
python crear_ficha.py
python reconstruir.py
python verificar_entrega.py
```

**MEDIDO:** medir.py reproduce las partes 1 y 2. crear_ficha.py genera ficha.bin desde el original y el MP3, sin cargar resultados de los ensayos. reconstruir.py es autónomo y no lee el original. verificar_entrega.py usa el original únicamente como verificador externo, después de ejecutar el reconstructor aislado. Los detalles de las pruebas están en mediciones.json, volteos.json, exploracion.json, predictores.json, afinacion.json, bloques.json, creacion_ficha.json, formula_comparacion.json y verificacion.json.

**ESPECULATIVO — Práctica opcional:** Puedes calcular por tu cuenta `(1352859-1294823)/1352859*100` y contrastar el porcentaje de ahorro con este informe, sin modificar los archivos sellados.
