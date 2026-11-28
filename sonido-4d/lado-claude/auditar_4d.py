# -*- coding: utf-8 -*-
"""Auditoría de la apuesta 4D (causa c: auditoría formal).

Al juez no se le cree: se vuelve a calcular. Este programa
  A) recompila las demostraciones del juez y del equipo de la hipótesis oculta,
  B) repite las pruebas del juez sobre una copia de su caja,
  C) abre la «mejora» (estéreo normal + ficha) con un decodificador PROPIO, escrito desde la especificación,
  D) rehace el contraejemplo y prueba el formato con dos millones de tramas al azar,
  E) comprueba si el campo de 4 canales se regenera desde el estéreo original y la receta,
  F) mide si el volumen entre oídos sigue a una fuente que da una vuelta,
  G) pesa cada pieza guardada con FLOW.
Todo se hace sobre copias: las cajas son evidencia y no se tocan.
"""
import hashlib
import importlib.util
import json
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True

RAIZ = Path(r"D:\antigravity-trabajo\apuesta-4d")
JUEZ, OCULTA = RAIZ / "JUEZ", RAIZ / "G-OCULTA"
LEAN = r"D:\elan\toolchains\leanprover--lean4---v4.36.0\bin\lean.exe"
AQUI = Path(__file__).resolve().parent
TMP = Path(r"D:\antigravity-trabajo\_auditoria-4d-tmp")        # en D: porque el disco C va justo de espacio
if TMP.exists():
    shutil.rmtree(TMP)
COPIA = TMP / "caja"
shutil.copytree(JUEZ, COPIA, ignore=shutil.ignore_patterns("__pycache__", "NVIDIA Corporation"))
PROTO = COPIA / "material" / "oculta" / "prototipo"
MEJORA = COPIA / "mejora_juez"
informe = {}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def correr(orden, carpeta, espera=1500):
    r = subprocess.run([str(a) for a in orden], cwd=carpeta, capture_output=True, timeout=espera)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


def leer_wav(ruta: Path):
    """Devuelve las muestras como enteros (tramas x canales)."""
    with wave.open(str(ruta), "rb") as w:
        assert w.getsampwidth() == 2 and w.getframerate() == 48000
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, w.getnchannels()).astype(np.int64)


# ------------------------------------------------------------------ A) las demostraciones
def compilar(origen: Path):
    carpeta = TMP / "lean"
    carpeta.mkdir(exist_ok=True)
    shutil.copyfile(origen, carpeta / origen.name)
    codigo, salida = correr([LEAN, origen.name], carpeta)
    texto = origen.read_text(encoding="utf-8")
    limpio = re.sub(r"--.*", "", re.sub(r"/-.*?-/", "", texto, flags=re.S))
    return {"codigo_de_salida": codigo,
            "axiomas": sorted(set(re.findall(r"propext|Classical\.choice|Quot\.sound|sorryAx|\w*ofReduceBool\w*|\w*trustCompiler\w*", salida))),
            "respuestas_de_axiomas": len(re.findall(r"depends on axioms|does not depend on any axioms", salida)),
            "atajos_prohibidos": len(re.findall(r"\b(sorry|admit|native_decide|bv_decide)\b|^\s*axiom\b", limpio, re.M)),
            "errores": len(re.findall(r"\berror\b", salida)), "lineas": texto.count("\n") + 1}, texto


lean = {}
lean["juez"], texto_juez = compilar(JUEZ / "Dictamen.lean")
lean["oculta"], _ = compilar(OCULTA / "pruebas" / "Teoremas4D.lean")
CITADOS = ["foa16_no_cabe_en_estereo16", "ficha_minima_foa16", "d2_binaural_cabe_en_estereo16", "reparto_exacto_64_en_32_mas_32",
           "contraejemplo_lifting_desborda_pcm16", "headroom_ficha32_no_universal", "render_constante_exige_ficha64",
           "d4_estereo_mas_metadatos_no_cabe", "d5_modelo_tres_ejes", "cinco_canales_no_caben_en_estereo16", "ficha_minima_espacio4D_16",
           "reversible_antes_no_permite_4D_en_estereo"]
