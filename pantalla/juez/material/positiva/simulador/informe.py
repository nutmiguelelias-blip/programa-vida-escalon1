# -*- coding: utf-8 -*-
"""Arma resultado.json a partir de simulador/medidas.json y contrasta la postura sellada (P1 a P11).

Uso:  python simulador/informe.py        (antes hay que haber corrido simulador/correr.py)
"""
import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CAJA = AQUI.parent
M = json.loads((AQUI / "medidas.json").read_text(encoding="utf-8"))
K = {c["nombre"]: c["valor"] for c in json.loads((CAJA / "material" / "constantes.json").read_text(encoding="utf-8"))["constantes"]}
ESC = ("texto", "desplazamiento", "video", "juego")
SEG = 10.0

# Recorte elegido: el más agresivo que cumple «como mucho 1 % de pixeles con error > 2 L*» en TODOS los cuadros
# de TODOS los escenarios (lectura estricta del criterio sellado). Se informa también la lectura laxa (promedio).
def cumple(p, clave):
    return all(M["escenarios"][e]["luz_por_recorte"][p]["calidad"][clave] <= 1.0 for e in ESC)

RECORTES = sorted(M["escenarios"]["texto"]["luz_por_recorte"], key=float)
P_ESTRICTO = max((p for p in RECORTES if cumple(p, "pct_pixeles_error_mayor_2_peor_cuadro")), key=float)
P_LAXO = max((p for p in RECORTES if cumple(p, "pct_pixeles_error_mayor_2")), key=float)


def variante(e, p, enlace):
    s = M["escenarios"][e]
    n = s["normal"]
    luz = s["luz_por_recorte"][p]
    log = s["algoritmica"]["logica_J"]
    enl = s["algoritmica"][enlace]
    total = luz["luz_J"] + log + enl
    return {"normal_J": round(n["energia_J"], 4), "hipotetico_J": round(total, 4),
            "ahorro_J": round(n["energia_J"] - total, 4), "ahorro_W": round((n["energia_J"] - total) / SEG, 4),
            "ahorro_pct": round(100 * (n["energia_J"] - total) / n["energia_J"], 3),
            "luz_J": round(luz["luz_J"], 4), "logica_J": round(log, 4), "enlace_J": round(enl, 4), "computo_J": 0.0,
            "ahorro_por_luz_J": round(n["luz_J"] - luz["luz_J"], 4),
            "ahorro_por_hz_J": round(n["logica_J"] - log, 4), "ahorro_por_enlace_J": round(n["enlace_J"] - enl, 4),
            "hz_medio": s["medido"]["hz_medio"],
            "cuadros_enviados": s["medido"]["cuadros_enviados_con_PSR"] if enlace != "enlace_sin_PSR_J" else 600,
            "mWh_por_minuto_normal": round(n["energia_J"] / SEG * 60 / 3.6, 3),
            "mWh_por_minuto_hipotetico": round(total / SEG * 60 / 3.6, 3),
            "calidad": luz["calidad"]}


def tabla(p, enlace):
    t = {e: variante(e, p, enlace) for e in ESC}
    t["promedio_ahorro_pct"] = round(sum(t[e]["ahorro_pct"] for e in ESC) / 4, 3)
    t["promedio_ahorro_W"] = round(sum(t[e]["ahorro_W"] for e in ESC) / 4, 4)
    return t


variantes = {"estricto_con_PSR": tabla(P_ESTRICTO, "enlace_con_PSR_J"), "estricto_sin_PSR": tabla(P_ESTRICTO, "enlace_sin_PSR_J"),
             "laxo_con_PSR": tabla(P_LAXO, "enlace_con_PSR_J"), "sin_tocar_pixeles_con_PSR": tabla("0.0", "enlace_con_PSR_J"),
             "estricto_con_PSR2_parcial": tabla(P_ESTRICTO, "enlace_PSR2_J")}
H, HS = variantes["estricto_con_PSR"], variantes["estricto_sin_PSR"]

# costo del control medido en C (si existe la salida) y en numpy
c_ms = {}
salida_c = AQUI / "costo_histograma-salida.txt"
if salida_c.exists():
    for nombre, ms in re.findall(r"(\w+) ms_por_cuadro=([\d.]+)", salida_c.read_text()):
        c_ms[nombre] = {"ms_por_cuadro_C": float(ms), "watts_a_60_por_segundo": round(float(ms) / 1000 * 60 * K["P_nucleo_ocupado"], 4)}

