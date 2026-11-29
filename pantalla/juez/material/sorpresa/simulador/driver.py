# -*- coding: utf-8 -*-
"""Driver hipotetico de G-SORPRESA: control submuestreado 16x16 + LUT/DPST en hardware + DRRS selectivo + PSR condicional."""
import sys
sys.dont_write_bytecode = True

import argparse
from collections import deque
import json
import math
import time
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "material" / "grabacion"))

import grabacion  # noqa: E402
import comun  # noqa: E402


def _percentil_submuestra(cuadro: np.ndarray, percentil: float = 99.0, paso: int = 16) -> int:
    """Estima el percentil de max(R,G,B) en una submuestra espacial (1/256 pixeles con paso=16)."""
    sub = cuadro[::paso, ::paso]
    mx = np.maximum(np.maximum(sub[:, :, 0], sub[:, :, 1]), sub[:, :, 2])
    hist = np.bincount(mx.ravel(), minlength=256)
    cdf = np.cumsum(hist)
    objetivo = int(math.ceil((percentil / 100.0) * mx.size))
    return int(np.searchsorted(cdf, objetivo))


def simular_escenario(
    esc: str,
    const: dict,
    usar_psr: bool = True,
    k_psr: int = 4,
    percentil_cabl: float = 99.0,
    paso_submuestra: int = 16,
    cadencia_control_cabl: int = 2,
    permitir_40hz_video: bool = False,
    ejecutar_en_cpu_sw: bool = False,
    evaluar_calidad: bool = True,
    calidad_paso_cuadros: int = 1,
) -> dict:
    """Simula 10 s (600 cuadros de entrada a 60 Hz) del driver hipotetico sobre un escenario."""
    b_norm = float(const["brillo_actual"])
    cr = float(const["contraste"])
    gamma = float(const["gamma"])
    p_luz_max = float(const["P_luz_max"])
    p_log_max = float(const["P_logica_max"])
    d_din = float(const["fraccion_dinamica_logica"])
    p_enl_act = float(const["P_enlace_activo"])
    p_enl_rep = float(const["P_enlace_reposo"])
    p_nuc = float(const["P_nucleo_ocupado"])
    base = comun.calcular_linea_base(const)
    yn = np.float32(b_norm)
    lut_norm = comun.tabla_luz_canal(b_norm, cr, gamma)
    total_px = 768 * 1366

    prev_in = None
    b_curr = b_norm
    b_obj = b_norm
    lut_v_curr = np.arange(256, dtype=np.uint8)

    # Estado DRRS / PSR con cola VSync (garantiza 0 cuadros distintos perdidos)
    hz_curr = 60.0
    t_prox_scan = 0.0
    t_ultimo_cambio = -1.0
    t_cambio_anterior = -1.0
    en_psr = False
    racha_vblanks_igual = 0
    cola_present = deque()

    energia_luz_J = 0.0
    energia_log_J = 0.0
    energia_enl_J = 0.0
    tiempo_cpu_control_s = 0.0

    cuadros_enviados = 0
    vblanks_totales = 0
    vblanks_en_psr = 0
    vblanks_40hz = 0

    cuadros_distintos_entrada = 0
    id_cuadro_distinto = -1
    distintos_mostrados = set()
    retraso_max_ms = 0.0

    acc = comun.AcumuladorErrorL()
    ultimo_L_norm = None
    ultimo_L_norm_id = -1
    ultimo_b_eval = None
    ultimo_err_eval = None

    for i, c in grabacion.cuadros(esc):
        t_ini = i / 60.0
        t_fin = (i + 1) / 60.0

        cambio = (prev_in is None) or (not np.array_equal(c, prev_in))
        if cambio:
            cuadros_distintos_entrada += 1
            id_cuadro_distinto += 1
            t_cambio_anterior = t_ultimo_cambio
            t_ultimo_cambio = t_ini
            prev_in = c
            cola_present.append((id_cuadro_distinto, t_ini))

            # Paso de control ultraligero: estima percentil cada `cadencia_control_cabl` cuadros distintos
            # (siempre en el primer cuadro y cada N cambios -> ~30 Hz en contenido de 60 fps)
            t_cpu0 = time.perf_counter()
            if (cuadros_distintos_entrada == 1) or ((cuadros_distintos_entrada - 1) % cadencia_control_cabl == 0):
                p_val = _percentil_submuestra(c, percentil=percentil_cabl, paso=paso_submuestra)
                if p_val >= 254:
                    b_obj = b_norm
                else:
                    factor = (max(1, p_val) / 255.0) ** gamma
                    b_obj = max(0.05 * b_norm, min(b_norm, b_norm * factor))

            # Suavizado temporal asimetrico: subida rapida en cortes fuertes (>20%), suave en bajada
            if b_obj >= b_curr:
                if b_obj > b_curr * 1.20:
                    b_curr = b_obj
                else:
                    b_curr = b_curr + 0.50 * (b_obj - b_curr)
            else:
                b_curr = b_curr + 0.25 * (b_obj - b_curr)

            if abs(b_curr - b_norm) < 1e-6:
                b_curr = b_norm
                lut_v_curr = np.arange(256, dtype=np.uint8)
            else:
                lut_v_curr = comun.compensar_lut_gamma(b_norm, b_curr, gamma)

            if ejecutar_en_cpu_sw and (abs(b_curr - b_norm) > 1e-6):
                # Variante de control: ejecutar el remapeo pixel a pixel en CPU cuando CABL esta activo
                _ = lut_v_curr[c]
            tiempo_cpu_control_s += (time.perf_counter() - t_cpu0)

        # Evaluar calidad L* de este cuadro (100% de pixeles)
        if evaluar_calidad and (i % calidad_paso_cuadros == 0):
            if abs(b_curr - b_norm) < 1e-9:
                acc.agregar(np.zeros((1,), dtype=np.float32), peso_repeticiones=total_px)
            else:
                if (ultimo_L_norm_id == id_cuadro_distinto) and (ultimo_b_eval == b_curr) and (ultimo_err_eval is not None):
                    acc.agregar(ultimo_err_eval)
                else:
                    if ultimo_L_norm_id != id_cuadro_distinto:
                        ultimo_L_norm = comun.y_a_Lstar(comun.luminancia_cuadro(c, lut_norm) / yn)
                        ultimo_L_norm_id = id_cuadro_distinto
                    lut_hip = comun.tabla_luz_canal(b_curr, cr, gamma)[lut_v_curr]
                    L_hip = comun.y_a_Lstar(comun.luminancia_cuadro(c, lut_hip) / yn)
                    err = np.abs(ultimo_L_norm - L_hip)
                    ultimo_b_eval = b_curr
                    ultimo_err_eval = err
                    acc.agregar(err)

        # Simular los vblanks del panel que ocurren dentro de [t_ini, t_fin)
        while t_prox_scan < t_fin - 1e-9:
            vblanks_totales += 1
            nuevo_para_panel = False
            if cola_present and cola_present[0][1] <= t_prox_scan + 1e-9:
                fid, t_llegada = cola_present.popleft()
                nuevo_para_panel = True
                distintos_mostrados.add(fid)
                retraso_ms = max(0.0, (t_prox_scan - t_llegada) * 1000.0)
                if retraso_ms > retraso_max_ms:
                    retraso_max_ms = retraso_ms

            # Regla DRRS 60 <-> 40 Hz:
            # - Si hay cola pendiente o movimiento rapido (2 cambios en <=0.10 s), sube inmediatamente a 60 Hz.
            # - Baja a 40 Hz tras >= 0.20 s sin nuevos cuadros (y se mantiene a 40 Hz ante parpadeos lentos > 0.10 s).
            dt_entre_cambios = (t_ultimo_cambio - t_cambio_anterior) if t_cambio_anterior >= 0 else 999.0
            tiempo_quieto = t_prox_scan - t_ultimo_cambio
            if len(cola_present) > 0:
                hz_curr = 60.0
            elif nuevo_para_panel:
                if dt_entre_cambios <= 0.10:
                    if permitir_40hz_video and dt_entre_cambios >= 0.030:
                        hz_curr = 40.0
                    else:
                        hz_curr = 60.0
            else:
                if tiempo_quieto >= 0.20:
                    hz_curr = 40.0

            if hz_curr == 40.0:
                vblanks_40hz += 1

            # Regla PSR1 condicional (histeresis de k_psr vblanks sin cambios)
            if usar_psr:
                if nuevo_para_panel:
                    en_psr = False
                    racha_vblanks_igual = 0
                    cuadros_enviados += 1
                else:
                    racha_vblanks_igual += 1
                    if racha_vblanks_igual >= k_psr:
                        en_psr = True
                        vblanks_en_psr += 1
                    else:
                        cuadros_enviados += 1
            else:
                en_psr = False
                cuadros_enviados += 1

            dt_vblank = 1.0 / hz_curr
            dt_efectivo = min(dt_vblank, max(0.0, 10.0 - t_prox_scan))
            p_luz_inst = p_luz_max * b_curr
            p_log_inst = p_log_max * ((1.0 - d_din) + d_din * (hz_curr / 60.0))
            p_enl_inst = p_enl_rep if en_psr else p_enl_act

            energia_luz_J += p_luz_inst * dt_efectivo
            energia_log_J += p_log_inst * dt_efectivo
            energia_enl_J += p_enl_inst * dt_efectivo

            t_prox_scan += dt_vblank

    energia_comp_J = p_nuc * min(10.0, tiempo_cpu_control_s)
    hipotetico_J = energia_luz_J + energia_log_J + energia_enl_J + energia_comp_J
    normal_J = base["energia_J"]
    ahorro_pct = 100.0 * (normal_J - hipotetico_J) / normal_J
    hz_medio = vblanks_totales / 10.0

    muestra_txt = (
        "100% de los 600 cuadros y 100% de los pixeles (629,452,800 pixeles/escenario)"
        if calidad_paso_cuadros == 1
        else f"1 de cada {calidad_paso_cuadros} cuadros ({600 // calidad_paso_cuadros} cuadros), 100% de los pixeles"
    )
    cal = acc.resumen()
    cal["muestra"] = muestra_txt

    return {
        "normal_J": round(normal_J, 4),
        "hipotetico_J": round(hipotetico_J, 4),
        "ahorro_pct": round(ahorro_pct, 2),
        "luz_J": round(energia_luz_J, 4),
        "logica_J": round(energia_log_J, 4),
        "enlace_J": round(energia_enl_J, 4),
        "computo_J": round(energia_comp_J, 4),
        "hz_medio": round(hz_medio, 2),
        "cuadros_enviados": int(cuadros_enviados),
        "calidad": cal,
        "diagnostico": {
            "cuadros_distintos_entrada": cuadros_distintos_entrada,
            "cuadros_distintos_mostrados": len(distintos_mostrados),
            "cuadros_perdidos": cuadros_distintos_entrada - len(distintos_mostrados),
            "retraso_max_ms": round(retraso_max_ms, 2),
            "vblanks_totales": vblanks_totales,
            "vblanks_40hz": vblanks_40hz,
            "vblanks_en_psr": vblanks_en_psr,
            "tiempo_cpu_control_ms_en_10s": round(tiempo_cpu_control_s * 1000.0, 2),
            "mWh_por_min_normal": round(normal_J / 10.0 * (1000.0 / 60.0), 3),
            "mWh_por_min_hipotetico": round(hipotetico_J / 10.0 * (1000.0 / 60.0), 3),
        },
    }


