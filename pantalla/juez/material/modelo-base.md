# Modelo base: del cuadro de imagen a la energía

Todo es un modelo en papel y en programa. Nada de esto se midió en el panel real. Es el punto de partida común; se puede cuestionar cualquier parte (y eso vale tanto como confirmarla).

## El camino

    imagen (8 bits por canal, sRGB) → driver → enlace eDP → lógica del panel → pixeles (6 bits) + luz de fondo → ojo

## Driver normal (N)

- 60 Hz fijos. Cada cuadro se envía completo, haya cambiado o no.
- Luz de fondo fija al nivel leído: `b = brillo_actual`.
- Pixeles sin modificar.

## Energía (potencia en watts; energía = potencia × tiempo)

    P_pantalla = P_luz + P_logica + P_enlace (+ P_computo, si el algoritmo corre en el procesador)

    P_luz     = P_luz_max · b                                   b = nivel de la luz de fondo, de 0 a 1
    P_logica  = P_logica_max · [ (1 − d) + d · f / 60 ]         d = fraccion_dinamica_logica; f = Hz reales de barrido
    P_enlace  = P_enlace_activo  mientras se envían cuadros;  P_enlace_reposo  si el panel se auto-refresca (PSR)

La parte `d · f/60` es la regla P = C·V²·f: cargar y descargar las líneas del panel cuesta en proporción a cuántas veces por segundo se hace.

## Luz que sale de un pixel

Para un valor `v` (0 a 255) en un canal, con la luz de fondo en `b`:

    L(v, b) = b · [ 1/CR + (1 − 1/CR) · (v/255)^gamma ]         CR = contraste; gamma = 2,2

Luminancia del pixel: `Y = 0,2126·L_rojo + 0,7152·L_verde + 0,0722·L_azul`.

## Lo que percibe el ojo (parte «logarítmica»)

El ojo no responde en línea recta a la luz. Se usa la luminosidad CIE 1976:

    L* = 116 · (Y/Yn)^(1/3) − 16     si Y/Yn > 0,008856;      L* = 903,3 · Y/Yn   en otro caso

con `Yn` = el blanco del driver normal al brillo actual. Una diferencia de 1 unidad de L* es, más o menos, lo mínimo que se nota.

## Calidad

Se compara, pixel por pixel, lo que mostraría el driver normal contra lo que mostraría el driver propuesto:

- error medio de L*, percentil 99 y máximo;
- porcentaje de pixeles con error mayor que 2 unidades de L*;
- cuadros distintos de la entrada que el panel sí llegó a mostrar (no se debe perder ninguno) y retraso añadido.

## Las cuatro variables de la apuesta

| Variable | Qué se reporta |
|---|---|
| Electricidad | watts por componente (luz, lógica, enlace, cómputo) y la parte que sigue P = C·V²·f |
| Energía | joules por escenario de 10 s y mWh por minuto |
| Pixelaje | pixeles que de verdad cambian entre un cuadro y el siguiente |
| Frecuencia de renderizado | Hz reales de barrido y cuadros realmente distintos |
