# Postura positiva sellada — apuesta de la pantalla

Autor: Claude Mythos 5.2 (hipótesis positiva). Fecha: 28 de noviembre de 2026.
Escrita ANTES de generar la grabación sintética, de escribir el simulador y de medir cualquier cosa.
Hasta este momento solo he leído la ficha del panel (EDID, modos, brillo, batería y valores crudos del Registro, todo en solo lectura).

## Lo que sé de entrada (leído, no medido)

- El panel que reporta el equipo es CMN 1541 (Chi Mei Innolux), de 2021: 1366×768, 60 Hz y un modo de 40 Hz, 6 bits por color, gamma 2,2.
- No encontré la hoja de datos de esa pieza exacta. De un panel hermano (N156BGE-L41, misma familia y tamaño) tomo: lógica del panel 1,19 W como máximo y luz de fondo 2,91 W como máximo. Es «familia cercana», no esta pieza.
- No hay medición del consumo real: la laptop estaba enchufada.

## Definiciones para que se me pueda refutar

- **Pantalla** = luz de fondo + lógica del panel + enlace de video (el cable interno eDP y su emisor). No incluye el procesador ni la gráfica dibujando.
- **Driver normal (N)** = 60 Hz fijos, luz fija al nivel leído (90 %), cada cuadro se envía completo, los 8 bits se pasan a 6 como hoy.
- **Driver hipotético (H)** = atenúa la luz según el contenido y compensa en los pixeles con la curva gamma (parte logarítmica); baja a 40 Hz y deja de enviar cuando la imagen está quieta; no reenvía lo que no cambió; usa tramado (parte algorítmica).
- **Calidad casi igual** = como mucho 1 % de los pixeles con un error mayor que 2 unidades de luminosidad percibida (L*; 1 unidad es más o menos la diferencia más chica que el ojo nota).
- Cuatro escenarios de 10 s a 60 Hz: texto quieto (página blanca con cursor que parpadea), desplazamiento (la misma página moviéndose a ratos), video (película a 24 cuadros por segundo con franjas negras, mitad oscura y mitad clara) y juego (toda la pantalla cambia en cada cuadro, con un tramo oscuro).

## Mi postura

**Sí se puede mejorar, pero poco, y depende de lo que haya en pantalla.** Números:

| # | Afirmación | Valor que predigo | Me refuta |
|---|---|---|---|
| P1 | Ahorro de energía de la pantalla, promedio de los 4 escenarios, con calidad casi igual | 13 % (entre 7 % y 20 %) | menos de 7 % o más de 20 % |
| P2 | Ahorro por escenario | texto 4–12 %; desplazamiento 2–9 %; video 12–35 %; juego 5–22 % | dos o más escenarios fuera de su rango |
| P3 | Ahorro en watts | menos de 1,0 W en todo escenario; promedio entre 0,3 y 0,8 W | algún escenario ≥ 1,0 W, o promedio fuera |
| P4 | Peso de la luz de fondo en el driver normal | 60 % o más de la energía de la pantalla, en los 4 escenarios | menos de 60 % en alguno |
| P5 | De dónde sale el ahorro | video y juego: 75 % o más viene de la luz (logarítmica). Texto y desplazamiento: 90 % o más viene de bajar Hz y dejar de enviar (algorítmica), y la luz aporta menos de 0,05 W | lo contrario en algún escenario |
| P6 | Solo bajar de 60 a 40 Hz (la regla P = C·V²·f) | ahorra como mucho 6 % de la pantalla | más de 6 % |
| P7 | Laptop completa (supongo 15 W en uso ligero y la batería leída de 25,1 Wh) | ahorro de 5 % o menos; como mucho unos 6 minutos más por carga | más de 5 % |
| P8 | Cuadros distintos al anterior | texto: menos de 5 % de los cuadros y menos de 0,01 % de los pixeles; desplazamiento: 35–50 % de los cuadros; video: 40 % exacto; juego: 100 % | fuera de esos valores |
| P9 | Tramado en panel de 6 bits | baja el error de tono a menos de la mitad frente a cortar bits; no ahorra energía (cuesta 2 % o menos) | no baja a la mitad, o ahorra energía |
| P10 | La fórmula F de Miguel como generador del tramado | no le gana a la matriz de Bayer clásica (error igual o mayor) y no aporta ahorro de energía | F gana en error o en energía |
| P11 | Costo de calcular el algoritmo | si el histograma completo se hace en el procesador en cada cuadro, cuesta más de 0,3 W y se come el ahorro; muestreando 1 de cada 16 pixeles cuesta menos de 0,05 W | el cálculo completo cuesta menos de 0,3 W |

## Lo que creo que encontrará la caja sorpresa

1. Que el driver de Intel que ya está instalado trae parte de esto (el Registro muestra entradas de DPST, PSR y DRRS), así que la mejora real sobre lo que ya existe es menor que la mejora sobre el «driver normal» del modelo.
2. Que una decisión humana le gana al driver: bajar el brillo 20 puntos a mano ahorra más que todo el driver H en el escenario de texto.

## Lo que no sé y lo digo

- Si este panel admite PSR (auto-refresco) o frecuencias intermedias como 48 Hz: el EDID no lo dice.
- Las constantes eléctricas son de un panel hermano y de bibliografía general. Todo ahorro que salga es **del modelo**, no del panel real.
