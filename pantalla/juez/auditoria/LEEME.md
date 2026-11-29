# Reproducir la auditoría

Trabajar desde la carpeta JUEZ. Solo Python, biblioteca estándar y NumPy; sin instalaciones, internet, ventanas, sensores ni procesos paralelos. Ejecutar cada comando después de que termine el anterior. No ejecutar el .exe C copiado.

## Corridas

```powershell
python auditoria/reproducir.py --caja verificar
python auditoria/reproducir.py --caja positiva
python auditoria/reproducir.py --caja sorpresa
python auditoria/calculo_independiente.py
python auditoria/emitir_dictamen.py
python herramienta/simular.py --json auditoria/herramienta-sin-psr.json
python auditoria/variantes_herramienta.py psr
python auditoria/variantes_herramienta.py 0.5
python auditoria/variantes_herramienta.py 2
python auditoria/completar_entrega.py
python auditoria/comparar_textos.py
python auditoria/verificar_entrega.py
```

La verificación de grabación se hace primero: reproduce los 600 cuadros de cada escenario y coteja el manifiesto. Las copias de las cajas tienen sus propios material/ y salidas; nunca se ejecutan los originales.

La auditoría de positiva tarda aproximadamente 192 s, sorpresa 335 s y el cálculo independiente original 365 s; el microbenchmark corregido usa tandas más largas y añade unos segundos. Cada ejecución de la herramienta con calidad completa tarda aproximadamente cuatro minutos en este entorno. Las variantes se ejecutan por separado. No lanzar todas en paralelo.

Los tiempos son MEDIDOS en el entorno de esta ejecución; las energías son del MODELO. Los tiempos cambiarán al repetir, y con ellos las estimaciones de CPU de las cajas. La herramienta final usa un presupuesto fijo y explícito para que sus resultados eléctricos no varíen por la carga accidental de la computadora que la audita.

## Qué cotejar

- `positiva-comparacion.csv/json` y `sorpresa-comparacion.csv/json`: cada hoja declarada frente a la regenerada, diferencia y procedencia. Los ocho números C heredados se marcan expresamente; igualdad de archivo no significa repetición del experimento.
- `*-numeros-en-texto.csv`: todos los números incrustados en cadenas, emparejados por su posición. Si una frase cambia su estructura, revisar el texto completo en la comparación principal.
- `*-salida.txt`: salida textual de cada caja y de la verificación.
- `calculo_independiente.py/json`: energía H positiva, todos los cambios de píxeles, calidad completa, p99 global acotado, candidatos S y 20 comparaciones de tramado sin invocar los simuladores ajenos.
- `*-rasgos.npz`: series pequeñas por cuadro, no una copia de la película entera.
- `REVISION.md`: errores de etiqueta, límites de evidencia y supuestos.
- `herramienta-*.json`: experimentos finales con y sin PSR y contraste a mitad/doble.
- `sensibilidad-detalle.json`: cada constante numérica de fuente familia/suposición y el presupuesto de control a mitad/doble. Potencias reutilizan la trayectoria sin cambiar imágenes; contraste vuelve a calcular imágenes y calidad.
- `verificacion-final.json`: formato, unidades, todos los cuadros mostrados, calidad, aislamiento del modo simulado, portabilidad y sellos.

`emitir_dictamen.py` vuelve a escribir el dictamen inicial (antes de herramienta); `completar_entrega.py` añade los resultados de herramienta y sensibilidad y crea los entregables finales. Nunca vuelven a escribir las hipótesis selladas.

## Correcciones conservadas

La primera prueba de CPU usó bloques demasiado cortos para la resolución de `process_time` de Windows: el submuestreo dio 0 ms. Se conservan `calculo_independiente-corrida1.json`, `DICTAMEN-previo-costos.md` y `fallo-previo-costos.json`. La versión actual del programa usa bloques largos. No tratar esos archivos previos como resultados finales.

El guardado inicial de los scripts largos superó el límite de longitud de comandos de Windows (error 206); se guardaron por partes. Un intento previo de lectura falló por comillas/sangría; tampoco cambió el material. La lectura inicial con PowerShell/rg antes de conocer R4 se reconoce en RESULTADO.md.

## Alcance

No hay resultados de sensores ni mediciones eléctricas del equipo. No se ejecutó `en_vivo.py` contra la computadora: la prueba sustituye sensores/captura por funciones que fallarían si el modo simulado las llamara. No se puede verificar con este material la compatibilidad física del panel, el costo adicional del hardware, el FRC real ni la calidad frente a un observador humano.
