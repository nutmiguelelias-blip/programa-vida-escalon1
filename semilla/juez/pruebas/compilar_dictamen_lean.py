"""Compila pruebas/Dictamen.lean (copia intacta de Teoremas.lean + Dictamen_Adicionales.lean) y audita axiomas."""
from __future__ import annotations

from pathlib import Path
import json
import re
import subprocess
import sys
from time import perf_counter

sys.dont_write_bytecode = True

RAIZ = Path(__file__).resolve().parent.parent
LEAN = "D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe"


def main() -> int:
    teoremas = (RAIZ / "material/herramientas/Teoremas.lean").read_text(encoding="utf-8-sig")
    adicionales = (RAIZ / "pruebas/Dictamen_Adicionales.lean").read_text(encoding="utf-8")
    texto = teoremas + "\n\n" + adicionales

    # Comprobar ausencia total de palabras prohibidas fuera de comentarios
    # (y comprobar también por línea quitando comentarios simples)
    sin_comentarios = re.sub(r"/-.*?-/", "", texto, flags=re.S)
    sin_comentarios = re.sub(r"--.*", "", sin_comentarios)
    prohibidas = re.findall(r"\b(sorry|admit|axiom|native_decide)\b", sin_comentarios)
    assert not prohibidas, f"Palabras prohibidas en código Lean: {prohibidas}"

    destino = RAIZ / "pruebas/Dictamen.lean"
    destino.write_text(texto, encoding="utf-8")

    t0 = perf_counter()
    r = subprocess.run(
        [LEAN, str(destino)],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    dt = perf_counter() - t0
    salida = r.stdout + r.stderr
    (RAIZ / "pruebas/dictamen_lean.log").write_text(salida, encoding="utf-8")

    mapa: dict[str, list[str]] = {}
    for m in re.finditer(r"'([^']+)' depends on axioms:\s*\[([^]]*)\]", r.stdout):
        mapa[m.group(1)] = [a.strip() for a in m.group(2).split(",") if a.strip()]
    for m in re.finditer(r"'([^']+)' does not depend on any axioms", r.stdout):
        mapa[m.group(1)] = []

    axiomas = sorted({a for lst in mapa.values() for a in lst})
    permitidos = {"propext", "Classical.choice", "Quot.sound"}
    tiene_sorry_ax = "sorryAx" in salida

    resumen = {
        "exit_code": r.returncode,
        "segundos": round(dt, 4),
        "declaraciones_auditadas": len(mapa),
        "axiomas_union": axiomas,
        "solo_axiomas_estandar": set(axiomas) <= permitidos,
        "sin_sorry_ax": not tiene_sorry_ax,
        "teoremas_constructivos_cero_axiomas": sorted([k for k, v in mapa.items() if not v]),
        "mapa_axiomas": mapa,
        "correcto": (
            r.returncode == 0
            and set(axiomas) <= permitidos
            and not tiene_sorry_ax
            and len(mapa) == 31  # 7 de Teoremas.lean + 24 de Dictamen
        ),
    }
    (RAIZ / "pruebas/dictamen_lean_verificacion.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(salida)
    print(json.dumps({k: v for k, v in resumen.items() if k != "mapa_axiomas"}, ensure_ascii=False, indent=2))
    return 0 if resumen["correcto"] else 1


if __name__ == "__main__":
    sys.exit(main())
