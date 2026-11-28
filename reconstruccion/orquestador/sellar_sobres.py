# -*- coding: utf-8 -*-
"""Sella cada caja de la apuesta en un sobre .zip con su huella, como pide el Pacto de la caja sellada.

El sobre guarda la carpeta completa del agente, sin tocar nada. Su huella SHA-256 se anota en la
bitácora de custodia (HUELLAS-sobres.txt) junto con la causa de apertura: estas cajas se abrieron
por la causa (c), auditoría formal, con verificar_cajas.py.
"""
import hashlib
import zipfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(r"D:\antigravity-trabajo\apuesta-reconstruccion")
JUEZ = Path(r"D:\antigravity-trabajo\juez-apuesta-20261128")
SOBRES = Path(r"D:\antigravity-trabajo\sobres")
BITACORA = SOBRES / "HUELLAS-sobres.txt"
NUEVAS = Path(__file__).resolve().parent.parent / "lado-claude" / "HUELLAS-nuevas.txt"

MOTIVOS = {
    "G-D": "Auditoría formal con verificar_cajas.py: huella del PCM entregado contra la huella objetivo",
    "C-D": "Auditoría formal con verificar_cajas.py: huella del PCM entregado contra la huella objetivo",
    "G-M": "Auditoría formal con verificar_cajas.py: recompilación de Demostracion.lean, lista blanca de axiomas y enunciados idénticos",
    "C-M": "Auditoría formal con verificar_cajas.py: recompilación de Demostracion.lean, lista blanca de axiomas y enunciados idénticos",
    "G-S": "Cierre de turno sin entregar RESULTADO.md completo (se agotó el tiempo); se auditaron las partes 1 y 2 y el gemelo",
    "C-S": "Auditoría formal con verificar_cajas.py: reconstructor ejecutado en carpeta sin el original, gemelo recodificado",
    "G-R": "Auditoría formal con verificar_cajas.py: mejor intento contra el original secreto y gemelos recodificados",
    "C-R": "Auditoría formal con verificar_cajas.py: mejor intento contra el original secreto y gemelos recodificados",
    "juez": "Auditoría formal: se guardó el dictamen sin cambios y se comprobó que el juez solo recibió la pregunta",
}


def sellar(nombre: str, carpeta: Path) -> str:
    ahora = datetime.now()
    sobre = SOBRES / f"sobre-reconstruccion-{nombre}-{ahora:%Y%m%d-%H%M}.zip"
    archivos = sorted(f for f in carpeta.rglob("*") if f.is_file())
    with zipfile.ZipFile(sobre, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in archivos:
            z.write(f, f.relative_to(carpeta).as_posix())
    h = hashlib.sha256()
    with open(sobre, "rb") as fh:
        for trozo in iter(lambda: fh.read(1 << 20), b""):
            h.update(trozo)
    lineas = [
        f"{h.hexdigest()}  {sobre.name}",
        f"# Fecha: {ahora:%Y-%m-%dT%H:%M:%S} | Origen: {carpeta} | Archivos: {len(archivos)}",
        "# Causa de apertura: ninguna (sellado sin abrir)",
        f"# APERTURA: [{ahora:%Y-%m-%dT%H:%M:%S}] CAUSA (c) Auditoría formal o cierre de turno sin entregar RESULTADO.md | "
        f"Caja: reconstruccion-{nombre} | Motivo: {MOTIVOS[nombre]}",
    ]
    return "\n".join(lineas) + "\n"


def main():
    SOBRES.mkdir(exist_ok=True)
    texto = ""
    for nombre in ("G-D", "C-D", "G-M", "C-M", "G-S", "C-S", "G-R", "C-R"):
        texto += sellar(nombre, RAIZ / nombre)
        print("sellada", nombre, flush=True)
    texto += sellar("juez", JUEZ)
    print("sellado el juez", flush=True)
    previo = BITACORA.read_bytes() if BITACORA.exists() else b""
    with open(BITACORA, "ab") as fh:                 # solo se añade al final; lo anterior no se toca
        if previo and not previo.endswith(b"\n"):
            fh.write(b"\n")
        fh.write(texto.encode("utf-8"))
    NUEVAS.write_text(texto, encoding="utf-8", newline="\n")
    print(texto)


if __name__ == "__main__":
    main()