lean["teoremas_que_cita_el_dictamen"] = {"citados": len(CITADOS),
                                         "no_encontrados": [c for c in CITADOS if not re.search(r"^\s*theorem\s+(?:\w+\.)?" + re.escape(c) + r"\b", texto_juez, re.M)]}
informe["A_demostraciones"] = lean

# ------------------------------------------------------------------ B) las pruebas del juez
pruebas = {}
for prueba in sorted((COPIA / "pruebas_juez").glob("*.py")):
    codigo, salida = correr([sys.executable, "-B", f"pruebas_juez/{prueba.name}"], COPIA)
    pruebas[prueba.name] = {"codigo_de_salida": codigo, "imprime": salida.strip()[-40:]}
codigo, salida = correr([sys.executable, "-B", "verificar_entrega.py"], COPIA)
pruebas["verificar_entrega.py"] = {"codigo_de_salida": codigo, "imprime": salida.strip()[-200:]}
informe["B_pruebas_del_juez"] = pruebas

# ------------------------------------------------------------------ C) la mejora, con mi propio decodificador
def s16(v):
    """Deja el número en el rango de 16 bits dando la vuelta, como un contador que al pasarse vuelve a empezar."""
    return ((v + 32768) % 65536) - 32768


def filtros(X, Z):
    H = Z - np.concatenate(([0, 0], Z[:-2]))
    Hd = np.concatenate(([0], H[:-1]))
    return X // 4 + H // 8, X // 4 + Hd // 8          # // redondea hacia abajo también en negativos


def codificar(W, X, Y, Z):
    gL, gR = filtros(X, Z)
    R0 = W - Y // 2
    return s16(R0 + Y + gL), s16(R0 + gR)


