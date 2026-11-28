"""Experimentos reproducibles de Parte 1 (a, b, c, d) sobre material/audio/original.pcm y FLOW."""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
import zlib
from fractions import Fraction
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PCM_PATH = ROOT / "material" / "audio" / "original.pcm"
GEOM_PATH = ROOT / "material" / "audio" / "geometria.json"
sys.path.insert(0, str(ROOT / "material" / "herramientas" / "flow"))
sys.path.insert(0, str(ROOT / "material" / "herramientas"))

import flow  # noqa: E402
import formula  # noqa: E402


def redondear_vec(x: np.ndarray, p: int, q: int) -> np.ndarray:
    """Exacto: floor((p*x)/q + 1/2) = (2*p*x + q) // (2*q) en aritmética entera int64 (Python floor div)."""
    return (2 * p * x + q) // (2 * q)


def recortar_int16(y: np.ndarray) -> np.ndarray:
    return np.clip(y, -32768, 32767)


def measure_ffmpeg_wav(wav_bytes: bytes) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_bytes)
        tmp_path = Path(tmp.name)
    try:
        r_vol = subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-i", str(tmp_path), "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        )
        r_ebur = subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-i", str(tmp_path), "-af", "ebur128=peak=sample+true", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    max_vol = None
    mean_vol = None
    for line in r_vol.stderr.splitlines():
        if "max_volume:" in line:
            max_vol = float(line.split("max_volume:")[1].strip().split()[0])
        if "mean_volume:" in line:
            mean_vol = float(line.split("mean_volume:")[1].strip().split()[0])

    lufs = None
    lra = None
    sample_peak = None
    true_peak = None
    lines = r_ebur.stderr.splitlines()
    section = None
    for line in lines:
        s = line.strip()
        if s == "Integrated loudness:":
            section = "I"
        elif s == "Loudness range:":
            section = "LRA"
        elif s == "Sample peak:":
            section = "SPK"
        elif s == "True peak:":
            section = "TPK"
        elif section == "I" and s.startswith("I:"):
            lufs = float(s.split()[1])
        elif section == "LRA" and s.startswith("LRA:"):
            lra = float(s.split()[1])
        elif section == "SPK" and s.startswith("Peak:"):
            sample_peak = float(s.split()[1])
        elif section == "TPK" and s.startswith("Peak:"):
            true_peak = float(s.split()[1])

    return {
        "volumedetect_max_db": max_vol,
        "volumedetect_mean_db": mean_vol,
        "ebur128_i_lufs": lufs,
        "ebur128_lra_lu": lra,
        "ebur128_sample_peak_dbfs": sample_peak,
        "ebur128_true_peak_dbfs": true_peak,
    }


def flow_sizes(wav_bytes: bytes, modes=("auto", "enigma-native", "enigma")) -> dict:
    res = {}
    for m in modes:
        arch, summary = flow.encode_music(wav_bytes, mode=m)
        res[m] = {
            "archive_bytes": summary["archive_bytes"],
            "storage": summary["storage"],
            "channel_methods": summary.get("channel_methods", []),
        }
    return res


def compress_sparse_ficha(original: np.ndarray, approx: np.ndarray) -> dict:
    """Ficha exacta mínima (índice delta + residuo exacto comprimido con zlib) para recuperar `original` desde `approx`."""
    diff = (original - approx).astype(np.int64)
    idx = np.flatnonzero(diff)
    if len(idx) == 0:
        return {"changed_samples": 0, "sparse_zlib_bytes": 0, "dense_zlib_bytes": 0}
    deltas = np.diff(idx, prepend=0).astype("<u4")
    vals = diff[idx].astype("<i4")
    sparse_raw = deltas.tobytes() + vals.tobytes()
    sparse_z = zlib.compress(sparse_raw, 9)
    # También densidad completa en int16/int32 por si cambian muchas muestras
    if diff.min() >= -32768 and diff.max() <= 32767:
        dense_z = zlib.compress(diff.astype("<i2").tobytes(), 9)
    else:
        dense_z = zlib.compress(diff.astype("<i4").tobytes(), 9)
    return {
        "changed_samples": int(len(idx)),
        "changed_pct": round(100.0 * len(idx) / len(original), 4),
        "sparse_zlib_bytes": len(sparse_z),
        "dense_zlib_bytes": len(dense_z),
        "min_ficha_bytes": min(len(sparse_z), len(dense_z)),
    }


