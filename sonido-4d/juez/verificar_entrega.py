"""Verificacion final local: integridad, pruebas binarias, Lean y esquema pedido."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

RAIZ = Path(__file__).resolve().parent
EVIDENCIA = RAIZ / "evidencia_juez"
LEAN = "D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe"


def ruta_local(texto):
    ruta = (RAIZ / texto).resolve()
    if not ruta.is_relative_to(RAIZ):
        raise ValueError("Ruta fuera de la caja")
    return ruta


def main():
    EVIDENCIA.mkdir(exist_ok=True)
    salida = {"integridad": [], "pruebas": []}
    for linea in (RAIZ / "SELLO-entrada.sha256").read_text(encoding="utf-8-sig").splitlines():
        if not linea.strip():
            continue
        esperado, nombre = linea.split(None, 1)
        obtenido = hashlib.sha256(ruta_local(nombre).read_bytes()).hexdigest()
        salida["integridad"].append({"archivo": nombre, "coincide": obtenido == esperado})
    esperado, nombre = (RAIZ / "HIPOTESIS-SELLADAS.md.sha256").read_text().strip().split(None, 1)
    salida["hipotesis_intactas"] = hashlib.sha256(ruta_local(nombre).read_bytes()).hexdigest() == esperado
    esperados_material = {r["archivo"].replace("\\", "/") for r in salida["integridad"]
                          if r["archivo"].replace("\\", "/").startswith("material/")}
    reales_material = {p.relative_to(RAIZ).as_posix() for p in (RAIZ / "material").rglob("*") if p.is_file()}
    salida["material_sin_archivos_nuevos"] = reales_material == esperados_material
    entorno = os.environ.copy()
    entorno["PYTHONDONTWRITEBYTECODE"] = "1"
    for programa in sorted((RAIZ / "pruebas_juez").glob("*.py")):
        comando = [sys.executable, "-B", str(programa)]
        proceso = subprocess.run(comando, cwd=RAIZ, env=entorno, capture_output=True, text=True)
        salida["pruebas"].append({"programa": programa.relative_to(RAIZ).as_posix(),
                                  "comando": comando, "codigo": proceso.returncode,
                                  "stdout": proceso.stdout, "stderr": proceso.stderr,
                                  "ok": proceso.returncode == 0 and proceso.stdout.strip() == "1" and not proceso.stderr})
    comando = [LEAN, "Dictamen.lean"]
    proceso = subprocess.run(comando, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    grupos = re.findall(r"depends on axioms: \[([^\]]*)\]", proceso.stdout)
    axiomas = sorted({a.strip() for grupo in grupos for a in grupo.split(",") if a.strip()})
    salida["lean"] = {"comando": comando, "codigo": proceso.returncode, "stdout": proceso.stdout,
                       "stderr": proceso.stderr, "axiomas": axiomas,
                       "ok": proceso.returncode == 0 and set(axiomas) <= {"propext", "Classical.choice", "Quot.sound"}}
    fuente = (RAIZ / "Dictamen.lean").read_text(encoding="utf-8")
    teoremas = re.findall(r"^theorem\s+(\w+)", fuente, re.M)
    impresos = re.findall(r"^#print axioms\s+(\w+)", fuente, re.M)
    salida["todos_teoremas_imprimen_axiomas"] = set(teoremas) == set(impresos)
    salida["numero_teoremas"] = len(teoremas)
    resultado = json.loads((RAIZ / "resultado.json").read_text(encoding="utf-8"))
    esquema_ok = set(resultado) == {"caja", "auditoria", "veredicto", "compila", "axiomas", "mejora"}
    esquema_ok &= resultado["caja"] == "JUEZ" and resultado["compila"] is True
    esquema_ok &= set(resultado["axiomas"]) == set(axiomas)
    esquema_ok &= len(resultado["auditoria"]) == 14
    esquema_ok &= {a["id"] for a in resultado["auditoria"]} == {f"A{i}" for i in range(1, 15)}
    for registro in resultado["auditoria"]:
        esquema_ok &= set(registro) == {"id", "declarado", "reproducido", "nota"}
        esquema_ok &= registro["declarado"] in (0, 1) and registro["reproducido"] in (0, 1)
    for registro in resultado["veredicto"]:
        esquema_ok &= set(registro) == {"definicion", "gana", "afirmacion_formal", "valor", "prueba"}
        esquema_ok &= registro["gana"] in {"A", "B", "ambas", "ninguna"} and registro["valor"] in (0, 1)
        prueba = registro["prueba"]
        if prueba.startswith("Dictamen.lean:"):
            esquema_ok &= prueba.split(":", 1)[1] in teoremas
        else:
            esquema_ok &= prueba.startswith("pruebas_juez/") and ruta_local(prueba).is_file()
    esquema_ok &= set(resultado["mejora"]) == {"nombre", "entrada", "salida", "bits", "comprobacion"}
    salida["esquema_exacto_y_referencias"] = bool(esquema_ok)
    salida["entregables"] = all((RAIZ / p).is_file() for p in ["RESULTADO.md", "resultado.json", "DICTAMEN.md",
                               "Dictamen.lean", "compilacion.txt", "HIPOTESIS-SELLADAS.md", "HIPOTESIS-SELLADAS.md.sha256"])
    salida["ok"] = (all(r["coincide"] for r in salida["integridad"]) and salida["hipotesis_intactas"]
                    and salida["material_sin_archivos_nuevos"] and all(r["ok"] for r in salida["pruebas"])
                    and salida["lean"]["ok"] and salida["todos_teoremas_imprimen_axiomas"]
                    and salida["esquema_exacto_y_referencias"] and salida["entregables"])
    (EVIDENCIA / "verificacion_final.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"ok": salida["ok"], "protegidos": len(salida["integridad"]),
                      "pruebas": len(salida["pruebas"]), "teoremas": len(teoremas), "axiomas": axiomas}))
    return 0 if salida["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
