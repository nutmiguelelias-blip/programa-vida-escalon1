# RESULTADO — caja de la hipótesis positiva (Claude Mythos 5.2)

Postura sellada antes de medir: `HIPOTESIS-SELLADAS.md` (SHA-256 `dc652e4c…8b211f2b9`, 28/11/2026 18:56:57). No se cambió.

Cómo se reproduce: `python simulador/correr.py` (3,5 min; escribe `simulador/medidas.json`) y luego `python simulador/informe.py` (escribe `resultado.json`). La segunda corrida dio los mismos números que la primera (`simulador/medidas-corrida1.json`), salvo los tiempos de reloj.

Excepción declarada a «solo python»: para medir el costo de calcular el histograma usé además el compilador Clang que ya estaba instalado (`simulador/costo_histograma.c`, salida en `simulador/costo_histograma-salida.txt`). Si no se puede recompilar, queda la medición con numpy dentro de `correr.py`.

## En corto

- **[MODELO]** El driver hipotético ahorra en promedio **16,0 %** de la energía de la pantalla si el panel admite auto-refresco (PSR) y **13,7 %** si no. Son **0,66 W** y **0,56 W** de una pantalla que en el modelo gasta 4,11 W.
- **[MODELO]** El ahorro depende casi por completo del contenido: texto 9,1 % (3,9 % sin PSR), desplazamiento 6,5 % (2,8 %), video 21,1 %, juego 27,0 %.
- **[MODELO]** La parte logarítmica (atenuar la luz y compensar) da todo el ahorro en video y juego, y cero en la página blanca. La parte algorítmica (40 Hz y dejar de enviar) da todo el ahorro en texto y desplazamiento, y cero en video y juego.
- **[MEDIDO]** La fórmula F no aporta aquí: como patrón de tramado pierde contra la matriz de Bayer en las 20 comparaciones.
- **De mis 11 afirmaciones selladas, 7 se sostienen y 4 no** (P2, P3, P8 y P11).

## Línea base del driver normal [MODELO]

41,07 J en 10 s en los cuatro escenarios (el modelo base no depende del contenido): luz 2,619 W (63,8 %), lógica 1,188 W, enlace 0,300 W. Total 4,107 W = 68,5 mWh por minuto.

## Lo medido en la grabación [MEDIDO]

| Escenario | Cuadros distintos al anterior | Pixeles que cambian (promedio) | Tiempo «quieto» | Hz medio con H |
|---|---|---|---|---|
| texto | 3,2 % (19 de 599) | 0,00011 % | 80,0 % | 44,0 |
| desplazamiento | 39,2 % | 5,57 % | 57,3 % | 48,5 |
| video | 39,9 % | 28,1 % | 0 % | 60 |
| juego | 98,3 % | 80,4 % | 0 % | 60 |

«Quieto» = 6 cuadros seguidos sin cambio. El cursor que parpadea despierta al panel 19 veces en 10 s.

## Driver hipotético, por escenario [MODELO]

Recorte elegido: p = 0,01 (se deja «quemar» el 1 % de pixeles más brillantes). Es el más agresivo que cumple el criterio sellado en todos los cuadros, no solo en promedio.

| Escenario | Normal (J) | H con PSR (J) | Ahorro | H sin PSR | Luz media | Error L* medio | Percentil 99 | Máximo | Pixeles con error > 2 |
|---|---|---|---|---|---|---|---|---|---|
| texto | 41,07 | 37,33 | 9,1 % (0,37 W) | 3,9 % | 100 % | 0 | 0 | 0 | 0 % |
| desplazamiento | 41,07 | 38,39 | 6,5 % (0,27 W) | 2,8 % | 100 % | 0 | 0 | 0 | 0 % |
| video | 41,07 | 32,39 | 21,1 % (0,87 W) | 21,1 % | 66,8 % | 0,39 | 0,72 | 38,4 | 0,16 % (peor cuadro 0,77 %) |
| juego | 41,07 | 29,97 | 27,0 % (1,11 W) | 27,0 % | 57,6 % | 0,27 | 0,71 | 42,9 | 0,39 % (peor cuadro 0,65 %) |

Calidad medida sobre 1 de cada 16 pixeles (rejilla distinta de la que usa el control), en los 600 cuadros.

**Aviso sobre la calidad.** El criterio que sellé (1 % de pixeles con error mayor que 2) es blando. El error máximo de 43 unidades es real: son las letras blancas de los indicadores del juego y los brillos más fuertes del video, que se ven más apagados. Si no se permite tocar ningún pixel (p = 0), el ahorro por la luz cae a 6,6 % en video y a 0 % en juego, y el promedio baja a 5,6 %.

## Mis afirmaciones contra lo medido

