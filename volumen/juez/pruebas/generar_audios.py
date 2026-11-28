"""Genera los WAV de Parte 3 en audios/ y mide pico y sonoridad con ffmpeg y ffprobe."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
CODEC_DIR = ROOT / "codec_nuevo"
AUDIOS_DIR = ROOT / "audios"
PCM_PATH = ROOT / "material" / "audio" / "original.pcm"
EXPECTED_PCM_SHA256 = "d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05"

sys.path.insert(0, str(CODEC_DIR))
import flow as new_flow  # noqa: E402
import volume  # noqa: E402


def probe_wav(wav_path: Path) -> dict:
    r = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,sample_rate,channels,bits_per_sample,duration",
            "-of", "json", str(wav_path),
        ],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(r.stdout)["streams"][0]
    return info


def measure_ffmpeg(wav_path: Path) -> dict:
    r_vol = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-i", str(wav_path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    r_ebur = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-i", str(wav_path), "-af", "ebur128=peak=sample+true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    max_vol = mean_vol = None
    for line in r_vol.stderr.splitlines():
        if "max_volume:" in line:
            max_vol = float(line.split("max_volume:")[1].strip().split()[0])
        if "mean_volume:" in line:
            mean_vol = float(line.split("mean_volume:")[1].strip().split()[0])

    lufs = lra = spk = tpk = None
    section = None
    for line in r_ebur.stderr.splitlines():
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
            spk = float(s.split()[1])
        elif section == "TPK" and s.startswith("Peak:"):
            tpk = float(s.split()[1])

    # Cálculo exacto del pico de muestra en Python para máxima precisión
    mat, meta = new_flow.extract_pcm_matrix(wav_path.read_bytes())
    exact_peak_db = volume.sample_peak_dbfs(mat, meta.bits)
    exact_max_abs = int(np.max(np.abs(mat)))
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(mat.astype(np.float64) ** 2))) / 32768.0)

    return {
        "exact_max_abs": exact_max_abs,
        "exact_sample_peak_dbfs": round(exact_peak_db, 4),
        "exact_rms_dbfs": round(rms_db, 4),
        "ffmpeg_volumedetect_max_db": max_vol,
        "ffmpeg_volumedetect_mean_db": mean_vol,
        "ffmpeg_ebur128_i_lufs": lufs,
        "ffmpeg_ebur128_lra_lu": lra,
        "ffmpeg_ebur128_sample_peak_dbfs": spk,
        "ffmpeg_ebur128_true_peak_dbfs": tpk,
    }


def make_loudnorm_wav(orig_wav_path: Path, out_wav_path: Path, target_i: float = -8.5, target_tp: float = -1.0) -> None:
    r1 = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-hide_banner", "-i", str(orig_wav_path),
            "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA=7:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    jstart = r1.stderr.rfind("{")
    jend = r1.stderr.rfind("}") + 1
    stats = json.loads(r1.stderr[jstart:jend])

    af2 = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA=7:"
        f"measured_I={stats['input_i']}:measured_LRA={stats['input_lra']}:"
        f"measured_TP={stats['input_tp']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(orig_wav_path), "-af", af2,
            "-map_metadata", "-1", "-bitexact",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", "-t", "15",
            str(out_wav_path),
        ],
        check=True,
    )


def main() -> None:
    AUDIOS_DIR.mkdir(parents=True, exist_ok=True)
    raw_pcm = PCM_PATH.read_bytes()
    assert hashlib.sha256(raw_pcm).hexdigest() == EXPECTED_PCM_SHA256
    wav_orig = new_flow.wrap_pcm(raw_pcm, "s16le", 48000, 2)
    orig_wav_sha = hashlib.sha256(wav_orig).hexdigest()

    # 1. Original sin cambio
    p1 = AUDIOS_DIR / "01_original_sin_cambio.wav"
    p1.write_bytes(wav_orig)

    # 2. Subida lineal exacta en el límite 0 dBFS mediante codec_nuevo (g = 32767/30081 = +0.7429 dB,
    #    con autorización explícita --allow-above-minus1db; reversible exacto al bit)
    p2 = AUDIOS_DIR / "02_lineal_exacto_0dbfs.wav"
    arch2, sum2 = new_flow.encode_with_volume(
        wav_orig, music_mode="enigma", gain_ratio="32767/30081",
        volume_mode="linear-exact", allow_above_minus1db=True,
    )
    wav2 = new_flow.decode_with_volume(arch2, allow_music=True)
    p2.write_bytes(wav2)
    # Comprobar deshacer exacto desde arch2 Y directamente desde las muestras del WAV p2
    undone2 = new_flow.decode_with_volume(arch2, allow_music=True, undo_gain=True)
    assert hashlib.sha256(undone2).hexdigest() == orig_wav_sha
    mat2, _ = new_flow.extract_pcm_matrix(wav2)
    mat2_inv = volume.undo_linear_gain(mat2, 32767, 30081)
    assert hashlib.sha256(new_flow.replace_pcm_matrix(wav2, mat2_inv)).hexdigest() == orig_wav_sha

    # 3. Subida de sonoridad con limitador lookahead de codec_nuevo (+3.0 dB, techo estricto -1.0 dBFS)
    #    Archivado con --keep-original (+24 B) -> reversible exacto desde el .flow; WAV por sí solo NO reversible
    p3 = AUDIOS_DIR / "03_limitador_flow_techo_m1dbfs.wav"
    arch3, sum3 = new_flow.encode_with_volume(
        wav_orig, music_mode="enigma", gain_db=3.0,
        volume_mode="limiter", keep_original=True,
    )
    wav3 = new_flow.decode_with_volume(arch3, allow_music=True, apply_gain=True)
    p3.write_bytes(wav3)
    undone3 = new_flow.decode_with_volume(arch3, allow_music=True, undo_gain=True)
    assert hashlib.sha256(undone3).hexdigest() == orig_wav_sha

    # 4. Subida de sonoridad EBU R128 2 pasadas con ffmpeg loudnorm (-8.5 LUFS, TP -1.05 dBFS -> pico exacto <= -1.0 dBFS)
    p4 = AUDIOS_DIR / "04_loudnorm_ffmpeg_techo_m1dbfs.wav"
    make_loudnorm_wav(p1, p4, target_i=-8.5, target_tp=-1.05)

    # Guardar los archivos .flow de prueba en pruebas/ como evidencia reproducible
    (ROOT / "pruebas" / "ejemplo_02_lineal_exacto.flow").write_bytes(arch2)
    (ROOT / "pruebas" / "ejemplo_03_limitador_keep_original.flow").write_bytes(arch3)

    specs = [
        (p1, "sin_cambio (referencia PCM16 original)", True,
         "Original sin modificar; coincide bit a bit con material/audio/original.pcm."),
        (p2, "lineal_exacto_g_32767_30081 (+0.7429 dB, --allow-above-minus1db)", True,
         "Escalado lineal exacto redondear(32767, 30081, x) sin saturación; reversible exacto bit a bit desde el WAV (redondear(30081, 32767, y)) y desde FLOWVOL1 (--undo-gain). Supera -1 dBFS por petición explícita."),
        (p3, "limitador_lookahead_flow (+3.0 dB, techo -1.0 dBFS)", False,
         "Limitador lookahead de codec_nuevo (+3.0 dB, techo -1.0 dBFS). El WAV PCM16 por sí solo es irreversible (no se recupera el original desde sus muestras), pero el contenedor FLOWVOL1 con --keep-original (+24 B) sí deshace exacto al bit."),
        (p4, "ffmpeg_loudnorm_2pasadas (objetivo -8.5 LUFS, TP -1.0 dBFS)", False,
         "Normalización dinámica EBU R128 de 2 pasadas con ffmpeg loudnorm respetando True Peak <= -1.0 dBFS; irreversible en el WAV."),
    ]

    report = []
    for path, metodo, reversible, nota in specs:
        pr = probe_wav(path)
        ms = measure_ffmpeg(path)
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        entry = {
            "archivo": f"audios/{path.name}",
            "metodo": metodo,
            "wav_bytes": path.stat().st_size,
            "sha256": sha,
            "ffprobe": pr,
            "mediciones": ms,
            "pico_db": ms["exact_sample_peak_dbfs"],
            "lufs": ms["ffmpeg_ebur128_i_lufs"],
            "reversible": reversible,
            "nota": nota,
        }
        report.append(entry)

    out_path = ROOT / "pruebas" / "mediciones_audios.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
