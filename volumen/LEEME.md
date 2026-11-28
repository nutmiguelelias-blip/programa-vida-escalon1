# volumen/

Evidencia de la apuesta del volumen (28/11/2026). El veredicto está en [`../VEREDICTO-VOLUMEN.md`](../VEREDICTO-VOLUMEN.md).

| Carpeta | Qué es |
| :--- | :--- |
| `lado-claude/` | La postura sorpresa sellada con su huella, el programa de la auditoría (`auditar_volumen.py`) y lo que encontró (`auditoria-volumen.json`). |
| `juez/` | La frase juzgada, el encargo, las hipótesis que el juez selló antes de medir, su dictamen y su resultado, sin cambios. En `pruebas/` van los 14 teoremas de Lean, sus programas de medición y sus números. |
| `codec_nuevo/` | El FLOW con control de volumen que armó el juez: `volume.py` es nuevo y `flow.py` cambió; lo demás es el mismo códec publicado en `musica-flow/`. Sus pruebas están en `tests/`. |

No hay audio aquí. El sobre `.zip` completo de la caja se guarda fuera del repo; su huella está en [`../HUELLAS-sobres.txt`](../HUELLAS-sobres.txt).

## Qué se puede comprobar solo con este repo

| Qué | Cómo |
| :--- | :--- |
| Los 14 teoremas | `lean juez/pruebas/TeoremasVolumen.lean` (Lean 4.36.0, sin Mathlib): código de salida 0 y solo los tres axiomas normales. |
| Que la postura no cambió después | `sha256sum lado-claude/POSTURA-SORPRESA-SELLADA.md` y comparar con su `.sha256`. |
| Que las hipótesis del juez quedaron como se sellaron | `sha256sum juez/HIPOTESIS-SELLADAS.md` y comparar con su `.sha256`. |
| El códec, sin audio real | `python -m unittest discover -s codec_nuevo/tests -v`: corren 5 de las 7 pruebas. |
| Los tres defectos conocidos del códec | `python lado-claude/reproducir_revision.py` (no necesita audio). Están explicados en el veredicto, en «Tres defectos del códec nuevo». |

Las otras dos pruebas (la 1 y la 7) buscan dos cosas que no están aquí. Para correrlas, crea junto a `codec_nuevo/` la carpeta `material/` con:

- `material/herramientas/flow/`: una copia de `../musica-flow/reproductor/codec/` (el FLOW original).
- `material/audio/original.pcm`: los segundos 101 a 116 de la pista 4, en PCM de 16 bits (la huella esperada está en el veredicto).

La auditoría completa (`lado-claude/auditar_volumen.py`) necesita la caja entera, con sus audios; por eso trae al inicio la ruta del equipo donde se hizo.

Esta carpeta lleva un `.gitattributes` con `* -text` para que git no cambie los finales de línea: un solo byte distinto rompería las huellas.
