"""Verificación reproducible de FLOW sobre todos los archivos WAV del prototipo.

Ejecuta `material/herramientas/flow/flow.py` mediante `python -B` (sin escribir bytecode en `material/`)
para cada WAV generado en `prototipo/`, mide los bytes de archivo en cada modo de FLOW
(`auto`, `enigma-native`, `enigma`, `enigma-pareja`), y verifica la recuperación exacta
byte a byte (SHA-256 idéntico) mediante `flow.py verify --expect-sha256` y `decode-music`.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FLOW_PY = RAIZ / "material" / "herramientas" / "flow" / "flow.py"
PROTO_DIR = RAIZ / "prototipo"
FLOW_OUT_DIR = PROTO_DIR / "archivos_flow"

ARCHIVOS = [
    "campo_foa_4d.wav",
    "estereo_normal_4d.wav",
    "ficha_espacial.wav",
    "binaural_3dt_d2.wav",
    "render_rotado_90deg.wav",
]

MODOS = ["auto", "enigma-native", "enigma", "enigma-pareja"]


def correr_flow(*args: str) -> dict:
    cmd = [sys.executable, "-B", str(FLOW_PY), *args]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def main() -> None:
    FLOW_OUT_DIR.mkdir(parents=True, exist_ok=True)
    resultados = {}

    for nombre in ARCHIVOS:
        wav_path = PROTO_DIR / nombre
        wav_bytes = wav_path.read_bytes()
        wav_sha = hashlib.sha256(wav_bytes).hexdigest()
        stem = wav_path.stem

        modos_info = {}
        mejor_modo = None
        mejor_bytes = None
        mejor_flow_path = None

        for modo in MODOS:
            out_flow = FLOW_OUT_DIR / f"{stem}.{modo}.flow"
            summary = correr_flow("encode-music", str(wav_path), str(out_flow), "--mode", modo)
            ver = correr_flow("verify", str(out_flow), "--expect-sha256", wav_sha)
            assert ver["sha256"] == wav_sha, f"SHA-256 no coincide en {nombre} ({modo})"
            arch_bytes = out_flow.stat().st_size
            modos_info[modo] = {
                "flow_archivo": str(out_flow.relative_to(RAIZ)).replace("\\", "/"),
                "flow_bytes": arch_bytes,
                "ratio_sobre_wav": round(arch_bytes / len(wav_bytes), 4),
                "storage": summary["storage"],
                "channel_methods": summary.get("channel_methods", []),
                "enigma": summary.get("enigma"),
                "verificado_sha256_exacto": True,
            }
            if mejor_bytes is None or arch_bytes < mejor_bytes:
                mejor_bytes = arch_bytes
                mejor_modo = modo
                mejor_flow_path = out_flow

        # Decodificación explícita del mejor archivo .flow y comparación directa byte a byte
        restaurado = FLOW_OUT_DIR / f"{stem}.restaurado.wav"
        dec = correr_flow(
            "decode-music", str(mejor_flow_path), str(restaurado), "--expect-sha256", wav_sha
        )
        rest_bytes = restaurado.read_bytes()
        exacto_bytes = (rest_bytes == wav_bytes)
        assert exacto_bytes, f"Los bytes decodificados difieren para {nombre}"

        resultados[nombre] = {
            "wav_bytes": len(wav_bytes),
            "wav_sha256": wav_sha,
            "mejor_modo": mejor_modo,
            "mejor_flow_bytes": mejor_bytes,
            "mejor_ratio": round(mejor_bytes / len(wav_bytes), 4),
            "recuperacion_exacta_byte_a_byte": exacto_bytes,
            "modos": modos_info,
        }

    # Verificación end-to-end: reconstruir campo_foa_4d.wav desde los WAV restaurados por FLOW
    # (estereo_normal_4d.restaurado.wav + ficha_espacial.restaurado.wav)
    sys.path.insert(0, str(PROTO_DIR))
    from construir_prototipo import leer_wav_pcm16, decodificar_lifting_4d  # noqa: E402
    import numpy as np  # noqa: E402

    est_rec, _ = leer_wav_pcm16(FLOW_OUT_DIR / "estereo_normal_4d.restaurado.wav")
    ficha_rec, _ = leer_wav_pcm16(FLOW_OUT_DIR / "ficha_espacial.restaurado.wav")
    foa_orig, _ = leer_wav_pcm16(PROTO_DIR / "campo_foa_4d.wav")
    W, X, Y, Z = decodificar_lifting_4d(
        est_rec[:, 0], est_rec[:, 1], ficha_rec[:, 0], ficha_rec[:, 1]
    )
    foa_desde_flow = np.stack([W, X, Y, Z], axis=1)
    errores_e2e = int(np.count_nonzero(foa_desde_flow != foa_orig))
    assert errores_e2e == 0

    salida = {
        "archivos": resultados,
        "verificacion_end_to_end_D3_tras_FLOW": {
            "errores_de_muestra_en_2880000": errores_e2e,
            "exacto": errores_e2e == 0,
            "suma_bytes_D3_wav_sin_comprimir": (
                resultados["estereo_normal_4d.wav"]["wav_bytes"]
                + resultados["ficha_espacial.wav"]["wav_bytes"]
            ),
            "suma_bytes_D3_mejor_flow": (
                resultados["estereo_normal_4d.wav"]["mejor_flow_bytes"]
                + resultados["ficha_espacial.wav"]["mejor_flow_bytes"]
            ),
            "suma_bytes_D3_flow_nativo": (
                resultados["estereo_normal_4d.wav"]["modos"]["enigma-native"]["flow_bytes"]
                + resultados["ficha_espacial.wav"]["modos"]["enigma-native"]["flow_bytes"]
            ),
            "bytes_D1_foa_4ch_mejor_flow": resultados["campo_foa_4d.wav"]["mejor_flow_bytes"],
        },
    }

    (PROTO_DIR / "medidas_flow.json").write_text(
        json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(salida, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
