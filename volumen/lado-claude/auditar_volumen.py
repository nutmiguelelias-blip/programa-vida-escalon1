# -*- coding: utf-8 -*-
"""Auditoría de la apuesta del volumen (causa c: auditoría formal).

Idea: al juez no se le cree, se le vuelve a calcular. Este programa
  A) rehace las cuentas con sus propios números (sin usar el código del juez),
  B) revisa los cuatro audios que entregó,
  C) prueba el códec nuevo como lo usaría cualquiera, desde la línea de comandos.
Todo se hace sobre una COPIA de la caja: la caja es evidencia y no se toca.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

CAJA = Path(r"D:\antigravity-trabajo\apuesta-volumen\G-JUEZ")
AQUI = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix="auditoria-volumen-"))
COPIA = TMP / "caja"
shutil.copytree(CAJA, COPIA)

# Lo que dijo el juez en su DICTAMEN.md, para ponerlo al lado de lo mío.
JUEZ_BARRIDO = {  # razón: (muestras saturadas, errores al deshacer, error máximo)
    "32767/30081": (0, 0, 0), "10902/10000": (1, 1, 25), "11220/10000": (8, 8, 877), "12589/10000": (424, 424, 4053),
    "14125/10000": (1528, 1528, 6883), "2/1": (22257, 22248, 13697), "4/1": (305005, 304974, 21889),
}
JUEZ_BAJAR = {"999/1000": (66, 1424), "29204/30081": (None, 41901), "1/2": (None, 719155)}  # (choques en 16 bits, fallos en el audio)
JUEZ_PESOS = {"base_enigma": 1325760, "receta_FLOWVOL1": 1325784, "lineal_exacto": 1363911}
JUEZ_LUFS = {"01": -11.4, "02": -10.7, "03": -9.1, "04": -9.5}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def redondear(p: int, q: int, x):
    """Multiplica por p/q y redondea al entero más cercano (la misma regla del teorema)."""
    return (2 * p * np.asarray(x, dtype=np.int64) + q) // (2 * q)


def recortar(y):
    """Lo que no cabe en 16 bits se aplasta contra el borde (eso es 'saturar')."""
    return np.clip(y, -32768, 32767)


def leer_wav(ruta: Path):
    with wave.open(str(ruta), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (2, 2, 48000), "formato inesperado"
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")


def medir_ffmpeg(ruta: Path):
    """Sonoridad (LUFS) y pico real según ffmpeg, la misma vara que usó el juez."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(ruta), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lufs = re.findall(r"I:\s+(-?\d+\.\d+) LUFS", r.stderr)
    pico = re.findall(r"Peak:\s+(-?\d+\.\d+) dBFS", r.stderr)
    return (float(lufs[-1]) if lufs else None, float(pico[-1]) if pico else None)


def pico_entre_muestras_db(canal) -> float:
    """Pico 'entre muestras': se reconstruye la onda 8 veces más fina y se mira su punto más alto."""
    n = len(canal)
    fino = np.fft.irfft(np.fft.rfft(canal.astype(np.float64)), n * 8) * 8
    return round(20 * float(np.log10(np.max(np.abs(fino)) / 32768)), 3)


def racha_en_el_pico(canal) -> int:
    """La racha más larga de muestras pegadas al pico. Una racha larga es la marca de un recorte plano."""
    pico = int(np.max(np.abs(canal.astype(np.int64))))
    pegadas = (np.abs(canal.astype(np.int64)) >= pico - 1).astype(np.int8)
    cambios = np.diff(np.concatenate(([0], pegadas, [0])))
    inicios, finales = np.flatnonzero(cambios == 1), np.flatnonzero(cambios == -1)
    return int((finales - inicios).max()) if len(inicios) else 0


informe = {}
x = np.frombuffer((CAJA / "material" / "audio" / "original.pcm").read_bytes(), dtype="<i2").astype(np.int64)
todos = np.arange(-32768, 32768, dtype=np.int64)          # los 65 536 números de 16 bits

# ------------------------------------------------------------------ A) las cuentas
informe["A_original"] = {
    "sha256": sha((CAJA / "material" / "audio" / "original.pcm").read_bytes()),
    "muestras": int(x.size), "minimo": int(x.min()), "maximo": int(x.max()),
    "pico_dbfs": round(20 * float(np.log10(np.max(np.abs(x)) / 32768)), 6),
    "margen_hasta_el_tope_db": round(20 * float(np.log10(32767 / np.max(np.abs(x)))), 6),
    "muestras_por_encima_de_menos_1_dbfs": int(np.count_nonzero(np.abs(x) > 29204)),
}

subir = {}
for p, q in ((32767, 30081), (1000, 999), (3, 2), (2, 1), (7, 3)):
    y = redondear(p, q, todos)                              # sin recortar: en enteros sin límite
    subir[f"{p}/{q}"] = {"salidas_distintas_de_65536": int(np.unique(y).size),
                         "errores_al_deshacer": int(np.count_nonzero(redondear(q, p, y) != todos))}
informe["A_subir_sin_tope"] = subir

