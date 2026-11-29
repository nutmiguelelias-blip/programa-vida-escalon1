# -*- coding: utf-8 -*-
"""Punto de entrada unico de G-SORPRESA: regenera e imprime todos los numeros del estudio."""
import sys
sys.dont_write_bytecode = True

import argparse
import json
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "material" / "grabacion"))

import grabacion  # noqa: E402
import comun  # noqa: E402
import candidatos  # noqa: E402
import driver  # noqa: E402


def construir_resultado_json(base: dict, cands: dict, drv_main: dict, abl: dict) -> dict:
    """Arma el diccionario exacto que cumple el esquema de resultado.json en encargo.txt."""
    linea_base = {}
    for esc in grabacion.ESCENARIOS:
        linea_base[esc] = {
            "energia_J": round(base["energia_J"], 4),
            "P_luz_W": round(base["P_luz_W"], 4),
            "P_logica_W": round(base["P_logica_W"], 4),
            "P_enlace_W": round(base["P_enlace_W"], 4),
        }

    s1 = cands["S1"]
    s2 = cands["S2"]
    s3 = cands["S3"]
    s4 = cands["S4"]
    s5 = cands["S5"]
    s6 = cands["S6"]
    s7 = cands["S7"]
    s8 = cands["S8"]
    ff = cands["formula"]

    m1 = s1["medido_i5_9300H"]
    lista_candidatos = [
        {
            "id": "S1",
            "enunciado": (
                "El impuesto de computo (P_computo con P_nucleo_ocupado = 10 W) anula e invierte el ahorro "
                "del driver si el procesamiento por pixel corre en CPU en lugar de hardware de pantalla."
            ),
            "efecto": (
                f"Un remapeo LUT por pixel en nucleo C (lut[c]) consume {m1['cota_C_solo_lut_px_P_computo_W']:.3f} W "
                f"({m1['cota_C_solo_lut_px_ms']:.2f} ms/cuadro); el pipeline completo en software satura 1 nucleo "
                f"({m1['pipeline_A_P_computo_W']:.1f} W, +143% sobre el panel); incluso un memcpy C puro cuesta "
                f"{m1['cota_C_solo_memcpy_P_computo_W']:.3f} W ({m1['cota_C_solo_memcpy_ms']:.2f} ms), superando el techo "
                f"DRRS+PSR ({s5['ahorro_algoritmico_max_con_PSR_W']:.3f} W, umbral {s1['umbral_equilibrio_DRRS_PSR_ms_cuadro']:.2f} ms/cuadro). "
                f"Con control submuestreado 16x16 + LUT en hardware baja a {m1['pipeline_C_P_computo_W']:.4f} W."
            ),
            "efecto_W": round(float(s1["efecto_W"]), 4),
            "tipo": "MODELO",
            "comprobacion_real": (
                "Medir potencia del paquete CPU (Intel RAPL / HWiNFO) y consumo total de bateria o enchufe (vatimetro DC/AC) "
                "comparando un filtro por pixel en CPU frente a la LUT de hardware / DPST de Intel UHD 630."
            ),
            "comando": "python simulador/candidatos.py --solo S1",
        },
        {
            "id": "S2",
            "enunciado": (
                "La trampa del pixel pico: un 0.65% de pixeles brillantes del HUD en juego (y el destello en video) "
                "paraliza la atenuacion de luz de fondo si se exige cero recorte (p100), mientras el 84-89% blanco la bloquea en texto/desplazamiento."
            ),
            "efecto": (
                f"En juego pasar de p100 (0.000 W ahorrados) a p99 desbloquea {s2['salto_p100_a_p99_juego_W']:.4f} W "
                f"({s2['por_escenario']['juego']['p99']['ahorro_pct_luz']:.1f}% de la luz de fondo) con solo "
                f"{s2['por_escenario']['juego']['p99']['calidad']['pct_pixeles_error_mayor_2']:.2f}% de pixeles > 2 L*; "
                f"en video p100->p99 salta de {s2['por_escenario']['video']['p100']['ahorro_W']:.4f} W a "
                f"{s2['por_escenario']['video']['p99']['ahorro_W']:.4f} W (+{s2['salto_p100_a_p99_video_W']:.4f} W); "
                f"en texto y desplazamiento el ahorro CABL es 0.000 W incluso en p98."
            ),
            "efecto_W": round(float(s2["efecto_W"]), 4),
            "tipo": "MEDIDO",
            "comprobacion_real": (
                "Reproducir escenas oscuras con y sin HUD brillante mientras se mide el ciclo PWM del LED de fondo "
                "con osciloscopio/derivacion INA219 y la luminancia real con fotometro/colorimetro (p. ej. CS-200 o i1Display Pro)."
            ),
            "comando": "python simulador/candidatos.py --solo S2",
        },
        {
            "id": "S3",
            "enunciado": (
                "Bajar el brillo global de Windows (hoy al 90%, ~198 cd/m2) aprovechando la adaptacion perceptual y la posible "
                "no linealidad brillo-potencia pesa mas que todas las mejoras algoritmicas juntas en una laptop de 15 W con bateria de 25.08 Wh."
            ),
            "efecto": (
                f"Bajar brillo 90%->50% ahorra {s3['bajada_windows_90_a_50_W']:.3f} W en los 4 escenarios (+{s3['autonomia_bateria_min']['brillo_50pct_mas_min']:.2f} min de bateria) "
                f"frente a +{s3['autonomia_bateria_min']['solo_DRRS_mas_min']:.2f} min de DRRS o +{s3['autonomia_bateria_min']['DRRS_mas_PSR_ideal_mas_min']:.2f} min de DRRS+PSR ideal; "
                f"si 90% en Windows sigue curva gamma 2.2 en vez de lineal, P_luz base cambia en {s3['desvio_si_curva_windows_gamma22_W']:.3f} W."
            ),
            "efecto_W": round(float(s3["efecto_W"]), 4),
            "tipo": "SUPOSICION",
            "comprobacion_real": (
                "Barrer el control de brillo de Windows (0% a 100% en pasos de 10%) midiendo simultaneamente luminancia (colorimetro) "
                "y potencia real del carril de retroiluminacion + descarga de bateria en DC (vatimetro o pinza amperimetrica DC)."
            ),
            "comando": "python simulador/candidatos.py --solo S3",
        },
        {
            "id": "S4",
            "enunciado": (
                "Las primarias reales del EDID del CMN1541 (66.6% sRGB, azul 2.41x mas pesado en Y) desvian L* > 2 en 47.0% de juego, "
                "y los valores maximos de hoja de familia (tablero 1x1) sobrestiman la actividad vertical real (0.1%-1.3%)."
            ),
            "efecto": (
                f"Error colorimetrico propio del modelo base frente al EDID real: {s4['por_escenario']['juego']['desvio_L_edid_vs_srgb']['pct_pixeles_error_mayor_2']:.2f}% "
                f"de pixeles > 2 L* en juego (media {s4['por_escenario']['juego']['desvio_L_edid_vs_srgb']['error_L_medio']:.2f} L*) y "
                f"{s4['por_escenario']['desplazamiento']['desvio_L_edid_vs_srgb']['error_L_max']:.2f} L* max en desplazamiento; "
                f"usar valores maximos de hoja de familia en vez de tipicos desplaza la linea base ~{s4['diferencia_tipico_vs_maximo_hoja_est_W']:.3f} W."
            ),
            "efecto_W": round(float(s4["efecto_W"]), 4),
            "tipo": "MEDIDO",
            "comprobacion_real": (
                "Medir espectro y coordenadas xy de R, G, B y blanco con espectrofotometro (i1Pro/CS-2000) y medir corriente del carril "
                "3.3 V de logica con derivacion/osciloscopio mostrando blanco uniforme frente a tablero de ajedrez 1x1."
            ),
            "comando": "python simulador/candidatos.py --solo S4",
        },
        {
            "id": "S5",
            "enunciado": (
                "En el panel real CMN1541 (EDID con solo 60 y 40 Hz fijos, sin VRR y PSR desconocido), la ley P = C*V^2*f "
                "mueve como maximo 0.198 W (4.8% del panel, 1.3% de la laptop, 0 W en juego) frente a 2.619 W (63.8%) de la luz de fondo."
            ),
            "efecto": (
                f"Techo algoritmico total <= {s5['ahorro_algoritmico_max_con_PSR_W']:.3f} W ({s5['ahorro_max_DRRS_60_a_40_W']:.3f} W de DRRS 60->40 Hz "
                f"+ {s5['ahorro_max_PSR_si_existe_W']:.3f} W de PSR si existiera; 0.198 W sin PSR), mientras forzar 40 Hz en juego "
                f"perderia ~{s5['cuadros_perdidos_juego_a_40Hz']} cuadros distintos. El Registro Intel ya muestra PowerDpstAggressivenessLevel=0 y Psr2DrrsEnable=1."
            ),
            "efecto_W": round(float(s5["efecto_W"]), 4),
            "tipo": "MODELO",
            "comprobacion_real": (
                "Leer los registros DPCD del enlace eDP (0x00070-0x00074 para PSR/PSR2 y rango de refresco) mediante herramienta de diagnostico Intel/Linux "
                "o analizador de canal AUX eDP, y medir potencia del carril 3.3 V al conmutar 60 Hz <-> 40 Hz."
            ),
            "comando": "python simulador/candidatos.py --solo S5",
        },
        {
            "id": "S6",
            "enunciado": (
                "La histeresis real de PSR (k=4) anula el ahorro de enlace en video (0.000 W pese a 60% de cuadros repetidos), "
                "el cursor de 36 pixeles despierta texto 19 veces, el grano impide actualizaciones parciales y 40 Hz empeora 41.4% el judder de 24 fps."
            ),
            "efecto": (
                f"En video el ahorro PSR cae de {s6['por_escenario']['video']['ahorro_enlace_naive_W']:.3f} W (ingenuo) a "
                f"{s6['por_escenario']['video']['ahorro_enlace_PSR_k4_W']:.3f} W (-100%, racha quieta maxima de 2 cuadros); en texto cae "
                f"de {s6['por_escenario']['texto']['ahorro_enlace_naive_W']:.3f} W a {s6['por_escenario']['texto']['ahorro_enlace_PSR_k4_W']:.3f} W "
                f"(19 despertares por 36 px); bajar video 24 fps a 40 Hz eleva la desviacion de duracion de cuadro en +{s6['cadencia_video_24fps']['aumento_judder_std_pct']:.1f}%."
            ),
            "efecto_W": round(float(s6["efecto_W"]), 4),
            "tipo": "MEDIDO",
            "comprobacion_real": (
                "Capturar trafico del carril eDP / contadores de residencia PSR del controlador Intel en texto con cursor y video 24 fps, "
                "y medir tiempos reales de cuadro con fotodiodo + osciloscopio o camara de alta velocidad (>= 240 fps)."
            ),
            "comando": "python simulador/candidatos.py --solo S6",
        },
        {
            "id": "S7",
            "enunciado": (
                "El modelo base omite que CMN1541 es 6 bits nativo (64 niveles): bajar a 40 Hz reduce el FRC de 4 cuadros a 10 Hz "
                "(parpadeo visible), mientras que atenuar la luz de fondo en escenas oscuras reduce hasta 61.2% el error de cuantizacion de 6 bits."
            ),
            "efecto": (
                f"0.0 W directos; en panel fisico de 6 bits sin tramado, el driver normal ya tiene hasta {s7['error_cuantizacion_6bit_driver_normal']['juego']['error_L_max']:.2f} L* "
                f"de error; al atenuar luz de fondo y estirar pixeles en la cueva de juego (de 20 a 63 niveles nativos), el error 6-bit baja un "
                f"{s7['ganancia_tonal_en_escenas_oscuras']['juego_cueva_c330']['reduccion_error_cuantizacion_pct']:.1f}% "
                f"({s7['ganancia_tonal_en_escenas_oscuras']['video_oscuro_c120']['reduccion_error_cuantizacion_pct']:.1f}% en video oscuro), "
                f"pero bajar a 40 Hz desplaza FRC-4 de 15 Hz a 10 Hz."
            ),
            "efecto_W": round(float(s7["efecto_W"]), 4),
            "tipo": "MODELO",
            "comprobacion_real": (
                "Mostrar rampas de gris de 8 bits a 60 Hz y 40 Hz observando bandas y modulacion temporal con fotodiodo rapido "
                "+ osciloscopio (espectro FFT a 10 Hz y 15 Hz) o camara macro de alta velocidad."
            ),
            "comando": "python simulador/candidatos.py --solo S7",
        },
        {
            "id": "S8",
            "enunciado": (
                "Con contraste 500:1, atenuar la luz de fondo reduce el sangrado de negro y multiplica el contraste real (1724:1-4167:1), "
                "pero la metrica de modelo-base.md penaliza ese negro mas profundo como error de L*."
            ),
            "efecto": (
                f"0.0 W directos; en video oscuro (25.5% de franjas negras), el negro pasa de L*={s8['L_negro_normal']:.2f} a "
                f"L*={s8['casos']['video_oscuro_c120']['L_negro_hipotetico_fisico']:.2f} (contraste efectivo {s8['casos']['video_oscuro_c120']['contraste_dinamico_efectivo']:.0f}:1), "
                f"pero la metrica lo castiga con {s8['casos']['video_oscuro_c120']['delta_L_penalizado_en_negro_puro']:.2f} L*, elevando "
                f"error_L_medio 10x ({s8['casos']['video_oscuro_c120']['err_L_medio_inversion_CR_artificial']:.3f} -> "
                f"{s8['casos']['video_oscuro_c120']['err_L_medio_gamma_fisica']:.3f}) salvo que se levante artificialmente v=0 a v'={s8['casos']['video_oscuro_c120']['valor_v_levantado_por_inv_CR_para_v0']}."
            ),
            "efecto_W": round(float(s8["efecto_W"]), 4),
            "tipo": "MODELO",
            "comprobacion_real": (
                "Medir luminancia de negro (v=0) y blanco (v=255) con fotometro de baja luminancia (capaz de <0.05 cd/m2) "
                "a brillo normal y atenuado en cuarto oscuro para obtener el contraste estatico y dinamico real."
            ),
            "comando": "python simulador/candidatos.py --solo S8",
        },
    ]

    # Construir escenarios del driver exactamente segun el esquema pedido (sin campos extra dentro de escenarios)
    drv_esc = {}
    for esc in grabacion.ESCENARIOS:
        d = drv_main[esc]
        drv_esc[esc] = {
            "normal_J": d["normal_J"],
            "hipotetico_J": d["hipotetico_J"],
            "ahorro_pct": d["ahorro_pct"],
            "luz_J": d["luz_J"],
            "logica_J": d["logica_J"],
            "enlace_J": d["enlace_J"],
            "computo_J": d["computo_J"],
            "hz_medio": d["hz_medio"],
            "cuadros_enviados": d["cuadros_enviados"],
            "calidad": d["calidad"],
        }

    # Resumen compacto de formula_F
    f_tram = ff["tramado_6bit_video_c120"]
    f_det = ff["deteccion_cambio_misma_submuestra_1_64"]

    # Resumen riguroso de limites (sensibilidad x2 + PSR desconocido)
    lim_txt = (
        f"1) Si panel_admite_PSR es falso (desconocido en CMN1541), el ahorro cae de {drv_main['texto']['ahorro_pct']:.2f}% a "
        f"{abl['sin_psr']['texto']['ahorro_pct']:.2f}% en texto y de {drv_main['desplazamiento']['ahorro_pct']:.2f}% a {abl['sin_psr']['desplazamiento']['ahorro_pct']:.2f}% "
        "en desplazamiento (video y juego no cambian). "
        "2) Si P_luz_max o P_logica_max (hoja de familia N156BGE-L41) o fraccion_dinamica_logica (suposicion) variaran x0.5-x2.0, "
        "los watts absolutos escalan pero la luz de fondo sigue dominando el ahorro en video/juego (0.65-2.58 W vs 0.10-0.40 W de DRRS). "
        "3) Si P_nucleo_ocupado (suposicion 10 W) fuera la mitad (5 W), el procesamiento por pixel en CPU seguiria costando ~4.0-5.0 W "
        "y arruinando el ahorro (umbral DRRS+PSR sube de 4.68% a 9.36% de 1 nucleo), por lo que S1 se sostiene. "
        "4) Si contraste (suposicion 500:1) fuera la mitad (250:1), el negro normal tendria L*=3.61 y al atenuar luz de fondo las franjas "
        "negras de video (25.5%) cruzarian |Delta L*|>2 por mejorar el negro, rompiendo la metrica de calidad si no se corrige el modelo."
    )

    sobre_vid = abs(abl["sw_cpu"]["video"]["ahorro_pct"])
    sobre_jue = abs(abl["sw_cpu"]["juego"]["ahorro_pct"])
    return {
        "caja": "SORPRESA",
        "linea_base": linea_base,
        "candidatos": lista_candidatos,
        "sorpresa_principal": {
            "id": "S1",
            "enunciado": (
                "La variable oculta que invierte la respuesta es el costo de computo del propio driver (P_computo con P_nucleo_ocupado = 10 W): "
                f"procesar pixeles por software en CPU quema {m1['cota_C_solo_lut_px_P_computo_W']:.2f}-{m1['pipeline_A_P_computo_W']:.1f} W "
                f"(e incluso un memcpy C puro cuesta {m1['cota_C_solo_memcpy_P_computo_W']:.2f} W), superando todo el ahorro "
                f"algoritmico (<=0.468 W) y convirtiendo el ahorro en sobrecosto (+{sobre_vid:.0f}% a +{sobre_jue:.0f}% en video/juego). "
                "Un driver solo ahorra energia neta si corre el analisis submuestreado (<0.1 ms) y delega LUT, luz de fondo, DRRS y PSR al hardware fijo del controlador grafico."
            ),
            "numero": (
                f"P_computo por pixel = {m1['cota_C_solo_lut_px_P_computo_W']:.2f}-{m1['pipeline_A_P_computo_W']:.1f} W "
                f"(memcpy C solo = {m1['cota_C_solo_memcpy_P_computo_W']:.2f} W) vs techo DRRS+PSR = 0.468 W "
                f"(equilibrio: {s1['umbral_equilibrio_DRRS_PSR_ms_cuadro']:.2f} ms/cuadro); "
                f"en juego el mismo driver pasa de +{drv_main['juego']['ahorro_pct']:.1f}% (LUT HW) a {abl['sw_cpu']['juego']['ahorro_pct']:.1f}% (LUT CPU)"
            ),
        },
        "driver": {
            "descripcion": (
                "Driver asistido por hardware (Intel Display Engine LUT + PWM) disenado contra S1 y S2: "
                "(1) control CABL submuestreado 16x16 (1/256 pixeles) cada 2 cuadros distintos usando percentil p99 "
                "(evita la trampa del HUD/destello) con suavizado temporal asimetrico y preservacion de negro puro; "
                "(2) DRRS selectivo 60<->40 Hz con cola VSync (0 cuadros perdidos) solo en contenido quieto/lento "
                "(texto y pausas de desplazamiento, manteniendo 60 Hz en video para evitar +41.4% judder y 10 Hz FRC); "
                "(3) PSR1 condicional con histeresis realista k=4 vblanks (reportado aparte el caso sin PSR dado que panel_admite_PSR=null)."
            ),
            "escenarios": drv_esc,
        },
        "formula_F": {
            "usada": False,
            "aporta": "no",
            "numero": (
                f"Reversibilidad exacta verificada (0 errores en 65536 palabras de 16 bits), pero en tramado 6-bit Toroide C-4 es "
                f"{ff['razon_tiempo_C4_sobre_bayer']:.2f}x mas lento que Bayer 4x4 ({f_tram['toroide_C4_16bit']['ms_cuadro']:.1f} vs "
                f"{f_tram['bayer_4x4']['ms_cuadro']:.1f} ms/cuadro) con {ff['razon_err2x2_C4_sobre_bayer']:.2f}x peor error L* 2x2 "
                f"({f_tram['toroide_C4_16bit']['err_L_2x2_med']:.4f} vs {f_tram['bayer_4x4']['err_L_2x2_med']:.4f}), y en deteccion de cambios "
                f"(submuestra 1/64) es {f_det['razon_tiempo_C4_sobre_array_equal_sub64']:.0f}x mas lento que array_equal "
                f"({f_det['toroide_C4_sub64_ms']:.4f} vs {f_det['array_equal_sub64_ms']:.4f} ms)."
            ),
        },
        "limites": lim_txt,
    }


