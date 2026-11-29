# -*- coding: utf-8 -*-
"""Modelo independiente para la auditoría (lado de Claude).

Está escrito aparte de los simuladores de las cajas y por otro camino:
  - no usa tablas precalculadas: aplica las fórmulas de modelo-base.md directamente, con números decimales;
  - mide la calidad en TODOS los pixeles del cuadro (no en una muestra), en 1 de cada `paso` cuadros.
Así, si un simulador tiene un error en sus tablas o en su muestreo, aquí se nota.

Una «traza» describe lo que decidió un driver en cada tic de 1/60 s:
    luz[i]      nivel de la luz de fondo relativo al normal (1.0 = igual que el driver normal)
    hz[i]       frecuencia de barrido del panel en ese tic (60 o 40)
    enlace[i]   watts del enlace de video en ese tic
    ganancia[i] por cuánto multiplica el driver los valores de los pixeles (1.0 = no los toca)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True


def cargar_constantes(ruta: Path) -> dict:
    return {c["nombre"]: c["valor"] for c in json.loads(Path(ruta).read_text(encoding="utf-8"))["constantes"]}


def energia(K: dict, luz, hz, enlace, hz_tic: int = 60) -> dict:
    """Joules de cada componente. Fórmulas de modelo-base.md, tic por tic."""
    dt = 1.0 / hz_tic
    luz, hz, enlace = (np.asarray(a, dtype=np.float64) for a in (luz, hz, enlace))
    d = K["fraccion_dinamica_logica"]
    e_luz = float(np.sum(K["P_luz_max"] * K["brillo_actual"] * luz) * dt)
    e_log = float(np.sum(K["P_logica_max"] * ((1.0 - d) + d * hz / 60.0)) * dt)
    e_enl = float(np.sum(enlace) * dt)
    return {"luz_J": e_luz, "logica_J": e_log, "enlace_J": e_enl, "energia_J": e_luz + e_log + e_enl}


def energia_normal(K: dict, n: int = 600) -> dict:
    return energia(K, np.ones(n), np.full(n, 60.0), np.full(n, K["P_enlace_activo"]))


def _luminancia(valores: np.ndarray, K: dict) -> np.ndarray:
    """valores: alto×ancho×3 en escala 0..255 (pueden traer decimales). Devuelve luz relativa al blanco, sin la luz de fondo."""
    x = np.clip(valores, 0.0, 255.0) / 255.0
    canal = 1.0 / K["contraste"] + (1.0 - 1.0 / K["contraste"]) * np.power(x, K["gamma"])
    return 0.2126 * canal[:, :, 0] + 0.7152 * canal[:, :, 1] + 0.0722 * canal[:, :, 2]


def _lstar(r: np.ndarray) -> np.ndarray:
    return np.where(r > 0.008856, 116.0 * np.cbrt(r) - 16.0, 903.3 * r)


def calidad(grabacion, escenario: str, K: dict, luz, ganancia, paso: int = 5, redondear: bool = True) -> dict:
    """Compara, en todos los pixeles, lo que mostraría el driver normal con lo que mostraría el driver de la traza."""
    suma, p99, peor, mayor2, peor_m2, n = 0.0, [], 0.0, 0.0, 0.0, 0
    for i in range(0, grabacion.N, paso):
        c = grabacion.cuadro(escenario, i).astype(np.float64)
        normal = _lstar(_luminancia(c, K))
        subido = np.minimum(255.0, c * ganancia[i])
        if redondear:                                   # el driver entrega valores enteros de 8 bits
            subido = np.rint(subido)
        err = np.abs(_lstar(luz[i] * _luminancia(subido, K)) - normal)
        suma += float(err.mean())
        p99.append(float(np.percentile(err, 99)))
        peor = max(peor, float(err.max()))
        m2 = float((err > 2.0).mean())
        mayor2 += m2
        peor_m2 = max(peor_m2, m2)
        n += 1
    return {"error_L_medio": round(suma / n, 4), "error_L_p99": round(float(np.mean(p99)), 4), "error_L_max": round(peor, 4),
            "pct_pixeles_error_mayor_2": round(100 * mayor2 / n, 4), "pct_pixeles_error_mayor_2_peor_cuadro": round(100 * peor_m2, 4),
            "muestra": f"todos los pixeles, 1 de cada {paso} cuadros ({n} cuadros)"}