bajar = {}
for p, q in ((999, 1000), (29204, 30081), (1, 2)):
    y = redondear(p, q, todos)
    ya = redondear(p, q, x)
    bajar[f"{p}/{q}"] = {"choques_en_16_bits": int(todos.size - np.unique(y).size),
                         "fallos_al_deshacer_en_el_audio": int(np.count_nonzero(redondear(q, p, ya) != x)),
                         "juez": JUEZ_BAJAR[f"{p}/{q}"]}
informe["A_bajar"] = bajar

barrido = {}
for clave, juez in JUEZ_BARRIDO.items():
    p, q = (int(n) for n in clave.split("/"))
    libre = redondear(p, q, x)
    saturadas = int(np.count_nonzero((libre > 32767) | (libre < -32768)))
    vuelta = redondear(q, p, recortar(libre))
    mio = (saturadas, int(np.count_nonzero(vuelta != x)), int(np.max(np.abs(vuelta - x))))
    barrido[clave] = {"db": round(20 * float(np.log10(p / q)), 4), "mio": mio, "juez": juez, "coincide": mio == juez}
informe["A_barrido_con_tope_de_16_bits"] = barrido

# ------------------------------------------------------------------ B) los audios entregados
audios = {}
nombres = {"01": "01_original_sin_cambio.wav", "02": "02_lineal_exacto_0dbfs.wav",
           "03": "03_limitador_flow_techo_m1dbfs.wav", "04": "04_loudnorm_ffmpeg_techo_m1dbfs.wav"}
ondas = {k: leer_wav(CAJA / "audios" / v).astype(np.int64) for k, v in nombres.items()}
subido = redondear(32767, 30081, x)
recorte_duro = recortar(redondear(14125, 10000, x))        # +3 dB a lo bruto, para comparar la forma
for k, v in nombres.items():
    y = ondas[k]
    lufs, pico_ffmpeg = medir_ffmpeg(CAJA / "audios" / v)
    audios[k] = {
        "archivo": v, "pico": int(np.max(np.abs(y))), "muestras_sobre_menos_1_dbfs": int(np.count_nonzero(np.abs(y) > 29204)),
        "muestras_distintas_del_original": int(np.count_nonzero(y != x)),
        "lufs": lufs, "lufs_del_juez": JUEZ_LUFS[k], "pico_real_ffmpeg_dbfs": pico_ffmpeg,
        "pico_entre_muestras_dbfs": max(pico_entre_muestras_db(y[0::2]), pico_entre_muestras_db(y[1::2])),
        "racha_mas_larga_en_el_pico": max(racha_en_el_pico(y[0::2]), racha_en_el_pico(y[1::2])),
    }
audios["01"]["es_el_original_exacto"] = bool(np.array_equal(ondas["01"], x))
audios["02"]["es_mi_misma_cuenta"] = bool(np.array_equal(ondas["02"], subido))
audios["02"]["se_deshace_exacto_desde_el_wav"] = bool(np.array_equal(redondear(30081, 32767, ondas["02"]), x))
audios["comparacion_recorte_duro_3db"] = {"racha_mas_larga_en_el_pico": max(racha_en_el_pico(recorte_duro[0::2]), racha_en_el_pico(recorte_duro[1::2])),
                                          "muestras_en_el_tope": int(np.count_nonzero(np.abs(recorte_duro) >= 32767))}
informe["B_audios"] = audios

# ------------------------------------------------------------------ C) el códec nuevo, usado desde fuera
FLOW_NUEVO = COPIA / "codec_nuevo" / "flow.py"
FLOW_VIEJO = COPIA / "material" / "herramientas" / "flow" / "flow.py"
ORIGINAL_WAV = COPIA / "audios" / "01_original_sin_cambio.wav"
T = TMP / "trabajo"
T.mkdir()


def flow(programa: Path, *args, espera=900):
    r = subprocess.run([sys.executable, "-B", str(programa), *[str(a) for a in args]], cwd=T, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=espera)
    return r.returncode, (r.stderr or r.stdout).strip()[-260:]


codec = {}
try:
    r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "codec_nuevo/tests", "-v"], cwd=COPIA, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=900)
    salida = r.stdout + r.stderr
    codec["pruebas_del_juez"] = {"codigo_de_salida": r.returncode, "resumen": (re.findall(r"Ran \d+ tests? in [\d.]+s", salida) or ["?"])[-1],
                                 "ok": len(re.findall(r"\.\.\. ok", salida)), "fallos": len(re.findall(r"\.\.\. (FAIL|ERROR)", salida))}
except Exception as e:                                       # si algo truena, se anota y se sigue
    codec["pruebas_del_juez"] = {"error": repr(e)[:200]}

