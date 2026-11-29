# Dictamen del juez

Fallo: **DEPENDE; ambas en parte**. Este fallo se emite antes de construir herramienta/.

1 significa sostenida bajo las condiciones indicadas; 0 significa refutada o no sostenida completa. En P9 y S7 faltan pruebas de parte del enunciado: no se inventa una refutación física.

## Positiva

| ID | Predicción | Cálculo propio | 1/0 | Alcance |
|---|---|---|---:|---|
| P1 | 13 % (7 a 20 %) | {"promedio_pct": 15.957559464699521, "calidad_completa_cumple": true} | 1 | MODELO con PSR y control sin costo para juzgar exactamente la pantalla definida por la positiva. Calidad MEDIDA sobre grabación con ecuaciones del MODELO. |
| P2 | texto 4-12, desplazamiento 2-9, video 12-35, juego 5-22 % | {"por_escenario_pct": {"texto": 9.116143170197224, "desplazamiento": 6.533235938641346, "video": 21.142637302051376, "juego": 27.038221447908143}, "fuera_con_PSR": ["juego"], "fuera_sin_PSR": ["texto", "juego"]} | 1 | MODELO. Se juzga la postura que supone PSR: solo juego queda fuera. Sin PSR, también texto queda fuera y P2 pasa a 0; no hay afirmación incondicional sobre el panel. |
| P3 | menos de 1,0 W en todo escenario; promedio 0,3 a 0,8 W | {"por_escenario_W": {"texto": 0.37440000000000007, "desplazamiento": 0.2683200000000001, "video": 0.8683281139952501, "juego": 1.1104597548655875}, "promedio_W": 0.6553769672152094} | 0 | MODELO: juego supera 1 W. |
| P4 | luz >= 60 % de la pantalla en el driver normal | {"luz_pct": 63.769174579985396} | 1 | MODELO dependiente de potencias de familia y brillo lineal. |
| P5 | video y juego: >= 75 % del ahorro por la luz; texto y desplazamiento: >= 90 % por Hz/enlace y luz < 0,05 W | {"luz_pct_del_ahorro": {"texto": 0.0, "desplazamiento": 0.0, "video": 99.99999999999997, "juego": 99.99999999999996}} | 1 | MODELO: luz 0 % en texto/desplazamiento y 100 % en video/juego; luz ahorrada 0 W en los dos primeros. |
| P6 | solo 60->40 Hz ahorra como mucho 6 % de la pantalla | {"solo_40_W": 0.198, "solo_40_pct": 4.821037253469686} | 1 | MODELO: no implica poder usar 40 Hz en todos los contenidos. |
| P7 | laptop completa: 5 % o menos; unos 6 minutos mas como mucho | {"ahorro_laptop_pct": 4.369179781434729, "minutos_extra": 4.582687963936864, "ahorro_juego_pct_laptop": 7.40306503243725} | 1 | SUPOSICIÓN: lectura como promedio de los cuatro usos y laptop de 15 W. No vale por escenario: juego supera 5 %. |
| P8 | cuadros distintos: texto < 5 % y < 0,01 % de pixeles; desplazamiento 35-50 %; video 40 %; juego 100 % | {"texto": {"cambios": 19, "cuadros_incluido_primero": 20, "pct_cambios_599": 3.1719532554257093, "pct_cambios_600": 3.3333333333333335, "pct_pixeles_cambiados": 0.00011075682506471255}, "desplazamiento": {"cambios": 235, "cuadros_incluido_primero": 236, "pct_cambios_599": 39.23205342237062, "pct_cambios_600": 39.33333333333333, "pct_pixeles_cambiados": 5.5685434907169995}, "video": {"cambios": 239, "cuadros_incluido_primero": 240, "pct_cambios_599": 39.89983305509182, "pct_cambios_600": 40.0, "pct_pixeles_cambiados": 28.109215561094587}, "juego": {"cambios": 589, "cuadros_incluido_primero": 590, "pct_cambios_599": 98.33055091819699, "pct_cambios_600": 98.33333333333333, "pct_pixeles_cambiados": 80.36394460381545}} | 0 | MEDIDO: video sí da 240/600 = 40 % al contar el primero; juego solo 590/600 = 98,333 %. Hay 18 parpadeos del cursor y un cambio de reloj en texto. |
| P9 | tramar baja el error de tono a menos de la mitad frente a cortar; no ahorra energia (cuesta 2 % o menos) | {"razon_bayer_cortar": [0.08793554895175996, 0.28519210492762254, 0.4294806988035256, 0.24071430053198714, 0.1329990001202596], "costo_energetico_del_tramado": "no identificado"} | 0 | MEDIDO en cinco cuadros con promedio espacial 4x4 y temporal de cuatro muestras: el error baja a menos de la mitad. No se puede confirmar la afirmación completa: el costo <=2 % carece de modelo o medición. 0 significa no sostenida completa, no prueba de que sea imposible. |
| P10 | la formula F como tramado no le gana a Bayer y no ahorra energia | {"victorias_F_o_C4": 0, "comparaciones": 20, "ahorro_directo_formula_W": 0} | 1 | MEDIDO para estos patrones y cinco cuadros, MODELO para 0 W directo. No prueba una inferioridad universal de toda aplicación posible de F. |
| P11 | histograma completo por software > 0,3 W; muestreado 1 de 16 < 0,05 W | {"histograma_completo": {"ms": 7.96875, "W_a_60": 4.78125, "repeticiones": 500}, "histograma_1_de_16": {"ms": 0.35625, "W_a_60": 0.21375000000000002, "repeticiones": 25000}, "LUT_numpy": {"ms": 12.96875, "W_a_60": 7.78125, "repeticiones": 500}, "copia_numpy": {"ms": 0.890625, "W_a_60": 0.534375, "repeticiones": 5000}, "control_histograma_ya_disponible_ms": 0.03125} | 0 | Tiempo MEDIDO del entorno de ejecución multiplicado por SUPOSICIÓN de 10 W/núcleo. El submuestreo NumPy excede 0,05 W. El C original no se ejecutó; su propio archivo declara 0,12094 ms = 0,072564 W, también superior a 0,05 W. |

