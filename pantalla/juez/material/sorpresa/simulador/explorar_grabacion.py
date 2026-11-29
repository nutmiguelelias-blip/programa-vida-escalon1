# -*- coding: utf-8 -*-
"""Exploracion exhaustiva de la grabacion, el EDID y la linea base (solo lectura de material/)."""
import sys
sys.dont_write_bytecode = True

import json
import math
import time
from pathlib import Path
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "material" / "grabacion"))
import grabacion  # noqa: E402


def cargar_constantes():
    datos = json.loads((RAIZ / "material" / "constantes.json").read_text(encoding="utf-8"))
    return {c["nombre"]: c["valor"] for c in datos["constantes"]}, datos["constantes"]


def cargar_ficha():
    return json.loads((RAIZ / "material" / "ficha-panel.json").read_text(encoding="utf-8"))


def analizar_edid(ficha):
    edid_hex = ficha["lectura_cruda"]["edid_hex"]
    raw = bytes.fromhex(edid_hex)
    byte24 = raw[24]
    flags = {
        "len_bytes": len(raw),
        "checksum_ok": (sum(raw) % 256) == 0,
        "byte24_hex": f"0x{byte24:02x}",
        "standby": bool(byte24 & 0x80),
        "suspend": bool(byte24 & 0x40),
        "active_off": bool(byte24 & 0x20),
        "color_encoding_bits": (byte24 >> 3) & 0x03,
        "srgb_default": bool(byte24 & 0x04),
        "preferred_timing_native": bool(byte24 & 0x02),
        "continuous_frequency": bool(byte24 & 0x01),
        "desc4_hex": raw[108:126].hex(),
    }

    crom = ficha["edid_decodificado"]["cromaticidad_xy"]

    def xy_to_XYZ(x, y):
        return np.array([x / y, 1.0, (1.0 - x - y) / y], dtype=np.float64)

    Xr, Yr, Zr = xy_to_XYZ(*crom["rojo"])
    Xg, Yg, Zg = xy_to_XYZ(*crom["verde"])
    Xb, Yb, Zb = xy_to_XYZ(*crom["azul"])
    Xw, Yw, Zw = xy_to_XYZ(*crom["blanco"])

    M_prim = np.array([[Xr, Xg, Xb], [Yr, Yg, Yb], [Zr, Zg, Zb]], dtype=np.float64)
    S = np.linalg.solve(M_prim, np.array([Xw, Yw, Zw], dtype=np.float64))

    def tri_area(p1, p2, p3):
        return 0.5 * abs((p1[0] * (p2[1] - p3[1]) + p2[0] * (p3[1] - p1[1]) + p3[0] * (p1[1] - p2[1])))

    area_panel = tri_area(crom["rojo"], crom["verde"], crom["azul"])
    area_srgb = tri_area((0.64, 0.33), (0.30, 0.60), (0.15, 0.06))
    area_ntsc = tri_area((0.67, 0.33), (0.21, 0.71), (0.14, 0.08))

    flags["pesos_Y_edid"] = [round(float(x), 6) for x in S]
    flags["pesos_Y_srgb"] = [0.2126, 0.7152, 0.0722]
    flags["area_gamut_vs_srgb_pct"] = round(100.0 * area_panel / area_srgb, 2)
    flags["area_gamut_vs_ntsc_pct"] = round(100.0 * area_panel / area_ntsc, 2)
    return flags


def _percentiles_uint8(arr):
    hist = np.bincount(arr.ravel(), minlength=256)
    cdf = np.cumsum(hist)
    n = int(cdf[-1])
    return {
        "min": int(np.searchsorted(cdf, 1)),
        "max": int(np.searchsorted(cdf, n)),
        "p50": int(np.searchsorted(cdf, math.ceil(0.50 * n))),
        "p95": int(np.searchsorted(cdf, math.ceil(0.95 * n))),
        "p99": int(np.searchsorted(cdf, math.ceil(0.99 * n))),
        "p99_9": int(np.searchsorted(cdf, math.ceil(0.999 * n))),
    }


