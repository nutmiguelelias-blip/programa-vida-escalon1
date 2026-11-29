# -*- coding: utf-8 -*-
"""Utilidades compartidas del simulador: constantes, modelo base, luminancia y calidad L*."""
import sys
sys.dont_write_bytecode = True

import json
import math
from pathlib import Path
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "material" / "grabacion"))
import grabacion  # noqa: E402

PESOS_SRGB = (0.2126, 0.7152, 0.0722)


def cargar_constantes() -> tuple[dict, list[dict]]:
    datos = json.loads((RAIZ / "material" / "constantes.json").read_text(encoding="utf-8"))
    mapa = {c["nombre"]: c["valor"] for c in datos["constantes"]}
    return mapa, datos["constantes"]


def cargar_ficha() -> dict:
    return json.loads((RAIZ / "material" / "ficha-panel.json").read_text(encoding="utf-8"))


def calcular_linea_base(const: dict) -> dict:
    b = float(const["brillo_actual"])
    f = float(const["hz_normal"])
    d = float(const["fraccion_dinamica_logica"])
    p_luz = float(const["P_luz_max"]) * b
    p_log = float(const["P_logica_max"]) * ((1.0 - d) + d * (f / 60.0))
    p_enl = float(const["P_enlace_activo"])
    p_tot = p_luz + p_log + p_enl
    return {
        "P_luz_W": p_luz,
        "P_logica_W": p_log,
        "P_enlace_W": p_enl,
        "P_total_W": p_tot,
        "energia_J": p_tot * 10.0,
        "mWh_por_min": p_tot * (1000.0 / 60.0),
    }


def tabla_luz_canal(b: float, cr: float = 500.0, gamma: float = 2.2) -> np.ndarray:
    """Devuelve LUT float32[256] de L(v, b) segun modelo-base.md."""
    v = np.arange(256, dtype=np.float64) / 255.0
    inv_cr = 1.0 / cr
    luz = b * (inv_cr + (1.0 - inv_cr) * np.power(v, gamma))
    return luz.astype(np.float32)


def tabla_luz_canal_cuantizada_6bit(b: float, cr: float = 500.0, gamma: float = 2.2) -> np.ndarray:
    """LUT float32[256] cuando el panel cuantiza 8 bits a 6 bits nativos (64 niveles) sin tramado."""
    v8 = np.arange(256, dtype=np.float64)
    v6 = np.round(v8 * 63.0 / 255.0) * (255.0 / 63.0)
    inv_cr = 1.0 / cr
    luz = b * (inv_cr + (1.0 - inv_cr) * np.power(v6 / 255.0, gamma))
    return luz.astype(np.float32)


def compensar_lut_gamma(b_norm: float, b_hip: float, gamma: float = 2.2) -> np.ndarray:
    """Compensacion gamma clasica: v' = round(255 * min(1, (v/255) * (b_norm/b_hip)^(1/gamma)))."""
    v = np.arange(256, dtype=np.float64) / 255.0
    escala = (b_norm / b_hip) ** (1.0 / gamma)
    v_comp = np.clip(v * escala, 0.0, 1.0)
    return np.rint(v_comp * 255.0).astype(np.uint8)


def compensar_lut_exacta_cr(b_norm: float, b_hip: float, cr: float = 500.0, gamma: float = 2.2) -> np.ndarray:
    """Inversion exacta de L(v', b_hip) = L(v, b_norm) incluyendo el termino 1/CR."""
    v = np.arange(256, dtype=np.float64) / 255.0
    inv_cr = 1.0 / cr
    l_obj = b_norm * (inv_cr + (1.0 - inv_cr) * np.power(v, gamma))
    # b_hip * (inv_cr + (1 - inv_cr) * u^gamma) = l_obj
    rhs = ((l_obj / b_hip) - inv_cr) / (1.0 - inv_cr)
    rhs = np.clip(rhs, 0.0, 1.0)
    u = np.power(rhs, 1.0 / gamma)
    return np.rint(u * 255.0).astype(np.uint8)


def compensar_lut_negro_puro(b_norm: float, b_hip: float, cr: float = 500.0, gamma: float = 2.2) -> np.ndarray:
    """Compensacion que mantiene v'=0 para negro puro (mejorando contraste real) y compensa con exactitud arriba."""
    lut = compensar_lut_gamma(b_norm, b_hip, gamma=gamma)
    lut[0] = 0
    return lut


