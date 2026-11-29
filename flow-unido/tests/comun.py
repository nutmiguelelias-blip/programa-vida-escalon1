"""Piezas que comparten todas las pruebas de flow-unido: rutas, ayudantes y señales de prueba.

Las rutas de `D:\\antigravity-trabajo\\...` son material de SOLO LECTURA: las pruebas nunca escriben
ahí. Todo lo que generan va a una carpeta temporal del sistema, que se borra al terminar.
Si un archivo externo no existe, la prueba que lo necesita se SALTA con un mensaje (no falla).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True          # no dejar carpetas __pycache__ en ningún lado

import numpy as np  # noqa: E402

CODEC_DIR = Path(__file__).resolve().parent.parent          # la carpeta flow-unido
if str(CODEC_DIR) not in sys.path:
    sys.path.insert(0, str(CODEC_DIR))

import flow  # noqa: E402
import volume  # noqa: E402

# --- Material externo (solo lectura) -------------------------------------------------------
REPO = CODEC_DIR.parent                                    # en el repo, flow-unido está en la raíz
ORIGINAL_CODEC_DIR = REPO / "musica-flow" / "reproductor" / "codec"       # el FLOW original
ORIGINAL_FLOW = ORIGINAL_CODEC_DIR / "flow.py"
OLD_VOLUME = REPO / "volumen" / "codec_nuevo" / "volume.py"               # volume.py antes de corregirlo
VOLUME_CODEC_DIR = REPO / "volumen" / "codec_nuevo"
SEED_CODEC_DIR = REPO / "semilla" / "codec_nuevo"
JUDGE_SPATIAL_CODEC = REPO / "sonido-4d" / "juez" / "mejora_juez" / "codec.py"
DEMO_FICHA = REPO / "sonido-4d" / "lado-claude" / "demo_ficha.py"

VOLUME_BOX = Path(r"D:\antigravity-trabajo\apuesta-volumen\G-JUEZ")
ORIGINAL_PCM = VOLUME_BOX / "material" / "audio" / "original.pcm"         # 15 s, 48 kHz, estéreo, 16 bits
ORIGINAL_PCM_SHA256 = "d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05"
ORIGINAL_WAV = VOLUME_BOX / "audios" / "01_original_sin_cambio.wav"
AUDIO_02 = VOLUME_BOX / "audios" / "02_lineal_exacto_0dbfs.wav"
AUDIO_03 = VOLUME_BOX / "audios" / "03_limitador_flow_techo_m1dbfs.wav"
EXAMPLE_02 = VOLUME_BOX / "pruebas" / "ejemplo_02_lineal_exacto.flow"
EXAMPLE_03 = VOLUME_BOX / "pruebas" / "ejemplo_03_limitador_keep_original.flow"

SEED_CASES = Path(r"D:\antigravity-trabajo\apuesta-semilla\G-JUEZ\pruebas\codec_nuevo_casos")
SEED_FLOW = SEED_CASES / "original-semilla.flow"
SEED_NATIVE_FLOW = SEED_CASES / "original-semilla-nativa.flow"
SYNTH_FLOW = SEED_CASES / "sint_F16_2880k.flow"
SYNTH_PCM = SEED_CASES / "sint_F16_2880k.pcm"

NEGATIVE_TESTS = Path(r"D:\antigravity-trabajo\apuesta-semilla\C-NEGATIVA\pruebas")
ENIGMA_FLOW = NEGATIVE_TESTS / "flow-hibrido" / "enigma.flow"
ENIGMA_PAIR_FLOW = NEGATIVE_TESTS / "flow-hibrido" / "enigma-pareja.flow"
AUTO_FLOW = NEGATIVE_TESTS / "flow" / "auto.flow"                         # extra: se usan si existen
ENIGMA_NATIVE_FLOW = NEGATIVE_TESTS / "flow" / "enigma-native.flow"

SPATIAL_BOX = Path(r"D:\antigravity-trabajo\apuesta-4d\JUEZ")
JUDGE_BASE = SPATIAL_BOX / "mejora_juez" / "base_estereo.wav"
JUDGE_TOKEN = SPATIAL_BOX / "mejora_juez" / "ficha_exacta.jz4d"
FIELD_4CH = SPATIAL_BOX / "material" / "oculta" / "prototipo" / "campo_foa_4d.wav"

# Tamaños que daban las tres copias con las mismas órdenes (tramo de 15 s).
SIZE_ENIGMA = 1_325_760
SIZE_LIMITER_KEEP_ORIGINAL = 1_325_784
SIZE_LINEAR_EXACT = 1_363_911
SIZE_SEED = 1_300_444
SIZE_SEED_NATIVE = 1_357_580
SIZE_SYNTH_SEED = 136

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)                   # no abrir ventanas en Windows
# Los procesos hijos no escriben .pyc y hablan en UTF-8 (así los acentos de sus mensajes se leen bien).
_ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")


class FlowTestCase(unittest.TestCase):
    """Caso de prueba con carpeta temporal propia y ayudantes para usar la línea de comandos."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="flow-unido-pruebas-")
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def need(self, *paths: Path) -> None:
        """Salta la prueba (sin fallar) si falta algún archivo externo."""
        need_files(self, *paths)

    def cli(self, *args, check: bool = True) -> subprocess.CompletedProcess:
        """Corre `python -B flow.py ...` del códec unido. Con check=True exige que termine bien."""
        result = run_flow(CODEC_DIR / "flow.py", *args, cwd=self.tmp)
        if check:
            self.assertEqual(result.returncode, 0, f"flow.py {' '.join(map(str, args))}\n{result.stderr}")
        return result

    def cli_json(self, *args) -> dict:
        return json.loads(self.cli(*args).stdout)


