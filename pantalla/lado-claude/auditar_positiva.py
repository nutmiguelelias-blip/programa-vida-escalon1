# -*- coding: utf-8 -*-
"""Auto-revisión de la caja positiva con el modelo independiente.

Vuelve a tomar las decisiones del driver por otro camino (ordenando los pixeles en vez de usar un histograma),
recalcula la energía con las fórmulas directas y mide la calidad en TODOS los pixeles.
Uso:  python auditar_positiva.py
"""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
MATERIAL = AQUI.parent / "juez" / "material"      # en el repo: la entrada común está en la caja del juez
CAJA = MATERIAL / "positiva"                      # y la caja positiva, tal como el juez la recibió
sys.path.insert(0, str(MATERIAL / "grabacion"))
sys.dont_write_bytecode = True
import grabacion                      # noqa: E402
import modelo_independiente as mi     # noqa: E402

K = mi.cargar_constantes(MATERIAL / "constantes.json")
P, PISO, BAJADA, QUIETO = 0.01, 0.25, 0.01, 6        # los parámetros que declara la caja


def traza(escenario: str):
    n = grabacion.N
    luz, hz, enlace, ganancia = np.ones(n), np.full(n, 60.0), np.full(n, K["P_enlace_activo"]), np.ones(n)
    previo, sin_cambio, s_prev = None, 0, 1.0
    for i, c in grabacion.cuadros(escenario):
        igual = previo is not None and np.array_equal(c, previo)
        sin_cambio = sin_cambio + 1 if igual else 0
        previo = c
        if sin_cambio >= QUIETO:
            hz[i], enlace[i] = K["hz_bajo"], K["P_enlace_reposo"]
        # el valor más bajo v tal que, como mucho, P de los pixeles de la rejilla de control lo superan
        m = np.sort(c[2::4, 2::4].max(axis=2).ravel())
        permitidos = int(np.floor(P * m.size + 1e-9))
        umbral = max(1, int(m[m.size - 1 - permitidos]))
        objetivo = max(PISO, (umbral / 255.0) ** K["gamma"])
        s = objetivo if objetivo >= s_prev else max(objetivo, s_prev - BAJADA)
        s_prev = s
        luz[i], ganancia[i] = s, (1.0 / s) ** (1.0 / K["gamma"])
    return luz, hz, enlace, ganancia


def main() -> None:
    declarado = json.loads((CAJA / "resultado.json").read_text(encoding="utf-8"))["driver"]["escenarios"]
    normal = mi.energia_normal(K)
    salida = {}
    for e in grabacion.ESCENARIOS:
        luz, hz, enlace, ganancia = traza(e)
        en = mi.energia(K, luz, hz, enlace)
        q = mi.calidad(grabacion, e, K, luz, ganancia, paso=5)
        d = declarado[e]
        fila = {"normal_J": round(normal["energia_J"], 4), "hipotetico_J": round(en["energia_J"], 4),
                "ahorro_pct": round(100 * (1 - en["energia_J"] / normal["energia_J"]), 3),
                "declarado_hipotetico_J": d["hipotetico_J"], "diferencia_J": round(en["energia_J"] - d["hipotetico_J"], 5),
                "calidad_todos_los_pixeles": q, "calidad_declarada_muestra": {k: v for k, v in d["calidad"].items() if k != "muestra"}}
        salida[e] = fila
        print(e, json.dumps(fila, ensure_ascii=False), flush=True)
    (AQUI / "auditoria-positiva.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
