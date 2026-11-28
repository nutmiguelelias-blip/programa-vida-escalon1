# -*- coding: utf-8 -*-
"""Pruebas del lado de Claude. Se corren DESPUÉS de sellar la predicción y no se enseñan a las cajas.

Sirven para dos cosas: tener mis propias cifras (el «lado Claude» del doble ciego) y saber qué
esperar cuando lleguen las cajas. Todo lo que mide aquí lo repiten los dos equipos a ciegas.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
SECRETO = AQUI / "secreto"
CAJAS = Path(r"D:\antigravity-trabajo\apuesta-reconstruccion")
SHOW = Path(r"D:\antigravity-trabajo\showcase-flow-canciones")
sys.path.insert(0, str(AQUI.parent / "orquestador" / "plantillas"))
import formula  # noqa: E402  (la herramienta: F_{2c+1,c} y Toroide C-4)

HZ, CANALES = 48000, 2
CODIFICAR = ["-c:a", "libmp3lame", "-b:a", "64k", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact"]
TMP = Path(tempfile.mkdtemp(prefix="apuesta-"))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def ffmpeg(*orden) -> bytes:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *[str(x) for x in orden]], capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[-400:])
    return r.stdout


def codificar(pcm: bytes) -> bytes:
    """La receta de las cajas, con archivos (no con tuberías) para que el MP3 salga byte a byte igual."""
    entrada, salida = TMP / "e.pcm", TMP / "s.mp3"
    entrada.write_bytes(pcm)
    ffmpeg("-f", "s16le", "-ar", HZ, "-ac", CANALES, "-i", entrada, *CODIFICAR, salida)
    return salida.read_bytes()


def volteos(base_pcm: np.ndarray, mp3_base: bytes):
    """Prueba fija: 100 veces se cambia el bit menos significativo de UNA muestra y se vuelve a codificar."""
    n, iguales, distintos = len(base_pcm), 0, []
    for i in range(100):
        j = (i * 7919 + 13) % n
        copia = base_pcm.copy()
        copia[j] ^= 1
        if codificar(copia.tobytes()) == mp3_base:
            iguales += 1
        else:
            distintos.append(i)
    return iguales, distintos


def entropia(v: np.ndarray) -> float:
    _, cuentas = np.unique(v, return_counts=True)
    p = cuentas / cuentas.sum()
    return float(-(p * np.log2(p)).sum())


def flac_bytes(pcm: bytes) -> int:
    entrada, salida = TMP / "f.pcm", TMP / "f.flac"
    entrada.write_bytes(pcm)
    ffmpeg("-f", "s16le", "-ar", HZ, "-ac", CANALES, "-i", entrada, "-c:a", "flac", "-compression_level", "8",
           "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", salida)
    return salida.stat().st_size


def rms_db(a: np.ndarray, b: np.ndarray) -> float:
    """Tamaño del error entre a y b, en dB respecto al tamaño de a (más negativo = más parecido)."""
    e = float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))
    return float("-inf") if e == 0 else 10 * float(np.log10(e / float(np.mean(a.astype(np.float64) ** 2))))


res = {}

# ---------------------------------------------------------------- Caso D
w = wave.open(str(SHOW / "04_Regalo_VIDA_Humanidad_Original.wav"), "rb")
objetivo = w.readframes(w.getnframes())
w.close()
fuente = SHOW / "04_Regalo_VIDA_Humanidad_fuente.mp3"
recetas = {
    "-ar 48000 -c:a pcm_s16le": ["-i", fuente, "-ar", 48000, "-c:a", "pcm_s16le", "-f", "s16le", "-"],
    "-ar 48000 -ac 2 -sample_fmt s16": ["-i", fuente, "-ar", 48000, "-ac", 2, "-sample_fmt", "s16", "-f", "s16le", "-"],
    "decodificador entero (-c:a mp3) -ar 48000": ["-c:a", "mp3", "-i", fuente, "-ar", 48000, "-c:a", "pcm_s16le", "-f", "s16le", "-"],
    "aresample soxr 48000": ["-i", fuente, "-af", "aresample=48000:resampler=soxr", "-c:a", "pcm_s16le", "-f", "s16le", "-"],
    "-ar 48000 -bitexact": ["-i", fuente, "-ar", 48000, "-c:a", "pcm_s16le", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-f", "s16le", "-"],
}
T = np.frombuffer(objetivo, dtype="<i2")
caso_d = []
for nombre, orden in recetas.items():
    try:
        pcm = ffmpeg(*orden)
    except RuntimeError as e:
        caso_d.append({"receta": nombre, "error": str(e)[:120]})
        continue
    fila = {"receta": nombre, "bytes": len(pcm), "huella_igual": sha(pcm) == sha(objetivo)}
    if not fila["huella_igual"]:
        P = np.frombuffer(pcm, dtype="<i2")
        m = min(len(P), len(T))
        dif = P[:m].astype(np.int32) - T[:m].astype(np.int32)
        fila.update(tramas_de_mas=(len(P) - len(T)) // 2, muestras_distintas=int(np.count_nonzero(dif)),
                    porcentaje_iguales=round(100 * float(np.mean(dif == 0)), 4), dif_max=int(np.abs(dif).max()))
    caso_d.append(fila)
res["caso_D"] = {"objetivo_bytes": len(objetivo), "fuente_mp3_bytes": fuente.stat().st_size, "recetas": caso_d,
                 "logrado": any(f.get("huella_igual") for f in caso_d)}

# ------------------------------------------------- Tramo S (con el original)
X = np.frombuffer((SECRETO / "original_S.pcm").read_bytes(), dtype="<i2").copy()
mp3_s = (CAJAS / "G-S" / "material" / "pista.mp3").read_bytes()
Y = np.frombuffer((CAJAS / "G-S" / "material" / "decodificada.pcm").read_bytes(), dtype="<i2").copy()
assert codificar(X.tobytes()) == mp3_s, "mi codificación no reproduce pista.mp3"
r = X.astype(np.int32) - Y.astype(np.int32)
g = float(np.sum(X.astype(np.float64) * Y) / np.sum(Y.astype(np.float64) ** 2))
iguales, distintos = volteos(X, mp3_s)
flac_x = flac_bytes(X.tobytes())
res["tramo_S"] = {
    "q1_iguales": int(np.count_nonzero(r == 0)), "porcentaje_iguales": round(100 * float(np.mean(r == 0)), 3),
    "q2_suma_abs": int(np.abs(r).sum()), "q3_max_abs": int(np.abs(r).max()),
    "q4_entropia_residuo": round(entropia(r), 6), "q5_entropia_original": round(entropia(X), 6),
    "q6_ganancia": round(g, 6), "q7_flac_original_bytes": flac_x, "q8_mp3_bytes": len(mp3_s),
    "volteos_iguales": iguales, "volteos_distintos": distintos,
    "error_decodificada_db": round(rms_db(X, Y), 2), "error_con_volumen_corregido_db": round(rms_db(X, g * Y.astype(np.float64)), 2),
}

# Una ficha sencilla mía, solo como referencia: el residuo (con el volumen corregido) guardado en FLAC.
r_g = X.astype(np.int32) - np.rint(g * Y.astype(np.float64)).astype(np.int32)
fichas = {}
for nombre, resto in (("residuo_directo", r), ("residuo_con_volumen", r_g)):
    if np.abs(resto).max() <= 32767:
        fichas[nombre] = flac_bytes(resto.astype("<i2").tobytes())
res["ficha_sencilla_claude"] = {k: {"ficha_bytes": v, "total_bytes": v + len(mp3_s), "cociente": round((v + len(mp3_s)) / flac_x, 4),
                                    "ficha_sobre_flac": round(v / flac_x, 4)} for k, v in fichas.items()}

# ¿La fórmula acerca la copia al original? Se aplica a las muestras decodificadas y se cuenta.
u = Y.astype(np.uint16)
pruebas = {"sin fórmula (decodificada)": Y}
for c in formula.CONSTANTES_C4:
    pruebas[f"F c={c}"] = formula.F_familia(u, c, 16).astype(np.uint16).astype(np.int16)
    pruebas[f"deshacer F c={c}"] = formula.deshacer_F_familia(u, c, 16).astype(np.uint16).astype(np.int16)
pruebas["Toroide C-4"] = formula.toroide_C4(u, 16).astype(np.uint16).astype(np.int16)
pruebas["deshacer Toroide C-4"] = formula.deshacer_toroide_C4(u, 16).astype(np.uint16).astype(np.int16)
res["formula_sobre_decodificada"] = {k: {"muestras_iguales_al_original": int(np.count_nonzero(v == X)),
                                         "error_db": round(rms_db(X, v), 2)} for k, v in pruebas.items()}

# ------------------------------------------- Tramo R (volteos sobre la decodificada)
B = np.frombuffer((CAJAS / "G-R" / "material" / "decodificada.pcm").read_bytes(), dtype="<i2").copy()
base = codificar(B.tobytes())
iguales_r, distintos_r = volteos(B, base)
XR = np.frombuffer((SECRETO / "original_R.pcm").read_bytes(), dtype="<i2")
res["tramo_R"] = {"volteos_iguales": iguales_r, "volteos_distintos": distintos_r,
                  "decodificada_iguales_al_original": int(np.count_nonzero(B == XR)),
                  "error_decodificada_db": round(rms_db(XR, B), 2),
                  "recodificar_la_decodificada_da_pista_mp3": base == (CAJAS / "G-R" / "material" / "pista.mp3").read_bytes()}

(AQUI / "mis-resultados.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(res, indent=2, ensure_ascii=False))