def need_files(test: unittest.TestCase, *paths: Path) -> None:
    for path in paths:
        if not Path(path).exists():
            test.skipTest(f"Falta el archivo externo (solo lectura): {path}")


def run_flow(flow_py: Path, *args, cwd: Path) -> subprocess.CompletedProcess:
    """Corre un flow.py como lo haría una persona en la terminal, sin escribir .pyc ni abrir ventanas."""
    return subprocess.run(
        [sys.executable, "-B", str(flow_py), *map(str, args)],
        cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=_ENV, creationflags=_NO_WINDOW,
    )


def load_module(name: str, path: Path):
    """Carga un .py suelto (por ejemplo, el volume.py de antes) con otro nombre, sin instalar nada."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stereo_wav(left, right=None, rate: int = 48000) -> bytes:
    """Arma un WAV estéreo de 16 bits a partir de uno o dos canales de enteros."""
    left = np.asarray(left, dtype=np.int64)
    right = left if right is None else np.asarray(right, dtype=np.int64)
    interleaved = np.column_stack((left, right)).astype("<i2").tobytes()
    return flow.wrap_pcm(interleaved, "s16le", rate, 2)


def sine_wav(rate: int = 48000, frames: int = 4800, amp: int = 8000) -> bytes:
    """WAV estéreo determinista con dos tonos (440 Hz y 660 Hz) de amplitud pico `amp`."""
    t = np.arange(frames, dtype=np.float64) / rate
    left = np.rint(amp * np.sin(2.0 * math.pi * 440.0 * t))
    right = np.rint(amp * np.sin(2.0 * math.pi * 660.0 * t + 0.3))
    return stereo_wav(left, right, rate)


def sharp_pattern(a: int = 20000, repeats: int = 24000) -> np.ndarray:
    """El patrón a, a, -a, -a: un tono de 12 kHz (a 48 kHz) cuya cresta cae justo ENTRE las muestras."""
    return np.tile(np.array([a, a, -a, -a], dtype=np.int64), repeats)


def fft_peak_dbfs(channel: np.ndarray, rate: int = 48000, factor: int = 8) -> float:
    """Pico entre muestras por un camino INDEPENDIENTE del códec (la «reconstrucción ideal»).

    Toda la señal se reconstruye `factor` veces más fina con UNA sola transformada de Fourier y
    se descartan 0,1 s de cada borde (ahí esta cuenta sencilla se confunde, porque trata la señal
    como si se repitiera en círculo). Es la vara con la que se revisó el limitador.
    """
    samples = np.asarray(channel, dtype=np.float64)
    fine = np.fft.irfft(np.fft.rfft(samples), len(samples) * factor) * factor
    edge = int(0.1 * rate) * factor
    return 20.0 * math.log10(float(np.abs(fine[edge:len(fine) - edge]).max()) / 32768.0)


def hard_signals(frames: int = 96000, rate: int = 48000) -> dict:
    """Siete señales difíciles para un limitador: su cresta cae ENTRE las muestras."""
    t = np.arange(frames)
    signals = {
        "ruido blanco fuerte": np.random.default_rng(7).integers(-24000, 24001, size=frames),
        "patron a,a,-a,-a": np.tile([20000, 20000, -20000, -20000], frames // 4),
        "patron 0,a,0,-a": np.tile([0, 28000, 0, -28000], frames // 4),
    }
    for hertz, phase in ((11025, 0.4), (15000, 0.9), (19000, 0.2)):
        signals[f"seno de {hertz} Hz"] = np.rint(22000 * np.sin(2 * math.pi * hertz * t / rate + phase))
    hits = np.zeros(frames)
    hits[::997] += 30000
    hits[::1009] -= 30000
    signals["golpes sueltos"] = hits
    return {name: np.asarray(signal, dtype=np.int64) for name, signal in signals.items()}


def wav_matrix(wav: bytes) -> np.ndarray:
    """Las muestras de un WAV como tabla de enteros (tramas x canales)."""
    return flow.extract_pcm_matrix(wav)[0]
