# Resultado del juez

**MODELO + SUPOSICIÓN — Veredicto: DEPENDE; ambas cajas tienen razón en parte.** Hay ahorro modelado sin perder cuadros, pero depende del contenido, de un procesamiento en hardware barato, de las potencias reales y de funciones cuya disponibilidad no está demostrada. No se probó un controlador real ni se midió energía del panel. La comparación usa un N ficticio a 60 Hz que reenvía todos los cuadros; no demuestra que el Intel instalado sea igual a N.

**MEDIDO — Integridad y alcance.** Se verificaron las huellas de los 36 archivos de entrada, ambos sellos internos y el sello del juez. La grabación coincide con su manifiesto. Se usaron copias propias para ejecutar código del material; no se cambiaron sus originales. No hubo internet, servicios externos, sensores, capturas, ventanas ni cambios del equipo durante el trabajo.

**MEDIDO — Desviación inicial de procedimiento.** Para abrir el encargo y enumerar los archivos, antes de conocer R4, se ejecutaron Get-Content y rg mediante PowerShell. Eso no cumple literalmente la restricción de ejecutar solo Python; no se oculta. Desde que se leyó la regla se ejecutó únicamente Python. Ninguno de esos accesos salió de esta carpeta. Hubo también un error de comillas en un comando de lectura (IndentationError), corregido sin alterar datos.

## Auditoría de las cajas

**MEDIDO en ejecución, no en el panel:** la positiva coincidió en 808/816 hojas numéricas; ocho coincidencias son números heredados del archivo C y no una nueva ejecución (R4 prohíbe el .exe). Las otras ocho diferencias corresponden a tiempos NumPy y watts derivados. La sorpresa coincidió en 63/76; trece diferencias numéricas y cinco textos proceden de tiempos o energía ligada a esos tiempos. Por eso reproduce=false significa que el resultado completo no es idéntico; no significa que sus ecuaciones deterministas hayan fallado.

**MEDIDO — Evidencia reproducible:** [comparación positiva](auditoria/positiva-comparacion.csv), [comparación sorpresa](auditoria/sorpresa-comparacion.csv), sus JSON, y archivos numeros-en-texto.csv registran cada valor declarado frente al nuevo. Los logs y copias están en auditoria/. [Revisión del código](auditoria/REVISION.md) explica los límites.

**MODELO — Correcciones relevantes:** la positiva promedia percentiles por cuadro y los llama p99; su calidad solo muestrea 1/16 de píxeles. Mi p99 global completo es [1,322;1,323) en video y [1,393;1,394) en juego, frente a 0,7239 y 0,7050 declarados. La sorpresa llama exacto a un histograma de 0,01 L*, compara la imagen de entrada en lugar de la efectivamente retrasada, y no incorpora 6 bits en su energía/calidad principal. Ninguna prueba la capacidad física de PSR.

**MODELO + SUPOSICIÓN — Otros límites:** NumPy no establece una cota inferior universal para C; tiempo transcurrido no es potencia. El supuesto cambio de 0,6305 W de S4 usa reducciones sin fuente del 20 % y 15 %. El contraste simultáneo permanece 500:1 en las ecuaciones: 1724 y 4167 comparan blanco y negro de estados distintos.

## Afirmaciones P1 a P11

**Criterio:** 1 = sostenida en el dominio indicado; 0 = refutada o no demostrada completa. La falta de prueba no se convierte en una supuesta medición negativa. Para P2 se juzga H con PSR como condición de la postura; sin PSR su resultado cambia. Para P7 se usa el promedio de los cuatro escenarios, no una garantía por escenario.

