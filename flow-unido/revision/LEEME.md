# Revisión independiente del códec unido

Esta carpeta guarda cómo se comprobó `flow-unido`, el códec que junta las tres mejoras de FLOW del 28/11/2026. La revisión no usa las pruebas del agente que lo armó: usa el códec desde la línea de comandos y lo compara con cosas que ya estaban comprobadas.

| Archivo | Qué es |
| :--- | :--- |
| `verificar_flow_unido.py` | La revisión completa. Tarda unos cinco minutos. |
| `verificacion-flow-unido.json` | Su resultado sobre el códec terminado. |
| `prueba-de-la-revision-con-la-copia-vieja.json` | La misma revisión corrida contra la copia vieja de volumen. Sirve para saber que la revisión sí detecta los tres defectos conocidos. |
| `medir_ruido.py`, `ruido-fuerte.json` | El caso más difícil (ruido fuerte de banda completa), medido con cuatro varas. |
| `ruido-fuerte-primer-medidor.json` | Ese mismo caso con el primer medidor del agente, que se quedaba corto. |

## Resultado (28/11/2026, 18:06)

| Revisión | Resultado |
| :--- | :--- |
| Sin opciones nuevas escribe lo mismo que el FLOW original | Idéntico byte a byte en `auto`, `enigma-native` y `enigma` |
| Abre los archivos viejos de las tres copias | 8 de 8 regresan exactos |
| Mismos tamaños con las mismas órdenes | 6 de 6 |
| Techo del limitador con siete señales difíciles | 7 de 7 cumplen, medido con la reconstrucción ideal |
| Receta que baja el volumen | Se aplica y se deshace exacto |
| Ganancias por debajo de −80 dB | −120 dB da −120 dB |
| Formato espacial | Abre la pareja del juez y escribe archivos idénticos a los suyos |
| Pruebas del agente | 66 de 66 pasan, ninguna saltada |
| Limpieza | El repo y las cajas quedaron sin tocar |

## Lo que sigue sin cubrir

- Un tono sostenido justo en la frecuencia más alta posible (24 000 Hz, muestras `+a, −a`): la salida del limitador lee +0,24 dBFS con la reconstrucción ideal. A 23 000 Hz ya cumple (−1,29 dBFS). El agente lo declaró y está en la guía del códec.
- Nadie lo ha escuchado.
- Solo se probó con 15 segundos de música y señales cortas, en 16 bits y 48 kHz.
- Lo armó una IA y lo revisó otra. Falta revisión humana.

## Cómo repetirla

```powershell
python -B verificar_flow_unido.py
```