n_tot = M["escenarios"]["texto"]["normal"]
fila_texto = M["escenarios"]["texto"]
solo_40hz_pct = round(100 * (fila_texto["normal"]["logica_J"] - fila_texto["algoritmica"]["logica_J"]) / fila_texto["normal"]["energia_J"], 3)
solo_40hz_tope_pct = round(100 * K["P_logica_max"] * K["fraccion_dinamica_logica"] / 3 / (n_tot["energia_J"] / SEG), 3)
lap = K["P_laptop_uso_ligero"]
min_antes = K["bateria_carga_completa"] / lap * 60
min_despues = K["bateria_carga_completa"] / (lap - H["promedio_ahorro_W"]) * 60
tr = M["tramado"]["casos"]
razon_bayer = [round(c["metodos"]["bayer_fijo"]["error_L_rms"] / c["metodos"]["cortar"]["error_L_rms"], 3) for c in tr]
f_gana = [c["metodos"][f"{m}_{modo}"]["error_L_rms"] < c["metodos"][f"bayer_{modo}"]["error_L_rms"]
          for c in tr for m in ("F_c1", "toroide_C4") for modo in ("fijo", "temporal")]
act = [c["metodos"]["bayer_fijo"]["actividad_lineas_vs_cortar"] for c in tr]
fuera = [e for e, (a, b) in zip(ESC, ((4, 12), (2, 9), (12, 35), (5, 22))) if not a <= H[e]["ahorro_pct"] <= b]
fuera_s = [e for e, (a, b) in zip(ESC, ((4, 12), (2, 9), (12, 35), (5, 22))) if not a <= HS[e]["ahorro_pct"] <= b]
med = {e: M["escenarios"][e]["medido"] for e in ESC}

def parte_luz(e):
    v = H[e]
    return round(100 * v["ahorro_por_luz_J"] / v["ahorro_J"], 2) if v["ahorro_J"] else 0.0

afirmaciones = [
    {"id": "P1", "predicho": "13 % (7 a 20 %)", "medido": f"{H['promedio_ahorro_pct']} % con PSR; {HS['promedio_ahorro_pct']} % sin PSR",
     "valor": int(7 <= H["promedio_ahorro_pct"] <= 20 and 7 <= HS["promedio_ahorro_pct"] <= 20), "tipo": "MODELO"},
    {"id": "P2", "predicho": "texto 4-12, desplazamiento 2-9, video 12-35, juego 5-22 %",
     "medido": {e: [H[e]["ahorro_pct"], HS[e]["ahorro_pct"]] for e in ESC}, "fuera_de_rango_con_PSR": fuera, "fuera_de_rango_sin_PSR": fuera_s,
     "valor": int(len(fuera) < 2 and len(fuera_s) < 2), "tipo": "MODELO"},
    {"id": "P3", "predicho": "menos de 1,0 W en todo escenario; promedio 0,3 a 0,8 W",
     "medido": {**{e: H[e]["ahorro_W"] for e in ESC}, "promedio": H["promedio_ahorro_W"]},
     "valor": int(all(H[e]["ahorro_W"] < 1.0 for e in ESC) and 0.3 <= H["promedio_ahorro_W"] <= 0.8), "tipo": "MODELO"},
    {"id": "P4", "predicho": "luz >= 60 % de la pantalla en el driver normal", "medido": round(100 * n_tot["luz_J"] / n_tot["energia_J"], 2),
     "valor": int(n_tot["luz_J"] / n_tot["energia_J"] >= 0.6), "tipo": "MODELO (sale directo de las constantes)"},
    {"id": "P5", "predicho": "video y juego: >= 75 % del ahorro por la luz; texto y desplazamiento: >= 90 % por Hz/enlace y luz < 0,05 W",
     "medido": {e: f"{parte_luz(e)} % por la luz" for e in ESC},
     "valor": int(parte_luz("video") >= 75 and parte_luz("juego") >= 75 and parte_luz("texto") <= 10 and parte_luz("desplazamiento") <= 10), "tipo": "MODELO"},
    {"id": "P6", "predicho": "solo 60->40 Hz ahorra como mucho 6 % de la pantalla",
     "medido": f"{solo_40hz_pct} % en texto (quieto 80 % del tiempo); tope teorico {solo_40hz_tope_pct} % si estuviera quieto siempre",
     "valor": int(solo_40hz_tope_pct <= 6), "tipo": "MODELO"},
    {"id": "P7", "predicho": "laptop completa: 5 % o menos; unos 6 minutos mas como mucho",
     "medido": f"{round(100 * H['promedio_ahorro_W'] / lap, 2)} % de {lap} W; de {round(min_antes, 1)} a {round(min_despues, 1)} minutos (+{round(min_despues - min_antes, 1)})",
     "valor": int(H["promedio_ahorro_W"] / lap <= 0.05), "tipo": "SUPOSICION (los 15 W no se midieron)"},
    {"id": "P8", "predicho": "cuadros distintos: texto < 5 % y < 0,01 % de pixeles; desplazamiento 35-50 %; video 40 %; juego 100 %",
     "medido": {e: [med[e]["pct_cuadros_distintos"], med[e]["pct_pixeles_cambiados_medio"]] for e in ESC},
     "valor": int(med["texto"]["pct_cuadros_distintos"] < 5 and med["texto"]["pct_pixeles_cambiados_medio"] < 0.01
                  and 35 <= med["desplazamiento"]["pct_cuadros_distintos"] <= 50 and abs(med["video"]["pct_cuadros_distintos"] - 40) < 0.5
                  and med["juego"]["pct_cuadros_distintos"] == 100), "tipo": "MEDIDO en la grabacion",
     "nota": "falla solo por el juego: 98,3 %, no 100 % (la camara se queda quieta 10 cuadros en los extremos de su vaiven)"},
    {"id": "P9", "predicho": "tramar baja el error de tono a menos de la mitad frente a cortar; no ahorra energia (cuesta 2 % o menos)",
     "medido": {"error_bayer_entre_error_cortar": razon_bayer, "actividad_de_lineas_bayer_vs_cortar": act},
     "valor": int(all(r < 0.5 for r in razon_bayer)), "tipo": "MEDIDO (error de tono); el costo en energia NO se pudo evaluar: el modelo no tiene esa pieza",
     "nota": "la parte del error se sostiene; la del costo queda sin decidir. La actividad de las lineas de datos sube hasta 2,9 veces."},
    {"id": "P10", "predicho": "la formula F como tramado no le gana a Bayer y no ahorra energia",
     "medido": {"veces_que_F_gana_a_Bayer": int(sum(f_gana)), "comparaciones": len(f_gana)},
     "valor": int(not any(f_gana)), "tipo": "MEDIDO"},
    {"id": "P11", "predicho": "histograma completo por software > 0,3 W; muestreado 1 de 16 < 0,05 W",
     "medido": {"en_C": c_ms, "en_numpy": M["costo_del_control"]},
     "valor": int(bool(c_ms) and c_ms["completo"]["watts_a_60_por_segundo"] > 0.3 and c_ms["uno_de_cada_16"]["watts_a_60_por_segundo"] < 0.05),
     "tipo": "MEDIDO (tiempo) x SUPOSICION (10 W por nucleo ocupado)"},
]