| ID | Tipo y cálculo propio | 1/0 |
|---|---|---:|
| P1 | MODELO: promedio H positiva con PSR 15.957559 %; calidad completa satisface el límite. | 1 |
| P2 | MODELO: 9,116143; 6,533236; 21,142637; 27,038221 %. Solo juego fuera con PSR; sin PSR también texto, por tanto allí vale 0. | 1 |
| P3 | MODELO: juego 1,110460 W supera 1 W; promedio 0,655377 W. | 0 |
| P4 | MODELO: luz normal 2,619/4,107 = 63,769174 %. | 1 |
| P5 | MODELO: luz aporta 0 % del ahorro en texto/desplazamiento y 100 % en video/juego. | 1 |
| P6 | MODELO: solo 60 a 40 Hz, 0,198 W = 4,821037 %. | 1 |
| P7 | SUPOSICIÓN: promedio de laptop de 15 W: 4,369180 % y alrededor de 4,58 minutos extra; juego por sí solo supera 5 %. | 1 |
| P8 | MEDIDO: 20, 236, 240 y 590 cuadros contando el inicial; 19, 235, 239 y 589 cambios entre 599 pares. Juego no es 100 %. | 0 |
| P9 | MEDIDO/MODELO: Bayer/cortar entre 0.087936 y 0.429481. Mejora el error promediado, pero no hay prueba del costo <=2 %. | 0 |
| P10 | MEDIDO/MODELO: F/C4 no gana ninguna de 20 comparaciones; no cambia la energía directa del modelo. | 1 |
| P11 | MEDIDO de CPU × SUPOSICIÓN: histograma completo 4.781250 W; 1/16 0.213750 W, supera 0,05 W. | 0 |

**MEDIDO — Corrección propia conservada:** la primera prueba de CPU usaba tandas demasiado cortas y devolvió 0 ms por la resolución del reloj de Windows. Se repitió con tandas largas; corrida1, dictamen previo y fallo previo se conservaron en auditoria/. El sello previo no cambió.

## Candidatos de la sorpresa

| ID | Declarado W | Juez W | 1/0 | Alcance |
|---|---:|---:|---:|---|
| S1 | 7.938000 | 7.781250 | 1 | MODELO confirmado para la LUT NumPy probada: no para todo software C. El cronómetro de las cajas mide tiempo transcurrido, no energía; el juez usa tiempo de proceso. La etiqueta 'C puro/cota inferior' no está justificada. |
| S2 | 1.292300 | 1.292312 | 1 | MODELO: confirma el salto p100 a p99. Video aumenta 0.658776694 W. Los percentiles se midieron en todos los cuadros; los watts requieren P_luz_max y brillo lineal. |
| S3 | 1.164000 | 1.164000 | 1 | SUPOSICIÓN lineal: 1,164 W al pasar 0,9 a 0,5. Cambia la apariencia: no compite bajo la misma calidad. La adaptación del ojo no se midió. |
| S4 | 0.630500 | 0.630450 | 0 | MODELO + SUPOSICIÓN: No confirmado como efecto real: 0,63045 W sale de inventar reducciones de 20 % en lógica y 15 % en luz, no de valores típicos documentados. La discrepancia colorimétrica sí se recalcula; EDID no es una calibración y área de triángulos no es cobertura de gamut. |
| S5 | 0.468000 | 0.468000 | 1 | MODELO: techo ideal de 0,198 + 0,270 W. PSR desconocido; no se identifica un estado real del driver por los valores crudos del Registro. |
| S6 | 0.162000 | 0.162000 | 1 | MODELO condicionado a k=4; este retardo no fue medido en el panel. MEDIDO: video tiene 360 duplicados pero ninguna racha de cuatro. Dispersión ideal de duración 8,333333 frente a 11,785113 ms, aumento 41,421356 %; no es medición de parpadeo real. |
| S7 | 0.000000 | 0.000000 | 0 | MEDIDO sintético + MODELO: Confirmación parcial: la reducción calculada es {"video": {"error_normal": 0.3285366615269291, "error_hip": 0.20583174768211016, "reduccion_pct": 37.348925771184064, "pct_excluido": 26.91261362249878}, "juego": {"error_normal": 0.38059609312613946, "error_hip": 0.14777159600398085, "reduccion_pct": 61.17364348377441, "pct_excluido": 1.317620638116157}}. No se confirma el enunciado completo: FRC de cuatro fases y su visibilidad no están comprobados; el cálculo excluye blancos recortados y negros. |
| S8 | 0.000000 | 0.000000 | 0 | MODELO: Refutado como contraste simultáneo: (b*s)/(b*s/CR)=CR=500, no CR/s. Los 1724 y 4167 comparan estados distintos. Sí baja el negro y la métrica lo cuenta como error: 1,282686 y 1,589808 L*. Efecto eléctrico directo adicional: 0 W. |

