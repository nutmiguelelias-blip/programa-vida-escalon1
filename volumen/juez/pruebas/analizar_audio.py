"""Análisis exacto de material/audio/original.pcm: geometría, picos, margen libre y mediciones FFmpeg."""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PCM_PATH = ROOT / "material" / "audio" / "original.pcm"
GEOM_PATH = ROOT / "material" / "audio" / "geometria.json"
sys.path.insert(0, str(ROOT / "material" / "herramientas" / "flow"))
import flow  # noqa: E402


def db_from_amp(amp: float, full_scale: float = 32768.0) -> float:
    return 20.0 * math.log10(amp / full_scale) if amp > 0 else float("-inf")


def max_safe_gain_exact(samples: np.ndarray, ceil_pos: int, floor_neg: int) -> dict:
    """Calcula la ganancia máxima exacta g = p/q (y decimal) sin que round(g*x) salga de [floor_neg, ceil_pos].

    Usa redondeo al entero más cercano con empate hacia +infinito: floor(g*x + 1/2),
    y también comprueba np.rint (empate a par).
    """
    max_pos = int(samples.max())
    min_neg = int(samples.min())
    # Para x > 0: floor(g*x + 1/2) <= ceil_pos  <=>  g*x < ceil_pos + 1/2  <=>  g < (ceil_pos + 1/2)/x
    # Conservador y válido bajo cualquier regla de redondeo (incluyendo empate a par / +inf / away-from-zero):
    # g * max_pos <= ceil_pos  (incluso exacto para round sin empate hacia arriba), y límite estricto (ceil_pos + 0.5 - eps) / max_pos.
    g_strict_pos = Fraction(2 * ceil_pos + 1, 2 * max_pos) if max_pos > 0 else None
    g_strict_neg = Fraction(2 * (-floor_neg) + 1, 2 * (-min_neg)) if min_neg < 0 else None
    g_no_overshoot_pos = Fraction(ceil_pos, max_pos) if max_pos > 0 else None
    g_no_overshoot_neg = Fraction(-floor_neg, -min_neg) if min_neg < 0 else None

    cands_no_over = [c for c in (g_no_overshoot_pos, g_no_overshoot_neg) if c is not None]
    g_linear_exact = min(cands_no_over)

    cands_strict = [c for c in (g_strict_pos, g_strict_neg) if c is not None]
    g_round_sup = min(cands_strict)

    return {
        "max_pos": max_pos,
        "min_neg": min_neg,
        "ceil_pos": ceil_pos,
        "floor_neg": floor_neg,
        "g_linear_exact_frac": f"{g_linear_exact.numerator}/{g_linear_exact.denominator}",
        "g_linear_exact_float": float(g_linear_exact),
        "g_linear_exact_db": 20.0 * math.log10(float(g_linear_exact)),
        "g_round_sup_frac": f"{g_round_sup.numerator}/{g_round_sup.denominator}",
        "g_round_sup_float": float(g_round_sup),
        "g_round_sup_db": 20.0 * math.log10(float(g_round_sup)),
    }


def ffmpeg_measure_pcm(pcm_path: Path, rate: int, channels: int) -> dict:
    cmd_vol = [
        "ffmpeg", "-nostdin", "-hide_banner",
        "-f", "s16le", "-ar", str(rate), "-ac", str(channels), "-i", str(pcm_path),
        "-af", "volumedetect", "-f", "null", "-",
    ]
    r_vol = subprocess.run(cmd_vol, capture_output=True, text=True, check=True)

    cmd_ebur = [
        "ffmpeg", "-nostdin", "-hide_banner",
        "-f", "s16le", "-ar", str(rate), "-ac", str(channels), "-i", str(pcm_path),
        "-af", "ebur128=peak=sample+true", "-f", "null", "-",
    ]
    r_ebur = subprocess.run(cmd_ebur, capture_output=True, text=True, check=True)

    return {
        "volumedetect_stderr": [line for line in r_vol.stderr.splitlines() if "volumedetect" in line],
        "ebur128_summary": [
            line for line in r_ebur.stderr.splitlines()
            if any(k in line for k in ("Integrated loudness:", "I:", "Threshold:", "Loudness range:", "LRA:", "Sample peak:", "True peak:", "Peak:"))
        ][-15:],
    }


def main() -> None:
    geom = json.loads(GEOM_PATH.read_text(encoding="utf-8"))
    raw = PCM_PATH.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    samples = np.frombuffer(raw, dtype="<i2").astype(np.int64)
    stereo = samples.reshape(-1, geom["canales"])
    left, right = stereo[:, 0], stereo[:, 1]

    max_abs = int(np.max(np.abs(samples)))
    max_pos = int(np.max(samples))
    min_neg = int(np.min(samples))
    rms = float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))

    # Límites de 16 bits con signo: [-32768, 32767]
    lim_0db = max_safe_gain_exact(samples, 32767, -32768)
    # Techo de seguridad -1 dBFS: |y| <= floor(32768 * 10^(-1/20)) y también respecto a 32767
    ceil_m1_32768 = math.floor(32768.0 * (10.0 ** (-1.0 / 20.0)))
    ceil_m1_32767 = math.floor(32767.0 * (10.0 ** (-1.0 / 20.0)))
    lim_m1db_32768 = max_safe_gain_exact(samples, ceil_m1_32768, -ceil_m1_32768)
    lim_m1db_32767 = max_safe_gain_exact(samples, ceil_m1_32767, -ceil_m1_32767)

    # Valores distintos presentes en el audio
    unique_vals = int(len(np.unique(samples)))
    ff = ffmpeg_measure_pcm(PCM_PATH, geom["hz"], geom["canales"])

    # Tamaños base en FLOW para el original envuelto en WAV
    wav = flow.wrap_pcm(raw, "s16le", geom["hz"], geom["canales"])
    flow_modes = {}
    for mode in ("store", "auto", "enigma-native", "enigma", "enigma-pareja"):
        arch, summary = flow.encode_music(wav, mode=mode)
        flow_modes[mode] = {
            "archive_bytes": summary["archive_bytes"],
            "storage": summary["storage"],
            "channel_methods": summary.get("channel_methods", []),
            "enigma": summary.get("enigma"),
        }

    out = {
        "pcm_bytes": len(raw),
        "pcm_sha256": sha,
        "frames": len(stereo),
        "total_samples": len(samples),
        "duration_s": len(stereo) / geom["hz"],
        "min_sample": min_neg,
        "max_sample": max_pos,
        "max_abs": max_abs,
        "left_min_max": [int(left.min()), int(left.max())],
        "right_min_max": [int(right.min()), int(right.max())],
        "unique_sample_values": unique_vals,
        "peak_dbfs_rel_32768": db_from_amp(max_abs, 32768.0),
        "peak_dbfs_rel_32767": db_from_amp(max_abs, 32767.0),
        "rms_dbfs_rel_32768": db_from_amp(rms, 32768.0),
        "crest_factor_db": db_from_amp(max_abs, rms),
        "headroom_0db_int16": lim_0db,
        "ceil_minus1_dbfs_32768": ceil_m1_32768,
        "ceil_minus1_dbfs_32767": ceil_m1_32767,
        "headroom_minus1db_rel32768": lim_m1db_32768,
        "headroom_minus1db_rel32767": lim_m1db_32767,
        "ffmpeg": ff,
        "flow_baseline": flow_modes,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    (ROOT / "pruebas" / "analisis_original.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
