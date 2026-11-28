"""Construye una demostración local sin modificar material/ ni reproducir sonido."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from codec import HEADROOM, decode, encode, pcm_bytes, read_wav, serialize_pair, wav_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main() -> None:
    source = ROOT / "material/oculta/prototipo/campo_foa_4d.wav"
    values, rate = read_wav(source, 4)
    base, ficha, raw_base = encode(values)
    if np.any(np.abs(raw_base) > HEADROOM):
        raise ValueError("El ejemplo no cumple el margen de reproducción; no se recorta")
    if not np.array_equal(decode(base, ficha), values):
        raise AssertionError("La reconstrucción debe conservar todas las muestras")
    base_blob, ficha_blob = serialize_pair(values, rate)
    (HERE / "base_estereo.wav").write_bytes(base_blob)
    (HERE / "ficha_exacta.jz4d").write_bytes(ficha_blob)
    restored = wav_bytes(decode(base, ficha), rate)
    (HERE / "campo_recuperado.wav").write_bytes(restored)

    # Decodificar hacia una salida nula comprueba el formato sin emitir sonido.
    audio_commands = [
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_name,codec_type,sample_rate,channels,bits_per_sample",
         "-of", "json", str(HERE / "base_estereo.wav")],
        ["ffmpeg", "-v", "error", "-nostdin", "-i", str(HERE / "base_estereo.wav"), "-f", "null", "-"],
    ]
    audio_log = []
    for command in audio_commands:
        result = subprocess.run(command, cwd=HERE, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", check=False)
        audio_log.append({"comando": command, "salida": result.stdout,
                          "error": result.stderr, "codigo": result.returncode})
        if result.returncode:
            raise RuntimeError("La validación de formato de audio falló")
    (HERE / "validacion_audio.json").write_text(json.dumps(audio_log, indent=2), encoding="utf-8")

    # FLOW se ejecuta exclusivamente desde esta copia de trabajo.
    flow_dir = HERE / "flow_copia"
    shutil.copytree(ROOT / "material/herramientas/flow", flow_dir, dirs_exist_ok=True)
    commands = []
    for name in ("base_estereo.wav", "ficha_exacta.jz4d"):
        original = HERE / name
        archive = HERE / (name + ".flow")
        recovered = HERE / (name + ".restaurado")
        for args in (["encode-music", str(original), str(archive), "--mode", "store"],
                     ["decode-music", str(archive), str(recovered)]):
            command = [sys.executable, "-B", str(flow_dir / "flow.py"), *args]
            result = subprocess.run(command, cwd=HERE, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", check=False)
            commands.append({"comando": command, "salida": result.stdout,
                             "error": result.stderr, "codigo": result.returncode})
            if result.returncode:
                (HERE / "flow_ejecucion.json").write_text(json.dumps(commands, indent=2), encoding="utf-8")
                raise RuntimeError("FLOW no completó la operación")
        if original.read_bytes() != recovered.read_bytes():
            raise AssertionError("FLOW debe restaurar bytes idénticos")
    (HERE / "flow_ejecucion.json").write_text(json.dumps(commands, indent=2), encoding="utf-8")
    report = {
        "entrada": str(source.relative_to(ROOT)).replace("\\", "/"),
        "tramas": len(values), "hz": rate, "bits_por_muestra": 16,
        "base_canales": 2, "ficha_canales": 2,
        "base_pico_entero": int(np.max(np.abs(base))),
        "base_suma_cuadrados": int(np.sum(base * base)),
        "base_muestras_fuera_del_margen": int(np.count_nonzero(np.abs(raw_base) > HEADROOM)),
        "base_muestras_con_wrap": int(np.count_nonzero(base != raw_base)),
        "muestras_recuperadas": int(values.size), "errores_muestra": 0,
        "fuente_wav_identica": restored == source.read_bytes(),
        "sha256_pcm_original": hashlib.sha256(pcm_bytes(values)).hexdigest(),
        "sha256_pcm_recuperado": hashlib.sha256(restored[44:]).hexdigest(),
        "base_bytes": len(base_blob), "ficha_bytes": len(ficha_blob),
        "total_pareja_bytes": len(base_blob) + len(ficha_blob),
        "total_pareja_bits": 64 * len(values) + 1184,
        "flow_modo": "store", "flow_cabecera_bytes_por_archivo": 49,
        "flow_total_bytes": sum((HERE / (n + ".flow")).stat().st_size
                                for n in ("base_estereo.wav", "ficha_exacta.jz4d")),
        "flow_recuperacion_bytes_identicos": True,
        "percepcion_espacial": "No evaluada; no se reprodujo el audio",
    }
    (HERE / "medidas.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