def decodificar(L, R, X, Z):
    gL, gR = filtros(X, Z)
    L0, R0 = s16(L - gL), s16(R - gR)
    Y = s16(L0 - R0)
    return s16(R0 + Y // 2), Y


campo = leer_wav(PROTO / "campo_foa_4d.wav")                       # W, X, Y, Z tal como los entregó el equipo de la oculta
base_bytes = (MEJORA / "base_estereo.wav").read_bytes()
ficha_bytes = (MEJORA / "ficha_exacta.jz4d").read_bytes()
magia, version, tam, flags, hz, tramas, bits, canales, transformacion, reservado, h_base, h_pcm = struct.unpack("<8sHHIIQHHII32s32s", ficha_bytes[:104])
base = leer_wav(MEJORA / "base_estereo.wav")
XZ = np.frombuffer(ficha_bytes[104:], dtype="<i2").reshape(-1, 2).astype(np.int64)
W, Y = decodificar(base[:, 0], base[:, 1], XZ[:, 0], XZ[:, 1])
mio = np.stack([W, XZ[:, 0], Y, XZ[:, 1]], axis=1)
L_mio, R_mio = codificar(campo[:, 0], campo[:, 1], campo[:, 2], campo[:, 3])
informe["C_mejora"] = {
    "base_bytes": len(base_bytes), "ficha_bytes": len(ficha_bytes), "pareja_bytes": len(base_bytes) + len(ficha_bytes),
    "campo_wav_bytes": (PROTO / "campo_foa_4d.wav").stat().st_size,
    "cabecera_de_la_ficha": {"firma": magia.rstrip(b"\0").decode("ascii", "replace"), "version": version, "bytes": tam, "hz": hz, "tramas": tramas,
                             "bits": bits, "canales": canales},
    "huella_de_la_base_coincide_con_la_ficha": h_base == hashlib.sha256(base_bytes).digest(),
    "huella_del_campo_coincide_con_la_ficha": h_pcm == hashlib.sha256(campo.astype("<i2").tobytes()).digest(),
    "mi_decodificador_devuelve_el_campo_exacto": bool(np.array_equal(mio, campo)),
    "muestras_distintas": int(np.count_nonzero(mio != campo)), "muestras_totales": int(campo.size),
    "mi_codificador_da_la_misma_base": bool(np.array_equal(np.stack([L_mio, R_mio], axis=1), base)),
    "el_campo_recuperado_del_juez_es_el_de_entrada": (MEJORA / "campo_recuperado.wav").read_bytes() == (PROTO / "campo_foa_4d.wav").read_bytes(),
    "pico_de_la_base": int(np.abs(base).max()), "muestras_de_la_base_sobre_menos_1_dbfs": int(np.count_nonzero(np.abs(base) > 29204)),
    "la_base_es_el_estereo_de_la_oculta": bool(np.array_equal(base, leer_wav(PROTO / "estereo_normal_4d.wav"))),
    "la_ficha_son_los_canales_X_y_Z_tal_cual": bool(np.array_equal(XZ, leer_wav(PROTO / "ficha_espacial.wav"))),
    "sin_la_ficha_muestras_que_no_regresan": int(np.count_nonzero(np.stack(decodificar(base[:, 0], base[:, 1], 0 * XZ[:, 0], 0 * XZ[:, 1]), axis=1) != campo[:, [0, 2]])),
}

# ------------------------------------------------------------------ D) el contraejemplo y dos millones de tramas al azar
def lifting_oculta(W, X, Y, Z):
    """El esquema original del equipo de la oculta: mismas sumas, pero sin dar la vuelta al llegar al límite."""
    gL, gR = filtros(X, Z)
    R0 = W - Y // 2
    return R0 + Y + gL, R0 + gR


def deshacer_oculta(L, R, X, Z):
    gL, gR = filtros(X, Z)
    L0, R0 = L - gL, R - gR
    Y = L0 - R0
    return R0 + Y // 2, Y


uno = [np.array([v], dtype=np.int64) for v in (32767, 0, 32767, 0)]
L1, R1 = lifting_oculta(*uno)
W1, Y1 = deshacer_oculta(s16(L1), s16(R1), uno[1], uno[3])                     # guardar en 16 bits = dar la vuelta
W2, Y2 = decodificar(*codificar(*uno), uno[1], uno[3])
azar = np.random.default_rng(20261128).integers(-32768, 32768, size=(4, 2_000_000), dtype=np.int64)
La, Ra = codificar(*azar)
Wa, Ya = decodificar(La, Ra, azar[1], azar[3])
Lo, Ro = lifting_oculta(*azar)
Wo, Yo = deshacer_oculta(s16(Lo), s16(Ro), azar[1], azar[3])
informe["D_contraejemplo_y_azar"] = {
    "entrada": [32767, 0, 32767, 0], "base_sin_limite": [int(L1[0]), int(R1[0])], "base_guardada_en_16_bits": [int(s16(L1)[0]), int(s16(R1)[0])],
    "esquema_original_devuelve": [int(W1[0]), 0, int(Y1[0]), 0], "formato_del_juez_devuelve": [int(W2[0]), 0, int(Y2[0]), 0],
    "al_azar_tramas": int(azar.shape[1]),
    "al_azar_formato_del_juez_tramas_mal": int(np.count_nonzero((Wa != azar[0]) | (Ya != azar[2]))),
    "al_azar_esquema_original_tramas_mal": int(np.count_nonzero((Wo != azar[0]) | (Yo != azar[2]))),
    "en_el_campo_entregado_el_esquema_original_tambien_acierta": bool(np.array_equal(
        np.stack(deshacer_oculta(*lifting_oculta(campo[:, 0], campo[:, 1], campo[:, 2], campo[:, 3]), campo[:, 1], campo[:, 3]), axis=1), campo[:, [0, 2]])),
}

# ------------------------------------------------------------------ E) ¿el campo sale del estéreo original y la receta?
spec = importlib.util.spec_from_file_location("prototipo", PROTO / "construir_prototipo.py")
proto = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proto)                                                  # el programa del equipo de la oculta, sin cambios
original = np.frombuffer((OCULTA / "material" / "audio" / "original.pcm").read_bytes(), dtype="<i2").reshape(-1, 2).astype(np.float64)
rehecho = np.stack(proto.construir_campo_foa(original[:, 0], original[:, 1]), axis=1)
informe["E_regenerar_el_campo"] = {
    "original_sha256": sha((OCULTA / "material" / "audio" / "original.pcm").read_bytes()),
    "el_campo_se_regenera_exacto_desde_el_estereo_original": bool(np.array_equal(rehecho, campo)),
    "muestras_distintas": int(np.count_nonzero(rehecho != campo)),
    "numeros_de_la_receta": "ángulos, ganancias y retardos de 4 capas: unas 20 cifras dentro de construir_campo_foa",
    "bytes_del_programa_de_la_receta": (PROTO / "construir_prototipo.py").stat().st_size,
}
bin_rehecho = np.stack(proto.render_binaural_desde_foa(*[campo[:, i] for i in range(4)])[:2], axis=1)
informe["E_regenerar_el_campo"]["el_audio_para_audifonos_se_rehace_exacto_desde_el_campo"] = bool(np.array_equal(bin_rehecho, leer_wav(PROTO / "binaural_3dt_d2.wav")))