## Sorpresa

| ID | Declarado W | Juez W | 1/0 | Alcance |
|---|---:|---:|---:|---|
| S1 | 7.938000000 | 7.781250000 | 1 | MODELO confirmado para la LUT NumPy probada: no para todo software C. El cronómetro de las cajas mide tiempo transcurrido, no energía; el juez usa tiempo de proceso. La etiqueta 'C puro/cota inferior' no está justificada. |
| S2 | 1.292300000 | 1.292312293 | 1 | MODELO: confirma el salto p100 a p99. Video aumenta 0.658776694 W. Los percentiles se midieron en todos los cuadros; los watts requieren P_luz_max y brillo lineal. |
| S3 | 1.164000000 | 1.164000000 | 1 | SUPOSICIÓN lineal: 1,164 W al pasar 0,9 a 0,5. Cambia la apariencia: no compite bajo la misma calidad. La adaptación del ojo no se midió. |
| S4 | 0.630500000 | 0.630450000 | 0 | No confirmado como efecto real: 0,63045 W sale de inventar reducciones de 20 % en lógica y 15 % en luz, no de valores típicos documentados. La discrepancia colorimétrica sí se recalcula; EDID no es una calibración y área de triángulos no es cobertura de gamut. |
| S5 | 0.468000000 | 0.468000000 | 1 | MODELO: techo ideal de 0,198 + 0,270 W. PSR desconocido; no se identifica un estado real del driver por los valores crudos del Registro. |
| S6 | 0.162000000 | 0.162000000 | 1 | MODELO condicionado a k=4; este retardo no fue medido en el panel. MEDIDO: video tiene 360 duplicados pero ninguna racha de cuatro. Dispersión ideal de duración 8,333333 frente a 11,785113 ms, aumento 41,421356 %; no es medición de parpadeo real. |
| S7 | 0.000000000 | 0.000000000 | 0 | Confirmación parcial: la reducción calculada es {"video": {"error_normal": 0.3285366615269291, "error_hip": 0.20583174768211016, "reduccion_pct": 37.348925771184064, "pct_excluido": 26.91261362249878}, "juego": {"error_normal": 0.38059609312613946, "error_hip": 0.14777159600398085, "reduccion_pct": 61.17364348377441, "pct_excluido": 1.317620638116157}}. No se confirma el enunciado completo: FRC de cuatro fases y su visibilidad no están comprobados; el cálculo excluye blancos recortados y negros. |
| S8 | 0.000000000 | 0.000000000 | 0 | Refutado como contraste simultáneo: (b*s)/(b*s/CR)=CR=500, no CR/s. Los 1724 y 4167 comparan estados distintos. Sí baja el negro y la métrica lo cuenta como error: 1,282686 y 1,589808 L*. Efecto eléctrico directo adicional: 0 W. |

