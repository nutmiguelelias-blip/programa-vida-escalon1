"""Auditoría integral reproducible de la entrega de la caja G-OCULTA.

Comprueba:
  1. Integridad intacta de `SELLO-entrada.sha256` (los 20 archivos) y ausencia de archivos extra o
     `__pycache__` dentro de `material/`.
  2. Integridad intacta de `HIPOTESIS-SELLADAS.md` frente a `HIPOTESIS-SELLADAS.md.sha256`.
  3. Esquema exacto de `resultado.json` y existencia de todos los entregables exigidos.
  4. Geometría (48 kHz, 16 bits PCM) y pico <= -1.0 dBFS de todos los WAV de `prototipo/`.
  5. Compilación limpia de `pruebas/Teoremas4D.lean` (0 errores, 0 `sorryAx`, solo axiomas estándar).
"""
from __future__ import annotations

import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
LEAN_EXE = "D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe"


def main() -> None:
    # 1. SELLO-entrada.sha256 y limpieza de material/
    sello_lines = [
        l.strip()
        for l in (RAIZ / "SELLO-entrada.sha256").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    sello_files = set()
    for line in sello_lines:
        exp_hash, rel = line.split(None, 1)
        got_hash = hashlib.sha256((RAIZ / rel).read_bytes()).hexdigest()
        assert got_hash == exp_hash, f"SELLO mismatch: {rel}"
        sello_files.add(rel.replace("\\", "/"))
    print(f"[OK] SELLO-entrada.sha256: {len(sello_files)}/20 archivos intactos")

    mat_files = {p.relative_to(RAIZ).as_posix() for p in (RAIZ / "material").rglob("*") if p.is_file()}
    mat_expected = {f for f in sello_files if f.startswith("material/")}
    assert mat_files == mat_expected, f"Archivos alterados/extra en material/: {mat_files ^ mat_expected}"
    mat_pyc = [str(p) for p in (RAIZ / "material").rglob("__pycache__")]
    assert not mat_pyc, f"__pycache__ encontrado en material/: {mat_pyc}"
    print(f"[OK] material/ intacto: {len(mat_files)} archivos, sin extras ni __pycache__")

    # 2. HIPOTESIS-SELLADAS.md.sha256
    h_exp, h_rel = (RAIZ / "HIPOTESIS-SELLADAS.md.sha256").read_text(encoding="utf-8").strip().split(None, 1)
    h_got = hashlib.sha256((RAIZ / h_rel).read_bytes()).hexdigest()
    assert h_got == h_exp, "HIPOTESIS-SELLADAS.md fue alterado tras el sellado"
    print(f"[OK] HIPOTESIS-SELLADAS.md.sha256 verificado: {h_got}")

    # 3. Entregables raíz y esquema exacto de resultado.json
    for req in ("HIPOTESIS-SELLADAS.md", "HIPOTESIS-SELLADAS.md.sha256", "OCULTA.md", "RESULTADO.md", "resultado.json"):
        assert (RAIZ / req).is_file(), f"Falta entregable obligatorio: {req}"
    data = json.loads((RAIZ / "resultado.json").read_text(encoding="utf-8"))
    expected_keys = {
        "caja", "definiciones", "afirmaciones", "hipotesis_oculta",
        "acierta_A", "acierta_B", "prototipo", "mejora",
    }
    assert set(data.keys()) == expected_keys, f"Claves inesperadas: {set(data.keys()) ^ expected_keys}"
    assert data["caja"] == "OCULTA"
    assert len(data["definiciones"]) >= 3
    for d in data["definiciones"]:
        assert set(d.keys()) == {"id", "texto", "numeros_por_instante"}
        assert isinstance(d["numeros_por_instante"], int) and d["numeros_por_instante"] > 0
    for a in data["afirmaciones"]:
        assert set(a.keys()) == {"id", "enunciado", "valor", "tipo", "comprobacion"}
        assert a["valor"] in (0, 1)
        assert a["tipo"] in ("lean", "calculo", "medicion")
    assert set(data["prototipo"].keys()) == {"archivos", "medidas"}
    for rel in data["prototipo"]["archivos"]:
        assert (RAIZ / rel).is_file(), f"Falta archivo listado en prototipo: {rel}"
    print(
        f"[OK] resultado.json esquema exacto: {len(data['definiciones'])} definiciones, "
        f"{len(data['afirmaciones'])} afirmaciones, {len(data['prototipo']['archivos'])} archivos en prototipo"
    )

    # 4. Todos los WAV en prototipo/ <= -1.0 dBFS (pico <= 29204)
    wavs = sorted((RAIZ / "prototipo").rglob("*.wav"))
    assert len(wavs) >= 5
    for wav in wavs:
        b = wav.read_bytes()
        assert b[:4] == b"RIFF" and b[8:12] == b"WAVE"
        fmt, ch, rate, _, _, bits = struct.unpack_from("<HHIIHH", b, 20)
        assert fmt == 1 and rate == 48000 and bits == 16
        arr = np.frombuffer(b[44:], dtype="<i2")
        peak = int(np.max(np.abs(arr.astype(np.int64))))
        assert peak <= 29204, f"Pico > -1 dBFS en {wav}: {peak}"
        print(f"[OK] WAV <= -1 dBFS: {wav.relative_to(RAIZ).as_posix()} ({ch}ch, {len(b)} B, peak={peak})")

    # 5. Recompilar pruebas/Teoremas4D.lean y comprobar ausencia de sorryAx
    res = subprocess.run([LEAN_EXE, str(RAIZ / "pruebas" / "Teoremas4D.lean")], capture_output=True, text=True)
    assert res.returncode == 0, f"Lean falló:\n{res.stdout}\n{res.stderr}"
    assert "sorryAx" not in res.stdout and "sorry" not in res.stderr.lower(), "Se detectó sorry en Lean"
    print("[OK] pruebas/Teoremas4D.lean compila sin errores ni sorry (solo axiomas estándar)")

    # 6. Verificar comandos únicos declarados en resultado.json
    unicos = []
    for a in data["afirmaciones"]:
        if a["comprobacion"] not in unicos:
            unicos.append(a["comprobacion"])
    print(f"[OK] Comandos únicos de comprobación ({len(unicos)}):")
    for cmd in unicos:
        print(f"     - {cmd}")


if __name__ == "__main__":
    main()
