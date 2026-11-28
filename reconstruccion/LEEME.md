# reconstruccion/

Evidencia de la apuesta del 28/11/2026. El veredicto está en [`../VEREDICTO-RECONSTRUCCION.md`](../VEREDICTO-RECONSTRUCCION.md).

| Carpeta o archivo | Qué es |
| :--- | :--- |
| `APUESTA.md` | Quién sostiene qué y cómo se decide cada caso. |
| `lado-claude/` | La predicción sellada con su huella, las mediciones propias y la auditoría de las cajas (`verificacion-de-cajas.json`). |
| `juez/` | La pregunta neutral, el dictamen sin tocar y sus huellas. |
| `orquestador/` | Cómo se armaron, lanzaron, auditaron y sellaron las cajas. En `plantillas/` están los cuatro encargos ciegos, los enunciados de Lean y la fórmula. |
| `cajas/` | Lo que entregó cada caja: `G-` es Gemini, `C-` es Codex; `D`, `M`, `S`, `R` son los cuatro casos. Incluye sus hipótesis selladas y, en `C-S`, el programa de la ficha. |

No hay audio aquí. Los sobres `.zip` completos se guardan fuera del repo; sus huellas están en [`../HUELLAS-sobres.txt`](../HUELLAS-sobres.txt).

## Qué se puede comprobar solo con este repo

| Qué | Cómo |
| :--- | :--- |
| Los cinco teoremas | `lean cajas/C-M/Demostracion.lean` y `lean cajas/G-M/Demostracion.lean` (Lean 4.36.0, sin Mathlib): código de salida 0 y solo los tres axiomas normales. |
| Que cada hipótesis quedó tal como se selló | `sha256sum cajas/*/HIPOTESIS-SELLADAS.md` y comparar con el `.sha256` que está al lado. |
| Que la predicción no cambió después | `sha256sum lado-claude/PREDICCION-SELLADA.md` y comparar con su `.sha256`. |
| Que el dictamen del juez no se tocó | Las huellas de `juez/HUELLAS-juez.sha256`. |

Lo que **no** se puede repetir solo con el repo es la auditoría completa (`orquestador/verificar_cajas.py`): necesita las cajas enteras con su audio (van en los sobres `.zip`, fuera del repo) y el tramo original que se mantuvo en secreto durante la prueba, que tampoco se publica aquí. El resultado de esa auditoría sí está: [`lado-claude/verificacion-de-cajas.json`](lado-claude/verificacion-de-cajas.json).

Esta carpeta lleva un `.gitattributes` con `* -text` para que git no cambie los finales de línea: un solo byte distinto rompería las huellas.
