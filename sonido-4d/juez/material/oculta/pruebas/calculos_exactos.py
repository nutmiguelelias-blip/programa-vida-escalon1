"""Cálculos exactos reproducibles a nivel de bits para las definiciones D1–D5 de «sonido 4D».

Verifica con aritmética exacta entera y racional:
  - Presupuesto de bits por trama y total en 15 s (720 000 tramas a 48 kHz, 16 bits) para D1–D5.
  - Cardinalidad exacta de estados por trama y multiplicidad media de gemelos (colisiones) al
    proyectar a estéreo de 2 canales (32 bits/trama).
  - Construcción explícita de D4 (objeto mono + trayectoria 3D (x(t), y(t), z(t))) y cálculo
    exacto de sus bits frente a un archivo PCM estéreo de 2 canales.
  - Conteo de componentes independientes de un campo acústico de primer orden en d dimensiones
    espaciales: 1 (presión escalar W) + d (gradientes de velocidad) = d + 1 canales (4 en R^3, 5 en R^4),
    y verificación de la incompatibilidad dimensional física de D5 en espacio físico d = 3.
"""
from __future__ import annotations

import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np

RATE = 48000
BITS = 16
TRAMAS = 720000
SEGUNDOS = Fraction(TRAMAS, RATE)
BITS_ESTEREO = 2 * BITS  # 32 bits/trama


def componentes_primer_orden(dim_espacial: int) -> int:
    """En d dimensiones espaciales, la expansión de 1.er orden del campo acústico tiene 1 + d canales."""
    return 1 + dim_espacial


def main() -> None:
    definiciones = [
        ("D1", "Campo espacial de 4 canales (FOA W,X,Y,Z o 4.0)", 4),
        ("D2", "Audio 3D+t pre-renderizado en binaural estéreo (L,R)", 2),
        ("D3", "Arquitectura escalable 2 capas (base estéreo 2ch + ficha 2ch)", 4),
        ("D4", "Audio basado en objetos 3D+t a tasa de muestra (s,x,y,z)", 4),
        ("D5", "Sonido físico en 4D espaciales R^4+t (1.er orden W,X,Y,Z,U)", componentes_primer_orden(4)),
    ]

    tabla_bits = []
    for did, desc, n_num in definiciones:
        bits_trama = n_num * BITS
        ficha_min = max(0, bits_trama - BITS_ESTEREO)
        bytes_pcm_15s = TRAMAS * n_num * (BITS // 8)
        bytes_wav_15s = bytes_pcm_15s + 44
        ratio_estados = 2 ** max(0, bits_trama - BITS_ESTEREO)
        cabe_estereo = int(bits_trama <= BITS_ESTEREO)
        tabla_bits.append({
            "id": did,
            "descripcion": desc,
            "numeros_por_instante": n_num,
            "bits_por_trama_16bit": bits_trama,
            "bits_por_segundo": bits_trama * RATE,
            "bytes_pcm_15s": bytes_pcm_15s,
            "bytes_wav_15s": bytes_wav_15s,
            "ficha_minima_bits_por_trama": ficha_min,
            "ficha_minima_canales_16bit": str(Fraction(ficha_min, BITS)),
            "colisiones_medias_por_estado_estereo": ratio_estados,
            "cabe_exacto_en_estereo_32bits": cabe_estereo,
        })

    # Verificación constructiva de D4: 1 objeto mono + trayectoria 3D (x(t), y(t), z(t)) cuantizada a int16
    t = np.arange(TRAMAS, dtype=np.float64) / RATE
    az = 2.0 * np.pi * t / 15.0
    el = np.deg2rad(30.0 * np.sin(2.0 * np.pi * t / 7.5))
    x_q = np.rint(32767.0 * np.cos(az) * np.cos(el)).astype(np.int16)
    y_q = np.rint(32767.0 * np.sin(az) * np.cos(el)).astype(np.int16)
    z_q = np.rint(32767.0 * np.sin(el)).astype(np.int16)
    # También a tasa de control típica de 100 Hz (1500 fotogramas de posición en 15 s)
    pasos_100hz = int(SEGUNDOS * 100)
    bits_meta_100hz = pasos_100hz * 3 * BITS  # 3 coordenadas * 16 bits * 1500 = 72 000 bits = 9 000 bytes
    bits_pcm_estereo_total = TRAMAS * BITS_ESTEREO

    d4_calculo = {
        "construible": 1,
        "a_tasa_muestra_48kHz": {
            "numeros_por_instante": 4,
            "bits_por_trama": 64,
            "bytes_totales_15s": TRAMAS * 4 * 2,
            "rango_x_int16": [int(x_q.min()), int(x_q.max())],
            "rango_y_int16": [int(y_q.min()), int(y_q.max())],
            "rango_z_int16": [int(z_q.min()), int(z_q.max())],
            "cabe_en_32bits_trama": 0,
        },
        "estereo_libre_mas_trayectoria_100Hz": {
            "bits_estereo_15s": bits_pcm_estereo_total,
            "bits_metadatos_100Hz_15s": bits_meta_100hz,
            "bytes_metadatos_100Hz_15s": bits_meta_100hz // 8,
            "bits_totales": bits_pcm_estereo_total + bits_meta_100hz,
            "excede_capacidad_pcm_estereo": int(bits_meta_100hz > 0),
            "cabe_sin_perdida_en_pcm_estereo_solo": 0,
        },
    }

    # Análisis dimensional exacto de D5 (espacio físico R^3 vs R^4)
    dim_universo_espacial = 3
    dim_pedida_D5 = 4
    d5_calculo = {
        "dimension_espacial_fisica": dim_universo_espacial,
        "dimension_espacial_D5": dim_pedida_D5,
        "ejes_espaciales_faltantes": dim_pedida_D5 - dim_universo_espacial,
        "canales_primer_orden_R3": componentes_primer_orden(3),
        "canales_primer_orden_R4": componentes_primer_orden(4),
        "oidos_humanos": 2,
        "senales_escalares_por_oido": 1,
        "construible_fisicamente_en_R4": int(dim_pedida_D5 <= dim_universo_espacial),
        "cabe_simulacion_5ch_en_estereo": 0,
    }

    salida = {
        "geometria_referencia": {
            "rate_hz": RATE,
            "bits": BITS,
            "tramas": TRAMAS,
            "duracion_s": float(SEGUNDOS),
            "bits_por_trama_estereo": BITS_ESTEREO,
            "bytes_pcm_estereo_15s": TRAMAS * 2 * 2,
        },
        "tabla_presupuesto_bits": tabla_bits,
        "verificacion_D4": d4_calculo,
        "verificacion_D5_dimensional": d5_calculo,
    }

    out = Path(__file__).resolve().parent / "calculos_exactos.json"
    out.write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(salida, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