def apply_ffmpeg_limiter(raw_pcm: bytes, rate: int, channels: int, pre_gain_db: float, limit_dbfs: float = -1.0) -> bytes:
    """Aplica ganancia previa + limitador transparente de FFmpeg (alimiter) con techo en limit_dbfs."""
    limit_lin = 10.0 ** (limit_dbfs / 20.0)
    # Usar formato interno float64/float32 y exportar s16le con límite estricto
    af = (
        f"aformat=sample_fmts=fltp,"
        f"volume={pre_gain_db}dB,"
        f"alimiter=level_in=1:level_out=1:limit={limit_lin:.6f}:attack=5:release=50:level=disabled:asc=1"
    )
    cmd = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        "-f", "s16le", "-ar", str(rate), "-ac", str(channels), "-i", "pipe:0",
        "-af", af,
        "-f", "s16le", "-c:a", "pcm_s16le", "pipe:1",
    ]
    r = subprocess.run(cmd, input=raw_pcm, capture_output=True, check=True)
    assert len(r.stdout) == len(raw_pcm), f"Unexpected length {len(r.stdout)} vs {len(raw_pcm)}"
    return r.stdout


def apply_ffmpeg_loudnorm(raw_pcm: bytes, rate: int, channels: int, target_i: float = -8.5, target_tp: float = -1.0) -> bytes:
    """Aplica normalización EBU R128 en dos pasadas (loudnorm) respetando true peak <= target_tp dBFS."""
    cmd1 = [
        "ffmpeg", "-nostdin", "-hide_banner",
        "-f", "s16le", "-ar", str(rate), "-ac", str(channels), "-i", "pipe:0",
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA=7:print_format=json",
        "-f", "null", "-",
    ]
    r1 = subprocess.run(cmd1, input=raw_pcm, capture_output=True, check=True)
    stderr = r1.stderr.decode("utf-8", errors="replace")
    jstart = stderr.rfind("{")
    jend = stderr.rfind("}") + 1
    stats = json.loads(stderr[jstart:jend])

    af2 = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA=7:"
        f"measured_I={stats['input_i']}:measured_LRA={stats['input_lra']}:"
        f"measured_TP={stats['input_tp']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    cmd2 = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        "-f", "s16le", "-ar", str(rate), "-ac", str(channels), "-i", "pipe:0",
        "-af", af2, "-ar", str(rate),
        "-f", "s16le", "-c:a", "pcm_s16le", "pipe:1",
    ]
    r2 = subprocess.run(cmd2, input=raw_pcm, capture_output=True, check=True)
    # loudnorm con oversampling interno puede añadir/recortar algún frame al final si cambia rate; normalizamos exacto a len(raw_pcm)
    out = r2.stdout
    if len(out) > len(raw_pcm):
        out = out[:len(raw_pcm)]
    elif len(out) < len(raw_pcm):
        out = out + bytes(len(raw_pcm) - len(out))
    return out


