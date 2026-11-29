# -*- coding: utf-8 -*-
"""Arma las tres cajas de la apuesta de la pantalla en D:\\antigravity-trabajo\\apuesta-pantalla.

    M-POSITIVA  hipótesis positiva (Claude Mythos): recibe el material común y su postura ya sellada.
    G-SORPRESA  caja ciega (Gemini Neon xhigh): recibe el material común y su encargo. NO recibe la postura positiva.
    JUEZ        Codex Astra: recibe el material común; las dos cajas se le copian cuando hayan entregado.

Todas reciben la MISMA entrada: ficha del panel, constantes, modelo base y grabación sintética.
"""
import hashlib
import shutil
import sys
from pathlib import Path

import numpy as np
import PIL

AQUI = Path(__file__).resolve().parent
COMUN = AQUI / "material-comun"
PLANTILLAS = AQUI / "plantillas"
RAIZ = Path(r"D:\antigravity-trabajo\apuesta-pantalla")
PACTO = Path(r"D:\antigravity-trabajo\apuesta-4d\G-OCULTA\PACTO.md")           # el mismo pacto de las otras apuestas
FORMULA = AQUI.parent.parent / "apuesta-reconstruccion" / "orquestador" / "plantillas" / "formula.py"
SELLADA = AQUI.parent / "lado-claude" / "PREDICCION-SELLADA.md"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sellar(caja: Path) -> None:
    """Anota la huella de todo lo que la caja recibe, para poder probar después que nadie lo cambió."""
    archivos = [caja / "encargo.txt", caja / "PACTO.md"] + sorted(f for f in (caja / "material").rglob("*") if f.is_file())
    lineas = [f"{sha(f.read_bytes())}  {f.relative_to(caja).as_posix()}" for f in archivos if f.exists()]
    (caja / "SELLO-entrada.sha256").write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")


def material(destino: Path) -> None:
    destino.mkdir(parents=True)
    for nombre in ("ficha-panel.json", "constantes.json", "modelo-base.md"):
        shutil.copyfile(COMUN / nombre, destino / nombre)
    (destino / "grabacion").mkdir()
    for nombre in ("grabacion.py", "recursos.npz", "manifiesto.json"):
        shutil.copyfile(COMUN / "grabacion" / nombre, destino / "grabacion" / nombre)
    (destino / "herramientas").mkdir()
    shutil.copyfile(FORMULA, destino / "herramientas" / "formula.py")
    (destino / "entorno.txt").write_text(
        f"python {sys.version.split()[0]}, numpy {np.__version__}, Pillow {PIL.__version__}\n"
        "Windows 11, procesador Intel Core i5-9300H (4 nucleos, 8 hilos), 16 GB de memoria\n"
        "Orden para python: python  (usar PYTHONUTF8=1 si se imprime texto con acentos)\n",
        encoding="utf-8", newline="\n")


def main() -> None:
    if RAIZ.exists():
        sys.exit(f"Ya existe {RAIZ}. No se sobrescribe evidencia.")
    for nombre in ("M-POSITIVA", "G-SORPRESA", "JUEZ"):
        caja = RAIZ / nombre
        material(caja / "material")
        shutil.copyfile(PACTO, caja / "PACTO.md")
        if nombre == "G-SORPRESA":
            shutil.copyfile(PLANTILLAS / "encargo-SORPRESA.txt", caja / "encargo.txt")
        elif nombre == "JUEZ":
            shutil.copyfile(PLANTILLAS / "encargo-JUEZ.txt", caja / "encargo.txt")
        else:                                   # la positiva: su postura sellada viaja idéntica, byte por byte
            shutil.copyfile(PLANTILLAS / "encargo-POSITIVA.txt", caja / "encargo.txt")
            shutil.copyfile(SELLADA, caja / "HIPOTESIS-SELLADAS.md")
            shutil.copyfile(SELLADA.with_name("PREDICCION-SELLADA.md.sha256"), caja / "HIPOTESIS-SELLADAS.md.sha256")
        if nombre != "JUEZ":
            sellar(caja)                        # la del juez se sella cuando reciba las dos cajas
    (RAIZ / "registro.txt").write_text("", encoding="utf-8")
    for guion in ("lanzar_sorpresa.sh", "lanzar_juez.sh"):
        shutil.copyfile(AQUI / guion, RAIZ / guion)
    print("Cajas armadas en", RAIZ)
    for caja in ("M-POSITIVA", "G-SORPRESA", "JUEZ"):
        archivos = sorted(f.relative_to(RAIZ / caja).as_posix() for f in (RAIZ / caja).rglob("*") if f.is_file())
        print(f"  {caja}: {len(archivos)} archivos ->", ", ".join(archivos))


if __name__ == "__main__":
    main()