# ------------------------------------------------------------------ F) una sola fuente que da una vuelta
t = np.arange(len(original)) / 48000.0
fuente = original.mean(axis=1)                                                  # la música en mono, como única fuente
az = 2 * np.pi * t / 15.0                                                       # una vuelta completa en los 15 segundos
Lb, Rb, _ = proto.render_binaural_desde_foa(0.5 * fuente, fuente * np.cos(az), fuente * np.sin(az), 0 * fuente)
ventana = 12000                                                                 # un cuarto de segundo
ild, esperado = [], []
for i in range(0, len(t) - ventana + 1, ventana):
    l, r = Lb[i:i + ventana].astype(np.float64), Rb[i:i + ventana].astype(np.float64)
    ild.append(20 * np.log10(np.sqrt(np.mean(l ** 2)) / np.sqrt(np.mean(r ** 2))))
    esperado.append(np.sin(az[i + ventana // 2]))                               # +1 = a la izquierda, -1 = a la derecha
ild, esperado = np.array(ild), np.array(esperado)
informe["F_fuente_que_da_una_vuelta"] = {
    "ventanas": len(ild), "correlacion_entre_volumen_entre_oidos_y_trayectoria": round(float(np.corrcoef(ild, esperado)[0, 1]), 4),
    "diferencia_maxima_a_la_izquierda_db": round(float(ild.max()), 2), "diferencia_maxima_a_la_derecha_db": round(float(ild.min()), 2),
    "nota": "prueba propia con el decodificador sintético del prototipo; mide el archivo, no lo que percibe una persona",
}

# ------------------------------------------------------------------ G) lo que pesa cada pieza en FLOW
FLOW = COPIA / "material" / "herramientas" / "flow" / "flow.py"
T = TMP / "flow"
T.mkdir()
pesos = {}
for nombre, origen, modos in (("campo_4_canales", PROTO / "campo_foa_4d.wav", ("enigma-native", "enigma")), ("base_estereo", MEJORA / "base_estereo.wav", ("enigma",)),
                              ("ficha_X_Z", PROTO / "ficha_espacial.wav", ("enigma",)), ("para_audifonos", PROTO / "binaural_3dt_d2.wav", ("enigma",))):
    shutil.copyfile(origen, T / (nombre + ".wav"))
    for modo in modos:
        c, s = correr([sys.executable, "-B", FLOW, "encode-music", nombre + ".wav", f"{nombre}-{modo}.flow", "--mode", modo], T)
        if c != 0:
            pesos[f"{nombre} ({modo})"] = {"error": s[-160:]}
            continue
        c, s = correr([sys.executable, "-B", FLOW, "decode-music", f"{nombre}-{modo}.flow", f"{nombre}-{modo}.wav"], T)
        pesos[f"{nombre} ({modo})"] = {"bytes": (T / f"{nombre}-{modo}.flow").stat().st_size,
                                       "regresa_identico": c == 0 and (T / f"{nombre}-{modo}.wav").read_bytes() == origen.read_bytes()}
informe["G_pesos_en_flow"] = pesos

(AQUI / "auditoria-4d.json").write_text(json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
shutil.rmtree(TMP, ignore_errors=True)
print(json.dumps(informe, indent=1, ensure_ascii=False))