**MODELO — Fórmula F:** 0/20 victorias de F/C4 sobre Bayer; F tiene 65536 y C4 65536 salidas distintas en 65536 entradas. Ahorro directo en este modelo: 0 W. No se adopta. El generador reversible no se integra en la herramienta.


## Herramienta entregada

**MEDIDO — Ejecución local:** se entregan simular.py, en_vivo.py, grabacion_local.py y [LEEME.md](herramienta/LEEME.md). Comando:

```powershell
python herramienta/simular.py
```

**MODELO — Resultado predeterminado sin PSR:**

| Escenario | Normal J | H J | Ahorro W | Ahorro % | Hz | Envíos |
|---|---:|---:|---:|---:|---:|---:|
| texto | 41.070000 | 39.139600 | 0.193040 | 4.700268 | 40.400 | 404 |
| desplazamiento | 41.070000 | 41.070000 | 0.000000 | 0.000000 | 60.000 | 600 |
| video | 41.070000 | 32.790307 | 0.827969 | 20.159954 | 60.000 | 600 |
| juego | 41.070000 | 30.365823 | 1.070418 | 26.063250 | 60.000 | 600 |

**MODELO:** promedio sin PSR 12.730868 %, con PSR 14.932292 %. Son promedios de cuatro cargas de diez segundos con el mismo peso.

**MEDIDO sintético + MODELO L* — Calidad completa y temporal, misma cuantización de 6 bits para N y H:**

| Escenario | Media L* | Intervalo p99 | Máximo L* | % error >2 | Peor instante % >2 | Perdidos | Retardo ms |
|---|---:|---|---:|---:|---:|---:|---:|
| texto | 0.000051 | [0.0, 0.001] | 98.193400 | 0.000051 | 0.003432 | 0 | 16.666667 |
| desplazamiento | 0.000000 | [0.0, 0.0] | 0.000000 | 0.000000 | 0.000000 | 0 | 0.000000 |
| video | 0.249742 | [0.781, 0.782] | 38.546350 | 0.166513 | 0.760565 | 0 | 0.000000 |
| juego | 0.331481 | [0.614, 0.615] | 42.924579 | 0.406237 | 0.687168 | 0 | 0.000000 |

**MODELO:** el máximo alto de texto es el cursor retrasado en unos pocos píxeles; video/juego tienen recorte de luces minoritarias. Cumplir el umbral porcentual no significa ausencia de diferencias visibles.

**SUPOSICIÓN — Diseño final:** estadística completa y LUT en hardware; presupuesto 0,05 ms de control por actualización; 40 Hz solo para el perfil texto después de 0,2 s; 60 Hz en movimiento; PSR opcional tras cuatro barridos iguales; compensación de la fuga de negro; ningún FRC nuevo. Se contabiliza el costo de control. Es una política justificada y conservadora, no una demostración del mejor algoritmo posible ni de compatibilidad del panel.

**MEDIDO — Modo en vivo:** solo se probó con --simulado. No se ejecutaron consultas CIM ni capturas. El dueño puede iniciar a mano el observador de solo lectura con los comandos de LEEME. Sin --mirar-pantalla no captura; sin imagen no finge conocer contenido y presenta un intervalo condicionado.

## Sensibilidad

**MODELO + SUPOSICIÓN:** cada valor numérico de familia/suposición se evaluó a mitad y doble. Se varió también el nuevo presupuesto de control. Ninguno cambió la conclusión condicionada ni anuló la mejora media con el criterio de calidad. La booleana luz_lineal_con_potencia no admite esa operación; se informa como no definida. Detalle de watts por escenario y autonomía en DICTAMEN.md y auditoria/sensibilidad-detalle.json.

