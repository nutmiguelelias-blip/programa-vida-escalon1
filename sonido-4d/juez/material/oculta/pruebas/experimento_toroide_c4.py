"""Experimento reproducible sobre F_{2c+1,c} y el Toroide C-4 (material/herramientas/formula.py).

Comprueba tres cosas con cálculo exacto y medición:
  1. Reversibilidad exhaustiva sobre las 65 536 palabras de 16 bits (0 errores, 65 536 salidas distintas).
  2. Instancia explícita del teorema T2 (`pasos_reversibles_no_quitan_gemelos`):
     aplicar Toroide C-4 palabra a palabra antes de proyectar 4 canales (64 bits) a 2 canales (32 bits)
     sigue generando gemelos distintos `x != y` con idéntica salida estéreo.
  3. Efecto real sobre el audio del prototipo (`estereo_normal_4d.wav` y `ficha_espacial.wav`):
     Toroide C-4 destruye la correlación temporal (convierte música en ruido de banda ancha con
     pico ~0 dBFS > -1 dBFS) y empeora fuertemente la compresión en FLOW, aunque recupera exacto al deshacerlo.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "material" / "herramientas"))
import formula  # noqa: E402

FLOW_PY = RAIZ / "material" / "herramientas" / "flow" / "flow.py"
PROTO_DIR = RAIZ / "prototipo"
OUT_DIR = RAIZ / "pruebas" / "salidas_toroide"


def dbfs(val: float) -> float:
    return 20.0 * math.log10(max(float(val), 1e-12) / 32768.0)


def escribir_wav_pcm16(path: Path, arr_i16: np.ndarray, rate: int = 48000) -> bytes:
    arr = np.ascontiguousarray(arr_i16, dtype="<i2")
    _, ch = arr.shape
    pcm = arr.tobytes()
    align = ch * 2
    header = (
        b"RIFF"
        + struct.pack("<I", 36 + len(pcm))
        + b"WAVEfmt "
        + struct.pack("<IHHIIHH", 16, 1, ch, rate, rate * align, align, 16)
        + b"data"
        + struct.pack("<I", len(pcm))
    )
    blob = header + pcm
    path.write_bytes(blob)
    return blob


def correr_flow(*args: str) -> dict:
    cmd = [sys.executable, "-B", str(FLOW_PY), *args]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def autocorr_lag1(x: np.ndarray) -> float:
    xf = x.astype(np.float64)
    return float(np.corrcoef(xf[:-1], xf[1:])[0, 1])


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Verificación exhaustiva en las 65 536 palabras de 16 bits
    todas = np.arange(65536, dtype=np.uint64)
    err_F = {}
    for c in formula.CONSTANTES_C4:
        y = formula.F_familia(todas, c=c, bits=16)
        x_back = formula.deshacer_F_familia(y, c=c, bits=16)
        err_F[f"c={c}"] = {
            "errores": int(np.count_nonzero(x_back != todas)),
            "salidas_distintas": int(len(np.unique(y))),
        }
    y_toro = formula.toroide_C4(todas, bits=16)
    x_toro_back = formula.deshacer_toroide_C4(y_toro, bits=16)
    err_toro = int(np.count_nonzero(x_toro_back != todas))
    dist_toro = int(len(np.unique(y_toro)))
    assert err_toro == 0 and dist_toro == 65536

    # 2. Construcción explícita de gemelos tras Toroide C-4 + embudo 4->2 canales (T2 concreto)
    # Dos tramas distintas tras el Toroide que colisionan al proyectar (a,b,c,d) -> (a,b)
    y1 = np.array([1000, 2000, 11111, 22222], dtype=np.uint64)
    y2 = np.array([1000, 2000, 33333, 44444], dtype=np.uint64)
    x1 = formula.deshacer_toroide_C4(y1, bits=16)
    x2 = formula.deshacer_toroide_C4(y2, bits=16)
    t1 = formula.toroide_C4(x1, bits=16)
    t2 = formula.toroide_C4(x2, bits=16)
    # Embudo L(w, x, y, z) = (w, x)
    proy1 = t1[:2]
    proy2 = t2[:2]
    assert not np.array_equal(x1, x2) and np.array_equal(proy1, proy2)

    # 3. Aplicación del Toroide C-4 sobre estereo_normal_4d.wav y ficha_espacial.wav
    pruebas_audio = {}
    for nombre in ("estereo_normal_4d.wav", "ficha_espacial.wav"):
        wav_path = PROTO_DIR / nombre
        blob = wav_path.read_bytes()
        arr_i16 = np.frombuffer(blob[44:], dtype="<i2").reshape(-1, 2)
        u16 = arr_i16.view(np.uint16).astype(np.uint64)

        # Aplicar Toroide C-4 y verificar recuperación exacta
        toro_u64 = formula.toroide_C4(u16, bits=16)
        back_u64 = formula.deshacer_toroide_C4(toro_u64, bits=16)
        err_audio = int(np.count_nonzero(back_u64 != u16))
        assert err_audio == 0

        toro_i16 = toro_u64.astype(np.uint16).view(np.int16)
        toro_wav = OUT_DIR / f"{wav_path.stem}.toroide_c4.wav"
        toro_blob = escribir_wav_pcm16(toro_wav, toro_i16)
        toro_sha = hashlib.sha256(toro_blob).hexdigest()

        # Comprimir con FLOW en auto y enigma-native (original vs toroide)
        orig_auto = OUT_DIR / f"{wav_path.stem}.orig.auto.flow"
        orig_nat = OUT_DIR / f"{wav_path.stem}.orig.native.flow"
        toro_auto = OUT_DIR / f"{wav_path.stem}.toro.auto.flow"
        toro_nat = OUT_DIR / f"{wav_path.stem}.toro.native.flow"

        s_oa = correr_flow("encode-music", str(wav_path), str(orig_auto), "--mode", "auto")
        s_on = correr_flow("encode-music", str(wav_path), str(orig_nat), "--mode", "enigma-native")
        s_ta = correr_flow("encode-music", str(toro_wav), str(toro_auto), "--mode", "auto")
        s_tn = correr_flow("encode-music", str(toro_wav), str(toro_nat), "--mode", "enigma-native")
        correr_flow("verify", str(toro_nat), "--expect-sha256", toro_sha)

        pico_orig = int(np.max(np.abs(arr_i16.astype(np.int64))))
        pico_toro = int(np.max(np.abs(toro_i16.astype(np.int64))))
        pruebas_audio[nombre] = {
            "wav_bytes": len(blob),
            "errores_deshacer_toroide": err_audio,
            "pico_orig_dbfs": round(dbfs(pico_orig), 4),
            "pico_toroide_dbfs": round(dbfs(pico_toro), 4),
            "toroide_viola_menos_1_dbfs": bool(pico_toro > 29204),
            "autocorr_lag1_ch0_orig": round(autocorr_lag1(arr_i16[:, 0]), 6),
            "autocorr_lag1_ch0_toroide": round(autocorr_lag1(toro_i16[:, 0]), 6),
            "flow_auto_orig_bytes": s_oa["archive_bytes"],
            "flow_auto_toroide_bytes": s_ta["archive_bytes"],
            "flow_auto_storage_toroide": s_ta["storage"],
            "flow_native_orig_bytes": s_on["archive_bytes"],
            "flow_native_toroide_bytes": s_tn["archive_bytes"],
            "flow_native_storage_toroide": s_tn["storage"],
            "penalizacion_bytes_native": s_tn["archive_bytes"] - s_on["archive_bytes"],
            "factor_expansion_native": round(s_tn["archive_bytes"] / s_on["archive_bytes"], 4),
        }

    resumen = {
        "biyeccion_exhaustiva_16bits": {
            "F_familia": err_F,
            "toroide_C4_errores": err_toro,
            "toroide_C4_salidas_distintas": dist_toro,
            "es_biyeccion_exacta": bool(err_toro == 0 and dist_toro == 65536),
        },
        "gemelos_explicitos_T2_con_toroide": {
            "entrada_x1_4ch_uint16": [int(v) for v in x1],
            "entrada_x2_4ch_uint16": [int(v) for v in x2],
            "entradas_distintas": bool(not np.array_equal(x1, x2)),
            "salida_proyectada_2ch_x1": [int(v) for v in proy1],
            "salida_proyectada_2ch_x2": [int(v) for v in proy2],
            "salidas_identicas_gemelos": bool(np.array_equal(proy1, proy2)),
        },
        "efecto_en_audio_y_FLOW": pruebas_audio,
    }

    (OUT_DIR / "medidas_toroide_c4.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
