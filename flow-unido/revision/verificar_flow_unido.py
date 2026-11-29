# -*- coding: utf-8 -*-
"""Revisión independiente del códec unido (carpeta flow-unido).

No usa las pruebas del agente que lo armó: usa el códec desde la línea de comandos, como cualquiera,
y compara contra cosas que ya estaban comprobadas (el FLOW original, los archivos de las tres copias,
el formato espacial escrito aparte en demo_ficha.py).

  A) Sin opciones nuevas, ¿escribe lo mismo que el FLOW original?
  B) ¿Abre los archivos viejos de las tres copias y devuelve lo que debe?
  C) Con las mismas órdenes, ¿salen los mismos tamaños?
  D) ¿Quedaron corregidos los tres defectos del volumen?
  E) ¿El formato espacial coincide con el del juez y con mi implementación?
  F) Sus propias pruebas, corridas otra vez.
  G) ¿Dejó algo fuera de su carpeta?

Uso:  python verificar_flow_unido.py
"""
import importlib.util
import json
import math
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
import os  # noqa: E402

# Por omisión revisa flow-unido. Con FLOW_UNIDO_DIR se puede apuntar a otra copia del códec
# (sirve para probar que esta revisión sí detecta los defectos en la copia vieja).
UNIDO = Path(os.environ.get("FLOW_UNIDO_DIR", str(AQUI.parent)))
SALIDA = AQUI / os.environ.get("FLOW_UNIDO_SALIDA", "verificacion-flow-unido.json")
FLOW = UNIDO / "flow.py"
REPO = Path(r"D:\antigravity-trabajo\repo-vida-escalon1")
FLOW_ORIGINAL = REPO / "musica-flow" / "reproductor" / "codec" / "flow.py"
VOL = Path(r"D:\antigravity-trabajo\apuesta-volumen\G-JUEZ")
SEM = Path(r"D:\antigravity-trabajo\apuesta-semilla\G-JUEZ\pruebas\codec_nuevo_casos")
NEG = Path(r"D:\antigravity-trabajo\apuesta-semilla\C-NEGATIVA\pruebas\flow-hibrido")
J4D = Path(r"D:\antigravity-trabajo\apuesta-4d\JUEZ")
WAV = VOL / "audios" / "01_original_sin_cambio.wav"
PCM = (VOL / "material" / "audio" / "original.pcm").read_bytes()
X = np.frombuffer(PCM, dtype="<i2").astype(np.int64)
T = Path(tempfile.mkdtemp(prefix="revision-flow-unido-"))
GEOMETRIA = ["--format", "s16le", "--rate", "48000", "--channels", "2"]
informe = {}


def correr(programa: Path, *args, espera=1200):
    """Corre un flow.py con sus argumentos dentro de la carpeta temporal. Devuelve (código, último renglón)."""
    r = subprocess.run([sys.executable, "-B", str(programa), *[str(a) for a in args]], cwd=T, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=espera)
    texto = (r.stderr or r.stdout).strip()
    return r.returncode, (texto.splitlines()[-1][:200] if texto else "")


def muestras(ruta: Path):
    """Las muestras de un WAV o de un PCM crudo, como enteros en una sola fila."""
    b = ruta.read_bytes()
    if b[:4] == b"RIFF":
        with wave.open(str(ruta), "rb") as w:
            b = w.readframes(w.getnframes())
    return np.frombuffer(b, dtype="<i2").astype(np.int64)


def escribir_wav(nombre: str, canales, hz=48000):
    """Guarda un WAV de 16 bits. `canales` es una tabla de tramas por canales."""
    canales = np.asarray(canales)
    with wave.open(str(T / nombre), "wb") as w:
        w.setnchannels(canales.shape[1])
        w.setsampwidth(2)
        w.setframerate(hz)
        w.writeframes(canales.astype("<i2").tobytes())