## Veredicto

La positiva acierta sobre ahorros condicionados del modelo y protagonismo de la luz; falla sus límites de juego y conteo, y no demuestra el costo del tramado. La sorpresa acierta sobre sobrecosto NumPy, picos y PSR, pero exagera la generalización a C, el contraste simultáneo y evidencia física.

Soporte real de PSR y cambios de modo, estadísticas y LUT en hardware con costo incremental bajo, contenido, curva brillo-potencia, potencias reales y tolerancia de calidad/latencia. Comparación contra N ficticio a 60 Hz, no contra el Intel instalado.

## Fórmula F

0/20 victorias de F/C4 sobre Bayer; F tiene 65536 y C4 65536 salidas distintas en 65536 entradas. Ahorro directo en este modelo: 0 W. No se adopta.

## Decisiones para la herramienta que se construirá

Usar percentil 99 del histograma completo, inversión de luz con contraste y cuantización nativa de 6 bits en ambos drivers; no introducir FRC ni F. Conservar 60 Hz en movimiento; permitir 40 Hz solo en el perfil texto, comprobando cronología y retraso. PSR será opcional y apagado por defecto. El histograma y la LUT deberán proceder de hardware hipotético; reservar 0,05 ms por actualización de control y mostrar ese supuesto. No afirmar óptimo global.

La sensibilidad y ejecución se anexan a continuación.

## Herramienta final y sensibilidad

MODELO: tabla sin PSR, con cuantización nativa y error temporal. Cada escenario dura diez segundos.

| Escenario | N J | H J | Ahorro W | Ahorro % | Hz H | Envíos H |
|---|---:|---:|---:|---:|---:|---:|
| texto | 41.070000 | 39.139600 | 0.193040 | 4.700268 | 40.400 | 404 |
| desplazamiento | 41.070000 | 41.070000 | 0.000000 | 0.000000 | 60.000 | 600 |
| video | 41.070000 | 32.790307 | 0.827969 | 20.159954 | 60.000 | 600 |
| juego | 41.070000 | 30.365823 | 1.070418 | 26.063250 | 60.000 | 600 |

MODELO: promedio sin PSR 12.730868 %; con PSR 14.932292 %.

La columna cambia_veredicto pregunta si se pierde el ahorro neto medio positivo con calidad <=1 % de píxeles >2 en el peor instante; el veredicto físico sigue dependiendo del hardware. V y luminancia absoluta no intervienen de forma independiente en las ecuaciones parametrizadas. La booleana no admite escalado.

