# Auditoría de las comprobaciones Python de C

Las siete afirmaciones A1, A4, A8, A10, A12, A13 y A14 citan **cinco comandos Python únicos**. Se copiaron literalmente los cinco programas a `literal/`, junto a los cinco WAV ya entregados, y se ejecutaron desde ese directorio. No se ejecutó ningún archivo dentro de `material/`.

La fase `recuperada/` mantiene el contenido de esos programas sin cambiar una línea. Reconstruye únicamente la ubicación relativa esperada de sus dependencias: copia `material/herramientas/formula.py` y `material/herramientas/flow/` a `recuperada/material/herramientas/`. Las entradas WAV de `recuperada/prototipo/` son copias de los WAV entregados, no productos nuevos del generador. Los manifiestos `literal_entradas.json` y `recuperada_entradas.json` registran SHA-256 de cada entrada copiada.

Todos los procesos usan `python -B`. Las variables `TEMP`, `TMP` y `TMPDIR` apuntan a un subdirectorio propio de `auditoria_calculos/`, también para los procesos FFmpeg que invoque FLOW. Se revisaron los programas y las llamadas de sus dependencias antes de ejecutarlos; no se usó red ni interfaces gráficas. La carga normal del intérprete y NumPy corresponde a los programas permitidos por R4.

## Fase literal

| Comando | Afirmaciones | Código | Resultado |
|---|---|---:|---|
| `python -B prototipo/construir_prototipo.py` | A1, A4 | 1 | `FileNotFoundError`: falta `material/audio/original.pcm`. |
| `python -B pruebas/calculos_exactos.py` | A8, A10 | 0 | Imprime D4 `construible: 1` y D5 `construible_fisicamente_en_R4: 0`. |
| `python -B pruebas/verificar_flow_prototipo.py` | A12 | 1 | FLOW no existe en la ruta relativa que espera el script; el subproceso termina con código 2. |
| `python -B pruebas/experimento_toroide_c4.py` | A13 | 1 | `ModuleNotFoundError: No module named 'formula'`. |
| `python -B pruebas/experimento_mejora_flow.py` | A14 | 1 | `ModuleNotFoundError: No module named 'flow'`. |

Cada ejecución conserva orden, directorio, tiempo, código de salida, stdout y stderr en `logs/literal/`. La fase recuperada conserva los mismos registros en `logs/recuperada/`.

## Alcance de la comprobación

- **A1 y A4:** no es posible regenerar el prototipo entregado desde su fuente, porque el PCM original no está incluido. No se inventó ni se sustituyó por un WAV. Validar las propiedades de los WAV preexistentes es una comprobación distinta, y no convierte el generador fallido en reproducido.
- **A8:** el programa calcula y cuantiza una trayectoria `(x,y,z)` en memoria, e imprime literalmente `construible: 1`; no escribe un objeto de audio completo con su señal y sus metadatos. Su presupuesto de bits se recalcula.
- **A10:** el cero se reproduce porque el programa fija `dim_universo_espacial = 3` y `dim_pedida_D5 = 4` y evalúa `4 <= 3`. Es un cálculo condicionado por esos valores, no una medición de la dimensión del universo ni una prueba física independiente.
- **A12:** la recuperación, si concluye, valida los WAV entregados y copiados. No reconstruye el PCM original ausente ni regenera el campo desde él.
- **A13:** sus mediciones corresponden solamente a los dos WAV elegidos y a los modos de compresión ensayados. Una biyección exacta de palabras no demuestra que preserve la percepción o que recupere canales descartados.
- **A14:** el programa comprueba la inversa del lifting sobre los residuos **antes** de comprimirlos. Después suma tamaños de partes comprimidas, metadatos y una cabecera propuesta. No escribe ni decodifica un nuevo contenedor completo de 2 690 851 bytes ni de 1 143 392 bytes; por tanto, esos totales son un cálculo de prototipo, no la validación integral de un códec nuevo. En cambio, la prueba FLAC sí genera y decodifica el archivo `.flac` y coteja su PCM mediante SHA-256. El total FLOW+FLAC de 2 448 226 bytes también es calculado: no se escribe el contenedor FLOW correspondiente ni se modifica la restricción a uno o dos canales del FLOW entregado.

## Resultado de la fase recuperada

Los cinco comandos terminaron. A1/A4 vuelven a fallar con código 1 por la fuente ausente; todos los demás terminan con código 0. Los cuatro objetos JSON nuevos de medidas (`calculos_exactos`, `medidas_flow`, `medidas_toroide_c4` y `medidas_mejora_flow`) son **idénticos, campo por campo**, a los entregados por C. Todas las copias Python son idénticas byte a byte a sus fuentes.

| Afirmación | Declarado | Observación reproducida | Alcance |
|---|---:|---|---|
| A1 | 1 | Sin valor: falla el generador. | No reproducida su generación desde la fuente. |
| A4 | 1 | Sin valor: falla el mismo generador. | No reproducida su generación desde la fuente. |
| A8 | 1 | `construible: 1`; D4 ocupa 64 bits/trama a tasa de muestra y la trayectoria de 100 Hz ocupa 9 000 bytes en 15 s. | EXACTO para los conteos; construcción limitada a trayectoria en memoria. |
| A10 | 0 | `construible_fisicamente_en_R4: 0`. | EXACTO para `4 <= 3`; ESPECULATIVO como prueba física independiente. |
| A12 | 1 | Los 20 pares de 5 WAV por 4 modos pasan SHA-256; los 5 mejores archivos se decodifican y comparan byte a byte; D3 tiene 0 errores entre 2 880 000 muestras. | EXACTO para las copias del audio entregado. |
| A13 | 1 | Toroide: 65 536 salidas distintas, 0 errores de inversa; ambos picos −0.0003 dBFS; factores de tamaño nativo 1.8061 y 2.0185. | EXACTO para la permutación; MEDIDO para esas dos señales y esos modos. |
| A14 | 1 | Repite 9.491%, 19.850% y 17.652%, con los límites de contenedor descritos arriba. | MEDIDO/CALCULADO para el prototipo; no valida un formato nuevo completo. |

En A12, los mejores tamaños FLOW para campo, estéreo base, ficha, binaural y rotado son respectivamente **2 973 036**, **1 336 289**, **1 179 913**, **1 283 492** y **1 185 758 bytes**. La base más ficha suma **2 516 202 bytes** y conserva la reconstrucción exacta del campo.

En A13, la correlación temporal de primer retardo pasa de **0.995826 a −0.000167** para el estéreo y de **0.996264 a 0.000215** para la ficha. El contraejemplo explícito vuelve a obtener:

```text
x1 = [60948, 62144, 63551, 57709]
x2 = [60948, 62144,  8859,  8580]
proyección(Toroide(x1)) = proyección(Toroide(x2)) = [1000, 2000]
```

En A14, la línea base nativa de **2 973 036 bytes** se compara con un total propuesto de **2 690 851 bytes**. La ficha independiente de **1 426 563 bytes** se compara con **1 143 392 bytes** propuestos. El archivo FLAC real ocupa **2 448 095 bytes** y su total estimado con cabecera FLOW es **2 448 226 bytes**. Las tres cifras porcentuales declaradas se recalcularon sin diferencia.

`resultados_auditoria.json` contiene cada orden, salida, código, tiempo, todas las medidas nuevas y las comparaciones. `resumir_auditoria.py` vuelve a crear ese informe estructurado usando los registros guardados; `ejecutar_auditoria.py literal` y `ejecutar_auditoria.py recuperada` repiten las respectivas fases.