pasos = {}
# 1) Sin opciones de volumen, ¿el códec nuevo escribe exactamente lo mismo que el viejo?
c1, e1 = flow(FLOW_VIEJO, "encode-music", ORIGINAL_WAV, "viejo.flow", "--mode", "enigma")
c2, e2 = flow(FLOW_NUEVO, "encode-music", ORIGINAL_WAV, "nuevo.flow", "--mode", "enigma")
if c1 == 0 and c2 == 0:
    a, b = (T / "viejo.flow").read_bytes(), (T / "nuevo.flow").read_bytes()
    pasos["modo_normal"] = {"bytes_viejo": len(a), "bytes_nuevo": len(b), "identicos_byte_a_byte": a == b, "juez_base": JUEZ_PESOS["base_enigma"]}
else:
    pasos["modo_normal"] = {"error": (c1, e1, c2, e2)}

# 2) Limitador guardando el original: +24 bytes, se oye más fuerte y se puede deshacer exacto.
c, e = flow(FLOW_NUEVO, "encode-music", ORIGINAL_WAV, "receta.flow", "--mode", "enigma", "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original")
if c == 0:
    fila = {"bytes": (T / "receta.flow").stat().st_size, "juez": JUEZ_PESOS["receta_FLOWVOL1"]}
    if "bytes_nuevo" in pasos["modo_normal"]:
        fila["bytes_de_mas_sobre_el_modo_normal"] = fila["bytes"] - pasos["modo_normal"]["bytes_nuevo"]
    c, e = flow(FLOW_NUEVO, "decode-music", "receta.flow", "receta-deshecha.wav", "--undo-gain")
    fila["deshacer_da_el_original_exacto"] = c == 0 and np.array_equal(leer_wav(T / "receta-deshecha.wav"), x)
    c, e = flow(FLOW_NUEVO, "decode-music", "receta.flow", "receta-aplicada.wav", "--apply-gain")
    fila["aplicar_da_el_audio_03_del_juez"] = c == 0 and np.array_equal(leer_wav(T / "receta-aplicada.wav"), ondas["03"])
    fila["igual_al_ejemplo_del_juez"] = (T / "receta.flow").read_bytes() == (CAJA / "pruebas" / "ejemplo_03_limitador_keep_original.flow").read_bytes()
    pasos["limitador_con_original_guardado"] = fila
else:
    pasos["limitador_con_original_guardado"] = {"error": (c, e)}

# 3) Subida lineal exacta hasta el tope (hay que pedir permiso para pasar de -1 dBFS).
c, e = flow(FLOW_NUEVO, "encode-music", ORIGINAL_WAV, "lineal.flow", "--mode", "enigma", "--gain-ratio", "32767/30081",
            "--volume-mode", "linear-exact", "--allow-above-minus1db")
if c == 0:
    fila = {"bytes": (T / "lineal.flow").stat().st_size, "juez": JUEZ_PESOS["lineal_exacto"]}
    c, e = flow(FLOW_NUEVO, "decode-music", "lineal.flow", "lineal-deshecha.wav", "--undo-gain")
    fila["deshacer_da_el_original_exacto"] = c == 0 and np.array_equal(leer_wav(T / "lineal-deshecha.wav"), x)
    pasos["lineal_exacto"] = fila
else:
    pasos["lineal_exacto"] = {"error": (c, e)}

# 4) Los ejemplos .flow que dejó el juez: ¿devuelven el original?
for nombre in ("ejemplo_02_lineal_exacto.flow", "ejemplo_03_limitador_keep_original.flow"):
    shutil.copyfile(CAJA / "pruebas" / nombre, T / nombre)
    c, e = flow(FLOW_NUEVO, "decode-music", nombre, nombre + ".wav", "--undo-gain")
    pasos[nombre] = {"bytes": (T / nombre).stat().st_size,
                     "deshacer_da_el_original_exacto": c == 0 and np.array_equal(leer_wav(T / (nombre + ".wav")), x), "aviso": "" if c == 0 else e}

# 5) Lo que el códec debe NEGARSE a hacer (un código distinto de 0 significa 'me negué').
negativas = {
    "bajar_el_volumen_en_modo_exacto": ["--gain-ratio", "1/2", "--volume-mode", "linear-exact"],
    "subir_3_db_en_modo_exacto_(satura)": ["--gain-db", "3.0", "--volume-mode", "linear-exact", "--allow-above-minus1db"],
    "subir_exacto_pasando_de_menos_1_dbfs_sin_permiso": ["--gain-ratio", "32767/30081", "--volume-mode", "linear-exact"],
    "limitador_sin_guardar_el_original_ni_permiso": ["--gain-db", "3.0", "--volume-mode", "limiter"],
}
pasos["negativas"] = {}
for nombre, opciones in negativas.items():
    c, e = flow(FLOW_NUEVO, "encode-music", ORIGINAL_WAV, "no.flow", "--mode", "enigma", *opciones)
    pasos["negativas"][nombre] = {"se_nego": c != 0, "mensaje": e.splitlines()[-1][:200] if e else ""}
    (T / "no.flow").unlink(missing_ok=True)
codec["pasos"] = pasos
informe["C_codec_nuevo"] = codec

(AQUI / "auditoria-volumen.json").write_text(json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
shutil.rmtree(TMP, ignore_errors=True)
print(json.dumps(informe, indent=1, ensure_ascii=False))