def analizar_recursos():
    r = grabacion.recursos()
    info = {}
    for k, arr in r.items():
        if arr.dtype == np.bool_:
            n_true = int(np.count_nonzero(arr))
            info[k] = {
                "shape": list(arr.shape),
                "dtype": str(arr.dtype),
                "true_count": n_true,
                "true_pct": round(100.0 * n_true / arr.size, 4),
            }
        elif arr.dtype == np.uint8:
            d = {"shape": list(arr.shape), "dtype": str(arr.dtype), "mean": round(float(arr.mean()), 2)}
            d.update(_percentiles_uint8(arr))
            info[k] = d
        else:
            info[k] = {
                "shape": list(arr.shape),
                "dtype": str(arr.dtype),
                "min": int(arr.min()),
                "max": int(arr.max()),
                "mean": round(float(arr.mean()), 2),
            }
    hud_vals = r["hud"][r["hud_mascara"]]
    mx_hud = np.maximum(np.maximum(hud_vals[:, 0], hud_vals[:, 1]), hud_vals[:, 2])
    info["hud_en_mascara"] = {
        "n_pixeles": int(hud_vals.shape[0]),
        "pct_pantalla": round(100.0 * hud_vals.shape[0] / (768 * 1366), 4),
        "max_por_canal": [int(hud_vals[:, c].max()) for c in range(3)],
        "max_rgb_percentiles": _percentiles_uint8(mx_hud),
    }
    return info


def explorar_escenarios():
    out = {}
    total_px = 768 * 1366
    for esc in grabacion.ESCENARIOS:
        t0 = time.perf_counter()
        prev = None
        cuadros_distintos = 0
        px_cambiados_lista = []
        max_rgb_lista = []
        p995_lista = []
        p99_lista = []
        p98_lista = []
        p95_lista = []
        negros_pct_lista = []
        blancos_pct_lista = []
        racha_quieta = 0
        rachas_quietas = []

        por_segundo = []
        sec_p100, sec_p99, sec_p98, sec_chg = [], [], [], []
        last_stats = None

        for i, c in grabacion.cuadros(esc):
            igual = prev is not None and np.array_equal(c, prev)
            if prev is None:
                cuadros_distintos += 1
                n_chg = total_px
                racha_quieta = 0
            elif igual:
                n_chg = 0
                racha_quieta += 1
            else:
                diff = (c[:, :, 0] != prev[:, :, 0]) | (c[:, :, 1] != prev[:, :, 1]) | (c[:, :, 2] != prev[:, :, 2])
                n_chg = int(np.count_nonzero(diff))
                cuadros_distintos += 1
                if racha_quieta > 0:
                    rachas_quietas.append(racha_quieta)
                racha_quieta = 0

            if not igual or last_stats is None:
                mx_px = np.maximum(np.maximum(c[:, :, 0], c[:, :, 1]), c[:, :, 2])
                hist = np.bincount(mx_px.ravel(), minlength=256)
                cdf = np.cumsum(hist)
                p100 = int(np.searchsorted(cdf, total_px))
                p995 = int(np.searchsorted(cdf, math.ceil(0.995 * total_px)))
                p99 = int(np.searchsorted(cdf, math.ceil(0.99 * total_px)))
                p98 = int(np.searchsorted(cdf, math.ceil(0.98 * total_px)))
                p95 = int(np.searchsorted(cdf, math.ceil(0.95 * total_px)))
                negros = int(hist[0])
                blancos = int(hist[240:].sum())
                last_stats = (p100, p995, p99, p98, p95, 100.0 * negros / total_px, 100.0 * blancos / total_px)
                prev = c

            p100, p995, p99, p98, p95, neg_pct, bla_pct = last_stats
            px_cambiados_lista.append(n_chg)
            max_rgb_lista.append(p100)
            p995_lista.append(p995)
            p99_lista.append(p99)
            p98_lista.append(p98)
            p95_lista.append(p95)
            negros_pct_lista.append(neg_pct)
            blancos_pct_lista.append(bla_pct)

            sec_p100.append(p100)
            sec_p99.append(p99)
            sec_p98.append(p98)
            sec_chg.append(n_chg)
            if (i + 1) % 60 == 0:
                por_segundo.append({
                    "seg": (i + 1) // 60,
                    "p100_med": round(float(np.mean(sec_p100)), 1),
                    "p99_med": round(float(np.mean(sec_p99)), 1),
                    "p98_med": round(float(np.mean(sec_p98)), 1),
                    "cuadros_dist": int(sum(1 for x in sec_chg if x > 0)),
                    "px_chg_pct_med": round(100.0 * float(np.mean(sec_chg)) / total_px, 3),
                })
                sec_p100, sec_p99, sec_p98, sec_chg = [], [], [], []

        if racha_quieta > 0:
            rachas_quietas.append(racha_quieta)

        chg_arr = np.array(px_cambiados_lista[1:], dtype=np.float64)
        chg_nonzero = chg_arr[chg_arr > 0]
        dt = time.perf_counter() - t0
        out[esc] = {
            "tiempo_exploracion_s": round(dt, 2),
            "cuadros_totales": 600,
            "cuadros_distintos": cuadros_distintos,
            "cuadros_repetidos": 600 - cuadros_distintos,
            "pct_cuadros_repetidos": round(100.0 * (600 - cuadros_distintos) / 600.0, 2),
            "px_cambiados_media_todos_pct": round(100.0 * float(chg_arr.mean()) / total_px, 4),
            "px_cambiados_media_cuando_cambia_pct": round(100.0 * float(chg_nonzero.mean()) / total_px, 4) if len(chg_nonzero) else 0.0,
            "px_cambiados_min_cuando_cambia": int(chg_nonzero.min()) if len(chg_nonzero) else 0,
            "px_cambiados_max_cuando_cambia": int(chg_nonzero.max()) if len(chg_nonzero) else 0,
            "rachas_quietas_n": len(rachas_quietas),
            "rachas_quietas_min_max_med": [int(min(rachas_quietas)), int(max(rachas_quietas)), round(float(np.mean(rachas_quietas)), 1)] if rachas_quietas else [],
            "p100_min_med_max": [int(min(max_rgb_lista)), round(float(np.mean(max_rgb_lista)), 1), int(max(max_rgb_lista))],
            "p995_min_med_max": [int(min(p995_lista)), round(float(np.mean(p995_lista)), 1), int(max(p995_lista))],
            "p99_min_med_max": [int(min(p99_lista)), round(float(np.mean(p99_lista)), 1), int(max(p99_lista))],
            "p98_min_med_max": [int(min(p98_lista)), round(float(np.mean(p98_lista)), 1), int(max(p98_lista))],
            "p95_min_med_max": [int(min(p95_lista)), round(float(np.mean(p95_lista)), 1), int(max(p95_lista))],
            "pct_negro_puro_med": round(float(np.mean(negros_pct_lista)), 2),
            "pct_casi_blanco_240_med": round(float(np.mean(blancos_pct_lista)), 2),
            "por_segundo": por_segundo,
        }
    return out