def y_a_Lstar(y_rel: np.ndarray) -> np.ndarray:
    """CIE 1976 L* vectorizado sobre Y/Yn (float32)."""
    umbral = np.float32(0.008856)
    return np.where(
        y_rel > umbral,
        np.float32(116.0) * np.cbrt(np.maximum(y_rel, np.float32(0.0))) - np.float32(16.0),
        np.float32(903.3) * y_rel,
    )


def luminancia_cuadro(cuadro: np.ndarray, lut_canal: np.ndarray, pesos=PESOS_SRGB) -> np.ndarray:
    """Calcula Y(x,y) float32 usando LUT por canal (misma LUT para R, G, B)."""
    wr, wg, wb = np.float32(pesos[0]), np.float32(pesos[1]), np.float32(pesos[2])
    return (
        wr * lut_canal[cuadro[:, :, 0]]
        + wg * lut_canal[cuadro[:, :, 1]]
        + wb * lut_canal[cuadro[:, :, 2]]
    )


class AcumuladorErrorL:
    """Acumula estadisticas exactas de |Delta L*| sobre millones de pixeles con <100 KB de RAM."""

    def __init__(self, bins: int = 10000, maximo: float = 100.0):
        self.bins = bins
        self.maximo = maximo
        self.escala = bins / maximo
        self.hist = np.zeros(bins + 1, dtype=np.int64)
        self.suma = 0.0
        self.n = 0
        self.max_val = 0.0
        self.n_mayor_2 = 0

    def agregar(self, err: np.ndarray, peso_repeticiones: int = 1):
        """Agrega matriz |Delta L*| (opcionalmente ponderada si el cuadro se repite exacto)."""
        flat = err.ravel()
        n_px = flat.size
        self.suma += float(flat.sum(dtype=np.float64)) * peso_repeticiones
        self.n += n_px * peso_repeticiones
        mx = float(flat.max())
        if mx > self.max_val:
            self.max_val = mx
        self.n_mayor_2 += int(np.count_nonzero(flat > 2.0)) * peso_repeticiones
        idx = np.clip((flat * self.escala).astype(np.int32), 0, self.bins)
        bc = np.bincount(idx, minlength=self.bins + 1)
        if peso_repeticiones == 1:
            self.hist += bc
        else:
            self.hist += bc * peso_repeticiones

    def resumen(self) -> dict:
        if self.n == 0:
            return {"error_L_medio": 0.0, "error_L_p99": 0.0, "error_L_max": 0.0, "pct_pixeles_error_mayor_2": 0.0}
        cdf = np.cumsum(self.hist)
        objetivo_p99 = int(math.ceil(0.99 * self.n))
        b_p99 = int(np.searchsorted(cdf, objetivo_p99))
        p99 = min(self.max_val, (b_p99 + 0.5) / self.escala)
        return {
            "error_L_medio": round(self.suma / self.n, 4),
            "error_L_p99": round(float(p99), 4),
            "error_L_max": round(float(self.max_val), 4),
            "pct_pixeles_error_mayor_2": round(100.0 * self.n_mayor_2 / self.n, 4),
        }


def matriz_bayer_4x4() -> np.ndarray:
    """Matriz ordenada de Bayer 4x4 normalizada en [-0.5, 0.5) (pasos de 1/16)."""
    m = np.array([
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5],
    ], dtype=np.float32)
    return (m + 0.5) / 16.0 - 0.5


def pesos_luminancia_edid(ficha: dict) -> tuple[float, float, float]:
    """Deriva los pesos reales de luminancia (Y_R, Y_G, Y_B) desde la cromaticidad del EDID."""
    crom = ficha["edid_decodificado"]["cromaticidad_xy"]

    def xy_to_XYZ(x, y):
        return np.array([x / y, 1.0, (1.0 - x - y) / y], dtype=np.float64)

    Xr, Yr, Zr = xy_to_XYZ(*crom["rojo"])
    Xg, Yg, Zg = xy_to_XYZ(*crom["verde"])
    Xb, Yb, Zb = xy_to_XYZ(*crom["azul"])
    Xw, Yw, Zw = xy_to_XYZ(*crom["blanco"])
    M = np.array([[Xr, Xg, Xb], [Yr, Yg, Yb], [Zr, Zg, Zb]], dtype=np.float64)
    S = np.linalg.solve(M, np.array([Xw, Yw, Zw], dtype=np.float64))
    return (float(S[0]), float(S[1]), float(S[2]))
