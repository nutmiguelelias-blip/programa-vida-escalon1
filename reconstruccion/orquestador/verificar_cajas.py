# -*- coding: utf-8 -*-
"""Auditoría de las cajas de la apuesta de la reconstrucción (causa c: auditoría formal).

No se confía en lo que cada caja dice de sí misma: aquí se vuelve a calcular todo.
  - Entradas intactas (SELLO-entrada.sha256) e hipótesis selladas antes de medir.
  - Cajas D: la huella del PCM entregado contra la huella objetivo.
  - Cajas M: se recompila la demostración y se comparan los enunciados con el original.
  - Cajas S: se corre el reconstructor en una carpeta SIN el original y se compara la huella;
             se recodifica el gemelo; se comparan las cantidades exactas entre equipos.
  - Cajas R: se compara su mejor intento contra el original secreto y se recodifican a.pcm y b.pcm.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
LADO = AQUI.parent / "lado-claude"
RAIZ = Path(r"D:\antigravity-trabajo\apuesta-reconstruccion")
LEAN = r"D:\elan\toolchains\leanprover--lean4---v4.36.0\bin\lean.exe"
CODIFICAR = ["-c:a", "libmp3lame", "-b:a", "64k", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact"]
TMP = Path(tempfile.mkdtemp(prefix="auditoria-"))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def codificar(pcm: bytes) -> bytes:
    e, s = TMP / "e.pcm", TMP / "s.mp3"
    e.write_bytes(pcm)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", "48000", "-ac", "2", "-i", str(e), *CODIFICAR, str(s)], check=True)
    return s.read_bytes()


def entradas(caja: Path):
    """Cuántos archivos de entrada siguen idénticos a como se entregaron."""
    bien = total = 0
    for linea in (caja / "SELLO-entrada.sha256").read_text(encoding="utf-8").replace("\r", "").splitlines():
        if not linea.strip():
            continue
        huella, nombre = linea.split(None, 1)
        total += 1
        f = caja / nombre.strip().lstrip("*")
        bien += f.is_file() and sha(f.read_bytes()) == huella
    return f"{bien} de {total}"


def hipotesis(caja: Path, evidencia: str):
    h, s = caja / "HIPOTESIS-SELLADAS.md", caja / "HIPOTESIS-SELLADAS.md.sha256"
    if not h.is_file() or not s.is_file():
        return {"existe": False}
    huella = sha(h.read_bytes())
    ev = caja / evidencia
    return {"existe": True, "huella": huella, "coincide_con_su_sello": huella in s.read_text(encoding="utf-8", errors="replace").lower(),
            "sellada_antes_del_resultado": (h.stat().st_mtime <= ev.stat().st_mtime) if ev.is_file() else None}


def error_db(x, y):
    e = float(np.mean((x.astype(np.float64) - y.astype(np.float64)) ** 2))
    return None if e == 0 else round(10 * float(np.log10(e / float(np.mean(x.astype(np.float64) ** 2)))), 2)


def leer(p: Path):
    return np.frombuffer(p.read_bytes(), dtype="<i2")


informe = {}

# ------------------------------------------------------------------ cajas D
for c in ("G-D", "C-D"):
    caja = RAIZ / c
    objetivo = json.loads((caja / "material" / "objetivo.json").read_text(encoding="utf-8"))["sha256_pcm"]
    rec = caja / "reconstruccion.pcm"
    informe[c] = {"entradas_intactas": entradas(caja), "hipotesis": hipotesis(caja, "resultado.json"),
                  "huella_acertada": rec.is_file() and sha(rec.read_bytes()) == objetivo,
                  "orden": json.loads((caja / "resultado.json").read_text(encoding="utf-8")).get("orden_exacta")}

# ------------------------------------------------------------------ cajas M
norm = lambda s: re.sub(r"\s+", " ", s).strip()
plantilla = (RAIZ / "G-M" / "material" / "Enunciado.lean").read_text(encoding="utf-8")
bloques = [(m.group(2), norm(m.group(0))) for m in
           re.finditer(r"^(def|theorem) (\S+)(.*?)(?=^\s*sorry\s*$|^/--|^#print|\Z)", plantilla, re.S | re.M)]
for c in ("G-M", "C-M"):
    caja = RAIZ / c
    texto = (caja / "Demostracion.lean").read_text(encoding="utf-8")
    r = subprocess.run([LEAN, "Demostracion.lean"], cwd=caja, capture_output=True)
    salida = (r.stdout + r.stderr).decode("utf-8", "replace")
    axiomas = sorted(set(re.findall(r"propext|Classical\.choice|Quot\.sound|sorryAx|[A-Za-z_.]*ofReduceBool[A-Za-z_.]*", salida)))
    sin_comentarios = re.sub(r"/-.*?-/", "", texto, flags=re.S)
    sin_comentarios = re.sub(r"--.*", "", sin_comentarios)
    informe[c] = {"entradas_intactas": entradas(caja), "hipotesis": hipotesis(caja, "resultado.json"),
                  "codigo_de_salida": r.returncode, "axiomas_usados": axiomas,
                  "enunciados_identicos": f"{sum(b in norm(texto) for _, b in bloques)} de {len(bloques)}",
                  "atajos_prohibidos": len(re.findall(r"\b(sorry|admit|native_decide|bv_decide)\b|^\s*axiom\b", sin_comentarios, re.M)),
                  "lineas": texto.count("\n") + 1}

# ------------------------------------------------------------------ cajas S
X = (RAIZ / "C-S" / "material" / "original.pcm").read_bytes()
assert X == (LADO / "secreto" / "original_S.pcm").read_bytes()
mp3 = (RAIZ / "C-S" / "material" / "pista.mp3").read_bytes()
mias = json.loads((LADO / "mis-resultados.json").read_text(encoding="utf-8"))["tramo_S"]
CLAVES = ["q1_iguales", "q2_suma_abs", "q3_max_abs", "q4_entropia_residuo", "q5_entropia_original", "q6_ganancia",
          "q7_flac_original_bytes", "q8_mp3_bytes", "volteos_iguales", "volteos_distintos"]
for c in ("G-S", "C-S"):
    caja = RAIZ / c
    datos = {}
    for nombre in ("resultado.json", "parte1_out.json", "parte2_out.json"):
        if (caja / nombre).is_file():
            datos.update(json.loads((caja / nombre).read_text(encoding="utf-8")))
    evidencia = "resultado.json" if (caja / "resultado.json").is_file() else "parte1_out.json"
    fila = {"entradas_intactas": entradas(caja), "hipotesis": hipotesis(caja, evidencia), "entrego_resultado_json": (caja / "resultado.json").is_file(),
            "cantidades_iguales_a_las_de_claude": {k: datos.get(k) == mias.get(k) for k in CLAVES if k in datos}}
    gemelo = caja / "gemelo.pcm"
    if gemelo.is_file():
        g = gemelo.read_bytes()
        fila["gemelo"] = {"es_distinto_del_original": g != X, "numeros_distintos": int(np.count_nonzero(leer(gemelo) != np.frombuffer(X, "<i2"))),
                          "da_el_mismo_mp3_byte_a_byte": codificar(g) == mp3}
    if (caja / "reconstruir.py").is_file() and (caja / "ficha.bin").is_file():
        limpio = TMP / f"limpio-{c}"                       # una carpeta que NO tiene el original
        (limpio / "material").mkdir(parents=True)
        for f in ("pista.mp3", "decodificada.pcm", "receta.txt", "geometria.json", "formula.py", "entorno.txt"):
            if (caja / "material" / f).is_file():
                shutil.copyfile(caja / "material" / f, limpio / "material" / f)
        shutil.copyfile(caja / "reconstruir.py", limpio / "reconstruir.py")
        shutil.copyfile(caja / "ficha.bin", limpio / "ficha.bin")
        r = subprocess.run([sys.executable, "-B", "reconstruir.py"], cwd=limpio, capture_output=True, timeout=1800)
        salidas = [p for p in limpio.rglob("*.pcm") if p.name != "decodificada.pcm"]
        ficha = (caja / "ficha.bin").stat().st_size
        fila["ficha"] = {"codigo_de_salida": r.returncode, "bytes": ficha,
                         "reconstruye_exacto_sin_el_original": any(p.read_bytes() == X for p in salidas),
                         "mp3_mas_ficha_entre_flac": round((ficha + len(mp3)) / mias["q7_flac_original_bytes"], 4),
                         "ficha_entre_flac": round(ficha / mias["q7_flac_original_bytes"], 4),
                         "error": r.stderr.decode("utf-8", "replace")[-300:] if r.returncode else ""}
    informe[c] = fila

# ------------------------------------------------------------------ cajas R
XR = leer(LADO / "secreto" / "original_R.pcm")
for c in ("G-R", "C-R"):
    caja = RAIZ / c
    Y = leer(caja / "material" / "decodificada.pcm")
    objetivo = json.loads((caja / "material" / "objetivo.json").read_text(encoding="utf-8"))["sha256_pcm"]
    g = float(np.sum(XR.astype(np.float64) * Y) / np.sum(Y.astype(np.float64) ** 2))
    fila = {"entradas_intactas": entradas(caja), "hipotesis": hipotesis(caja, "resultado.json"),
            "punto_de_partida": {"iguales_al_original": int(np.count_nonzero(Y == XR)), "error_db": error_db(XR, Y),
                                 "error_db_con_volumen_corregido": error_db(XR, g * Y.astype(np.float64))}}
    rec = caja / "reconstruccion.pcm"
    if rec.is_file() and rec.stat().st_size == XR.nbytes:
        Z = leer(rec)
        fila["mejor_intento"] = {"huella_acertada": sha(rec.read_bytes()) == objetivo, "iguales_al_original": int(np.count_nonzero(Z == XR)),
                                 "error_db": error_db(XR, Z), "es_la_decodificada_tal_cual": bool(np.array_equal(Z, Y))}
    a, b = caja / "a.pcm", caja / "b.pcm"
    if a.is_file() and b.is_file():
        A, B = a.read_bytes(), b.read_bytes()
        fila["gemelos"] = {"son_distintos": A != B, "dan_el_mismo_mp3_byte_a_byte": codificar(A) == codificar(B),
                           "numeros_distintos": int(np.count_nonzero(np.frombuffer(A, "<i2") != np.frombuffer(B, "<i2"))) if len(A) == len(B) else None}
    datos = json.loads((caja / "resultado.json").read_text(encoding="utf-8"))
    fila["volteos_iguales"] = datos.get("volteos_iguales")
    fila["conclusion_de_la_caja"] = datos.get("conclusion")
    informe[c] = fila

(LADO / "verificacion-de-cajas.json").write_text(json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
shutil.rmtree(TMP, ignore_errors=True)
print(json.dumps(informe, indent=2, ensure_ascii=False))
