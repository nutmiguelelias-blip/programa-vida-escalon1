# -*- coding: utf-8 -*-
"""Auditoría del juez: vuelvo a calcular los números de su herramienta con un programa escrito aparte.

No importo nada de su código. Reconstruyo su driver a partir de lo que DICE que hace (LEEME.md y DICTAMEN.md):
  - luz: percentil 99 del canal más brillante de TODO el cuadro; la luz baja hasta la luminancia de ese valor
         (ya pasado a 6 bits), con piso 0,25; sube de golpe y baja 0,01 por cuadro;
  - pixeles: se compensan invirtiendo la ecuación completa (incluida la fuga de negro) y se redondean a 6 bits;
  - Hz: solo en el escenario «texto» pasa a 40 Hz tras 0,2 s; en los demás, 60 Hz;
  - PSR apagado; cómputo: 0,05 ms de procesador por cada actualización del control.
La energía sale de las fórmulas de modelo-base.md y la calidad se mide con decimales, sin tablas, en todos los pixeles.

Uso:  python auditar_juez.py           (compara contra ../juez/resultado.json)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
COPIA = AQUI.parent / "juez"                 # en el repo, la caja del juez está al lado
sys.path.insert(0, str(COPIA / "material" / "grabacion"))
sys.dont_write_bytecode = True
import grabacion                      # noqa: E402  (la grabación original, no la copia retocada del juez)
import modelo_independiente as mi     # noqa: E402

K = mi.cargar_constantes(COPIA / "material" / "constantes.json")
CR, GAMMA, B0 = K["contraste"], K["gamma"], K["brillo_actual"]
MS_CONTROL = 0.05                     # supuesto del juez: milisegundos de procesador por actualización
PASO = {"texto": 1, "desplazamiento": 1, "video": 5, "juego": 5}      # cada cuántos cuadros mido la calidad completa


def luz_canal_6bits(v):
    """Luz relativa de un canal cuando el panel de 6 bits muestra el valor v (0..255), redondeando al nivel más cercano."""
    q = np.rint(np.asarray(v, dtype=np.float64) * 63.0 / 255.0)
    return 1.0 / CR + (1.0 - 1.0 / CR) * np.power(q / 63.0, GAMMA)


def luminancia(canales):
    return 0.2126 * canales[..., 0] + 0.7152 * canales[..., 1] + 0.0722 * canales[..., 2]


def lstar(r):
    return np.where(r > 0.008856, 116.0 * np.cbrt(r) - 16.0, 903.3 * r)


def mostrado_por_H(img, s):
    """Luz por canal que muestra el driver hipotético con la luz de fondo en s (relativa a la normal)."""
    deseada = luz_canal_6bits(img)                                   # la que mostraría el driver normal
    x = np.clip((deseada / s - 1.0 / CR) / (1.0 - 1.0 / CR), 0.0, 1.0) ** (1.0 / GAMMA)
    q = np.clip(np.rint(x * 63.0), 0, 63)
    return s * (1.0 / CR + (1.0 - 1.0 / CR) * np.power(q / 63.0, GAMMA))


def auditar(escenario: str) -> dict:
    n = grabacion.N
    # --- 1) decisiones del driver, cuadro por cuadro ---
    s_por_cuadro = np.ones(n)
    distinto = np.zeros(n, dtype=bool)
    previo, s, objetivo = None, 1.0, 1.0
    for i, c in grabacion.cuadros(escenario):
        distinto[i] = previo is None or not np.array_equal(c, previo)
        if distinto[i]:
            mx = np.sort(c.max(axis=2).ravel())
            tope = int(mx[math.ceil(0.99 * mx.size) - 1])            # percentil 99 por «rango más cercano»
            objetivo = max(0.25, float(luz_canal_6bits(tope)))
        s = objetivo if objetivo >= s else max(objetivo, s - 0.01)
        s_por_cuadro[i] = s
        previo = c

    # --- 2) cronología en tics de 1/120 s: ¿qué cuadro está en el panel en cada tic? ---
    tics = 2 * n
    en_panel = np.zeros(tics, dtype=int)          # índice del cuadro de entrada que se ve en ese tic
    hz = np.zeros(tics)
    siguiente, visible, frecuencia, barridos = 0, 0, 60.0, 0
    for t in range(tics):
        if t == siguiente:
            visible = t // 2
            barridos += 1
            frecuencia = 40.0 if (escenario == "texto" and t >= 24) else 60.0
            siguiente = t + (3 if frecuencia == 40.0 else 2)
        en_panel[t], hz[t] = visible, frecuencia
    luz_tic = s_por_cuadro[en_panel]

    # --- 3) energía con las fórmulas del modelo base ---
    en = mi.energia(K, luz_tic, hz, np.full(tics, K["P_enlace_activo"]), hz_tic=120)
    controles = 0
    for i in range(n):
        antes = s_por_cuadro[i - 1] if i else 1.0
        controles += int(s_por_cuadro[i] != 1.0 or antes != 1.0 or (distinto[i] and escenario == "texto"))
    computo_J = K["P_nucleo_ocupado"] * min(1.0, controles * MS_CONTROL / 1000.0 / 10.0) * 10.0
    normal_J = mi.energia_normal(K)["energia_J"]
    hip_J = en["energia_J"] + computo_J

    # --- 4) calidad: lo que mostraría N con el cuadro actual contra lo que H tiene en el panel en ese tic ---
    suma, n_tics, peor, mayor2, peor_m2 = 0.0, 0, 0.0, 0.0, 0.0
    cache = {}
    for t in range(0, tics, PASO[escenario]):
        i, j = t // 2, int(en_panel[t])
        sj = float(s_por_cuadro[j])
        mismo = j == i or not distinto[j + 1:i + 1].any()            # el cuadro en el panel es igual al actual
        if mismo and sj == 1.0:
            m, m2, mx = 0.0, 0.0, 0.0
        else:
            clave = (j if not mismo else -1, i, sj)
            if clave not in cache:
                actual = grabacion.cuadro(escenario, i).astype(np.float64)
                panel = actual if mismo else grabacion.cuadro(escenario, j).astype(np.float64)
                err = np.abs(lstar(luminancia(luz_canal_6bits(actual))) - lstar(luminancia(mostrado_por_H(panel, sj))))
                cache = {clave: (float(err.mean()), float((err > 2.0).mean()), float(err.max()))}
            m, m2, mx = cache[clave]
        suma += m
        mayor2 += m2
        peor, peor_m2 = max(peor, mx), max(peor_m2, m2)
        n_tics += 1

    # --- 5) ¿se perdió algún cuadro distinto? ¿cuánto se retrasó el que más? ---
    tanda = np.cumsum(distinto) - 1                       # número de «imagen distinta» al que pertenece cada cuadro
    vistas, retraso_max = set(), 0.0
    for t in range(tics):
        if t == 0 or en_panel[t] != en_panel[t - 1]:      # en este tic el panel estrenó un cuadro
            k_img = int(tanda[en_panel[t]])
            if k_img not in vistas:
                inicio = int(np.flatnonzero(tanda == k_img)[0])
                retraso_max = max(retraso_max, (t - 2 * inicio) * 1000.0 / 120.0)
                vistas.add(k_img)
    perdidos = int(distinto.sum()) - len(vistas)
    return {"retraso_max_ms": retraso_max,"normal_J": normal_J, "hipotetico_J": hip_J, "ahorro_W": (normal_J - hip_J) / 10.0,
            "ahorro_pct": 100.0 * (normal_J - hip_J) / normal_J, "luz_J": en["luz_J"], "logica_J": en["logica_J"],
            "enlace_J": en["enlace_J"], "computo_J": computo_J, "hz_medio": float(hz.mean()), "barridos": barridos,
            "cuadros_distintos_entrada": int(distinto.sum()), "cuadros_perdidos": perdidos,
            "calidad": {"error_L_medio": suma / n_tics, "error_L_max": peor, "pct_pixeles_error_mayor_2": 100.0 * mayor2 / n_tics,
                        "peor_instante_pct_mayor_2": 100.0 * peor_m2,
                        "muestra": f"todos los pixeles; 1 de cada {PASO[escenario]} tics de 1/120 s"}}


def main() -> None:
    juez = json.loads((COPIA / "resultado.json").read_text(encoding="utf-8"))["herramienta"]
    salida, peor_dif = {}, 0.0
    for e in grabacion.ESCENARIOS:
        mio = auditar(e)
        suyo = juez["escenarios"][e]
        comparacion = {}
        for clave in ("normal_J", "hipotetico_J", "ahorro_pct", "ahorro_W", "hz_medio"):
            comparacion[clave] = {"juez": suyo[clave], "claude": mio[clave], "diferencia": mio[clave] - suyo[clave]}
        for clave in ("error_L_medio", "error_L_max", "pct_pixeles_error_mayor_2"):
            comparacion["calidad." + clave] = {"juez": suyo["calidad"][clave], "claude": mio["calidad"][clave],
                                               "diferencia": mio["calidad"][clave] - suyo["calidad"][clave]}
        peor_dif = max(peor_dif, abs(comparacion["hipotetico_J"]["diferencia"]))
        salida[e] = {"recalculo": mio, "comparacion": comparacion}
        print(f"== {e}: energía H juez {suyo['hipotetico_J']:.6f} J | Claude {mio['hipotetico_J']:.6f} J | "
              f"ahorro {suyo['ahorro_pct']:.4f} % vs {mio['ahorro_pct']:.4f} %")
        print(f"   calidad: error medio {suyo['calidad']['error_L_medio']:.6f} vs {mio['calidad']['error_L_medio']:.6f}; "
              f">2 L*: {suyo['calidad']['pct_pixeles_error_mayor_2']:.6f} % vs {mio['calidad']['pct_pixeles_error_mayor_2']:.6f} %; "
              f"máximo {suyo['calidad']['error_L_max']:.4f} vs {mio['calidad']['error_L_max']:.4f} ({mio['calidad']['muestra']})", flush=True)
    promedio = sum(salida[e]["recalculo"]["ahorro_pct"] for e in salida) / 4
    salida["promedio_ahorro_pct"] = {"juez": juez["promedio_ahorro_pct"], "claude": promedio}
    salida["mayor_diferencia_de_energia_J"] = peor_dif
    print(f"promedio: juez {juez['promedio_ahorro_pct']:.6f} % | Claude {promedio:.6f} % | mayor diferencia de energía {peor_dif:.2e} J")
    (AQUI / "auditoria-juez.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