def imprimir_resumen(res: dict, cands: dict, drv_main: dict, abl: dict, dur_s: float):
    print("=" * 78)
    print("CAJA G-SORPRESA — REPRODUCCION COMPLETA DE RESULTADOS")
    print("=" * 78)

    lb = res["linea_base"]["texto"]
    p_tot = lb["P_luz_W"] + lb["P_logica_W"] + lb["P_enlace_W"]
    print("\n[1] LINEA BASE (driver normal: 60 Hz, b=0.90, enlace activo; identica en los 4 escenarios)")
    print(f"    P_total = {p_tot:.4f} W | Energia 10 s = {lb['energia_J']:.4f} J | {p_tot*1000/60:.2f} mWh/min")
    print(f"    Reparto: P_luz = {lb['P_luz_W']:.4f} W ({100*lb['P_luz_W']/p_tot:.2f}%), "
          f"P_logica = {lb['P_logica_W']:.4f} W ({100*lb['P_logica_W']/p_tot:.2f}%), "
          f"P_enlace = {lb['P_enlace_W']:.4f} W ({100*lb['P_enlace_W']/p_tot:.2f}%)")

    print("\n[2] CANDIDATOS A SORPRESA (ordenados por efecto)")
    for c in res["candidatos"]:
        print(f"  - {c['id']} [{c['tipo']}] ({c['efecto_W']:.4f} W): {c['enunciado']}")
        print(f"      Efecto : {c['efecto']}")
        print(f"      Comando: {c['comando']}")

    sp = res["sorpresa_principal"]
    print(f"\n[3] SORPRESA PRINCIPAL: {sp['id']}")
    print(f"    {sp['enunciado']}")
    print(f"    Numero: {sp['numero']}")

    print("\n[4] DRIVER HIPOTETICO (HW LUT + CABL p99 + DRRS selectivo + PSR condicional k=4)")
    print(f"    {'Escenario':<15} {'Norm(J)':>8} {'Hip(J)':>8} {'Ahorro%':>8} {'Luz(J)':>8} {'Log(J)':>8} {'Enl(J)':>7} {'Comp(J)':>8} {'Hz':>6} {'Env':>5} {'Perd':>5} {'Lmed':>6} {'Lp99':>6} {'%>2':>6}")
    for esc in grabacion.ESCENARIOS:
        d = drv_main[esc]
        q = d["calidad"]
        diag = d["diagnostico"]
        print(
            f"    {esc:<15} {d['normal_J']:8.2f} {d['hipotetico_J']:8.2f} {d['ahorro_pct']:7.2f}% "
            f"{d['luz_J']:8.2f} {d['logica_J']:8.2f} {d['enlace_J']:7.2f} {d['computo_J']:8.2f} "
            f"{d['hz_medio']:6.1f} {d['cuadros_enviados']:5d} {diag['cuadros_perdidos']:5d} "
            f"{q['error_L_medio']:6.3f} {q['error_L_p99']:6.3f} {q['pct_pixeles_error_mayor_2']:5.2f}%"
        )

    print("\n    Ablaciones del driver (comparativa directa):")
    for esc in grabacion.ESCENARIOS:
        a_np = abl["sin_psr"][esc]
        a_sw = abl["sw_cpu"][esc]
        print(f"      {esc:<15} | sin PSR: {a_np['hipotetico_J']:6.2f} J ({a_np['ahorro_pct']:+6.2f}%) "
              f"| LUT en CPU (SW): {a_sw['hipotetico_J']:6.2f} J ({a_sw['ahorro_pct']:+7.2f}%, computo={a_sw['computo_J']:.2f} J)")
    v40 = abl["video_40hz"]
    print(f"      video a 40 Hz   | {v40['hipotetico_J']:6.2f} J ({v40['ahorro_pct']:+6.2f}%), hz={v40['hz_medio']:.1f}, "
          f"perdidos={v40['diagnostico']['cuadros_perdidos']}, pero judder +{cands['S6']['cadencia_video_24fps']['aumento_judder_std_pct']:.1f}%")

    print("\n[5] EVALUACION DE herramientas/formula.py")
    print(f"    usada={res['formula_F']['usada']}, aporta={res['formula_F']['aporta']}")
    print(f"    {res['formula_F']['numero']}")

    print("\n[6] LIMITES Y SENSIBILIDAD (factor x2 en constantes de familia/suposicion)")
    for row in cands["limites"]["tabla_sensibilidad"]:
        print(f"    {row['caso']:<48} | base={row['P_total_base_W']:5.3f} W | DRRS={row['ahorro_DRRS_W']:5.3f} W "
              f"| PSR={row['ahorro_PSR_ideal_W']:5.3f} W | CABL_j={row['ahorro_CABL_juego_W']:5.3f} W | umbralCPU={row['umbral_CPU_algoritmico_pct']:5.2f}%")
    print(f"    Contraste CR=250/500/1000 -> L* negro normal: {cands['limites']['contraste_sensibilidad']}")
    print(f"\nTiempo total de ejecucion: {dur_s:.1f} s")


