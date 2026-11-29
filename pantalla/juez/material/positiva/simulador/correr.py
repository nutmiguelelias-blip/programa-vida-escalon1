# -*- coding: utf-8 -*-
"""Simulador de la hipótesis positiva: imagen -> driver -> panel, con un modelo de energía.

Uso:  python simulador/correr.py          (regenera todos los números y escribe simulador/medidas.json)

No toca el equipo: solo lee la grabación sintética y hace cuentas.

Driver normal (N):     60 Hz fijos, luz fija, se envía cada cuadro completo.
Driver hipotético (H): tres piezas que se pueden medir por separado
  1. LUZ (parte logarítmica): mira qué tan brillante es lo más brillante del cuadro, baja la luz de fondo
     hasta ahí y sube los pixeles con la curva gamma para que el ojo reciba la misma luz.
  2. HZ (parte algorítmica): si la imagen lleva 6 cuadros sin cambiar (0,1 s), el panel barre a 40 Hz.
  3. ENLACE (parte algorítmica): si el panel admite auto-refresco (PSR), el cable de video duerme mientras
     la imagen está quieta. No se sabe si este panel lo admite: se reporta con y sin.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
CAJA = AQUI.parent
sys.path.insert(0, str(CAJA / "material" / "grabacion"))
sys.path.insert(0, str(CAJA / "material" / "herramientas"))
sys.dont_write_bytecode = True
import grabacion  # noqa: E402
import formula    # noqa: E402

K = {c["nombre"]: c["valor"] for c in json.loads((CAJA / "material" / "constantes.json").read_text(encoding="utf-8"))["constantes"]}
GAMMA, CR, B0 = K["gamma"], K["contraste"], K["brillo_actual"]
P_LUZ, P_LOG, D_DIN = K["P_luz_max"], K["P_logica_max"], K["fraccion_dinamica_logica"]
P_ENL, P_ENL_REPOSO = K["P_enlace_activo"], K["P_enlace_reposo"]
DT = 1.0 / grabacion.HZ
PESOS = np.array([0.2126, 0.7152, 0.0722])

V = np.arange(256) / 255.0
PURO = V ** GAMMA                                   # luz relativa de un valor, sin fuga
LIN = 1.0 / CR + (1.0 - 1.0 / CR) * PURO            # con la luz que se cuela en negro (contraste)

RECORTES = (0.0, 0.001, 0.005, 0.01, 0.02)          # fracción de pixeles que se permite «quemar» (p)
PISO_LUZ = 0.25                                     # la luz no baja de 25 % de su nivel normal (suposición prudente)
BAJADA_POR_TIC = 0.01                               # la luz sube de golpe pero baja despacio, para que no «respire»
QUIETO_TRAS = 6                                     # cuadros sin cambio para declarar «imagen quieta»


def lstar(r):
    """Luminosidad percibida CIE 1976 (0 a 100) a partir de la luz relativa al blanco."""
    return np.where(r > 0.008856, 116.0 * np.cbrt(r) - 16.0, 903.3 * r)


def lum(muestra, tabla=LIN):
    """Luminancia relativa de una muestra de pixeles (alto×ancho×3, uint8)."""
    return tabla[muestra] @ PESOS


def simular(escenario: str) -> dict:
    n = grabacion.N
    cambio = np.zeros(n, dtype=bool)
    frac_pix = np.zeros(n)
    frac_filas = np.zeros(n)
    quieto = np.zeros(n, dtype=bool)
    luz = {p: np.zeros(n) for p in RECORTES}                       # nivel de luz relativo al normal (1 = igual)
    calidad = {p: {"suma": 0.0, "p99": [], "max": 0.0, "mayor2": 0.0, "peor_cuadro_mayor2": 0.0} for p in RECORTES}
    s_prev = {p: 1.0 for p in RECORTES}
    previo, sin_cambio, t_control, n_control = None, 0, 0.0, 0

    for i, c in grabacion.cuadros(escenario):
        # --- pixelaje: ¿qué cambió de verdad? (el sistema ya lo sabe; aquí se mide comparando) ---
        if previo is None:
            cambio[i], frac_pix[i], frac_filas[i] = True, 1.0, 1.0
        else:
            dif = (c != previo).any(axis=2)
            cambio[i] = bool(dif.any())
            frac_pix[i] = dif.mean()
            frac_filas[i] = dif.any(axis=1).mean()
        sin_cambio = 0 if cambio[i] else sin_cambio + 1
        quieto[i] = sin_cambio >= QUIETO_TRAS
        previo = c

        # --- control de la luz: histograma sobre 1 de cada 16 pixeles (rejilla 2::4) ---
        t0 = time.perf_counter()
        m4 = c[2::4, 2::4]
        ctrl = np.maximum(np.maximum(m4[:, :, 0], m4[:, :, 1]), m4[:, :, 2])     # canal más brillante de cada pixel
        cola = np.cumsum(np.bincount(ctrl.ravel(), minlength=256)[::-1])[::-1]     # cola[v] = pixeles con valor >= v
        t_control += time.perf_counter() - t0
        n_control += 1
        total = ctrl.size

        # --- calidad: se mide en OTRA rejilla (0::4), distinta de la que usa el control ---
        muestra = c[::4, ::4]
        l_normal = lstar(lum(muestra))                             # lo que mostraría el driver normal
        for p in RECORTES:
            sobre = np.append(cola[1:], 0)                         # sobre[v] = pixeles con valor > v
            umbral = int(np.argmax(sobre <= p * total))            # el valor más bajo que deja «quemar» solo p
            umbral = max(umbral, 1)
            objetivo = max(PISO_LUZ, PURO[umbral])
            s = objetivo if objetivo >= s_prev[p] else max(objetivo, s_prev[p] - BAJADA_POR_TIC)
            s_prev[p] = s
            luz[p][i] = s
            ganancia = (1.0 / s) ** (1.0 / GAMMA)                  # cuánto se suben los valores de los pixeles
            tabla = np.minimum(255, np.rint(np.arange(256) * ganancia)).astype(np.uint8)
            l_hip = lstar(s * lum(tabla[muestra]))
            err = np.abs(l_hip - l_normal)
            q = calidad[p]
            q["suma"] += err.mean()
            q["p99"].append(np.percentile(err, 99))
            q["max"] = max(q["max"], float(err.max()))
            m2 = float((err > 2.0).mean())
            q["mayor2"] += m2
            q["peor_cuadro_mayor2"] = max(q["peor_cuadro_mayor2"], m2)

    # --- energía (joules en los 10 s) ---
    hz = np.where(quieto, K["hz_bajo"], K["hz_normal"]).astype(float)
    e_log_n = P_LOG * n * DT
    e_log_h = float((P_LOG * ((1 - D_DIN) + D_DIN * hz / 60.0)).sum() * DT)
    e_enl_n = P_ENL * n * DT
    e_enl_psr = float(np.where(quieto, P_ENL_REPOSO, P_ENL).sum() * DT)
    # PSR2 (envío parcial): además, cuando sí hay cuadro, el enlace trabaja en proporción a las filas que cambiaron
    e_enl_psr2 = float(np.where(quieto, P_ENL_REPOSO, P_ENL_REPOSO + (P_ENL - P_ENL_REPOSO) * frac_filas).sum() * DT)
    e_luz_n = P_LUZ * B0 * n * DT
    salida = {
        "escenario": escenario, "cuadros": n,
        "medido": {"cuadros_distintos_al_anterior": int(cambio[1:].sum()), "de": n - 1,
                   "pct_cuadros_distintos": round(100 * cambio[1:].mean(), 3),
                   "pct_pixeles_cambiados_medio": round(100 * frac_pix[1:].mean(), 5),
                   "pct_filas_cambiadas_medio": round(100 * frac_filas[1:].mean(), 4),
                   "pct_tiempo_quieto": round(100 * quieto.mean(), 3),
                   "despertares": int((quieto[:-1] & ~quieto[1:]).sum()),
                   "hz_medio": round(float(hz.mean()), 3),
                   "cuadros_enviados_con_PSR": int((~quieto).sum())},
        "normal": {"luz_J": e_luz_n, "logica_J": e_log_n, "enlace_J": e_enl_n, "energia_J": e_luz_n + e_log_n + e_enl_n},
        "algoritmica": {"logica_J": e_log_h, "enlace_sin_PSR_J": e_enl_n, "enlace_con_PSR_J": e_enl_psr, "enlace_PSR2_J": e_enl_psr2},
        "luz_por_recorte": {},
        "control_ms_por_cuadro_numpy": round(1000 * t_control / n_control, 4),
    }
    for p in RECORTES:
        q = calidad[p]
        salida["luz_por_recorte"][str(p)] = {
            "luz_J": float((P_LUZ * B0 * luz[p]).sum() * DT), "luz_media_relativa": round(float(luz[p].mean()), 5),
            "calidad": {"error_L_medio": round(q["suma"] / n, 4), "error_L_p99": round(float(np.mean(q["p99"])), 4),
                        "error_L_p99_peor_cuadro": round(float(np.max(q["p99"])), 4), "error_L_max": round(q["max"], 4),
                        "pct_pixeles_error_mayor_2": round(100 * q["mayor2"] / n, 4),
                        "pct_pixeles_error_mayor_2_peor_cuadro": round(100 * q["peor_cuadro_mayor2"], 4),
                        "muestra": "1 de cada 16 pixeles (rejilla 0::4), los 600 cuadros"}}
    return salida


# ------------------------------------------------------------------------------------------------
# Estudio de tramado: el panel es de 6 bits (64 niveles). ¿Cuánto tono se pierde y cuánto se recupera?
# ------------------------------------------------------------------------------------------------
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
LIN6 = 1.0 / CR + (1.0 - 1.0 / CR) * (np.arange(64) / 63.0) ** GAMMA


def bloques(a):
    """Promedio en bloques de 4×4: imita que el ojo, a distancia normal, mezcla pixeles vecinos."""
    h, w = a.shape[0] // 4 * 4, a.shape[1] // 4 * 4
    return a[:h, :w].reshape(h // 4, 4, w // 4, 4).mean(axis=(1, 3))


def umbrales(metodo: str, alto: int, ancho: int, t: int = 0) -> np.ndarray:
    y, x = np.mgrid[0:alto, 0:ancho]
    if metodo == "bayer":                                # con t distinto, el patrón se corre un paso por cuadro (FRC)
        return (BAYER4[y % 4, x % 4] + t / 4.0) % 1.0
    if metodo == "azar":
        return np.random.Generator(np.random.PCG64(7 + t)).random((alto, ancho))
    indice = (y * ancho + x + 40503 * t) & 0xFFFF
    if metodo == "F_c1":                                 # una ronda de la fórmula F, c = 1, 16 bits
        return formula.F_familia(indice, c=1, bits=16) / 65536.0
    if metodo == "toroide_C4":                           # las cuatro rondas del Toroide C-4
        return formula.toroide_C4(indice, bits=16) / 65536.0
    raise ValueError(metodo)


def a_6_bits(img: np.ndarray, metodo: str, t: int = 0) -> np.ndarray:
    exacto = img.astype(np.float64) * 63.0 / 255.0
    if metodo == "cortar":
        return (img >> 2).astype(np.uint8)
    if metodo == "redondear":
        return np.rint(exacto).astype(np.uint8)
    u = umbrales(metodo, img.shape[0], img.shape[1], t)[:, :, None]
    return np.minimum(63, np.floor(exacto + u)).astype(np.uint8)


def estudio_tramado() -> dict:
    casos = (("texto", 0), ("video", 60), ("video", 400), ("juego", 100), ("juego", 300))
    simples = ("cortar", "redondear")
    patrones = ("bayer", "azar", "F_c1", "toroide_C4")
    # «fijo» = el mismo patrón en los 4 cuadros; «temporal» = el patrón cambia en cada cuadro
    metodos = [(m, m, (0, 0, 0, 0)) for m in simples] + [(f"{m}_{modo}", m, ts) for m in patrones
                                                         for modo, ts in (("fijo", (0, 0, 0, 0)), ("temporal", (0, 1, 2, 3)))]
    filas = []
    for escenario, i in casos:
        img = grabacion.cuadro(escenario, i)
        ideal = lstar(bloques(LIN[img] @ PESOS))
        fila = {"escenario": escenario, "cuadro": i, "metodos": {}}
        base_actividad = None
        for nombre, m, ts in metodos:
            cuadros6 = [a_6_bits(img, m, t) for t in ts]                # 4 cuadros seguidos de la misma imagen
            vista = np.mean([bloques(LIN6[q] @ PESOS) for q in cuadros6], axis=0)   # el ojo promedia en espacio y tiempo
            err = np.abs(lstar(vista) - ideal)
            q0 = cuadros6[0].astype(np.int16)
            actividad = float(np.abs(np.diff(q0, axis=0)).mean())       # saltos de nivel entre filas (trabajo de las líneas de datos)
            base_actividad = base_actividad or actividad or 1e-9
            fila["metodos"][nombre] = {"error_L_rms": round(float(np.sqrt((err ** 2).mean())), 4),
                                  "error_L_p99": round(float(np.percentile(err, 99)), 4),
                                  "actividad_lineas_vs_cortar": round(actividad / base_actividad, 3)}
        filas.append(fila)

    # ¿Atenuar y compensar ayuda a los tonos en una escena oscura? (misma escena, 6 bits, con y sin compensación)
    img = grabacion.cuadro("video", 60)
    tope = int(img.max())
    s = max(PISO_LUZ, PURO[tope])
    ganancia = (1.0 / s) ** (1.0 / GAMMA)
    comp = {}
    for nombre, factor, luz in (("sin_compensar", 1.0, 1.0), ("atenuar_y_compensar", ganancia, s)):
        subido = np.minimum(255.0, img.astype(np.float64) * factor)
        ideal = lstar(luz * bloques((1.0 / CR + (1.0 - 1.0 / CR) * (subido / 255.0) ** GAMMA) @ PESOS))   # sin cuantizar
        exacto = subido * 63.0 / 255.0
        for m in ("redondear", "bayer"):
            if m == "redondear":
                q = np.rint(exacto).astype(np.uint8)
            else:
                q = np.minimum(63, np.floor(exacto + umbrales("bayer", img.shape[0], img.shape[1])[:, :, None])).astype(np.uint8)
            err = np.abs(lstar(luz * bloques(LIN6[q] @ PESOS)) - ideal)
            comp[f"{nombre}_{m}"] = {"error_L_rms": round(float(np.sqrt((err ** 2).mean())), 4), "luz_relativa": round(float(luz), 4)}
    return {"vista": "promedio en bloques de 4x4 pixeles y 4 cuadros", "casos": filas, "escena_oscura_video_60": comp}


def costo_del_control() -> dict:
    """¿Cuánto cuesta calcular el histograma en el procesador? Medido con numpy (un programa en C sería más rápido)."""
    c = grabacion.cuadro("juego", 100)
    tiempos = {}
    for nombre, vista in (("completo", c), ("uno_de_cada_16", c[2::4, 2::4])):
        t0 = time.perf_counter()
        for _ in range(60):
            np.bincount(np.maximum(np.maximum(vista[:, :, 0], vista[:, :, 1]), vista[:, :, 2]).ravel(), minlength=256)
        ms = 1000 * (time.perf_counter() - t0) / 60
        tiempos[nombre] = {"ms_por_cuadro_numpy": round(ms, 4),
                           "watts_a_60_por_segundo": round(ms / 1000 * 60 * K["P_nucleo_ocupado"], 4)}
    return tiempos


def main() -> None:
    t0 = time.time()
    medidas = {"constantes_usadas": {k: K[k] for k in ("gamma", "contraste", "brillo_actual", "P_luz_max", "P_logica_max",
                                                        "fraccion_dinamica_logica", "P_enlace_activo", "P_enlace_reposo",
                                                        "hz_normal", "hz_bajo", "P_nucleo_ocupado")},
               "parametros_del_driver": {"recortes": RECORTES, "piso_luz": PISO_LUZ, "bajada_por_tic": BAJADA_POR_TIC, "quieto_tras": QUIETO_TRAS},
               "escenarios": {}}
    for e in grabacion.ESCENARIOS:
        medidas["escenarios"][e] = simular(e)
        m = medidas["escenarios"][e]
        print(f"{e:15s} normal {m['normal']['energia_J']:.2f} J | cuadros distintos {m['medido']['pct_cuadros_distintos']} % | "
              f"quieto {m['medido']['pct_tiempo_quieto']} % | Hz medio {m['medido']['hz_medio']}", flush=True)
    medidas["tramado"] = estudio_tramado()
    medidas["costo_del_control"] = costo_del_control()
    medidas["segundos_de_corrida"] = round(time.time() - t0, 1)
    (AQUI / "medidas.json").write_text(json.dumps(medidas, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("escrito simulador/medidas.json en", medidas["segundos_de_corrida"], "s")


if __name__ == "__main__":
    main()