| # | Predije | Salió | ¿Se sostiene? |
|---|---|---|---|
| P1 | promedio 13 % (7 a 20 %) | 16,0 % con PSR; 13,7 % sin PSR | Sí |
| P2 | texto 4–12, despl. 2–9, video 12–35, juego 5–22 % | juego 27,0 % (fuera). Sin PSR, texto 3,9 % (fuera) | **No** (con PSR solo falla el juego; sin PSR fallan dos) |
| P3 | menos de 1,0 W en todo; promedio 0,3–0,8 W | juego 1,11 W; promedio 0,66 W | **No** (por el juego) |
| P4 | luz ≥ 60 % | 63,8 % | Sí (sale directo de las constantes) |
| P5 | de dónde sale el ahorro | 100 % luz en video y juego; 0 % luz en texto y desplazamiento | Sí |
| P6 | solo 60→40 Hz ≤ 6 % | 3,9 % en texto; tope 4,8 % | Sí |
| P7 | laptop ≤ 5 %; ≤ 6 min | 4,4 % de 15 W supuestos; de 100,3 a 104,9 min | Sí [SUPOSICIÓN: los 15 W no se midieron] |
| P8 | cuadros distintos | juego 98,3 %, no 100 % | **No** (por el juego) |
| P9 | tramar baja el error a menos de la mitad | error entre 9 % y 43 % del de cortar | Sí en el error. El costo en energía no se pudo evaluar |
| P10 | F no le gana a Bayer | F gana 0 de 20 | Sí |
| P11 | histograma completo > 0,3 W; muestreado < 0,05 W | en C: 1,12 W y 0,073 W | **No** (la mitad: el muestreado cuesta 0,07 W, no menos de 0,05) |

## Tramado en el panel de 6 bits [MEDIDO en 5 cuadros de la grabación]

Error de tono (RMS de L*, visto en bloques de 4×4 pixeles y 4 cuadros):

| Cuadro | Cortar bits | Redondear | Bayer fijo | Bayer temporal | Azar temporal | F una ronda, temporal | Toroide C-4, temporal |
|---|---|---|---|---|---|---|---|
| texto 0 | 0,307 | 0,161 | 0,027 | 0,014 | 0,032 | 0,083 | 0,040 |
| video 60 | 0,324 | 0,116 | 0,092 | 0,040 | 0,073 | 0,204 | 0,093 |
| video 400 | 0,204 | 0,113 | 0,087 | 0,040 | 0,064 | 0,176 | 0,081 |
| juego 100 | 0,289 | 0,273 | 0,070 | 0,046 | 0,072 | 0,215 | 0,096 |
| juego 300 | 0,510 | 0,384 | 0,068 | 0,051 | 0,091 | 0,273 | 0,119 |

- El tramado sí gana tonos. Todos los errores son menores que 1 unidad de L*: a esta distancia de visión simulada, la diferencia es pequeña.
- F con una ronda deja un patrón con estructura y es peor que redondear en 4 de 5 cuadros. El Toroide C-4 se comporta como ruido al azar: sirve, pero Bayer es mejor y más barato.
- El tramado sube el trabajo de las líneas de datos entre 1,03 y 2,9 veces [MEDIDO]. Cuántos watts es eso no se sabe: el modelo base no tiene esa pieza.
- Hallazgo no previsto: en la escena oscura, atenuar y compensar baja el error de tono de 0,116 a 0,079, porque la imagen usa más de los 64 niveles del panel.

## Costo de calcular el algoritmo [MEDIDO el tiempo; SUPOSICIÓN los 10 W por núcleo]

| Dónde | Cuadro completo | 1 de cada 16 pixeles |
|---|---|---|
| C sencillo (`-O2`) | 1,87 ms → 1,12 W a 60 por segundo | 0,12 ms → 0,073 W |
| numpy | 9,3 ms → 5,6 W | 0,35 ms → 0,21 W |

Si el histograma completo se calculara por software en cada cuadro, costaría más (1,12 W) que el ahorro promedio (0,66 W). Los totales de arriba no incluyen cómputo: suponen que el histograma lo hace el hardware de video, que la compensación es una tabla cargada en la tubería de imagen y que el sistema ya sabe qué zonas cambiaron.

## Lo que no se sostendría

- Todo ahorro es **del modelo**. P_luz_max y P_logica_max son de un panel hermano; el enlace (0,30 W), la fracción dinámica (0,5), el contraste y los 15 W de la laptop son suposiciones.
- No se sabe si el panel admite PSR ni si la luz emitida es proporcional a la potencia.
- El escenario de juego lo diseñé yo, con indicadores blancos pequeños y un tramo oscuro: favorece al control de la luz. Con otro juego el número cambia.