def pico_real_dbfs(canal) -> float:
    """Pico entre muestras: la onda reconstruida 8 veces más fina (sin los bordes)."""
    c = np.asarray(canal, dtype=np.float64)
    fina = np.fft.irfft(np.fft.rfft(c), len(c) * 8) * 8
    borde = min(len(fina) // 10, 8 * 4800)
    return round(20 * math.log10(max(float(np.abs(fina[borde:-borde]).max()), 1e-9) / 32768), 2)


# ------------------------------------------------------------------ A) modo normal idéntico al original
normal = {}
for modo in ("auto", "enigma-native", "enigma"):
    c1, e1 = correr(FLOW_ORIGINAL, "encode-music", WAV, f"viejo-{modo}.flow", "--mode", modo)
    c2, e2 = correr(FLOW, "encode-music", WAV, f"nuevo-{modo}.flow", "--mode", modo)
    if c1 == 0 and c2 == 0:
        a, b = (T / f"viejo-{modo}.flow").read_bytes(), (T / f"nuevo-{modo}.flow").read_bytes()
        normal[modo] = {"bytes": len(b), "identico_al_original": a == b}
    else:
        normal[modo] = {"error": [c1, e1, c2, e2]}
informe["A_modo_normal"] = normal

# ------------------------------------------------------------------ B) archivos viejos
viejos = {}


def abrir(nombre, origen: Path, esperado, *opciones):
    """Copia un archivo viejo, lo decodifica con el códec unido y compara las muestras con lo esperado."""
    shutil.copyfile(origen, T / origen.name)
    for orden, salida in (("decode-music", origen.name + ".wav"), ("decode-pcm", origen.name + ".pcm")):
        c, e = correr(FLOW, orden, origen.name, salida, *opciones)
        if c == 0 and (T / salida).is_file():
            viejos[nombre] = {"orden": orden, "igual_a_lo_esperado": bool(np.array_equal(muestras(T / salida), esperado))}
            return
    viejos[nombre] = {"error": e}


abrir("original_enigma", NEG / "enigma.flow", X)
abrir("original_enigma_pareja", NEG / "enigma-pareja.flow", X)
abrir("volumen_lineal_deshacer", VOL / "pruebas" / "ejemplo_02_lineal_exacto.flow", X, "--undo-gain")
abrir("volumen_limitador_deshacer", VOL / "pruebas" / "ejemplo_03_limitador_keep_original.flow", X, "--undo-gain")
abrir("volumen_limitador_aplicar", VOL / "pruebas" / "ejemplo_03_limitador_keep_original.flow", muestras(VOL / "audios" / "03_limitador_flow_techo_m1dbfs.wav"), "--apply-gain")
abrir("semilla_musica", SEM / "original-semilla.flow", X)
abrir("semilla_nativa_musica", SEM / "original-semilla-nativa.flow", X)
abrir("semilla_sintetica", SEM / "sint_F16_2880k.flow", muestras(SEM / "sint_F16_2880k.pcm"))
informe["B_archivos_viejos"] = viejos

# ------------------------------------------------------------------ C) mismos tamaños con las mismas órdenes
(T / "original.pcm").write_bytes(PCM)
shutil.copyfile(SEM / "sint_F16_2880k.pcm", T / "sintetico.pcm")
ESPERADOS = {
    "enigma": (["encode-music", WAV, "t-enigma.flow", "--mode", "enigma"], 1325760),
    "limitador_con_original": (["encode-music", WAV, "t-limitador.flow", "--mode", "enigma", "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original"], 1325784),
    "subida_exacta": (["encode-music", WAV, "t-lineal.flow", "--mode", "enigma", "--gain-ratio", "32767/30081", "--volume-mode", "linear-exact", "--allow-above-minus1db"], 1363911),
    "semilla": (["encode-pcm", "original.pcm", "t-semilla.flow", *GEOMETRIA, "--mode", "semilla"], 1300444),
    "semilla_nativa": (["encode-pcm", "original.pcm", "t-nativa.flow", *GEOMETRIA, "--mode", "semilla-nativa"], 1357580),
    "semilla_sintetica": (["encode-pcm", "sintetico.pcm", "t-sintetico.flow", *GEOMETRIA, "--mode", "semilla"], 136),
}
pesos = {}
for nombre, (orden, esperado) in ESPERADOS.items():
    c, e = correr(FLOW, *orden)
    archivo = T / orden[2]
    pesos[nombre] = {"bytes": archivo.stat().st_size if c == 0 else None, "esperado": esperado,
                     "coincide": c == 0 and archivo.stat().st_size == esperado, "aviso": "" if c == 0 else e}
informe["C_tamanos"] = pesos

# ------------------------------------------------------------------ D) los tres defectos
defectos = {}
# (a) el techo del limitador con sonidos difíciles
t = np.arange(96000) / 48000.0
rng = np.random.default_rng(7)
dificiles = {
    "patron_12_khz": np.tile(np.array([20000, 20000, -20000, -20000]), 24000),
    "patron_12_khz_desfasado": np.tile(np.array([0, 28000, 0, -28000]), 24000),
    "seno_11025_hz": np.rint(22000 * np.sin(2 * np.pi * 11025 * t + 0.4)),
    "seno_15_khz": np.rint(22000 * np.sin(2 * np.pi * 15000 * t + 0.9)),
    "seno_19_khz": np.rint(22000 * np.sin(2 * np.pi * 19000 * t + 0.2)),
    "ruido_fuerte": rng.integers(-24000, 24001, size=96000),
    "golpes": np.where(np.arange(96000) % 997 == 0, 30000, 0) - np.where(np.arange(96000) % 1009 == 0, 30000, 0),
}
techo = {}
for nombre, canal in dificiles.items():
    canal = np.asarray(canal, dtype=np.int64)
    escribir_wav(f"d-{nombre}.wav", np.stack([canal, canal], axis=1))
    c1, e1 = correr(FLOW, "encode-music", f"d-{nombre}.wav", f"d-{nombre}.flow", "--mode", "auto", "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original")
    c2, e2 = correr(FLOW, "decode-music", f"d-{nombre}.flow", f"d-{nombre}-salida.wav", "--apply-gain") if c1 == 0 else (1, e1)
    if c2 == 0:
        y = muestras(T / f"d-{nombre}-salida.wav")[0::2]
        fila = {"pico_de_muestra_dbfs": round(20 * math.log10(max(int(np.abs(y).max()), 1) / 32768), 2), "pico_entre_muestras_dbfs": pico_real_dbfs(y)}
        fila["cumple_menos_1_dbfs"] = fila["pico_entre_muestras_dbfs"] <= -0.95        # 0,05 dB de tolerancia de medida
        c3, _ = correr(FLOW, "decode-music", f"d-{nombre}.flow", f"d-{nombre}-vuelta.wav", "--undo-gain")
        fila["deshacer_da_el_original"] = c3 == 0 and bool(np.array_equal(muestras(T / f"d-{nombre}-vuelta.wav"), muestras(T / f"d-{nombre}.wav")))
        techo[nombre] = fila
    else:
        techo[nombre] = {"el_codec_se_nego": True, "mensaje": e2}
defectos["a_techo_del_limitador"] = techo

# (b) una receta que baja el volumen
tono = np.rint(8000 * np.sin(2 * np.pi * 440 * t[:48000])).astype(np.int64)
escribir_wav("tono.wav", np.stack([tono, tono], axis=1))
g, _ = correr(FLOW, "encode-music", "tono.wav", "tono.flow", "--mode", "auto", "--gain-ratio", "1/2", "--volume-mode", "metadata")
ap, mensaje = correr(FLOW, "decode-music", "tono.flow", "tono-aplicado.wav", "--apply-gain")
de, _ = correr(FLOW, "decode-music", "tono.flow", "tono-deshecho.wav", "--undo-gain")
mitad = (2 * 1 * tono + 2) // (2 * 2)                                         # redondear(1, 2, x), la regla del teorema
rech, _ = correr(FLOW, "encode-music", "tono.wav", "no.flow", "--mode", "auto", "--gain-ratio", "1/2", "--volume-mode", "linear-exact")
defectos["b_receta_que_baja"] = {
    "se_guarda": g == 0, "se_puede_aplicar": ap == 0, "mensaje": "" if ap == 0 else mensaje,
    "lo_aplicado_es_la_mitad_redondeada": ap == 0 and bool(np.array_equal(muestras(T / "tono-aplicado.wav")[0::2], mitad)),
    "deshacer_da_el_original": de == 0 and bool(np.array_equal(muestras(T / "tono-deshecho.wav")[0::2], tono)),
    "bajar_en_modo_exacto_se_sigue_rechazando": rech != 0,
}

# (c) ganancias muy bajas
sys.path.insert(0, str(UNIDO))
import volume as vol  # noqa: E402  el módulo de volumen de la copia que se está revisando
bajas = {}
for pedido in (3.0, -6.0, -60, -80, -90, -100, -120):
    try:
        p, q = vol.gain_db_to_ratio(pedido)
        bajas[f"{pedido} dB"] = {"razon": f"{p}/{q}", "db_real": round(20 * math.log10(p / q), 3), "cabe_en_32_bits": p < 2 ** 32 and q < 2 ** 32,
                                 "error_db": round(abs(20 * math.log10(p / q) - pedido), 3)}
    except Exception as e:                                                     # rechazar con mensaje claro también vale
        bajas[f"{pedido} dB"] = {"rechazado": str(e)[:120]}
defectos["c_ganancias_muy_bajas"] = bajas
informe["D_defectos"] = defectos

# ------------------------------------------------------------------ E) el formato espacial
sys.path.insert(0, str(AQUI.parents[1] / "sonido-4d" / "lado-claude"))
import demo_ficha  # noqa: E402  mi implementación del formato, escrita desde la especificación

espacial = {}
campo_wav = J4D / "material" / "oculta" / "prototipo" / "campo_foa_4d.wav"
shutil.copyfile(J4D / "mejora_juez" / "base_estereo.wav", T / "juez-base.wav")
shutil.copyfile(J4D / "mejora_juez" / "ficha_exacta.jz4d", T / "juez-ficha.jz4d")
c, e = correr(FLOW, "decode-spatial", "juez-base.wav", "juez-ficha.jz4d", "campo-vuelta.wav")
espacial["abre_la_pareja_del_juez"] = {"codigo": c, "identico_al_campo": c == 0 and (T / "campo-vuelta.wav").read_bytes() == campo_wav.read_bytes(), "aviso": "" if c == 0 else e}
c, e = correr(FLOW, "encode-spatial", campo_wav, "mi-base.wav", "mi-ficha.jz4d")
espacial["codifica_igual_que_el_juez"] = {"codigo": c, "aviso": "" if c == 0 else e,
                                          "base_identica": c == 0 and (T / "mi-base.wav").read_bytes() == (T / "juez-base.wav").read_bytes(),
                                          "ficha_identica": c == 0 and (T / "mi-ficha.jz4d").read_bytes() == (T / "juez-ficha.jz4d").read_bytes()}
# Un campo al azar de volumen moderado (para que la base no rebase su margen), contra MI implementación.
azar = rng.integers(-7000, 7001, size=(50000, 4)).astype(np.int64)
escribir_wav("azar4.wav", azar)
c, e = correr(FLOW, "encode-spatial", "azar4.wav", "azar-base.wav", "azar-ficha.jz4d")
fila = {"codigo": c, "aviso": "" if c == 0 else e}
if c == 0:
    L, R = demo_ficha.codificar(azar[:, 0], azar[:, 1], azar[:, 2], azar[:, 3])
    base = muestras(T / "azar-base.wav").reshape(-1, 2)
    fila["la_base_es_la_de_mi_implementacion"] = bool(np.array_equal(base, np.stack([L, R], axis=1)))
    c2, _ = correr(FLOW, "decode-spatial", "azar-base.wav", "azar-ficha.jz4d", "azar-vuelta.wav")
    fila["ida_y_vuelta_exacta"] = c2 == 0 and bool(np.array_equal(muestras(T / "azar-vuelta.wav").reshape(-1, 4), azar))
    # Una ficha estropeada debe rechazarse.
    rota = bytearray((T / "azar-ficha.jz4d").read_bytes())
    rota[200] ^= 1
    (T / "rota.jz4d").write_bytes(bytes(rota))
    c3, _ = correr(FLOW, "decode-spatial", "azar-base.wav", "rota.jz4d", "rota-vuelta.wav")
    fila["rechaza_una_ficha_estropeada"] = c3 != 0
espacial["campo_al_azar"] = fila
informe["E_espacial"] = espacial

# ------------------------------------------------------------------ F) sus propias pruebas
import re  # noqa: E402

copia = T / "copia"
shutil.copytree(UNIDO, copia, ignore=shutil.ignore_patterns("__pycache__"))
r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=copia, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=3000)
salida = r.stdout + r.stderr
informe["F_pruebas_del_agente"] = {
    "codigo_de_salida": r.returncode, "resumen": (re.findall(r"Ran \d+ tests? in [\d.]+s", salida) or ["?"])[-1],
    "ok": len(re.findall(r"\.\.\. ok", salida)), "saltadas": len(re.findall(r"\.\.\. skipped", salida)),
    "fallos": len(re.findall(r"\.\.\. (?:FAIL|ERROR)", salida)), "final": salida.strip().splitlines()[-1] if salida.strip() else "",
}

# ------------------------------------------------------------------ G) limpieza
g = subprocess.run(["git", "status", "--short"], cwd=REPO, capture_output=True, text=True)
basura = [str(p) for carpeta in (VOL, SEM.parent.parent, NEG.parent.parent, J4D) for p in carpeta.rglob("__pycache__")]
informe["G_limpieza"] = {"el_repo_sigue_limpio": g.stdout.strip() == "", "carpetas_pycache_en_las_cajas": len(basura),
                         "archivos_en_flow_unido": sum(1 for p in UNIDO.rglob("*") if p.is_file() and "__pycache__" not in p.parts)}

SALIDA.write_text(json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
shutil.rmtree(T, ignore_errors=True)
print(json.dumps(informe, indent=1, ensure_ascii=False))
