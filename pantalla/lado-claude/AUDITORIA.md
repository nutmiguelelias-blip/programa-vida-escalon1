# Auditoría del fallo — lado de Claude

28 de noviembre de 2026. Todo se hizo sobre copias (`copia-juez/`); la caja del juez no se tocó.

## Resultado

**El fallo del juez se reproduce y se confirma por un camino independiente.** Tengo tres reservas, al final.

## 1. Sellos

| Qué | Estado |
|---|---|
| Mi postura (`PREDICCION-SELLADA.md`), sellada 18:56:57 | Huella `dc652e4c…8b211f2b9`; idéntica byte por byte a la copia que recibió el juez |
| Entrada de la caja sorpresa (`SELLO-entrada.sha256`) | Los 10 archivos intactos al terminar |
| Hipótesis de la sorpresa | Huella `c50af207…41150521`, coincide con su archivo |
| Entrada del juez | Los archivos intactos al terminar |
| Hipótesis del juez | Huella `c68528f6…bd77080`, coincide; escritas a las 19:57, antes de auditar |
| Sobres | Tres `.zip` con huella en `../sobres/HUELLAS-sobres.txt` |

## 2. Volver a correr la herramienta del juez (sobre copia)

`python herramienta/simular.py --json recorrida-sin-psr.json`

- Los 40 números comparados (energía, ahorro, Hz, cuadros enviados y calidad de los cuatro escenarios) salen **idénticos** a los de su `resultado.json`: diferencia máxima 0.
- Promedio sin auto-refresco 12,730868 %; con auto-refresco (`--con-psr`) 14,932292 %. Los dos coinciden con el dictamen.
- Cuadros perdidos: 0 en los cuatro escenarios. Retraso máximo: 16,67 ms, solo en texto.
- `en_vivo.py --simulado --segundos 3` corre y termina. El modo real no se ejecutó.

## 3. Recalcular por otro camino (`auditar_juez.py`)

No importa nada del código del juez. Reconstruye su driver a partir de lo que su LEEME dice que hace, usa mis fórmulas de energía (`modelo_independiente.py`) y mide la calidad con decimales, sin tablas, en todos los pixeles.

| Escenario | Energía H del juez (J) | Mi recálculo (J) | Error medio L* (juez / mío) | Pixeles > 2 L* (juez / mío) | Máximo (juez / mío) |
|---|---|---|---|---|---|
| texto | 39,139600 | 39,139600 | 0,000051 / 0,000051 | 0,000051 % / 0,000051 % | 98,19 / 98,19 |
| desplazamiento | 41,070000 | 41,070000 | 0 / 0 | 0 % / 0 % | 0 / 0 |
| video | 32,790307 | 32,790307 | 0,2497 / 0,2492 | 0,1665 % / 0,1682 % | 38,55 / 38,55 |
| juego | 30,365823 | 30,365823 | 0,3315 / 0,3317 | 0,4062 % / 0,4056 % | 42,92 / 42,92 |

- Mayor diferencia de energía: 1,4·10⁻¹³ J (ruido de redondeo).
- En video y juego medí 1 de cada 5 instantes; por eso la calidad difiere en la tercera cifra. En texto y desplazamiento medí todos.

## 4. Lo que el juez corrigió de mi caja (y tiene razón)

- Llamé `error_L_p99` a un **promedio de percentiles por cuadro**. El percentil 99 global es 1,32 en video y 1,39 en juego, no 0,72 y 0,71.
- Mi driver medía la calidad en 1 de cada 16 pixeles. Con todos los pixeles el criterio se sigue cumpliendo (peor cuadro 0,76 % y 0,69 %); yo mismo lo había comprobado en `auditoria-positiva.json`.
- Mi simulador no llevaba la cuenta de en qué instante se muestra cada cuadro, así que no podía demostrar que el cursor no se retrasa.
- Mi medición en C usó ruido sintético y el mejor de cinco tiempos: no es el costo en todos los casos.

## 5. Revisión de `en_vivo.py` (leído, no ejecutado contra el equipo)

- Las tres consultas son de solo lectura (`Get-CimInstance` de brillo, Hz y batería), con ventana oculta y tiempo límite.
- No hay ninguna orden que cambie brillo, frecuencia, Registro o plan de energía.
- Solo captura la pantalla si se le pasa `--mirar-pantalla`; la imagen queda en memoria y no se guarda.
- Se detiene sola a los `--segundos` indicados o con Ctrl+C.

## 6. Mis tres reservas

1. **La regla de 40 Hz no detecta nada: va por nombre.** El código baja a 40 Hz solo si el escenario se llama «texto». Por eso desplazamiento da 0 %: es una decisión prudente del juez, no un resultado físico. Un driver real necesitaría un detector de imagen quieta, y ese detector tendría sus propios errores.
2. **El modo en vivo exagera al mirar un solo instante.** En la prueba simulada con video estima 2,29 W contra 4,11 W (44 % menos), mientras la simulación completa da 20 %. La herramienta lo avisa («sin suavizado»), pero conviene no leer ese número como el ahorro.
3. **El código de la herramienta es compacto.** Funciona y trae comentarios en español, pero para un principiante es denso. Mi simulador (`M-POSITIVA/simulador/correr.py`) es más fácil de leer, aunque menos completo.

## Cómo repetir esta auditoría

```
python auditar_juez.py        (unos 6 minutos)
python auditar_positiva.py    (unos 4 minutos)
```
