# -*- coding: utf-8 -*-
"""Arma las dos cajas de la apuesta 4D: G-OCULTA (Gemini) y JUEZ (Codex, modo ultra).

El juez recibe después, de forma automática, lo que entregue Gemini (lo copia cadena.sh).
Ninguna caja recibe la apuesta ni la predicción sellada de Claude.
"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
PLANTILLAS = AQUI / "plantillas"
RAIZ = Path(r"D:\antigravity-trabajo\apuesta-4d")
PACTO = Path(r"D:\antigravity-trabajo\avalancha-enigma-completo\E1-lean-completitud\PACTO.md")
FLOW = Path(r"C:\Users\usuario\.gemini\antigravity\brain\fabb17f5-4674-4f16-b543-21ebf9d52d8e"
            r"\scratch\FLOW_VIDA_Milenario\Codigo")
FORMULA = AQUI.parent.parent / "apuesta-reconstruccion" / "orquestador" / "plantillas" / "formula.py"
TEOREMAS = Path(r"D:\antigravity-trabajo\apuesta-reconstruccion\C-M\Demostracion.lean")   # ya recompilados y verificados
AUDIO = Path(r"D:\antigravity-trabajo\apuesta-reconstruccion\G-S\material\original.pcm")
LEAN = "D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sellar(caja: Path) -> None:
    archivos = [caja / "encargo.txt", caja / "PACTO.md"] + sorted(f for f in (caja / "material").rglob("*") if f.is_file())
    lineas = [f"{sha(f.read_bytes())}  {f.relative_to(caja).as_posix()}" for f in archivos]
    (caja / "SELLO-entrada.sha256").write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")


def herramientas(destino: Path) -> None:
    destino.mkdir(parents=True)
    shutil.copyfile(FORMULA, destino / "formula.py")
    shutil.copyfile(TEOREMAS, destino / "Teoremas.lean")
    (destino / "flow").mkdir()
    for f in FLOW.iterdir():          # el códec, sin sus pruebas ni archivos temporales
        if f.is_file() and f.suffix in (".py", ".md", ".txt") or f.name == "LICENSE":
            shutil.copyfile(f, destino / "flow" / f.name)


def main() -> None:
    if RAIZ.exists():
        sys.exit(f"Ya existe {RAIZ}. No se sobrescribe evidencia.")
    ffmpeg = subprocess.run(["ffmpeg", "-version"], capture_output=True).stdout.decode("utf-8", "replace").splitlines()[0]
    entorno = (f"{ffmpeg}\npython {sys.version.split()[0]}, numpy {np.__version__}\n"
               f"Lean 4.36.0: {LEAN}\n")
    geometria = {"formato": "PCM entero con signo, 16 bits, little-endian, canales intercalados (izquierda, derecha)",
                 "hz": 48000, "canales": 2, "bits": 16, "tramas": 720000, "bytes": 2880000}

    for nombre in ("G-OCULTA", "JUEZ"):
        caja = RAIZ / nombre
        m = caja / "material"
        m.mkdir(parents=True)
        shutil.copyfile(PLANTILLAS / ("encargo-OCULTA.txt" if nombre == "G-OCULTA" else "encargo-JUEZ.txt"), caja / "encargo.txt")
        shutil.copyfile(PACTO, caja / "PACTO.md")
        shutil.copyfile(PLANTILLAS / "posturas.md", m / "posturas.md")
        herramientas(m / "herramientas")
        (m / "entorno.txt").write_text(entorno, encoding="utf-8", newline="\n")
        if nombre == "G-OCULTA":
            (m / "audio").mkdir()
            shutil.copyfile(AUDIO, m / "audio" / "original.pcm")
            (m / "audio" / "geometria.json").write_text(json.dumps(geometria, indent=2, ensure_ascii=False) + "\n",
                                                        encoding="utf-8", newline="\n")
            sellar(caja)          # la caja del juez se sella cuando reciba el trabajo de Gemini

    (RAIZ / "registro.txt").write_text("", encoding="utf-8")
    shutil.copyfile(AQUI / "cadena.sh", RAIZ / "cadena.sh")
    print("Cajas armadas en", RAIZ)
    for caja in ("G-OCULTA", "JUEZ"):
        archivos = sorted(f.relative_to(RAIZ / caja).as_posix() for f in (RAIZ / caja).rglob("*") if f.is_file())
        print(f"  {caja}: {len(archivos)} archivos ->", ", ".join(archivos[:14]) + (" ..." if len(archivos) > 14 else ""))


if __name__ == "__main__":
    main()