| Constante | Promedio ahorro % a mitad | A doble | Cambia |
|---|---:|---:|---|
| P_luz_max | 9.960532 | 15.035363 | False |
| P_logica_max | 14.193047 | 10.790684 | False |
| V_logica | 12.730868 | 12.730868 | False |
| fraccion_dinamica_logica | 12.140291 | 13.912022 | False |
| P_enlace_activo | 13.213463 | 11.864233 | False |
| P_enlace_reposo | 12.730868 | 12.730868 | False |
| contraste | 12.714409 | 12.739097 | False |
| luminancia_blanco_max | 12.730868 | 12.730868 | False |
| luz_lineal_con_potencia | No definido | No definido | False |
| P_laptop_uso_ligero | 12.730868 | 12.730868 | False |
| P_nucleo_ocupado | 12.902222 | 12.388160 | False |
| control_ms_por_cuadro | 12.902222 | 12.388160 | False |

**MODELO:** V_logica no cambia el resultado al mantener P_logica_max fijada; luminancia_blanco_max se cancela en Y/Yn. P_laptop_uso_ligero cambia la autonomía supuesta, no el panel. Para contraste se repitieron imágenes y calidad; para potencias se reutilizaron trayectorias idénticas y se recalculó energía con la herramienta.

## Qué faltaría en el equipo real

**SUPOSICIÓN — Propuestas pendientes; ninguna se ejecutó:**

- Potencias de luz, lógica y enlace en reposo y contenido cambiante; curva brillo-luminancia-potencia. Instrumento: Técnico con medidor DC en rieles o derivación calibrada; colorímetro para luminancia. Riesgo: Medio/alto si exige abrir el equipo o intervenir rieles; un vatímetro externo tiene riesgo bajo pero solo mide el total.
- Soporte efectivo de PSR y 40/60 Hz, residencia del enlace, latencia y costo de entrar/salir; comparar contra el Intel instalado. Instrumento: Diagnóstico de solo lectura del fabricante/DPCD y contadores del enlace; analizador eDP si hace falta. Riesgo: Bajo en lectura; medio al cambiar modos durante una prueba manual por posible interrupción de imagen.
- Calidad de sombras, blanco, color y recorte, incluidas primarias reales frente al EDID. Instrumento: Colorímetro o espectrofotómetro con patrones conocidos y cámara de medición. Riesgo: Bajo; molestia por cambios de brillo. No demuestra por sí solo ahorro eléctrico.
- Cadencia, cuadros perdidos, retardo del cursor, parpadeo y existencia real de FRC. Instrumento: Fotodiodo y osciloscopio externos o cámara rápida con tiempo calibrado. Riesgo: Bajo si son externos; evitar exposición a parpadeo en personas sensibles.
- Costo incremental del control y transformación, y autonomía real con el driver existente frente a una implementación autorizada. Instrumento: Contadores de energía CPU/GPU y medidor eléctrico total, carga repetible, batería descargando. Riesgo: Bajo/moderado por carga y calor; instalar un controlador experimental sería una prueba distinta con riesgo de perder imagen.

**MEDIDO — Cómo reproducir:** ver auditoria/LEEME.md. Los programas trabajan secuencialmente. Las corridas registradas de grabación, cajas y herramienta quedaron por debajo de diez minutos cada una. Las matrices se procesan por cuadro y no se almacena la película entera en RAM; no hubo procesos de cálculo paralelos.

**Práctica opcional dentro del MODELO:** ejecutar --escenario texto --brillo 0.5 y observar cómo cambia el peso relativo de la lógica, sin cambiar el brillo real.

**MEDIDO — Verificación final:** pasó el esquema exacto de JSON, conservación de unidades y cuadros, límites de calidad, prueba de portabilidad con --escenario/--brillo/--constantes/--con-psr/--json y aislamiento de sensores/captura en --simulado. Los 36 archivos protegidos y los tres sellos siguen intactos. Registro: auditoria/verificacion-final.json.
