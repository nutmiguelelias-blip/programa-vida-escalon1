# -*- coding: utf-8 -*-
"""Arma ficha-panel.json a partir de lo leído del equipo EN SOLO LECTURA el 28/11/2026.

Nada de aquí cambia el equipo: los valores se leyeron con consultas WMI/CIM y lectura del Registro
(ver leer_ficha.ps1) y se pegaron tal cual en LECTURA. Este programa solo decodifica el EDID
(la «cédula» de 128 bytes que el panel le entrega a la computadora) y deja todo en un JSON.
"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent

# --- Lo leído tal cual (28/11/2026) -------------------------------------------------------------
LECTURA = {
    "fecha_lectura": "2026-11-28",
    "equipo": "ASUS ROG G531GT (segun el usuario); procesador Intel Core i5-9300H",
    "grafica_que_maneja_el_panel": {
        "nombre": "Intel(R) UHD Graphics 630", "version_controlador": "26.20.100.6911",
        "fecha_controlador": "2019-05-27",
        "modo_actual": "1366 x 768, 60 Hz, 32 bits por pixel", "hz_max": 60, "hz_min": 40},
    "otra_grafica": {"nombre": "NVIDIA GeForce GTX 1650", "version_controlador": "32.0.16.1692"},
    "monitor": {"instancia": "DISPLAY\\CMN1541", "fabricante": "CMN", "producto": "1541",
                "semana_fabricacion": 21, "anio_fabricacion": 2021,
                "tamano_cm": [34, 19], "brillo_windows_pct": 90, "niveles_brillo": 101},
    "modos_listados": [{"ancho": 1366, "alto": 768, "reloj_hz": 76420000, "hz": 60.0},
                       {"ancho": 1366, "alto": 768, "reloj_hz": 50950000, "hz": 40.0}],
    "edid_hex": ("00ffffffffffff000dae411500000000151f01049522137803c3c5915554942922505400000001010101"
                 "010101010101010101010101da1d56e250002030442d470058c11000001ae71356e250002030442d4700"
                 "58c11000001a00000000000000000000000000000000000000000002000c3dff0d3c7d0c0e1d7d000000"
                 "00c7"),
    "registro_intel_solo_lectura": {
        "clave": "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}\\0001",
        "FeatureTestControl": 33280, "PowerDpstAggressivenessLevel": 0, "Dpst6_3ApplyExtraDimming": 0,
        "PSR2Disable": 0, "Psr2DrrsEnable": 1, "MediaRefreshRateSupport": 32831,
        "nota": "Valores crudos. No se interpreta aqui que significa cada bit: no hay tabla oficial publica."},
    "bateria": {"conectada_a_corriente": True, "cargando": True, "voltaje_mV": 12476,
                "carga_completa_mWh": 25076, "restante_mWh": 20572, "tasa_descarga_mW": 0,
                "nota": "Al leer estaba enchufada: no hay medicion de consumo real del equipo."},
}


def decodificar(hexa: str) -> dict:
    b = bytes.fromhex(hexa)
    assert len(b) == 128 and b[:8] == bytes.fromhex("00ffffffffffff00"), "cabecera EDID invalida"
    assert sum(b) % 256 == 0, "la suma de control del EDID no cuadra"
    fab = (b[8] << 8) | b[9]
    letras = "".join(chr(((fab >> s) & 31) + 64) for s in (10, 5, 0))
    entrada = b[20]
    bits_por_color = {1: 6, 2: 8, 3: 10, 4: 12, 5: 14, 6: 16}.get((entrada >> 4) & 7)
    interfaz = {1: "DVI", 2: "HDMI-a", 3: "HDMI-b", 4: "MDDI", 5: "DisplayPort"}.get(entrada & 15, "no definida")

    def crom(alto, bajo2):                       # coordenadas de color: 10 bits, se dividen entre 1024
        return round(((alto << 2) | bajo2) / 1024, 4)
    rg, bw = b[25], b[26]
    colores = {"rojo": [crom(b[27], rg >> 6), crom(b[28], (rg >> 4) & 3)],
               "verde": [crom(b[29], (rg >> 2) & 3), crom(b[30], rg & 3)],
               "azul": [crom(b[31], bw >> 6), crom(b[32], (bw >> 4) & 3)],
               "blanco": [crom(b[33], (bw >> 2) & 3), crom(b[34], bw & 3)]}
    modos, otros = [], []
    for i in range(54, 126, 18):
        d = b[i:i + 18]
        reloj = (d[0] | (d[1] << 8)) * 10000
        if reloj == 0:
            otros.append({"tipo_hex": f"{d[3]:02x}", "bytes": d.hex()})
            continue
        ha, hb = d[2] | ((d[4] >> 4) << 8), d[3] | ((d[4] & 15) << 8)
        va, vb = d[5] | ((d[7] >> 4) << 8), d[6] | ((d[7] & 15) << 8)
        modos.append({"ancho": ha, "alto": va, "h_total": ha + hb, "v_total": va + vb, "reloj_hz": reloj,
                      "hz": round(reloj / ((ha + hb) * (va + vb)), 3),
                      "ancho_mm": d[12] | ((d[14] >> 4) << 8), "alto_mm": d[13] | ((d[14] & 15) << 8)})
    return {"fabricante": letras, "producto_hex": f"{b[11]:02x}{b[10]:02x}",
            "semana": b[16], "anio": 1990 + b[17], "version_edid": f"{b[18]}.{b[19]}",
            "entrada_digital": bool(entrada & 128), "bits_por_color": bits_por_color, "interfaz": interfaz,
            "tamano_cm": [b[21], b[22]], "gamma": (b[23] + 100) / 100,
            "cromaticidad_xy": colores, "modos_detallados": modos, "descriptores_sin_modo": otros,
            "bloques_de_extension": b[126],
            "tiene_descriptor_de_rango_de_frecuencias": any(o["tipo_hex"] == "fd" for o in otros),
            "tiene_nombre_de_modelo": any(o["tipo_hex"] in ("fc", "fe") for o in otros)}


def main() -> None:
    edid = decodificar(LECTURA["edid_hex"])
    pixeles = edid["modos_detallados"][0]["ancho"] * edid["modos_detallados"][0]["alto"]
    ficha = {
        "que_es": "Ficha del panel leida del equipo en solo lectura. Cada dato dice de donde sale.",
        "lectura_cruda": LECTURA,
        "edid_decodificado": edid,
        "resumen": {
            "panel": f"{edid['fabricante']} {edid['producto_hex']} (Chi Mei Innolux), fabricado en {edid['anio']}, semana {edid['semana']}",
            "resolucion": [edid["modos_detallados"][0]["ancho"], edid["modos_detallados"][0]["alto"]],
            "pixeles": pixeles, "subpixeles": pixeles * 3,
            "hz_disponibles": [m["hz"] for m in edid["modos_detallados"]],
            "bits_por_color_nativos": edid["bits_por_color"], "gamma": edid["gamma"],
            "interfaz": edid["interfaz"] + " (interna de laptop: eDP)",
            "diagonal_pulgadas_aprox": round(((edid["modos_detallados"][0]["ancho_mm"] ** 2 + edid["modos_detallados"][0]["alto_mm"] ** 2) ** 0.5) / 25.4, 2),
        },
        "avisos": [
            "El EDID no trae nombre de modelo ni rango de frecuencias: solo dos modos fijos, 60 Hz y 40 Hz.",
            "El EDID dice 6 bits por color: el panel muestra 64 niveles por canal de forma nativa; los 256 se simulan con tramado.",
            "La hoja de datos de esta pieza exacta (CMN1541) no se encontro. No se sabe por lectura si el panel admite PSR, ni su consumo real.",
            "El ROG G531GT se vendia con paneles de 1920x1080; este EDID es de un panel de 1366x768 de 2021. Interpretacion (no dato): la pantalla pudo ser reemplazada.",
        ],
    }
    salida = AQUI / "material-comun" / "ficha-panel.json"
    salida.write_text(json.dumps(ficha, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(ficha["resumen"], indent=2, ensure_ascii=False))
    print(json.dumps(edid["modos_detallados"], ensure_ascii=False))
    print("descriptores:", edid["descriptores_sin_modo"])


if __name__ == "__main__":
    main()