def main():
    parser = argparse.ArgumentParser(description="Regenera e imprime todos los numeros de G-SORPRESA.")
    parser.add_argument("--escribir-json", action="store_true", help="Escribe resultado.json en la raiz de la caja.")
    args = parser.parse_args()

    t0 = time.perf_counter()
    const, _ = comun.cargar_constantes()
    ficha = comun.cargar_ficha()
    base = comun.calcular_linea_base(const)

    cands = candidatos.correr_todos_candidatos(const, ficha)
    drv_main = driver.correr_todos(const, usar_psr=True, permitir_40hz_video=False, ejecutar_en_cpu_sw=False, calidad_paso=1)

    # Ablaciones sin re-evaluar calidad pixel a pixel (ya verificada al 100% en drv_main)
    abl = {
        "sin_psr": {
            esc: driver.simular_escenario(esc, const, usar_psr=False, evaluar_calidad=False)
            for esc in grabacion.ESCENARIOS
        },
        "video_40hz": driver.simular_escenario("video", const, usar_psr=True, permitir_40hz_video=True, evaluar_calidad=False),
        "sw_cpu": {
            esc: driver.simular_escenario(esc, const, usar_psr=True, ejecutar_en_cpu_sw=True, evaluar_calidad=False)
            for esc in grabacion.ESCENARIOS
        },
    }

    res = construir_resultado_json(base, cands, drv_main, abl)
    dur = time.perf_counter() - t0
    imprimir_resumen(res, cands, drv_main, abl, dur)

    if args.escribir_json:
        (RAIZ / "resultado.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        # Guardar snapshot detallado de evidencia dentro de simulador/
        evidencia = {"resultado_json": res, "candidatos_detalle": cands, "driver_detalle": drv_main, "ablaciones": abl}
        (AQUI / "evidencia_completa.json").write_text(json.dumps(evidencia, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"\nEscritos resultado.json y simulador/evidencia_completa.json.")


if __name__ == "__main__":
    main()
