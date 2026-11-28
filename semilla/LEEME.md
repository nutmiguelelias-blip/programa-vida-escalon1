# semilla/

Evidencia de la apuesta de la semilla (28/11/2026). El veredicto está en [`../VEREDICTO-SEMILLA.md`](../VEREDICTO-SEMILLA.md).

| Carpeta | Qué es |
| :--- | :--- |
| `lado-claude/` | La postura sorpresa sellada con su huella, el programa de la auditoría (`auditar_semilla.py`) y lo que encontró (`auditoria-semilla.json`). |
| `negativa/` | El alegato en contra (Codex): encargo, hipótesis selladas, alegato, resultado y, en `pruebas/`, sus demostraciones de Lean y sus programas de búsqueda. |
| `juez/` | La frase juzgada, el encargo, las hipótesis selladas, el dictamen y el resultado, sin cambios. En `pruebas/` van sus demostraciones de Lean, la auditoría que le hizo a la negativa y sus mediciones. |
| `reconstructor/` | El programa que hace crecer una semilla (formato `SEM1`) y comprueba la huella. |
| `codec_nuevo/` | El FLOW con `--mode semilla` y `--mode semilla-nativa`. Son nuevos `semilla_param.py` y `semilla_lpc.py`; cambiaron `flow.py` y `verbatim_flac.py`; lo demás es el mismo códec publicado en `musica-flow/`. |
| `semillas/` | Las semillas diminutas, cada una con la huella de lo que debe salir, y un archivo FLOW de 136 bytes. |

No hay audio aquí. Los sobres `.zip` completos de las cajas se guardan fuera del repo; sus huellas están en [`../HUELLAS-sobres.txt`](../HUELLAS-sobres.txt).

## Qué se puede comprobar solo con este repo

| Qué | Cómo |
| :--- | :--- |
| Las demostraciones | `lean negativa/pruebas/Negativa.lean` y `lean juez/pruebas/Dictamen.lean` (Lean 4.36.0, sin Mathlib): código de salida 0 y solo los tres axiomas normales. |
| Que 18 bytes dan 2 880 000 | `python reconstructor/reconstructor.py decode semillas/entrega_sintetico_C4_2880k.sem salida.pcm --sha256-file semillas/entrega_sintetico_C4_2880k.pcm.sha256` |
| Las otras semillas | La misma orden con cada `.sem` y su `.pcm.sha256`. La del control «incompresible» pesa 16 bytes más que su archivo: es el muro. |
| El archivo FLOW de 136 bytes | `python codec_nuevo/flow.py decode-pcm semillas/sint_F16_2880k.flow salida2.pcm` |
| Que la postura y las hipótesis no cambiaron | `sha256sum` de cada archivo sellado, y comparar con el `.sha256` de al lado. |

Lo que no se puede repetir solo con el repo es la parte de música real y la auditoría completa (`lado-claude/auditar_semilla.py`): necesitan el tramo de audio y las cajas enteras. Tampoco corren aquí las pruebas automáticas del juez, que buscan ese mismo material.

Esta carpeta lleva un `.gitattributes` con `* -text` para que git no cambie los finales de línea: un solo byte distinto rompería las huellas.