def main() -> None:
    geom = json.loads(GEOM_PATH.read_text(encoding="utf-8"))
    rate, channels = geom["hz"], geom["canales"]
    raw = PCM_PATH.read_bytes()
    samples = np.frombuffer(raw, dtype="<i2").astype(np.int64)
    wav_orig = flow.wrap_pcm(raw, "s16le", rate, channels)

    results: dict = {}

    # ------------------------------------------------------------------
    # Parte 1(a): Gemelos para g >= 1 y g < 1 (dominio int16 completo y señal real)
    # ------------------------------------------------------------------
    all_int16 = np.arange(-32768, 32768, dtype=np.int64)
    uniq_orig = np.unique(samples)
    parte_1a = []
    casos_g = [
        ("g=1/2 (-6.02 dB)", 1, 2),
        ("g=9/10 (-0.92 dB)", 9, 10),
        ("g=29204/30081 (-0.257 dB, bajar a -1 dBFS)", 29204, 30081),
        ("g=999/1000 (-0.0087 dB)", 999, 1000),
        ("g=1/1 (0 dB)", 1, 1),
        ("g=1001/1000 (+0.0087 dB)", 1001, 1000),
        ("g=32767/30081 (+0.7429 dB, tope 0 dBFS original)", 32767, 30081),
        ("g=5/4 (+1.94 dB)", 5, 4),
        ("g=3/2 (+3.52 dB)", 3, 2),
        ("g=2/1 (+6.02 dB)", 2, 1),
    ]
    for label, p, q in casos_g:
        # Sin recorte (en Z)
        y_all_z = redondear_vec(all_int16, p, q)
        rec_all_z = redondear_vec(y_all_z, q, p)
        twins_all_z = int(len(all_int16) - len(np.unique(y_all_z)))
        err_all_z = int(np.count_nonzero(rec_all_z != all_int16))

        y_orig_z = redondear_vec(samples, p, q)
        rec_orig_z = redondear_vec(y_orig_z, q, p)
        err_orig_z = int(np.count_nonzero(rec_orig_z != samples))

        # Con recorte int16
        y_all_c = recortar_int16(y_all_z)
        twins_all_c = int(len(all_int16) - len(np.unique(y_all_c)))
        y_orig_c = recortar_int16(y_orig_z)
        rec_orig_c = redondear_vec(y_orig_c, q, p)
        err_orig_c = int(np.count_nonzero(rec_orig_c != samples))
        clipped_orig = int(np.count_nonzero((y_orig_z < -32768) | (y_orig_z > 32767)))
        twins_uniq_orig_c = int(len(uniq_orig) - len(np.unique(recortar_int16(redondear_vec(uniq_orig, p, q)))))

        parte_1a.append({
            "caso": label,
            "p": p, "q": q,
            "g_float": p / q,
            "db": round(20.0 * math.log10(p / q), 6),
            "en_Z_colisiones_int16_completo": twins_all_z,
            "en_Z_errores_vuelta_int16_completo": err_all_z,
            "en_Z_errores_vuelta_original": err_orig_z,
            "en_int16_recorte_colisiones_dominio_completo": twins_all_c,
            "en_int16_recorte_muestras_saturadas_original": clipped_orig,
            "en_int16_recorte_colisiones_valores_original": twins_uniq_orig_c,
            "en_int16_recorte_errores_vuelta_original": err_orig_c,
        })
    results["parte_1a_gemelos"] = parte_1a

    # ------------------------------------------------------------------
    # Parte 1(b): Detalle exacto de margen libre de original.pcm
    # ------------------------------------------------------------------
    top_pos = sorted(int(v) for v in np.unique(samples)[-10:])[::-1]
    top_neg = sorted(int(v) for v in np.unique(samples)[:10])
    above_m1 = int(np.count_nonzero(np.abs(samples) > 29204))
    results["parte_1b_margen"] = {
        "top_10_positivos": top_pos,
        "top_10_negativos": top_neg,
        "muestras_que_ya_superan_menos1_dbfs_29204": above_m1,
        "margen_hasta_32767_db": round(20.0 * math.log10(32767 / 30081), 6),
        "margen_hasta_32768_db": round(20.0 * math.log10(32768 / 30081), 6),
        "margen_supremo_redondeo_db": round(20.0 * math.log10(65535 / 60162), 6),
        "margen_hasta_menos1_dbfs_db": round(20.0 * math.log10(29204 / 30081), 6),
    }

    # ------------------------------------------------------------------
    # Parte 1(c): Barrido al pasar el límite (recorte duro vs limitador)
    # ------------------------------------------------------------------
    parte_1c = []
    # Ganancias racionales exactas: en el límite, +1 dB, +2 dB, +3 dB, +6 dB, +12 dB
    sweep_db = [
        ("limite_exacto_+0.7429dB", 32767, 30081),
        ("exceso_+0.75dB", round(10000 * 10 ** (0.75 / 20)), 10000),
        ("exceso_+1.0dB", round(10000 * 10 ** (1.0 / 20)), 10000),
        ("exceso_+2.0dB", round(10000 * 10 ** (2.0 / 20)), 10000),
        ("exceso_+3.0dB", round(10000 * 10 ** (3.0 / 20)), 10000),
        ("exceso_+6.0dB", 2, 1),
        ("exceso_+12.0dB", 4, 1),
    ]
    for label, p, q in sweep_db:
        g = p / q
        y_ideal = g * samples.astype(np.float64)
        y_z = redondear_vec(samples, p, q)
        y_clip = recortar_int16(y_z)
        rec = redondear_vec(y_clip, q, p)

        clipped_pos = int(np.count_nonzero(y_z > 32767))
        clipped_neg = int(np.count_nonzero(y_z < -32768))
        clipped_tot = clipped_pos + clipped_neg
        # Distintos valores originales que colapsan al techo 32767 o piso -32768
        vals_at_hi = int(len(np.unique(samples[y_clip == 32767])))
        vals_at_lo = int(len(np.unique(samples[y_clip == -32768])))

        err_signal = y_clip.astype(np.float64) - y_ideal
        sig_power = float(np.mean(y_ideal ** 2))
        err_power = float(np.mean(err_signal ** 2))
        snr_db = 10.0 * math.log10(sig_power / err_power) if err_power > 0 else float("inf")

        rec_diff = np.abs(samples - rec)
        wav_c = flow.wrap_pcm(y_clip.astype("<i2").tobytes(), "s16le", rate, channels)
        ff = measure_ffmpeg_wav(wav_c)

        parte_1c.append({
            "caso": label,
            "p": p, "q": q, "db_nominal": round(20.0 * math.log10(g), 4),
            "muestras_saturadas_pos": clipped_pos,
            "muestras_saturadas_neg": clipped_neg,
            "muestras_saturadas_total": clipped_tot,
            "pct_saturadas": round(100.0 * clipped_tot / len(samples), 4),
            "valores_originales_colapsados_a_32767": vals_at_hi,
            "valores_originales_colapsados_a_m32768": vals_at_lo,
            "errores_vuelta_muestras": int(np.count_nonzero(rec_diff)),
            "error_vuelta_max_lsb": int(rec_diff.max()),
            "snr_vs_ideal_db": round(snr_db, 3) if math.isfinite(snr_db) else None,
            "ffmpeg": ff,
        })
    results["parte_1c_barrido_saturacion"] = parte_1c

    # ------------------------------------------------------------------
    # Parte 1(d): Costo en bytes en FLOW por cada método
    # ------------------------------------------------------------------
    base_flow = flow_sizes(wav_orig)

    # M1: Metadato de ganancia en cabecera extendida FLOW (exacto: 24 bytes de cabecera de ganancia)
    # (Se confirmará el tamaño exacto de cabecera en codec_nuevo/)
    m1_overhead = 24

    # M2a: Pre-escalado lineal exacto al límite 0 dBFS (g = 32767/30081, +0.7429 dB)
    y_m2 = redondear_vec(samples, 32767, 30081)
    assert np.array_equal(redondear_vec(y_m2, 30081, 32767), samples)
    wav_m2 = flow.wrap_pcm(y_m2.astype("<i2").tobytes(), "s16le", rate, channels)
    m2_flow = flow_sizes(wav_m2)

    # M2b: Escalado lineal x2 (+6.02 dB) en 24 bits (s24le, sin saturar, 0 error de cuantización!)
    # En 24 bits, desplazar original a 16 bits altos y multiplicar por 1 es equivalente a <<8; aquí ponemos y = 2*x (sin saturar, cabe en 17 bits dentro de 24 bits)
    # y también probamos s24le con g = 32767/30081 multiplicando 256*x por g (aprovechando los 8 bits finos de 24 bits).
    y_24_exact_g = redondear_vec(samples * 256, 32767, 30081)
    # Comprobar reversibilidad exacta a original
    assert np.array_equal(redondear_vec(y_24_exact_g, 30081, 32767 * 256), samples)
    # Empaquetar s24le intercalado
    s24_stereo = y_24_exact_g.reshape(-1, 2)
    lanes24 = np.empty((len(s24_stereo), 2, 3), dtype=np.uint8)
    for ch in range(2):
        v = s24_stereo[:, ch]
        lanes24[:, ch, 0] = v & 0xFF
        lanes24[:, ch, 1] = (v >> 8) & 0xFF
        lanes24[:, ch, 2] = (v >> 16) & 0xFF
    wav_24_g = flow.wrap_pcm(lanes24.tobytes(), "s24le", rate, channels)
    m24_flow = flow_sizes(wav_24_g)

    # Control H4.2: prueba de escalado x2 en PCM16 sobre señal atenuada a la mitad (para aislar el costo de +1 bit/muestra)
    # y también sobre s24le (sin recorte, valores 2*x en los 17 bits bajos de 24 bits vs x en los 16 bits bajos)
    # Mejor aún: tomar samples // 2 (rango <= 15040) y compararlo con (samples // 2) * 2!
    s_half = samples // 2
    wav_half = flow.wrap_pcm(s_half.astype("<i2").tobytes(), "s16le", rate, channels)
    wav_half_x2 = flow.wrap_pcm((s_half * 2).astype("<i2").tobytes(), "s16le", rate, channels)
    flow_half = flow_sizes(wav_half)
    flow_half_x2 = flow_sizes(wav_half_x2)

    # M4: Recorte duro +3 dB y +6 dB en PCM16 + ficha exacta para deshacer
    p3, q3 = round(10000 * 10 ** (3.0 / 20)), 10000
    y_clip3 = recortar_int16(redondear_vec(samples, p3, q3))
    wav_clip3 = flow.wrap_pcm(y_clip3.astype("<i2").tobytes(), "s16le", rate, channels)
    m4_clip3_flow = flow_sizes(wav_clip3)
    m4_clip3_ficha = compress_sparse_ficha(samples, redondear_vec(y_clip3, q3, p3))

    y_clip6 = recortar_int16(redondear_vec(samples, 2, 1))
    wav_clip6 = flow.wrap_pcm(y_clip6.astype("<i2").tobytes(), "s16le", rate, channels)
    m4_clip6_flow = flow_sizes(wav_clip6)
    m4_clip6_ficha = compress_sparse_ficha(samples, redondear_vec(y_clip6, 1, 2))

    # M5a: Limitador transparente (alimiter +3 dB, techo -1 dBFS) + ficha exacta
    raw_lim3 = apply_ffmpeg_limiter(raw, rate, channels, pre_gain_db=3.0, limit_dbfs=-1.0)
    y_lim3 = np.frombuffer(raw_lim3, dtype="<i2").astype(np.int64)
    wav_lim3 = flow.wrap_pcm(raw_lim3, "s16le", rate, channels)
    m5_lim3_flow = flow_sizes(wav_lim3)
    m5_lim3_ff = measure_ffmpeg_wav(wav_lim3)
    # Ficha respecto a inversa lineal aproximada (dividir por +3 dB) y respecto a y_lim3 directo
    m5_lim3_ficha_vs_inv = compress_sparse_ficha(samples, redondear_vec(y_lim3, q3, p3))
    m5_lim3_ficha_vs_dir = compress_sparse_ficha(samples, y_lim3)

    # M5b: Loudnorm 2 pasadas (-8.5 LUFS, TP -1.0 dBFS) + ficha exacta
    raw_ln = apply_ffmpeg_loudnorm(raw, rate, channels, target_i=-8.5, target_tp=-1.0)
    y_ln = np.frombuffer(raw_ln, dtype="<i2").astype(np.int64)
    wav_ln = flow.wrap_pcm(raw_ln, "s16le", rate, channels)
    m5_ln_flow = flow_sizes(wav_ln)
    m5_ln_ff = measure_ffmpeg_wav(wav_ln)
    m5_ln_ficha_vs_dir = compress_sparse_ficha(samples, y_ln)

    # M6: Toroide C-4 (material/herramientas/formula.py) sobre original.pcm
    u16 = np.frombuffer(raw, dtype="<u2").astype(np.uint64)
    tor = formula.toroide_C4(u16, bits=16)
    tor_back = formula.deshacer_toroide_C4(tor, bits=16)
    tor_errors = int(np.count_nonzero(tor_back != u16))
    raw_tor = tor.astype("<u2").tobytes()
    wav_tor = flow.wrap_pcm(raw_tor, "s16le", rate, channels)
    m6_tor_flow = flow_sizes(wav_tor)
    m6_tor_ff = measure_ffmpeg_wav(wav_tor)

    results["parte_1d_costos_flow"] = {
        "wav_original_bytes": len(wav_orig),
        "pcm_original_bytes": len(raw),
        "baseline_original": base_flow,
        "M1_metadato_ganancia_overhead_bytes": m1_overhead,
        "M2_lineal_exacto_0dbfs_32767_30081": {
            "flow": m2_flow,
            "delta_auto": m2_flow["auto"]["archive_bytes"] - base_flow["auto"]["archive_bytes"],
            "delta_enigma_native": m2_flow["enigma-native"]["archive_bytes"] - base_flow["enigma-native"]["archive_bytes"],
            "delta_enigma": m2_flow["enigma"]["archive_bytes"] - base_flow["enigma"]["archive_bytes"],
            "teorico_N_log2g_bytes": round(len(samples) * math.log2(32767 / 30081) / 8.0, 1),
        },
        "M2_control_x2_sin_recorte_sobre_mitad": {
            "half": flow_half,
            "half_x2": flow_half_x2,
            "delta_auto": flow_half_x2["auto"]["archive_bytes"] - flow_half["auto"]["archive_bytes"],
            "delta_enigma_native": flow_half_x2["enigma-native"]["archive_bytes"] - flow_half["enigma-native"]["archive_bytes"],
            "delta_enigma": flow_half_x2["enigma"]["archive_bytes"] - flow_half["enigma"]["archive_bytes"],
            "teorico_1bit_por_muestra_bytes": len(samples) // 8,
        },
        "M3_lineal_24bits_32767_30081": {
            "wav_24bits_bytes": len(wav_24_g),
            "flow": m24_flow,
            "delta_auto_vs_base16": m24_flow["auto"]["archive_bytes"] - base_flow["auto"]["archive_bytes"],
            "delta_enigma_native_vs_base16": m24_flow["enigma-native"]["archive_bytes"] - base_flow["enigma-native"]["archive_bytes"],
            "delta_enigma_vs_base16": m24_flow["enigma"]["archive_bytes"] - base_flow["enigma"]["archive_bytes"],
        },
        "M4_recorte_duro_3dB": {
            "flow": m4_clip3_flow,
            "ficha_exacta": m4_clip3_ficha,
            "total_enigma_mas_ficha": m4_clip3_flow["enigma"]["archive_bytes"] + m4_clip3_ficha["min_ficha_bytes"],
            "total_auto_mas_ficha": m4_clip3_flow["auto"]["archive_bytes"] + m4_clip3_ficha["min_ficha_bytes"],
        },
        "M4_recorte_duro_6dB": {
            "flow": m4_clip6_flow,
            "ficha_exacta": m4_clip6_ficha,
            "total_enigma_mas_ficha": m4_clip6_flow["enigma"]["archive_bytes"] + m4_clip6_ficha["min_ficha_bytes"],
            "total_auto_mas_ficha": m4_clip6_flow["auto"]["archive_bytes"] + m4_clip6_ficha["min_ficha_bytes"],
        },
        "M5a_limitador_alimiter_3dB_techo_m1dbfs": {
            "ffmpeg": m5_lim3_ff,
            "flow": m5_lim3_flow,
            "ficha_vs_inversa_lineal": m5_lim3_ficha_vs_inv,
            "ficha_vs_directo": m5_lim3_ficha_vs_dir,
            "total_enigma_mas_mejor_ficha": m5_lim3_flow["enigma"]["archive_bytes"] + min(
                m5_lim3_ficha_vs_inv["min_ficha_bytes"], m5_lim3_ficha_vs_dir["min_ficha_bytes"]
            ),
        },
        "M5b_loudnorm_m8_5_LUFS_TP_m1dbfs": {
            "ffmpeg": m5_ln_ff,
            "flow": m5_ln_flow,
            "ficha_vs_directo": m5_ln_ficha_vs_dir,
            "total_enigma_mas_ficha": m5_ln_flow["enigma"]["archive_bytes"] + m5_ln_ficha_vs_dir["min_ficha_bytes"],
        },
        "M6_toroide_C4": {
            "errores_vuelta": tor_errors,
            "ffmpeg": m6_tor_ff,
            "flow": m6_tor_flow,
        },
    }

    out_path = ROOT / "pruebas" / "resultados_parte1.json"
    out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Escrito {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
