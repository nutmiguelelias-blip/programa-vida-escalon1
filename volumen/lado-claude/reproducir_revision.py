# -*- coding: utf-8 -*-
"""Reproduce los tres defectos que la revisión automática encontró en el códec de volumen.

Al abrir la solicitud de cambios en GitHub, un revisor automático (Codex) dejó tres observaciones sobre
`codec_nuevo/`, el FLOW con volumen que armó el juez. Este programa las comprueba una por una:

  1. El limitador promete no pasar del techo, pero solo mira las muestras. Con un sonido muy agudo,
     la onda que pasa ENTRE las muestras sí lo rebasa.
  2. Una receta que BAJA el volumen se puede guardar y deshacer, pero no se puede aplicar.
  3. Las ganancias por debajo de -80 dB se convierten en -80 dB sin avisar.

No necesita audio: fabrica sus propias señales.  Uso:  python reproducir_revision.py
"""
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
CODEC = AQUI.parent / "codec_nuevo"                                    # así está en el repo
if not CODEC.is_dir():
    CODEC = Path("D:/antigravity-trabajo/apuesta-volumen/G-JUEZ/codec_nuevo")   # así está en la caja del juez
sys.path.insert(0, str(CODEC))
import volume  # noqa: E402

T = Path(tempfile.mkdtemp(prefix="revision-volumen-"))


def escribir_wav(nombre: str, canal):
    """Guarda un WAV estéreo de 16 bits y 48 kHz con el mismo canal en los dos lados."""
    with wave.open(str(T / nombre), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(np.stack([canal, canal], axis=1).astype("<i2").tobytes())


def leer_wav(nombre: str):
    with wave.open(str(T / nombre), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2).astype(np.int64)


def flow(*args):
    """Usa el códec desde la línea de comandos, como lo usaría cualquiera. Devuelve (código, último renglón)."""
    r = subprocess.run([sys.executable, "-B", str(CODEC / "flow.py"), *args], cwd=T, capture_output=True, text=True, encoding="utf-8", errors="replace")
    texto = (r.stderr or r.stdout).strip()
    return r.returncode, texto.splitlines()[-1] if texto else ""


def db(x: float) -> float:
    return round(20 * math.log10(x / 32768), 2)


informe = {}

# 1) El techo del limitador con un sonido muy agudo: a, a, -a, -a es un tono de 12 kHz.
a = 20000
escribir_wav("agudo.wav", np.tile(np.array([a, a, -a, -a], dtype=np.int64), 24000))
c1, _ = flow("encode-music", "agudo.wav", "agudo.flow", "--mode", "auto", "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original")
c2, _ = flow("decode-music", "agudo.flow", "agudo-limitado.wav", "--apply-gain")
y = leer_wav("agudo-limitado.wav")[:, 0]
centro = y[4800:-4800].astype(np.float64)                             # sin los bordes
fina = np.fft.irfft(np.fft.rfft(centro), len(centro) * 8) * 8        # la misma onda, 8 veces más fina
informe["1_techo_del_limitador"] = {
    "el_codec_acepto": c1 == 0 and c2 == 0, "techo_prometido_dbfs": -1.0,
    "pico_de_muestra_dbfs": db(float(np.abs(y).max())), "pico_entre_muestras_dbfs": db(float(np.abs(fina).max())),
    "se_pasa_del_techo_entre_muestras": db(float(np.abs(fina).max())) > -1.0,
}

# 2) Una receta que baja el volumen a la mitad.
t = np.arange(48000) / 48000.0
escribir_wav("tono.wav", np.rint(8000 * np.sin(2 * np.pi * 440 * t)).astype(np.int64))
guardar, _ = flow("encode-music", "tono.wav", "tono.flow", "--mode", "auto", "--gain-ratio", "1/2", "--volume-mode", "metadata")
aplicar, mensaje = flow("decode-music", "tono.flow", "tono-aplicado.wav", "--apply-gain")
deshacer, _ = flow("decode-music", "tono.flow", "tono-deshecho.wav", "--undo-gain")
informe["2_receta_que_baja_el_volumen"] = {
    "se_guarda": guardar == 0, "se_puede_aplicar": aplicar == 0, "mensaje_al_aplicar": mensaje[:160],
    "al_deshacer_regresa_el_original": deshacer == 0 and bool(np.array_equal(leer_wav("tono-deshecho.wav"), leer_wav("tono.wav"))),
}

# 3) Ganancias muy bajas.
informe["3_ganancias_muy_bajas"] = {}
for pedido in (-60, -80, -90, -100, -120):
    p, q = volume.gain_db_to_ratio(pedido)
    informe["3_ganancias_muy_bajas"][f"{pedido} dB"] = f"{p}/{q} = {20 * math.log10(p / q):.1f} dB"

(AQUI / "revision-automatica.json").write_text(json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(informe, indent=2, ensure_ascii=False))
