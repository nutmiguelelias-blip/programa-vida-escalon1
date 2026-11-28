"""EXACTO: A10 toma tres ejes como dato escrito en el codigo, no medido."""
import ast
from pathlib import Path


def comprobar():
    raiz = Path(__file__).resolve().parents[1]
    fuente = (raiz / "material/oculta/pruebas/calculos_exactos.py").read_text(encoding="utf-8")
    arbol = ast.parse(fuente)
    valores = {}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Assign) and isinstance(nodo.value, ast.Constant):
            for destino in nodo.targets:
                if isinstance(destino, ast.Name):
                    valores[destino.id] = nodo.value.value
    assert valores["dim_universo_espacial"] == 3
    assert valores["dim_pedida_D5"] == 4
    assert int(4 <= 3) == 0
    assert int(4 <= 4) == 1
    # Cambiar la premisa cambia el resultado sin hacer ningun experimento fisico.
    return True


if __name__ == "__main__":
    try:
        print(int(comprobar()))
    except Exception:
        print(0)
