"""Reproduce las cajas por separado, con un único proceso Python y sin tocar material."""
from pathlib import Path
import argparse, contextlib, csv, hashlib, json, os, re, runpy, shutil, sys, time
sys.dont_write_bytecode = True
for nombre in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[nombre] = "1"
RAIZ = Path(__file__).resolve().parent.parent
AQUI = RAIZ / "auditoria"

def verificar_sellos():
    filas = []
    for linea in (RAIZ / "SELLO-entrada.sha256").read_text().splitlines():
        if not linea.strip():
            continue
        esperado, nombre = linea.split(maxsplit=1)
        ruta = (RAIZ / nombre).resolve()
        ruta.relative_to(RAIZ)
        actual = hashlib.sha256(ruta.read_bytes()).hexdigest()
        filas.append({"archivo": nombre, "coincide": actual == esperado})
    propio = hashlib.sha256((RAIZ / "HIPOTESIS-SELLADAS.md").read_bytes()).hexdigest()
    assert propio == (RAIZ / "HIPOTESIS-SELLADAS.md.sha256").read_text().split()[0]
    assert all(f["coincide"] for f in filas)
    (AQUI / "sellos.json").write_text(json.dumps(filas, indent=2))
    print("Sellos de entrada y del juez intactos:", len(filas), flush=True)

def preparar(caja):
    destino = AQUI / caja
    shutil.copytree(RAIZ / "material" / caja, destino, dirs_exist_ok=True)
    for nombre in ("grabacion", "herramientas"):
        shutil.copytree(RAIZ / "material" / nombre, destino / "material" / nombre, dirs_exist_ok=True)
    for nombre in ("constantes.json", "ficha-panel.json"):
        shutil.copy2(RAIZ / "material" / nombre, destino / "material" / nombre)
    return destino

def hojas(valor, ruta=""):
    if isinstance(valor, dict):
        for k, v in valor.items():
            yield from hojas(v, ruta + "/" + k)
    elif isinstance(valor, list):
        for i, v in enumerate(valor):
            yield from hojas(v, ruta + "/" + str(i))
    else:
        yield ruta, valor

def comparar(caja, destino):
    antes = dict(hojas(json.loads((RAIZ / "material" / caja / "resultado.json").read_text(encoding="utf-8"))))
    despues = dict(hojas(json.loads((destino / "resultado.json").read_text(encoding="utf-8"))))
    filas = []
    for ruta in sorted(antes.keys() | despues.keys()):
        a, b = antes.get(ruta), despues.get(ruta)
        numerico = isinstance(a, (int, float)) and not isinstance(a, bool)
        diferencia = b-a if numerico and isinstance(b, (int, float)) else ""
        coincide = a == b
        # Las cifras incrustadas en frases también se conservan para revisión.
        filas.append({"ruta": ruta, "declarado": a, "recalculado": b, "diferencia": diferencia,
                      "coincide": coincide, "numerico": numerico, "procedencia": "archivo C heredado; no ejecutado" if "/en_C/" in ruta else "regenerado por simulador"})
    with (AQUI / (caja + "-comparacion.csv")).open("w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    (AQUI / (caja + "-comparacion.json")).write_text(json.dumps(filas, indent=2, ensure_ascii=False), encoding="utf-8")
    resumen = {"hojas": len(filas), "numeros": sum(f["numerico"] for f in filas),
               "numeros_distintos": sum(f["numerico"] and not f["coincide"] for f in filas),
               "hojas_distintas": sum(not f["coincide"] for f in filas)}
    print("Comparación:", resumen, flush=True)
    return resumen

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--caja", choices=["positiva", "sorpresa", "verificar"], required=True)
    args = p.parse_args()
    AQUI.mkdir(exist_ok=True)
    verificar_sellos()
    caja = args.caja
    destino = preparar("positiva" if caja == "verificar" else caja)
    inicio = time.perf_counter()
    with (AQUI / (caja + "-salida.txt")).open("w", encoding="utf-8") as salida:
        with contextlib.redirect_stdout(salida):
            if caja == "verificar":
                sys.argv = ["grabacion.py", "--verificar"]
                try:
                    runpy.run_path(str(destino / "material/grabacion/grabacion.py"), run_name="__main__")
                except SystemExit as exc:
                    if exc.code:
                        raise
            else:
                sys.argv = ["correr.py"] + (["--escribir-json"] if caja == "sorpresa" else [])
                runpy.run_path(str(destino / "simulador/correr.py"), run_name="__main__")
                if caja == "positiva":
                    sys.argv = ["informe.py"]
                    runpy.run_path(str(destino / "simulador/informe.py"), run_name="__main__")
    resumen = comparar(caja, destino) if caja != "verificar" else {"verificada": True}
    resumen["segundos"] = time.perf_counter()-inicio
    assert resumen["segundos"] < 600, "Corrida superó diez minutos"
    (AQUI / (caja + "-resumen.json")).write_text(json.dumps(resumen, indent=2))
    print(json.dumps(resumen), flush=True)

if __name__ == "__main__":
    main()