def linea_base(const):
    b = const["brillo_actual"]
    P_luz = const["P_luz_max"] * b
    P_log = const["P_logica_max"] * ((1.0 - const["fraccion_dinamica_logica"]) + const["fraccion_dinamica_logica"] * 60.0 / 60.0)
    P_enl = const["P_enlace_activo"]
    P_tot = P_luz + P_log + P_enl
    return {
        "P_luz_W": round(P_luz, 6),
        "P_logica_W": round(P_log, 6),
        "P_enlace_W": round(P_enl, 6),
        "P_total_W": round(P_tot, 6),
        "energia_10s_J": round(P_tot * 10.0, 6),
        "mWh_por_minuto": round(P_tot * (1000.0 / 60.0), 4),
        "reparto_pct": {
            "luz": round(100.0 * P_luz / P_tot, 2),
            "logica": round(100.0 * P_log / P_tot, 2),
            "enlace": round(100.0 * P_enl / P_tot, 2),
        },
        "P_logica_dinamica_60Hz_W": round(const["P_logica_max"] * const["fraccion_dinamica_logica"], 6),
        "ahorro_max_DRRS_60_a_40_W": round(const["P_logica_max"] * const["fraccion_dinamica_logica"] * (20.0 / 60.0), 6),
        "ahorro_max_PSR_W": round(const["P_enlace_activo"] - const["P_enlace_reposo"], 6),
    }


def main():
    const, _ = cargar_constantes()
    ficha = cargar_ficha()
    res = {
        "linea_base": linea_base(const),
        "edid": analizar_edid(ficha),
        "recursos": analizar_recursos(),
        "escenarios": explorar_escenarios(),
    }
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
