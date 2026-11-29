# -*- coding: utf-8 -*-
"""El único caso que mi revisión marcó: ruido fuerte de banda completa pasado por el limitador.

Mide el pico de la salida con cuatro varas distintas, para saber cuánto se le puede creer al techo:
  1. el pico de muestra,
  2. el medidor del propio códec (filtro FIR x8),
  3. ffmpeg (medidor de pico real de la norma EBU R128),
  4. la reconstrucción matemática ideal de toda la señal (la más estricta).
También prueba qué leería el medidor del códec si su filtro fuera más largo.

Uso:  python medir_ruido.py
"""
import json
import math
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
UNIDO = AQUI.parent
sys.path.insert(0, str(UNIDO))
import volume  # noqa: E402

T = Path(tempfile.mkdtemp(prefix="ruido-"))


def db(x: float) -> float:
    return round(20 * math.log10(max(x, 1e-9) / 32768), 2)


def flow(*args):
    r = subprocess.run([sys.executable, "-B", str(UNIDO / "flow.py"), *args], cwd=T, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode


ruido = np.random.default_rng(7).integers(-24000, 24001, size=96000).astype(np.int64)   # el mismo ruido de la revisión
with wave.open(str(T / "ruido.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(48000)
    w.writeframes(np.stack([ruido, ruido], axis=1).astype("<i2").tobytes())
assert flow("encode-music", "ruido.wav", "ruido.flow", "--mode", "auto", "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original") == 0
assert flow("decode-music", "ruido.flow", "salida.wav", "--apply-gain") == 0
with wave.open(str(T / "salida.wav"), "rb") as w:
    y2 = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2).astype(np.int64)
y = y2[:, 0]

fina = np.fft.irfft(np.fft.rfft(y.astype(np.float64)), len(y) * 8) * 8
ideal = db(float(np.abs(fina[8 * 4800:-8 * 4800]).max()))
r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(T / "salida.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
ffmpeg = re.findall(r"Peak:\s+(-?\d+\.\d+) dBFS", r.stderr)

informe = {
    "pico_de_muestra_dbfs": db(float(np.abs(y).max())),
    "medidor_del_codec_dbfs": round(float(volume.true_peak_dbfs(y2, 16)), 2),
    "ffmpeg_pico_real_dbfs": float(ffmpeg[-1]) if ffmpeg else None,
    "reconstruccion_ideal_dbfs": ideal,
    "techo_prometido_dbfs": -1.0,
}
# Solo para el primer medidor (el de filtro corto): ¿qué leería con un filtro más largo?
# El medidor definitivo ya no usa ese filtro, así que esta parte se salta sola.
if hasattr(volume, "TRUE_PEAK_HALF_TAPS"):
    mas_largo = {}
    original = volume.TRUE_PEAK_HALF_TAPS
    for mitad in (32, 64, 128, 256):
        volume.TRUE_PEAK_HALF_TAPS = mitad
        volume._TRUE_PEAK_TAPS = None                   # obliga a recalcular el filtro
        mas_largo[f"{mitad} muestras por lado"] = round(float(volume.true_peak_dbfs(y2, 16)), 2)
    volume.TRUE_PEAK_HALF_TAPS = original
    volume._TRUE_PEAK_TAPS = None
    informe["lectura_del_medidor_segun_el_largo_del_filtro"] = mas_largo
(AQUI / "ruido-fuerte.json").write_text(json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(informe, indent=2, ensure_ascii=False))
