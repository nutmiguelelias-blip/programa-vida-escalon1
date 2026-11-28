# sonido-4d/

Evidencia de la apuesta 4D (28/11/2026). El veredicto está en [`../VEREDICTO-4D.md`](../VEREDICTO-4D.md).

| Carpeta o archivo | Qué es |
| :--- | :--- |
| `APUESTA.md` | Quién sostiene qué y en qué orden se hizo. |
| `lado-claude/` | La predicción sellada con su huella, el programa de la auditoría (`auditar_4d.py`), lo que encontró (`auditoria-4d.json`) y una demostración sin audio del formato (`demo_ficha.py`). |
| `oculta/` | El encargo y las hipótesis que selló el equipo de la hipótesis oculta (Gemini) antes de medir. |
| `juez/` | La caja del juez con su forma original: posturas, encargo, hipótesis selladas, dictamen, resultado, `Dictamen.lean`, sus pruebas (`pruebas_juez/`), sus dos informes de auditoría, la mejora (`mejora_juez/`) y, en `material/oculta/`, el trabajo de Gemini tal como lo recibió. |
| `orquestador/` | Cómo se armó y lanzó la cadena, el relanzamiento del juez y el registro con las horas. |

No hay audio aquí. Los sobres `.zip` completos de las cajas se guardan fuera del repo; sus huellas están en [`../HUELLAS-sobres.txt`](../HUELLAS-sobres.txt).

## Qué se puede comprobar solo con este repo

| Qué | Cómo |
| :--- | :--- |
| Las demostraciones | `lean juez/Dictamen.lean` y `lean juez/material/oculta/pruebas/Teoremas4D.lean` (Lean 4.36.0, sin Mathlib): código de salida 0 y solo los tres axiomas normales. |
| El formato «estéreo + ficha» | `python lado-claude/demo_ficha.py`: el caso que rompía el esquema original, 200 000 tramas al azar y un par de gemelos. |
| Tres pruebas del juez | `python juez/pruebas_juez/presupuestos_bits.py`, `objetos_bits.py` y `limite_prueba_fisica.py`: cada una imprime 1. |
| Que la predicción y las hipótesis no cambiaron | `sha256sum` de cada archivo sellado, y comparar con el `.sha256` de al lado. |

Las otras cuatro pruebas del juez imprimen 0 aquí porque buscan el audio o archivos de la caja que no se publican. La auditoría completa (`lado-claude/auditar_4d.py`) necesita las cajas enteras.

Esta carpeta lleva un `.gitattributes` con `* -text` para que git no cambie los finales de línea: un solo byte distinto rompería las huellas.