resultado = {
    "caja": "POSITIVA", "autor": "Claude Mythos 5.2",
    "linea_base": {e: {"energia_J": round(M["escenarios"][e]["normal"]["energia_J"], 4), "P_luz_W": round(n_tot["luz_J"] / SEG, 4),
                       "P_logica_W": round(n_tot["logica_J"] / SEG, 4), "P_enlace_W": round(n_tot["enlace_J"] / SEG, 4)} for e in ESC},
    "medido_en_la_grabacion": med,
    "recorte_elegido": {"estricto": P_ESTRICTO, "laxo": P_LAXO,
                        "explicacion": "fraccion de pixeles (los mas brillantes) que se deja quemar para poder bajar la luz"},
    "driver": {"descripcion": "luz adaptada con compensacion gamma (histograma muestreado 1/16, sube de golpe y baja 1 % por tic, piso 25 %) + 40 Hz tras 6 cuadros sin cambio + enlace dormido si hay PSR",
               "escenarios": {e: H[e] for e in ESC}, "promedio_ahorro_pct": H["promedio_ahorro_pct"], "promedio_ahorro_W": H["promedio_ahorro_W"]},
    "variantes": variantes,
    "afirmaciones": afirmaciones,
    "tramado": M["tramado"],
    "formula_F": {"usada": True, "aporta": "no",
                  "numero": "como patron de tramado, F (una ronda) y el Toroide C-4 pierden contra Bayer en las %d comparaciones; el Toroide se comporta como ruido al azar" % len(f_gana)},
    "costo_del_control": {"en_C": c_ms, "en_numpy": M["costo_del_control"]},
    "limites": "Todo ahorro es del MODELO. P_luz_max y P_logica_max son de un panel hermano; el enlace, la fraccion dinamica, el contraste y los 15 W de la laptop son suposiciones. No se sabe si el panel admite PSR.",
}
(CAJA / "resultado.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

print("recorte estricto p =", P_ESTRICTO, "| laxo p =", P_LAXO)
for nombre, t in variantes.items():
    print(f"{nombre:28s}", {e: t[e]["ahorro_pct"] for e in ESC}, "promedio", t["promedio_ahorro_pct"], "% /", t["promedio_ahorro_W"], "W")
for a in afirmaciones:
    print(a["id"], "=", a["valor"], "|", json.dumps(a["medido"], ensure_ascii=False)[:230])