def correr_todos(const: dict, usar_psr: bool = True, permitir_40hz_video: bool = False, ejecutar_en_cpu_sw: bool = False, calidad_paso: int = 1) -> dict:
    salida = {}
    for esc in grabacion.ESCENARIOS:
        salida[esc] = simular_escenario(
            esc,
            const,
            usar_psr=usar_psr,
            permitir_40hz_video=permitir_40hz_video,
            ejecutar_en_cpu_sw=ejecutar_en_cpu_sw,
            calidad_paso_cuadros=calidad_paso,
        )
    return salida


def main():
    parser = argparse.ArgumentParser(description="Simulador del driver hipotetico G-SORPRESA.")
    parser.add_argument("--sin-psr", action="store_true", help="Desactiva PSR (panel sin soporte PSR).")
    parser.add_argument("--video-40hz", action="store_true", help="Permite 40 Hz en video 24 fps (con mas judder).")
    parser.add_argument("--sw-cpu", action="store_true", help="Ejecuta el remapeo por pixel en CPU en vez de LUT en hardware.")
    parser.add_argument("--paso-calidad", type=int, default=1, help="Evaluar calidad cada N cuadros (1 = 100% de cuadros).")
    args = parser.parse_args()

    const, _ = comun.cargar_constantes()
    res = correr_todos(
        const,
        usar_psr=not args.sin_psr,
        permitir_40hz_video=args.video_40hz,
        ejecutar_en_cpu_sw=args.sw_cpu,
        calidad_paso=args.paso_calidad,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