| Constante | Mitad | Doble | Cambia |
|---|---|---|---|
| P_luz_max | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.401335 W, juego: 0.520209 W; promedio 9.960532 %; peor instante >2 L*: 0.760565 %; laptop 1.857639 %, +1.898555 min (SUPOSICIÓN). | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 1.681239 W, juego: 2.170835 W; promedio 15.035363 %; peor instante >2 L*: 0.760565 %; laptop 6.741857 %, +7.251219 min (SUPOSICIÓN). | False |
| P_logica_max | texto: 0.096020 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 14.193047 %; peor instante >2 L*: 0.760565 %; laptop 3.324012 %, +3.448754 min (SUPOSICIÓN). | texto: 0.387080 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 10.790684 %; peor instante >2 L*: 0.760565 %; laptop 3.809112 %, +3.971989 min (SUPOSICIÓN). | False |
| V_logica | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). Sin efecto: el modelo parametriza P_logica_max directamente; se mantiene fija, no una capacitancia conocida. | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). Sin efecto: el modelo parametriza P_logica_max directamente; se mantiene fija, no una capacitancia conocida. | False |
| fraccion_dinamica_logica | texto: 0.096020 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.140291 %; peor instante >2 L*: 0.760565 %; laptop 3.324012 %, +3.448754 min (SUPOSICIÓN). | texto: 0.387080 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 13.912022 %; peor instante >2 L*: 0.760565 %; laptop 3.809112 %, +3.971989 min (SUPOSICIÓN). | False |
| P_enlace_activo | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 13.213463 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 11.864233 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). | False |
| P_enlace_reposo | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). | False |
| contraste | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.826489 W, juego: 1.069194 W; promedio 12.714409 %; peor instante >2 L*: 0.760565 %; laptop 3.481205 %, +3.617728 min (SUPOSICIÓN). | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.828709 W, juego: 1.071030 W; promedio 12.739097 %; peor instante >2 L*: 0.760565 %; laptop 3.487965 %, +3.625007 min (SUPOSICIÓN). | False |
| luminancia_blanco_max | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). Sin efecto: L* usa Y/Yn y la escala absoluta se cancela. | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 3.485712 %, +3.622581 min (SUPOSICIÓN). Sin efecto: L* usa Y/Yn y la escala absoluta se cancela. | False |
| luz_lineal_con_potencia | No definida: True/2 no es una curva física; se rechaza como valor inválido. | No definida: True*2 no es una curva física. False también exige una curva alternativa ausente. | False |
| P_laptop_uso_ligero | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 6.971423 %, +15.033265 min (SUPOSICIÓN). No cambia la pantalla; sí la escala de autonomía supuesta. | texto: 0.193040 W, desplazamiento: 0.000000 W, video: 0.827969 W, juego: 1.070418 W; promedio 12.730868 %; peor instante >2 L*: 0.760565 %; laptop 1.742856 %, +0.889581 min (SUPOSICIÓN). No cambia la pantalla; sí la escala de autonomía supuesta. | False |
| P_nucleo_ocupado | texto: 0.193540 W, desplazamiento: 0.000000 W, video: 0.840619 W, juego: 1.085418 W; promedio 12.902222 %; peor instante >2 L*: 0.760565 %; laptop 3.532628 %, +3.673125 min (SUPOSICIÓN). | texto: 0.192040 W, desplazamiento: 0.000000 W, video: 0.802669 W, juego: 1.040418 W; promedio 12.388160 %; peor instante >2 L*: 0.760565 %; laptop 3.391878 %, +3.521639 min (SUPOSICIÓN). | False |
| control_ms_por_cuadro | texto: 0.193540 W, desplazamiento: 0.000000 W, video: 0.840619 W, juego: 1.085418 W; promedio 12.902222 %; peor instante >2 L*: 0.760565 %; laptop 3.532628 %, +3.673125 min (SUPOSICIÓN). | texto: 0.192040 W, desplazamiento: 0.000000 W, video: 0.802669 W, juego: 1.040418 W; promedio 12.388160 %; peor instante >2 L*: 0.760565 %; laptop 3.391878 %, +3.521639 min (SUPOSICIÓN). | False |

MODELO: las constantes puramente energéticas reutilizan la misma trayectoria y se evalúan con energia() de la herramienta. El contraste obliga a repetir los cuatro escenarios y toda su calidad. No se sustituyó por una simple regla de tres.

SUPOSICIÓN: ningún escalado numérico evaluado elimina la mejora media en estos cuatro escenarios. Sí se pueden romper umbrales particulares de P4/P6 al alterar las potencias de familia; eso no valida una predicción física absoluta.
