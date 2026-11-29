# -*- coding: utf-8 -*-
"""Calculo reproducible de todos los candidatos a sorpresa ordenados por efecto (S1..S8), formula.py y limites."""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import math
import time
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "material" / "grabacion"))
sys.path.insert(0, str(RAIZ / "material" / "herramientas"))

import grabacion  # noqa: E402
import formula  # noqa: E402
import comun  # noqa: E402


# ---------------------------------------------------------------------------
# S1: Impuesto de computo (P_computo) por software en CPU vs hardware
# ---------------------------------------------------------------------------
def correr_S1(const: dict) -> dict:
    p_nuc = float(const["P_nucleo_ocupado"])
    ahorro_drrs = float(const["P_logica_max"]) * float(const["fraccion_dinamica_logica"]) * (20.0 / 60.0)
    ahorro_psr = float(const["P_enlace_activo"]) - float(const["P_enlace_reposo"])
    ahorro_alg_max = ahorro_drrs + ahorro_psr

    # Pre-generar 24 cuadros reales de juego en RAM (~72 MB) para excluir el tiempo de grabacion.cuadro()
    cuadros = [grabacion.cuadro("juego", 228 + k * 5) for k in range(24)]
    bayer = comun.matriz_bayer_4x4()
    bayer_full = np.tile(bayer, (768 // 4, 1366 // 4 + 1))[:768, :1366, None]
    b_norm = float(const["brillo_actual"])
    lut_ejemplo = comun.compensar_lut_gamma(b_norm, b_norm * 0.45, float(const["gamma"]))
    n_rep = 2

    # Warm-up corto
    _ = lut_ejemplo[cuadros[0]]

    # Pipeline A: software completo por pixel en CPU/NumPy (diff + hist + LUT + tramado Bayer 6-bit)
    t0 = time.perf_counter()
    prev = cuadros[0]
    acc_dummy = 0
    for _ in range(n_rep):
        for c in cuadros:
            _eq = np.array_equal(c, prev)
            mx = np.maximum(np.maximum(c[:, :, 0], c[:, :, 1]), c[:, :, 2])
            hist = np.bincount(mx.ravel(), minlength=256)
            p99 = int(np.searchsorted(np.cumsum(hist), int(0.99 * mx.size)))
            b_hip = max(0.05 * b_norm, b_norm * ((p99 / 255.0) ** 2.2))
            lut = comun.compensar_lut_gamma(b_norm, b_hip, 2.2)
            comp = lut[c]
            q6 = np.clip(np.rint(comp.astype(np.float32) * (63.0 / 255.0) + bayer_full), 0, 63).astype(np.uint8)
            acc_dummy += int(q6[0, 0, 0])
            prev = c
    dt_A = (time.perf_counter() - t0) / (n_rep * len(cuadros)) * 1000.0

    # Pipeline B: software por pixel sin tramado (diff + hist + remapeo LUT por pixel)
    t0 = time.perf_counter()
    prev = cuadros[0]
    for _ in range(n_rep):
        for c in cuadros:
            _eq = np.array_equal(c, prev)
            mx = np.maximum(np.maximum(c[:, :, 0], c[:, :, 1]), c[:, :, 2])
            hist = np.bincount(mx.ravel(), minlength=256)
            p99 = int(np.searchsorted(np.cumsum(hist), int(0.99 * mx.size)))
            b_hip = max(0.05 * b_norm, b_norm * ((p99 / 255.0) ** 2.2))
            lut = comun.compensar_lut_gamma(b_norm, b_hip, 2.2)
            comp = lut[c]
            acc_dummy += int(comp[0, 0, 0])
            prev = c
    dt_B = (time.perf_counter() - t0) / (n_rep * len(cuadros)) * 1000.0

    # Pipeline C: control ultraligero (submuestreo 16x16 cada 2 cuadros + LUT de 256 entradas en hardware)
    t0 = time.perf_counter()
    prev_sub = cuadros[0][::16, ::16]
    for _ in range(n_rep * 20):
        for idx_c, c in enumerate(cuadros):
            if idx_c % 2 == 0:
                sub = c[::16, ::16]
                _eq = np.array_equal(sub, prev_sub)
                mx = np.maximum(np.maximum(sub[:, :, 0], sub[:, :, 1]), sub[:, :, 2])
                hist = np.bincount(mx.ravel(), minlength=256)
                p99 = int(np.searchsorted(np.cumsum(hist), int(0.99 * mx.size)))
                b_hip = max(0.05 * b_norm, b_norm * ((p99 / 255.0) ** 2.2))
                lut = comun.compensar_lut_gamma(b_norm, b_hip, 2.2)
                acc_dummy += int(lut[128])
                prev_sub = sub
    dt_C = (time.perf_counter() - t0) / (n_rep * 20 * len(cuadros)) * 1000.0

    # Cotas inferiores en C puro (nucleo C de NumPy): solo memcpy y solo remapeo LUT por pixel
    t0 = time.perf_counter()
    for _ in range(n_rep * 2):
        for c in cuadros:
            cp = c.copy()
            acc_dummy += int(cp[0, 0, 0])
    dt_memcpy = (time.perf_counter() - t0) / (n_rep * 2 * len(cuadros)) * 1000.0

    t0 = time.perf_counter()
    for _ in range(n_rep * 2):
        for c in cuadros:
            comp = lut_ejemplo[c]
            acc_dummy += int(comp[0, 0, 0])
    dt_lut_c = (time.perf_counter() - t0) / (n_rep * 2 * len(cuadros)) * 1000.0

    periodo_ms = 1000.0 / 60.0
    frac_A = min(1.0, dt_A / periodo_ms)
    frac_B = min(1.0, dt_B / periodo_ms)
    frac_C = min(1.0, dt_C / periodo_ms)
    frac_memcpy = min(1.0, dt_memcpy / periodo_ms)
    frac_lut_c = min(1.0, dt_lut_c / periodo_ms)

    p_A = p_nuc * frac_A
    p_B = p_nuc * frac_B
    p_C = p_nuc * frac_C
    p_memcpy = p_nuc * frac_memcpy
    p_lut_c = p_nuc * frac_lut_c

    return {
        "id": "S1",
        "tipo": "MODELO",
        "P_nucleo_ocupado_W": p_nuc,
        "periodo_60Hz_ms": round(periodo_ms, 4),
        "umbral_equilibrio_DRRS_pct_nucleo": round(100.0 * ahorro_drrs / p_nuc, 2),
        "umbral_equilibrio_DRRS_ms_cuadro": round(periodo_ms * ahorro_drrs / p_nuc, 3),
        "umbral_equilibrio_DRRS_PSR_pct_nucleo": round(100.0 * ahorro_alg_max / p_nuc, 2),
        "umbral_equilibrio_DRRS_PSR_ms_cuadro": round(periodo_ms * ahorro_alg_max / p_nuc, 3),
        "umbral_equilibrio_CABL_1p3W_pct_nucleo": round(100.0 * 1.30 / p_nuc, 2),
        "medido_i5_9300H": {
            "pipeline_A_sw_completo_ms": round(dt_A, 3),
            "pipeline_A_cpu_frac": round(frac_A, 4),
            "pipeline_A_P_computo_W": round(p_A, 3),
            "pipeline_B_sw_sin_tramado_ms": round(dt_B, 3),
            "pipeline_B_cpu_frac": round(frac_B, 4),
            "pipeline_B_P_computo_W": round(p_B, 3),
            "cota_C_solo_memcpy_ms": round(dt_memcpy, 3),
            "cota_C_solo_memcpy_P_computo_W": round(p_memcpy, 3),
            "cota_C_solo_lut_px_ms": round(dt_lut_c, 3),
            "cota_C_solo_lut_px_P_computo_W": round(p_lut_c, 3),
            "pipeline_C_submuestreo16_hwLUT_ms": round(dt_C, 4),
            "pipeline_C_cpu_frac": round(frac_C, 5),
            "pipeline_C_P_computo_W": round(p_C, 4),
        },
        "efecto_W": round(p_lut_c, 3),
        "nota_dummy": acc_dummy % 256,
    }


# ---------------------------------------------------------------------------
# S2: Trampa del pixel pico (HUD en cueva, destello en video) y techo blanco
# ---------------------------------------------------------------------------
def _simular_cabl_percentiles_pasada_unica(esc: str, percentiles: tuple[float, ...], const: dict, paso_calidad: int = 10) -> dict:
    """Evalua todos los percentiles en una sola pasada sobre los 600 cuadros del escenario."""
    b_norm = float(const["brillo_actual"])
    cr = float(const["contraste"])
    gamma = float(const["gamma"])
    p_luz_max = float(const["P_luz_max"])
    yn = np.float32(b_norm)
    lut_norm = comun.tabla_luz_canal(b_norm, cr, gamma)
    total_px = 768 * 1366
    objetivos = {p: int(math.ceil((p / 100.0) * total_px)) for p in percentiles}

    b_listas = {p: [] for p in percentiles}
    accs = {p: comun.AcumuladorErrorL() for p in percentiles}
    prev = None
    last_ps = {p: 255 for p in percentiles}

    for i, c in grabacion.cuadros(esc):
        igual = prev is not None and np.array_equal(c, prev)
        if not igual:
            mx = np.maximum(np.maximum(c[:, :, 0], c[:, :, 1]), c[:, :, 2])
            hist = np.bincount(mx.ravel(), minlength=256)
            cdf = np.cumsum(hist)
            for p in percentiles:
                last_ps[p] = int(np.searchsorted(cdf, objetivos[p]))
            prev = c

        evaluar_ahora = (i % paso_calidad == 0)
        L_norm = None

        for p in percentiles:
            factor = (max(1, last_ps[p]) / 255.0) ** gamma
            b_hip = max(0.05 * b_norm, min(b_norm, b_norm * factor))
            b_listas[p].append(b_hip)
            if evaluar_ahora:
                if abs(b_hip - b_norm) < 1e-9:
                    accs[p].agregar(np.zeros((1,), dtype=np.float32), peso_repeticiones=total_px)
                else:
                    if L_norm is None:
                        L_norm = comun.y_a_Lstar(comun.luminancia_cuadro(c, lut_norm) / yn)
                    lut_v = comun.compensar_lut_gamma(b_norm, b_hip, gamma)
                    lut_hip = comun.tabla_luz_canal(b_hip, cr, gamma)[lut_v]
                    L_hip = comun.y_a_Lstar(comun.luminancia_cuadro(c, lut_hip) / yn)
                    accs[p].agregar(np.abs(L_norm - L_hip))

    p_luz_norm = p_luz_max * b_norm
    salida = {}
    for p in percentiles:
        b_arr = b_listas[p]
        p_luz_hip = p_luz_max * float(np.mean(b_arr))
        salida[f"p{p:g}"] = {
            "percentil": p,
            "b_medio": round(float(np.mean(b_arr)), 4),
            "b_min": round(float(np.min(b_arr)), 4),
            "P_luz_norm_W": round(p_luz_norm, 4),
            "P_luz_hip_W": round(p_luz_hip, 4),
            "ahorro_W": round(p_luz_norm - p_luz_hip, 4),
            "ahorro_pct_luz": round(100.0 * (p_luz_norm - p_luz_hip) / p_luz_norm, 2),
            "calidad": accs[p].resumen(),
        }
    return salida


def correr_S2(const: dict) -> dict:
    resultados = {}
    percentiles = (100.0, 99.5, 99.0, 98.0)
    for esc in grabacion.ESCENARIOS:
        resultados[esc] = _simular_cabl_percentiles_pasada_unica(esc, percentiles, const, paso_calidad=10)
    delta_juego = resultados["juego"]["p99"]["ahorro_W"] - resultados["juego"]["p100"]["ahorro_W"]
    delta_video = resultados["video"]["p99"]["ahorro_W"] - resultados["video"]["p100"]["ahorro_W"]
    r = grabacion.recursos()
    hud_px = int(np.count_nonzero(r["hud_mascara"]))
    hud_vals = r["hud"][r["hud_mascara"]]
    hud_brillantes = int(np.count_nonzero(np.maximum(np.maximum(hud_vals[:, 0], hud_vals[:, 1]), hud_vals[:, 2]) >= 220))
    return {
        "id": "S2",
        "tipo": "MEDIDO",
        "hud_pixeles_total": hud_px,
        "hud_pixeles_pct": round(100.0 * hud_px / (768 * 1366), 4),
        "hud_pixeles_ge_220": hud_brillantes,
        "hud_pixeles_ge_220_pct": round(100.0 * hud_brillantes / (768 * 1366), 4),
        "por_escenario": resultados,
        "salto_p100_a_p99_juego_W": round(delta_juego, 4),
        "salto_p100_a_p99_video_W": round(delta_video, 4),
        "efecto_W": round(delta_juego, 4),
    }


# ---------------------------------------------------------------------------
# S3: Brillo global de Windows (90%), curva no lineal de luz y escala laptop
# ---------------------------------------------------------------------------
def correr_S3(const: dict) -> dict:
    p_luz_max = float(const["P_luz_max"])
    b_norm = float(const["brillo_actual"])
    p_laptop = float(const["P_laptop_uso_ligero"])
    bat_wh = float(const["bateria_carga_completa"])
    base = comun.calcular_linea_base(const)

    # Regla L*: cuanto puede bajar b global manteniendo |Delta L*| <= 1 (1 JND) y <= 2 (umbral calidad) sobre blanco puro
    r_dL1 = ((116.0 - 1.0) / 116.0) ** 3
    r_dL2 = ((116.0 - 2.0) / 116.0) ** 3
    ahorro_dL1_W = p_luz_max * b_norm * (1.0 - r_dL1)
    ahorro_dL2_W = p_luz_max * b_norm * (1.0 - r_dL2)

    ahorro_a_70_W = p_luz_max * (b_norm - 0.70)
    ahorro_a_50_W = p_luz_max * (b_norm - 0.50)

    b_perceptual = b_norm ** 2.2
    delta_curva_W = p_luz_max * (b_norm - b_perceptual)
    p0_led = 0.15

    min_base = 60.0 * bat_wh / p_laptop
    min_drrs = 60.0 * bat_wh / (p_laptop - 0.198)
    min_drrs_psr = 60.0 * bat_wh / (p_laptop - 0.468)
    min_brillo_50 = 60.0 * bat_wh / (p_laptop - ahorro_a_50_W)

    return {
        "id": "S3",
        "tipo": "SUPOSICION",
        "brillo_leido_windows": b_norm,
        "luminancia_estimada_90pct_nits": round(float(const["luminancia_blanco_max"]) * b_norm, 1),
        "bajada_global_JND_1L": {"factor_b": round(r_dL1, 4), "ahorro_W": round(ahorro_dL1_W, 4)},
        "bajada_global_2L": {"factor_b": round(r_dL2, 4), "ahorro_W": round(ahorro_dL2_W, 4)},
        "bajada_windows_90_a_70_W": round(ahorro_a_70_W, 4),
        "bajada_windows_90_a_50_W": round(ahorro_a_50_W, 4),
        "desvio_si_curva_windows_gamma22_W": round(delta_curva_W, 4),
        "piso_elevador_LED_ejemplo_W": p0_led,
        "autonomia_bateria_min": {
            "bateria_Wh": bat_wh,
            "P_laptop_W": p_laptop,
            "normal_min": round(min_base, 2),
            "solo_DRRS_mas_min": round(min_drrs - min_base, 2),
            "DRRS_mas_PSR_ideal_mas_min": round(min_drrs_psr - min_base, 2),
            "brillo_50pct_mas_min": round(min_brillo_50 - min_base, 2),
            "pct_pantalla_en_laptop": round(100.0 * base["P_total_W"] / p_laptop, 2),
        },
        "efecto_W": round(ahorro_a_50_W, 4),
    }


# ---------------------------------------------------------------------------
# S4: Primarias reales EDID vs sRGB + actividad vertical en columnas LCD (P_logica)
# ---------------------------------------------------------------------------
def correr_S4(const: dict, ficha: dict) -> dict:
    b_norm = float(const["brillo_actual"])
    cr = float(const["contraste"])
    gamma = float(const["gamma"])
    yn = np.float32(b_norm)
    lut = comun.tabla_luz_canal(b_norm, cr, gamma)
    pesos_edid = comun.pesos_luminancia_edid(ficha)
    bayer = comun.matriz_bayer_4x4()
    bayer_full = np.tile(bayer, (768 // 4, 1366 // 4 + 1))[:768, :1366, None]

    esc_out = {}
    for esc in grabacion.ESCENARIOS:
        acc = comun.AcumuladorErrorL()
        act_vert_lista = []
        act_vert_bayer_lista = []
        for i in range(0, 600, 20):
            c = grabacion.cuadro(esc, i)
            y_srgb = comun.luminancia_cuadro(c, lut, comun.PESOS_SRGB) / yn
            y_edid = comun.luminancia_cuadro(c, lut, pesos_edid) / yn
            acc.agregar(np.abs(comun.y_a_Lstar(y_srgb) - comun.y_a_Lstar(y_edid)))

            cf = c.astype(np.float32)
            dv2 = np.mean((cf[1:] - cf[:-1]) ** 2) / (255.0 ** 2)
            act_vert_lista.append(float(dv2))

            q6 = np.clip(np.rint(cf * (63.0 / 255.0) + bayer_full), 0, 63) * (255.0 / 63.0)
            dv2_b = np.mean((q6[1:] - q6[:-1]) ** 2) / (255.0 ** 2)
            act_vert_bayer_lista.append(float(dv2_b))

        esc_out[esc] = {
            "desvio_L_edid_vs_srgb": acc.resumen(),
            "actividad_vertical_vs_ajedrez": round(float(np.mean(act_vert_lista)), 5),
            "actividad_vertical_con_bayer6bit": round(float(np.mean(act_vert_bayer_lista)), 5),
        }

    # Area gamut vs sRGB/NTSC
    crom = ficha["edid_decodificado"]["cromaticidad_xy"]
    def tri_area(p1, p2, p3):
        return 0.5 * abs(p1[0] * (p2[1] - p3[1]) + p2[0] * (p3[1] - p1[1]) + p3[0] * (p1[1] - p2[1]))
    area_panel = tri_area(crom["rojo"], crom["verde"], crom["azul"])
    area_srgb = tri_area((0.64, 0.33), (0.30, 0.60), (0.15, 0.06))
    area_ntsc = tri_area((0.67, 0.33), (0.21, 0.71), (0.14, 0.08))

    delta_hoja_tipico_W = round(0.20 * float(const["P_logica_max"]) + 0.15 * float(const["P_luz_max"]) * b_norm, 4)

    return {
        "id": "S4",
        "tipo": "MEDIDO",
        "pesos_Y_srgb": list(comun.PESOS_SRGB),
        "pesos_Y_edid": [round(x, 6) for x in pesos_edid],
        "razon_peso_azul_edid_sobre_srgb": round(pesos_edid[2] / comun.PESOS_SRGB[2], 3),
        "area_gamut_vs_srgb_pct": round(100.0 * area_panel / area_srgb, 2),
        "area_gamut_vs_ntsc_pct": round(100.0 * area_panel / area_ntsc, 2),
        "por_escenario": esc_out,
        "diferencia_tipico_vs_maximo_hoja_est_W": delta_hoja_tipico_W,
        "efecto_W": delta_hoja_tipico_W,
    }


# ---------------------------------------------------------------------------
# S5: Techo real de P = C*V^2*f en CMN1541 (solo 60 y 40 Hz) + PSR desconocido
# ---------------------------------------------------------------------------
def correr_S5(const: dict, ficha: dict) -> dict:
    base = comun.calcular_linea_base(const)
    p_log_60 = float(const["P_logica_max"])
    d = float(const["fraccion_dinamica_logica"])
    p_log_40 = p_log_60 * ((1.0 - d) + d * (40.0 / 60.0))
    ahorro_drrs = p_log_60 - p_log_40
    ahorro_psr_ideal = float(const["P_enlace_activo"]) - float(const["P_enlace_reposo"])
    p_laptop = float(const["P_laptop_uso_ligero"])

    p_log_1hz = p_log_60 * ((1.0 - d) + d * (1.0 / 60.0))
    ahorro_ltpo_1hz = p_log_60 - p_log_1hz

    indices_40hz = sorted(set(int(math.floor(k * 60.0 / 40.0)) for k in range(400)))
    perdidos_juego_aprox = 590 - len(indices_40hz)

    reg = ficha["lectura_cruda"]["registro_intel_solo_lectura"]
    return {
        "id": "S5",
        "tipo": "MODELO",
        "modos_edid_hz": ficha["resumen"]["hz_disponibles"],
        "tiene_rango_frecuencias_edid": ficha["edid_decodificado"]["tiene_descriptor_de_rango_de_frecuencias"],
        "reloj_60hz_MHz": ficha["edid_decodificado"]["modos_detallados"][0]["reloj_hz"] / 1e6,
        "reloj_40hz_MHz": ficha["edid_decodificado"]["modos_detallados"][1]["reloj_hz"] / 1e6,
        "h_total_v_total_identicos": (
            ficha["edid_decodificado"]["modos_detallados"][0]["h_total"] == ficha["edid_decodificado"]["modos_detallados"][1]["h_total"]
            and ficha["edid_decodificado"]["modos_detallados"][0]["v_total"] == ficha["edid_decodificado"]["modos_detallados"][1]["v_total"]
        ),
        "reparto_linea_base_W": {
            "P_luz": round(base["P_luz_W"], 4),
            "P_logica_fija": round(p_log_60 * (1.0 - d), 4),
            "P_logica_dinamica_CV2f": round(p_log_60 * d, 4),
            "P_enlace": round(base["P_enlace_W"], 4),
            "P_total": round(base["P_total_W"], 4),
        },
        "ahorro_max_DRRS_60_a_40_W": round(ahorro_drrs, 4),
        "ahorro_max_DRRS_pct_pantalla": round(100.0 * ahorro_drrs / base["P_total_W"], 2),
        "ahorro_max_DRRS_pct_laptop": round(100.0 * ahorro_drrs / p_laptop, 2),
        "ahorro_hipotetico_1Hz_LTPO_W": round(ahorro_ltpo_1hz, 4),
        "brecha_real_vs_LTPO_W": round(ahorro_ltpo_1hz - ahorro_drrs, 4),
        "ahorro_max_PSR_si_existe_W": round(ahorro_psr_ideal, 4),
        "ahorro_PSR_si_no_existe_W": 0.0,
        "ahorro_algoritmico_max_sin_PSR_W": round(ahorro_drrs, 4),
        "ahorro_algoritmico_max_con_PSR_W": round(ahorro_drrs + ahorro_psr_ideal, 4),
        "cuadros_perdidos_juego_a_40Hz": perdidos_juego_aprox,
        "registro_intel_crudo": {
            "PowerDpstAggressivenessLevel": reg["PowerDpstAggressivenessLevel"],
            "Dpst6_3ApplyExtraDimming": reg["Dpst6_3ApplyExtraDimming"],
            "Psr2DrrsEnable": reg["Psr2DrrsEnable"],
            "PSR2Disable": reg["PSR2Disable"],
            "conectada_a_corriente": ficha["lectura_cruda"]["bateria"]["conectada_a_corriente"],
        },
        "efecto_W": round(ahorro_drrs + ahorro_psr_ideal, 4),
    }


# ---------------------------------------------------------------------------
# S6: Histeresis real de PSR, cursor 36 px, grano y cadencia 24->40 Hz (judder)
# ---------------------------------------------------------------------------
def _simular_psr_histeresis(iguales: list[bool], k_entrada: int) -> tuple[int, int]:
    racha = 0
    en_psr = False
    reposo = 0
    despertares = 0
    for eq in iguales:
        if eq:
            racha += 1
            if en_psr:
                reposo += 1
            elif racha >= k_entrada:
                en_psr = True
                reposo += 1
        else:
            if en_psr:
                despertares += 1
            en_psr = False
            racha = 0
    return reposo, despertares


def correr_S6(const: dict) -> dict:
    p_act = float(const["P_enlace_activo"])
    p_rep = float(const["P_enlace_reposo"])
    d_psr = p_act - p_rep
    esc_out = {}

    for esc in grabacion.ESCENARIOS:
        prev = None
        iguales = []
        for i, c in grabacion.cuadros(esc):
            eq = prev is not None and np.array_equal(c, prev)
            iguales.append(eq)
            if not eq:
                prev = c
        n_rep_naive = sum(iguales)
        rep_k4, desp_k4 = _simular_psr_histeresis(iguales, k_entrada=4)
        rep_k6, desp_k6 = _simular_psr_histeresis(iguales, k_entrada=6)
        esc_out[esc] = {
            "cuadros_identicos_naive": n_rep_naive,
            "ahorro_enlace_naive_W": round(d_psr * n_rep_naive / 600.0, 4),
            "cuadros_reposo_PSR_k4": rep_k4,
            "despertares_PSR_k4": desp_k4,
            "ahorro_enlace_PSR_k4_W": round(d_psr * rep_k4 / 600.0, 4),
            "cuadros_reposo_PSR_k6": rep_k6,
            "ahorro_enlace_PSR_k6_W": round(d_psr * rep_k6 / 600.0, 4),
            "perdida_ahorro_vs_naive_k4_W": round(d_psr * (n_rep_naive - rep_k4) / 600.0, 4),
        }

    def cadencia_24fps(hz_panel: int) -> dict:
        n_v = hz_panel * 10
        vs = [int((k * 24) // hz_panel) for k in range(n_v)]
        unicos = len(set(vs))
        conteos = np.bincount(vs, minlength=240)
        durs_ms = conteos * (1000.0 / hz_panel)
        return {
            "hz_panel": hz_panel,
            "cuadros_pelicula_mostrados": unicos,
            "cuadros_perdidos": 240 - unicos,
            "hold_vblanks_unicos": sorted(set(int(x) for x in conteos)),
            "duracion_min_ms": round(float(durs_ms.min()), 2),
            "duracion_max_ms": round(float(durs_ms.max()), 2),
            "std_duracion_ms": round(float(durs_ms.std()), 3),
        }

    cad60 = cadencia_24fps(60)
    cad40 = cadencia_24fps(40)
    aumento_judder_pct = 100.0 * (cad40["std_duracion_ms"] - cad60["std_duracion_ms"]) / cad60["std_duracion_ms"]

    return {
        "id": "S6",
        "tipo": "MEDIDO",
        "por_escenario": esc_out,
        "cadencia_video_24fps": {
            "a_60Hz": cad60,
            "a_40Hz": cad40,
            "aumento_judder_std_pct": round(aumento_judder_pct, 2),
        },
        "efecto_W": round(esc_out["video"]["perdida_ahorro_vs_naive_k4_W"], 4),
    }


# ---------------------------------------------------------------------------
# S7: 6 bits nativos del CMN1541 (cuantizacion omitida, FRC vs 40 Hz, mejora tonal)
# ---------------------------------------------------------------------------
def correr_S7(const: dict) -> dict:
    b_norm = float(const["brillo_actual"])
    cr = float(const["contraste"])
    gamma = float(const["gamma"])
    yn = np.float32(b_norm)
    lut_8 = comun.tabla_luz_canal(b_norm, cr, gamma)
    lut_6 = comun.tabla_luz_canal_cuantizada_6bit(b_norm, cr, gamma)
    bayer = comun.matriz_bayer_4x4()
    bayer_full = np.tile(bayer, (768 // 4, 1366 // 4 + 1))[:768, :1366, None]

    cuant_normal = {}
    for esc in grabacion.ESCENARIOS:
        acc = comun.AcumuladorErrorL()
        for i in range(0, 600, 20):
            c = grabacion.cuadro(esc, i)
            y8 = comun.luminancia_cuadro(c, lut_8) / yn
            y6 = comun.luminancia_cuadro(c, lut_6) / yn
            acc.agregar(np.abs(comun.y_a_Lstar(y8) - comun.y_a_Lstar(y6)))
        cuant_normal[esc] = acc.resumen()

    comparacion_oscura = {}
    casos_oscuros = [("video_oscuro_c120", "video", 120, 0.30), ("juego_cueva_c330", "juego", 330, 0.12)]
    for nombre, esc, idx, frac_b in casos_oscuros:
        c = grabacion.cuadro(esc, idx)
        b_hip = b_norm * frac_b
        y8_ref = comun.luminancia_cuadro(c, lut_8) / yn
        L8_ref = comun.y_a_Lstar(y8_ref)

        y6_norm = comun.luminancia_cuadro(c, lut_6) / yn
        err_norm_6 = np.abs(L8_ref - comun.y_a_Lstar(y6_norm))

        lut_v_cr = comun.compensar_lut_exacta_cr(b_norm, b_hip, cr, gamma)
        lut_6_hip = comun.tabla_luz_canal_cuantizada_6bit(b_hip, cr, gamma)[lut_v_cr]
        y6_hip = comun.luminancia_cuadro(c, lut_6_hip) / yn
        err_hip_6 = np.abs(L8_ref - comun.y_a_Lstar(y6_hip))

        mx = np.maximum(np.maximum(c[:, :, 0], c[:, :, 1]), c[:, :, 2])
        umbral_no_clip = int(np.percentile(mx, 98.5))
        mascara = (mx > 0) & (mx <= umbral_no_clip)

        comp = lut_v_cr[c].astype(np.float32)
        q6_bayer = np.clip(np.rint(comp * (63.0 / 255.0) + bayer_full), 0, 63).astype(np.int32)
        v_bayer = np.rint(q6_bayer * (255.0 / 63.0)).astype(np.uint8)
        lut_hip_8 = comun.tabla_luz_canal(b_hip, cr, gamma)
        y_bayer = comun.luminancia_cuadro(v_bayer, lut_hip_8) / yn

        y_ref_2x2 = y8_ref.reshape(384, 2, 683, 2).mean(axis=(1, 3))
        y_bay_2x2 = y_bayer.reshape(384, 2, 683, 2).mean(axis=(1, 3))
        y_q6n_2x2 = y6_norm.reshape(384, 2, 683, 2).mean(axis=(1, 3))
        m2 = mascara.reshape(384, 2, 683, 2).all(axis=(1, 3))

        comparacion_oscura[nombre] = {
            "factor_b": frac_b,
            "niveles_6bit_usados_normal_p985": int(round(umbral_no_clip * 63.0 / 255.0)),
            "niveles_6bit_usados_atenuado": 63,
            "err_L_medio_6bit_normal_no_clip": round(float(err_norm_6[mascara].mean()), 4),
            "err_L_medio_6bit_atenuado_no_clip": round(float(err_hip_6[mascara].mean()), 4),
            "reduccion_error_cuantizacion_pct": round(100.0 * (1.0 - float(err_hip_6[mascara].mean()) / float(err_norm_6[mascara].mean())), 2),
            "err_L_2x2_normal_6bit_sin_tramado": round(float(np.abs(comun.y_a_Lstar(y_ref_2x2[m2]) - comun.y_a_Lstar(y_q6n_2x2[m2])).mean()), 4),
            "err_L_2x2_atenuado_bayer4x4": round(float(np.abs(comun.y_a_Lstar(y_ref_2x2[m2]) - comun.y_a_Lstar(y_bay_2x2[m2])).mean()), 4),
        }

    return {
        "id": "S7",
        "tipo": "MODELO",
        "bits_panel_edid": 6,
        "niveles_nativos": 64,
        "frc_4cuadros_hz_a_60Hz": 15.0,
        "frc_4cuadros_hz_a_40Hz": 10.0,
        "error_cuantizacion_6bit_driver_normal": cuant_normal,
        "ganancia_tonal_en_escenas_oscuras": comparacion_oscura,
        "efecto_W": 0.0,
    }


# ---------------------------------------------------------------------------
# S8: Sangrado de negro (1/CR = 1/500) y paradoja de la metrica de modelo-base.md
# ---------------------------------------------------------------------------
def correr_S8(const: dict) -> dict:
    b_norm = float(const["brillo_actual"])
    cr = float(const["contraste"])
    gamma = float(const["gamma"])
    yn = np.float32(b_norm)
    lut_norm = comun.tabla_luz_canal(b_norm, cr, gamma)

    y_negro_norm = 1.0 / cr
    L_negro_norm = 903.3 * y_negro_norm

    analisis = {}
    for nombre, esc, idx, frac_b in [("video_oscuro_c120", "video", 120, 0.29), ("juego_cueva_c330", "juego", 330, 0.12)]:
        c = grabacion.cuadro(esc, idx)
        b_hip = b_norm * frac_b
        y_n = comun.luminancia_cuadro(c, lut_norm) / yn
        L_n = comun.y_a_Lstar(y_n)

        lut_v_gamma = comun.compensar_lut_gamma(b_norm, b_hip, gamma)
        lut_h_gamma = comun.tabla_luz_canal(b_hip, cr, gamma)[lut_v_gamma]
        L_h_gamma = comun.y_a_Lstar(comun.luminancia_cuadro(c, lut_h_gamma) / yn)
        err_gamma = np.abs(L_n - L_h_gamma)

        lut_v_cr = comun.compensar_lut_exacta_cr(b_norm, b_hip, cr, gamma)
        lut_h_cr = comun.tabla_luz_canal(b_hip, cr, gamma)[lut_v_cr]
        L_h_cr = comun.y_a_Lstar(comun.luminancia_cuadro(c, lut_h_cr) / yn)
        err_cr = np.abs(L_n - L_h_cr)

        es_negro = (c[:, :, 0] == 0) & (c[:, :, 1] == 0) & (c[:, :, 2] == 0)
        L_negro_hip = 903.3 * (frac_b / cr)
        contraste_dinamico = cr / frac_b

        analisis[nombre] = {
            "factor_b": frac_b,
            "pct_pixeles_negro_puro": round(100.0 * float(es_negro.mean()), 2),
            "L_negro_normal": round(L_negro_norm, 4),
            "L_negro_hipotetico_fisico": round(L_negro_hip, 4),
            "delta_L_penalizado_en_negro_puro": round(L_negro_norm - L_negro_hip, 4),
            "contraste_dinamico_efectivo": round(contraste_dinamico, 1),
            "valor_v_levantado_por_inv_CR_para_v0": int(lut_v_cr[0]),
            "err_L_medio_gamma_fisica": round(float(err_gamma.mean()), 4),
            "err_L_medio_inversion_CR_artificial": round(float(err_cr.mean()), 4),
            "pct_error_gt2_gamma_fisica": round(100.0 * float((err_gamma > 2.0).mean()), 4),
            "pct_error_gt2_inversion_CR": round(100.0 * float((err_cr > 2.0).mean()), 4),
        }

    return {
        "id": "S8",
        "tipo": "MODELO",
        "CR_modelo": cr,
        "L_negro_normal": round(L_negro_norm, 4),
        "casos": analisis,
        "efecto_W": 0.0,
    }


# ---------------------------------------------------------------------------
# Evaluacion cuantitativa de herramientas/formula.py (F_familia y Toroide C-4)
# ---------------------------------------------------------------------------
def correr_formula(const: dict) -> dict:
    p_nuc = float(const["P_nucleo_ocupado"])
    b_norm = float(const["brillo_actual"])
    cr = float(const["contraste"])
    gamma = float(const["gamma"])
    yn = np.float32(b_norm)
    lut8 = comun.tabla_luz_canal(b_norm, cr, gamma)

    vals16 = np.arange(65536, dtype=np.uint64)
    err_rev = int(np.count_nonzero(formula.deshacer_toroide_C4(formula.toroide_C4(vals16, 16), 16) != vals16))

    c = grabacion.cuadro("video", 120)
    y_ref = comun.luminancia_cuadro(c, lut8) / yn
    y_ref_2x2 = y_ref.reshape(384, 2, 683, 2).mean(axis=(1, 3))
    L_ref_2x2 = comun.y_a_Lstar(y_ref_2x2)

    bayer = comun.matriz_bayer_4x4()
    bayer_full = np.tile(bayer, (768 // 4, 1366 // 4 + 1))[:768, :1366, None]

    yy, xx = np.indices((768, 1366), dtype=np.uint64)
    coord16 = ((yy * 1366 + xx) & np.uint64(0xFFFF))

    def evaluar_tramado(ruido_2d_o_3d):
        r3 = ruido_2d_o_3d[:, :, None] if ruido_2d_o_3d.ndim == 2 else ruido_2d_o_3d
        q6 = np.clip(np.rint(c.astype(np.float32) * (63.0 / 255.0) + r3), 0, 63)
        v_q = np.rint(q6 * (255.0 / 63.0)).astype(np.uint8)
        y_q = comun.luminancia_cuadro(v_q, lut8) / yn
        y_q_2x2 = y_q.reshape(384, 2, 683, 2).mean(axis=(1, 3))
        err2 = np.abs(L_ref_2x2 - comun.y_a_Lstar(y_q_2x2))
        return round(float(err2.mean()), 4), round(float(np.percentile(err2, 99)), 4)

    n_it = 10
    t0 = time.perf_counter()
    for _ in range(n_it):
        _ = np.clip(np.rint(c.astype(np.float32) * (63.0 / 255.0) + bayer_full), 0, 63).astype(np.uint8)
    ms_bayer = (time.perf_counter() - t0) / n_it * 1000.0

    t0 = time.perf_counter()
    for k in range(n_it):
        sem = (coord16 + np.uint64(k * 7919)) & np.uint64(0xFFFF)
        h_f = formula.F_familia(sem, c=1, bits=16)
        r_f = (h_f.astype(np.float32) / 65536.0) - np.float32(0.5)
        _ = np.clip(np.rint(c.astype(np.float32) * (63.0 / 255.0) + r_f[:, :, None]), 0, 63).astype(np.uint8)
    ms_F = (time.perf_counter() - t0) / n_it * 1000.0

    t0 = time.perf_counter()
    for k in range(n_it):
        sem = (coord16 + np.uint64(k * 7919)) & np.uint64(0xFFFF)
        h_c4 = formula.toroide_C4(sem, bits=16)
        r_c4 = (h_c4.astype(np.float32) / 65536.0) - np.float32(0.5)
        _ = np.clip(np.rint(c.astype(np.float32) * (63.0 / 255.0) + r_c4[:, :, None]), 0, 63).astype(np.uint8)
    ms_C4 = (time.perf_counter() - t0) / n_it * 1000.0

    err_bayer_med, err_bayer_p99 = evaluar_tramado(bayer_full)
    err_F_med, err_F_p99 = evaluar_tramado((formula.F_familia(coord16, c=1, bits=16).astype(np.float32) / 65536.0) - 0.5)
    err_C4_med, err_C4_p99 = evaluar_tramado((formula.toroide_C4(coord16, bits=16).astype(np.float32) / 65536.0) - 0.5)

    c2 = grabacion.cuadro("video", 123)
    t0 = time.perf_counter()
    for _ in range(100):
        _ = np.array_equal(c, c2)
    ms_eq_full = (time.perf_counter() - t0) / 100.0 * 1000.0

    sub1 = np.ascontiguousarray(c[::8, ::8, 0])
    sub2 = np.ascontiguousarray(c2[::8, ::8, 0])
    t0 = time.perf_counter()
    for _ in range(500):
        _ = np.array_equal(sub1, sub2)
    ms_eq_sub64 = (time.perf_counter() - t0) / 500.0 * 1000.0

    sub64_u64 = sub1.astype(np.uint64)
    t0 = time.perf_counter()
    for _ in range(100):
        _ = int(np.bitwise_xor.reduce(formula.toroide_C4(sub64_u64, bits=16).ravel()))
    ms_hash_c4_sub64 = (time.perf_counter() - t0) / 100.0 * 1000.0

    periodo = 1000.0 / 60.0
    return {
        "reversibilidad_16bit_errores": err_rev,
        "tramado_6bit_video_c120": {
            "bayer_4x4": {"ms_cuadro": round(ms_bayer, 3), "P_computo_W": round(p_nuc * min(1.0, ms_bayer / periodo), 3), "err_L_2x2_med": err_bayer_med, "err_L_2x2_p99": err_bayer_p99},
            "F_familia_16bit": {"ms_cuadro": round(ms_F, 3), "P_computo_W": round(p_nuc * min(1.0, ms_F / periodo), 3), "err_L_2x2_med": err_F_med, "err_L_2x2_p99": err_F_p99},
            "toroide_C4_16bit": {"ms_cuadro": round(ms_C4, 3), "P_computo_W": round(p_nuc * min(1.0, ms_C4 / periodo), 3), "err_L_2x2_med": err_C4_med, "err_L_2x2_p99": err_C4_p99},
        },
        "deteccion_cambio_misma_submuestra_1_64": {
            "array_equal_full_ms": round(ms_eq_full, 4),
            "array_equal_sub64_ms": round(ms_eq_sub64, 4),
            "toroide_C4_sub64_ms": round(ms_hash_c4_sub64, 4),
            "razon_tiempo_C4_sobre_array_equal_sub64": round(ms_hash_c4_sub64 / max(1e-6, ms_eq_sub64), 1),
        },
        "razon_tiempo_C4_sobre_bayer": round(ms_C4 / max(1e-6, ms_bayer), 2),
        "razon_err2x2_C4_sobre_bayer": round(err_C4_med / max(1e-6, err_bayer_med), 2),
        "aporta": "no",
    }


# ---------------------------------------------------------------------------
# Limites: sensibilidad a error de factor x2 (x0.5 y x2.0) en constantes no leidas
# ---------------------------------------------------------------------------
def correr_limites(const: dict) -> dict:
    base = comun.calcular_linea_base(const)
    escenarios_sens = []

    def evaluar_caso(nombre: str, overrides: dict) -> dict:
        c = dict(const)
        c.update(overrides)
        b_norm = float(c["brillo_actual"])
        p_luz = float(c["P_luz_max"]) * b_norm
        p_log = float(c["P_logica_max"])
        d = min(1.0, float(c["fraccion_dinamica_logica"]))
        p_enl = float(c["P_enlace_activo"])
        p_rep = float(c["P_enlace_reposo"])
        p_tot = p_luz + p_log + p_enl
        ahorro_drrs = p_log * d * (20.0 / 60.0)
        ahorro_psr = max(0.0, p_enl - p_rep)
        ahorro_cabl_juego = p_luz * 0.4934  # fraccion exacta medida en S2 (p99 juego)
        p_nuc = float(c["P_nucleo_ocupado"])
        umbral_alg_pct = 100.0 * (ahorro_drrs + ahorro_psr) / p_nuc
        return {
            "caso": nombre,
            "P_total_base_W": round(p_tot, 3),
            "pct_luz_en_base": round(100.0 * p_luz / p_tot, 1),
            "ahorro_DRRS_W": round(ahorro_drrs, 3),
            "ahorro_PSR_ideal_W": round(ahorro_psr, 3),
            "ahorro_CABL_juego_W": round(ahorro_cabl_juego, 3),
            "umbral_CPU_algoritmico_pct": round(umbral_alg_pct, 2),
            "luz_domina_sobre_DRRS_PSR": ahorro_cabl_juego > (ahorro_drrs + ahorro_psr),
        }

    escenarios_sens.append(evaluar_caso("nominal", {}))
    escenarios_sens.append(evaluar_caso("P_luz_max x0.5 (familia)", {"P_luz_max": const["P_luz_max"] * 0.5}))
    escenarios_sens.append(evaluar_caso("P_luz_max x2.0 (familia)", {"P_luz_max": const["P_luz_max"] * 2.0}))
    escenarios_sens.append(evaluar_caso("P_logica_max x2.0 (familia)", {"P_logica_max": const["P_logica_max"] * 2.0}))
    escenarios_sens.append(evaluar_caso("fraccion_dinamica_logica x2.0 (=1.0, suposicion)", {"fraccion_dinamica_logica": 1.0}))
    escenarios_sens.append(evaluar_caso("fraccion_dinamica_logica x0.5 (=0.25, suposicion)", {"fraccion_dinamica_logica": 0.25}))
    escenarios_sens.append(evaluar_caso("P_enlace_activo x2.0 (suposicion)", {"P_enlace_activo": const["P_enlace_activo"] * 2.0}))
    escenarios_sens.append(evaluar_caso("P_nucleo_ocupado x0.5 (=5 W, suposicion)", {"P_nucleo_ocupado": const["P_nucleo_ocupado"] * 0.5}))
    escenarios_sens.append(evaluar_caso("P_nucleo_ocupado x2.0 (=20 W, suposicion)", {"P_nucleo_ocupado": const["P_nucleo_ocupado"] * 2.0}))

    cr_sens = {
        "CR_250_L_negro_normal": round(903.3 / 250.0, 3),
        "CR_500_L_negro_normal": round(903.3 / 500.0, 3),
        "CR_1000_L_negro_normal": round(903.3 / 1000.0, 3),
    }

    return {
        "base_nominal_W": round(base["P_total_W"], 4),
        "tabla_sensibilidad": escenarios_sens,
        "contraste_sensibilidad": cr_sens,
    }


def correr_todos_candidatos(const: dict, ficha: dict) -> dict:
    return {
        "S1": correr_S1(const),
        "S2": correr_S2(const),
        "S3": correr_S3(const),
        "S4": correr_S4(const, ficha),
        "S5": correr_S5(const, ficha),
        "S6": correr_S6(const),
        "S7": correr_S7(const),
        "S8": correr_S8(const),
        "formula": correr_formula(const),
        "limites": correr_limites(const),
    }


def main():
    parser = argparse.ArgumentParser(description="Ejecuta candidatos a sorpresa de G-SORPRESA.")
    parser.add_argument("--solo", choices=["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "formula", "limites", "todos"], default="todos")
    args = parser.parse_args()

    const, _ = comun.cargar_constantes()
    ficha = comun.cargar_ficha()

    mapa = {
        "S1": lambda: correr_S1(const),
        "S2": lambda: correr_S2(const),
        "S3": lambda: correr_S3(const),
        "S4": lambda: correr_S4(const, ficha),
        "S5": lambda: correr_S5(const, ficha),
        "S6": lambda: correr_S6(const),
        "S7": lambda: correr_S7(const),
        "S8": lambda: correr_S8(const),
        "formula": lambda: correr_formula(const),
        "limites": lambda: correr_limites(const),
    }

    salida = correr_todos_candidatos(const, ficha) if args.solo == "todos" else mapa[args.solo]()
    print(json.dumps(salida, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
