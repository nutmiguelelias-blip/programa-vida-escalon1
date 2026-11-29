# pantalla/

Evidencia de la apuesta de la pantalla (28/11/2026). El veredicto está en [`../VEREDICTO-PANTALLA.md`](../VEREDICTO-PANTALLA.md).

> **Todo aquí es un simulador.** No hay ningún controlador real y ningún watt se midió en una pantalla.

| Carpeta o archivo | Qué es |
| :--- | :--- |
| `APUESTA.md` | El pedido, la pregunta, quién hace qué y los límites. Se escribió antes de correr las cajas. |
| `lado-claude/` | La postura positiva sellada con su huella, el informe de la auditoría (`AUDITORIA.md`), los programas con que se volvió a calcular (`auditar_juez.py`, `auditar_positiva.py`, `modelo_independiente.py`), lo que encontraron y, en `recorridas/`, la herramienta del juez vuelta a correr. |
| `positiva/` y `sorpresa/` | El encargo de cada caja, sus hipótesis selladas y el sello de lo que recibió. |
| `juez/` | La caja del juez con su forma original: encargo, pacto, hipótesis selladas, `DICTAMEN.md`, `RESULTADO.md`, `resultado.json`, su auditoría de las dos cajas (`auditoria/`), la herramienta (`herramienta/`) y la entrada común (`material/`). En `material/positiva/` y `material/sorpresa/` está el trabajo de las otras dos cajas tal como lo recibió. |
| `orquestador/` | Cómo se armaron y lanzaron las cajas, cómo se hizo la grabación sintética, la consulta de solo lectura con que se leyó la ficha (`leer_ficha.ps1`), el programa que la armó (`hacer_ficha.py`) y el registro con las horas. |
| `capturas/escenarios.jpg` | Seis cuadros de la grabación sintética. |

## Qué se puede comprobar solo con este repo

Hace falta Python 3 con NumPy y Pillow. Desde esta carpeta:

| Qué | Cómo |
| :--- | :--- |
| Que la grabación sintética es la del manifiesto | `python juez/material/grabacion/grabacion.py --verificar` responde `GRABACION IDENTICA AL MANIFIESTO`. |
| Los números de la herramienta del juez | `python juez/herramienta/simular.py` (unos 5 minutos), o `--escenario texto` para uno solo. |
| El observador, sin tocar nada | `python juez/herramienta/en_vivo.py --simulado --segundos 3 --escenario video`. |
| El recálculo independiente | `python lado-claude/auditar_juez.py` (unos 6 minutos): compara contra `juez/resultado.json` y vuelve a escribir `lado-claude/auditoria-juez.json`. |
| Que la postura y las hipótesis no cambiaron | `sha256sum` de cada archivo sellado, y comparar con el `.sha256` de al lado. |

## Lo que no está aquí, y por qué

- **Los sobres `.zip`** de las tres cajas (21,7 MB). Sus huellas están en [`../HUELLAS-sobres.txt`](../HUELLAS-sobres.txt).
- **Los registros de trabajo de los agentes** (`salida-agente.txt`): traen rutas y configuración del equipo del autor.
- **Un ejecutable** (`costo_histograma.exe`) que la caja positiva compiló para medir tiempos. Sí están su código en C y su salida.
- **Las copias de trabajo del juez** (`auditoria/positiva/`, `auditoria/sorpresa/` y `auditoria/prueba_portable/`). Por eso `auditoria/reproducir.py` y `auditoria/verificar_entrega.py` no corren completos desde aquí.

De los 36 archivos del sello del juez (`juez/SELLO-entrada.sha256`), 35 están aquí con la misma huella; el único que falta es el ejecutable.

## La ficha del panel va completa

Desde el 29/11/2026, `juez/material/ficha-panel.json` es el mismo archivo que recibieron las tres cajas, con la huella de los sellos (`64a96462141054786efb47f06ad44bbfd16ae67e7f376a94f99d13ac3ea77e54`). En la primera publicación (28/11/2026) fue un extracto: se le habían quitado el modelo exacto de la laptop (y un aviso que hablaba de él), las versiones de los controladores de video, una clave del Registro con dos valores y el estado de la batería en ese instante, porque describen el equipo personal del autor. Después el autor decidió publicarla entera.

También está el programa que la armó, `orquestador/hacer_ficha.py`: lleva pegados esos mismos valores y decodifica el EDID. Copiado a una carpeta aparte, con una subcarpeta `material-comun/` al lado, vuelve a escribir la ficha con esa misma huella (comprobado el 29/11/2026). `orquestador/leer_ficha.ps1` vuelve a leer casi todo de un equipo, sin cambiar nada; no incluye la consulta de los valores del Registro, y el modelo de la laptop es lo que dijo el autor (así lo anota la ficha).

Ningún resultado de la apuesta cambió.

Los simuladores de las cajas positiva y sorpresa están en `juez/material/positiva/simulador/` y `juez/material/sorpresa/simulador/`. Buscan una carpeta `material/` a su lado, así que para correrlos hay que copiarlos junto a una copia de `juez/material/`, como hizo el juez.

## Antes de correr algo

- **`orquestador/` está para leerse, no para correrse.** Sus guiones documentan cómo se armó todo: lanzan agentes externos (Codex y Antigravity), crean carpetas en rutas del equipo del autor y uno empaqueta sobres.
- **Dos programas del juez vuelven a escribir sus entregables** (`juez/auditoria/emitir_dictamen.py` y `completar_entrega.py`, sobre `DICTAMEN.md`, `RESULTADO.md` y `resultado.json`). Si los corres, compara después con `git diff`.
- Las órdenes de la tabla de arriba solo calculan: no cambian nada del equipo. `auditar_juez.py` vuelve a escribir su propio resultado, con los mismos números.

## Aviso sobre `en_vivo.py`

Con `--simulado` no lee nada del equipo. Sin esa opción, lee de la computadora donde se corra el brillo, los Hz y la descarga de la batería (solo lectura), y con `--mirar-pantalla` captura la pantalla en memoria. **Nadie lo ha corrido contra un equipo real** y no forma parte de ningún resultado. Es para que el dueño de un equipo lo arranque a mano, sabiendo lo que hace.

## Nombres que cambian

`lado-claude/AUDITORIA.md` se escribió en el equipo del autor. Donde dice `copia-juez/`, aquí es `juez/` (y `lado-claude/recorridas/` para las corridas); donde dice `../sobres/HUELLAS-sobres.txt`, aquí es [`../HUELLAS-sobres.txt`](../HUELLAS-sobres.txt); y `M-POSITIVA/simulador/` es `juez/material/positiva/simulador/`. Los enlaces `file:///D:/...` del resultado de la caja sorpresa apuntan a su carpeta original y aquí no abren.

Esta carpeta lleva un `.gitattributes` con `* -text` para que git no cambie los finales de línea: un solo byte distinto rompería las huellas.
