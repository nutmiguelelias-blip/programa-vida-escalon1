"""Experimento reproducible para la Mejora concreta de FLOW (Tarea 5).

Evalúa cuantitativamente sobre `prototipo/campo_foa_4d.wav` (4 canales: W, X, Y, Z) y sobre la
pareja D3 (`estereo_normal_4d.wav` + `ficha_espacial.wav`) tres mejoras concretas sin modificar
ningún archivo de `material/`:

  1. Línea base: FLOW actual sobre `campo_foa_4d.wav` (4 canales). Como `enigma-pareja` está
     restringido a `channels == 2` y `verbatim_flac.py` a `channels in (1, 2)`, FLOW codifica
     cada canal por separado (`storage = "pcm"`).
  2. Mejora A — Lifting triangular multicanal reversible por bloques (formalizado en Lean 4 como
     `liftingMulticanal_reversible` en `pruebas/Teoremas4D.lean`):
     En bloques de B = 4096 tramas (~85,3 ms), predice X desde W, Y desde (W, X) y Z desde
     (W, X, Y) con pesos enteros cuantizados a Q10 (int16) y selección adaptativa por bloque
     (solo activa si reduce la energía L1 del bloque). Los residuos exactos se comprimen con el
     codificador de canal nativo de FLOW (`enigma_bands`/predicción), sumando el coste exacto
     de la cabecera de pesos cuantizados. Verifica recuperación con 0 errores en 2 880 000 muestras.
  3. Mejora B — Ficha espacial condicional para entrega escalable en 2 capas (D3):
     Dado el estéreo base ya decodificado (L, R), predice (X, Z) de la ficha por bloques con
     lifting entero reversible y mide los bytes totales de (estéreo base + ficha condicional).
  4. Mejora C — Habilitar FLAC multicanal (3..8 canales) en `verbatim_flac.py`:
     Mide con FFmpeg `-c:a flac -compression_level 12` sobre el WAV de 4 canales y verifica
     exactitud MD5/SHA-256 del PCM decodificado.
"""
from __future__ import annotations

import hashlib
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "material" / "herramientas" / "flow"))
import flow as flow_mod  # noqa: E402

PROTO_DIR = RAIZ / "prototipo"
OUT_DIR = RAIZ / "pruebas" / "salidas_mejora_flow"

BLOQUE = 4096
Q_SHIFT = 10
Q_SCALE = 1 << Q_SHIFT  # 1024


def leer_wav(path: Path) -> tuple[bytes, np.ndarray, int, int]:
    blob = path.read_bytes()
    meta = flow_mod.require_pcm(blob)
    pcm = np.frombuffer(blob[meta.start:meta.end], dtype="<i2").reshape(meta.frames, meta.channels)
    return blob, pcm.astype(np.int64), meta.rate, meta.bits


def ajustar_pesos_q10(target: np.ndarray, regs: list[np.ndarray]) -> np.ndarray:
    """Ajusta pesos enteros Q10 por mínimos cuadrados con regularización suave y recorte int16."""
    A = np.column_stack([r.astype(np.float64) for r in regs])
    y = target.astype(np.float64)
    gram = A.T @ A + 1e-6 * np.eye(A.shape[1])
    rhs = A.T @ y
    w = np.linalg.solve(gram, rhs)
    wq = np.clip(np.rint(w * Q_SCALE), -32767, 32767).astype(np.int64)
    return wq


def predecir_bloque(wq: np.ndarray, regs: list[np.ndarray]) -> np.ndarray:
    acc = np.zeros(len(regs[0]), dtype=np.int64)
    for coeff, r in zip(wq, regs):
        acc += int(coeff) * r
    return acc >> Q_SHIFT


def codificar_lifting_foa_bloques(
    W: np.ndarray, X: np.ndarray, Y: np.ndarray, Z: np.ndarray, bloque: int = BLOQUE
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, bytes, dict]:
    """Lifting triangular multicanal reversible por bloques (W -> X -> Y -> Z)."""
    n = len(W)
    n_bloques = (n + bloque - 1) // bloque
    eX = np.empty(n, dtype=np.int64)
    eY = np.empty(n, dtype=np.int64)
    eZ = np.empty(n, dtype=np.int64)

    pesos = np.zeros((n_bloques, 6), dtype=np.int16)  # [a1, b1, b2, c1, c2, c3]
    activos = {"X": 0, "Y": 0, "Z": 0}

    for b in range(n_bloques):
        i0 = b * bloque
        i1 = min(n, i0 + bloque)
        w, x, y, z = W[i0:i1], X[i0:i1], Y[i0:i1], Z[i0:i1]

        # Canal X predicho desde W
        wx = ajustar_pesos_q10(x, [w])
        cand_x = x - predecir_bloque(wx, [w])
        if np.abs(cand_x).sum() < np.abs(x).sum():
            eX[i0:i1] = cand_x
            pesos[b, 0] = int(wx[0])
            activos["X"] += 1
        else:
            eX[i0:i1] = x

        # Canal Y predicho desde (W, X)
        wy = ajustar_pesos_q10(y, [w, x])
        cand_y = y - predecir_bloque(wy, [w, x])
        if np.abs(cand_y).sum() < np.abs(y).sum():
            eY[i0:i1] = cand_y
            pesos[b, 1:3] = wy.astype(np.int16)
            activos["Y"] += 1
        else:
            eY[i0:i1] = y

        # Canal Z predicho desde (W, X, Y)
        wz = ajustar_pesos_q10(z, [w, x, y])
        cand_z = z - predecir_bloque(wz, [w, x, y])
        if np.abs(cand_z).sum() < np.abs(z).sum():
            eZ[i0:i1] = cand_z
            pesos[b, 3:6] = wz.astype(np.int16)
            activos["Z"] += 1
        else:
            eZ[i0:i1] = z

    meta_pesos = zlib.compress(struct.pack("<IH", bloque, n_bloques) + pesos.tobytes(), 9)
    return W.copy(), eX, eY, eZ, meta_pesos, {"bloques": n_bloques, "bloques_activos": activos}


def decodificar_lifting_foa_bloques(
    W: np.ndarray, eX: np.ndarray, eY: np.ndarray, eZ: np.ndarray, meta_pesos: bytes
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Inversa exacta del lifting triangular multicanal por bloques."""
    raw = zlib.decompress(meta_pesos)
    bloque, n_bloques = struct.unpack_from("<IH", raw, 0)
    pesos = np.frombuffer(raw[6:], dtype="<i2").reshape(n_bloques, 6).astype(np.int64)
    n = len(W)
    X = np.empty(n, dtype=np.int64)
    Y = np.empty(n, dtype=np.int64)
    Z = np.empty(n, dtype=np.int64)

    for b in range(n_bloques):
        i0 = b * bloque
        i1 = min(n, i0 + bloque)
        w = W[i0:i1]
        x = eX[i0:i1] + predecir_bloque(pesos[b, 0:1], [w])
        y = eY[i0:i1] + predecir_bloque(pesos[b, 1:3], [w, x])
        z = eZ[i0:i1] + predecir_bloque(pesos[b, 3:6], [w, x, y])
        X[i0:i1], Y[i0:i1], Z[i0:i1] = x, y, z
    return W.copy(), X, Y, Z


def codificar_ficha_condicional(
    L: np.ndarray, R: np.ndarray, F0: np.ndarray, F1: np.ndarray, bloque: int = BLOQUE
) -> tuple[np.ndarray, np.ndarray, bytes, dict]:
    """Predicción reversible por bloques de ficha espacial (F0=X, F1=Z) desde estéreo base (L, R)."""
    n = len(L)
    n_bloques = (n + bloque - 1) // bloque
    e0 = np.empty(n, dtype=np.int64)
    e1 = np.empty(n, dtype=np.int64)
    pesos = np.zeros((n_bloques, 5), dtype=np.int16)  # F0 <- (L,R); F1 <- (L,R,F0)
    activos = {"F0": 0, "F1": 0}

    for b in range(n_bloques):
        i0 = b * bloque
        i1 = min(n, i0 + bloque)
        l, r, f0, f1 = L[i0:i1], R[i0:i1], F0[i0:i1], F1[i0:i1]

        w0 = ajustar_pesos_q10(f0, [l, r])
        c0 = f0 - predecir_bloque(w0, [l, r])
        if np.abs(c0).sum() < np.abs(f0).sum():
            e0[i0:i1] = c0
            pesos[b, 0:2] = w0.astype(np.int16)
            activos["F0"] += 1
        else:
            e0[i0:i1] = f0

        w1 = ajustar_pesos_q10(f1, [l, r, f0])
        c1 = f1 - predecir_bloque(w1, [l, r, f0])
        if np.abs(c1).sum() < np.abs(f1).sum():
            e1[i0:i1] = c1
            pesos[b, 2:5] = w1.astype(np.int16)
            activos["F1"] += 1
        else:
            e1[i0:i1] = f1

    meta = zlib.compress(struct.pack("<IH", bloque, n_bloques) + pesos.tobytes(), 9)
    return e0, e1, meta, {"bloques": n_bloques, "bloques_activos": activos}


def decodificar_ficha_condicional(
    L: np.ndarray, R: np.ndarray, e0: np.ndarray, e1: np.ndarray, meta: bytes
) -> tuple[np.ndarray, np.ndarray]:
    raw = zlib.decompress(meta)
    bloque, n_bloques = struct.unpack_from("<IH", raw, 0)
    pesos = np.frombuffer(raw[6:], dtype="<i2").reshape(n_bloques, 5).astype(np.int64)
    n = len(L)
    F0 = np.empty(n, dtype=np.int64)
    F1 = np.empty(n, dtype=np.int64)
    for b in range(n_bloques):
        i0 = b * bloque
        i1 = min(n, i0 + bloque)
        l, r = L[i0:i1], R[i0:i1]
        f0 = e0[i0:i1] + predecir_bloque(pesos[b, 0:2], [l, r])
        f1 = e1[i0:i1] + predecir_bloque(pesos[b, 2:5], [l, r, f0])
        F0[i0:i1], F1[i0:i1] = f0, f1
    return F0, F1


def codificar_canal_flow_residuo(residuo: np.ndarray, rate: int) -> tuple[bytes, str, int]:
    """Codifica un canal residuo entero usando el codificador de canal nativo de FLOW.

    Usa bits = 16 si el residuo cabe en int16, o bits = 24 si algún residuo excede int16
    (manteniendo 100 % exactitud sin saturar ni recortar).
    """
    mn, mx = int(residuo.min()), int(residuo.max())
    bits = 16 if (-32768 <= mn and mx <= 32767) else 24
    part, method = flow_mod.encode_channel(residuo, rate, bits, try_bands=True)
    return part, method, bits


def probar_flac_4ch(foa_blob: bytes, rate: int, bits: int) -> dict:
    """Evalúa FFmpeg FLAC nivel 12 sobre los 4 canales (sin la restricción channels in (1,2))."""
    meta = flow_mod.require_pcm(foa_blob)
    pcm = foa_blob[meta.start:meta.end]
    pcm_sha = hashlib.sha256(pcm).hexdigest()
    flac_path = OUT_DIR / "campo_foa_4d.flac"

    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
            "-f", f"s{bits}le", "-ar", str(rate), "-ac", str(meta.channels), "-i", "pipe:0",
            "-map", "0:a:0", "-map_metadata", "-1", "-c:a", "flac",
            "-compression_level", "12", "-exact_rice_parameters", "1",
            "-metadata_header_padding", "0", str(flac_path),
        ],
        input=pcm,
        check=True,
    )
    flac_bytes = flac_path.read_bytes()
    dec = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-f", "flac", "-i", str(flac_path),
            "-map", "0:a:0", "-c:a", f"pcm_s{bits}le", "-f", f"s{bits}le", "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    pcm_dec = dec.stdout
    exacto = (len(pcm_dec) == len(pcm) and hashlib.sha256(pcm_dec).hexdigest() == pcm_sha)
    assert exacto, "FLAC 4ch no restauró el PCM exacto"

    # Tamaño total empaquetado como contenedor FLOWWAV1 (ARCHIVE_HEADER + PCM_HEADER + container_data + flac)
    container_data = zlib.compress(foa_blob[:meta.start] + foa_blob[meta.end:], 6)
    overhead = flow_mod.ARCHIVE_HEADER.size + flow_mod.PCM_HEADER.size + len(container_data)
    return {
        "flac_stream_bytes": len(flac_bytes),
        "flow_con_flac_4ch_bytes": overhead + len(flac_bytes),
        "pcm_exacto_sha256": exacto,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    foa_blob, foa_pcm, rate, bits = leer_wav(PROTO_DIR / "campo_foa_4d.wav")
    est_blob, est_pcm, _, _ = leer_wav(PROTO_DIR / "estereo_normal_4d.wav")
    ficha_blob, ficha_pcm, _, _ = leer_wav(PROTO_DIR / "ficha_espacial.wav")

    # 1. Línea base: FLOW actual sobre campo_foa_4d.wav (4 ch)
    _, base_auto = flow_mod.encode(foa_blob, profile=None)
    _, base_nat = flow_mod.encode(foa_blob, profile="enigma-native")
    _, base_enigma = flow_mod.encode(foa_blob, profile="enigma")
    _, base_pareja = flow_mod.encode(foa_blob, profile="enigma-pareja")

    meta = flow_mod.require_pcm(foa_blob)
    container_data = zlib.compress(foa_blob[:meta.start] + foa_blob[meta.end:], 6)
    overhead_foa = flow_mod.ARCHIVE_HEADER.size + flow_mod.PCM_HEADER.size + len(container_data)

    # 2. Mejora A: Lifting triangular multicanal reversible por bloques en FOA 4 canales
    W, X, Y, Z = foa_pcm[:, 0], foa_pcm[:, 1], foa_pcm[:, 2], foa_pcm[:, 3]
    W_c, eX, eY, eZ, meta_pesos, diag_lift = codificar_lifting_foa_bloques(W, X, Y, Z)
    W_r, X_r, Y_r, Z_r = decodificar_lifting_foa_bloques(W_c, eX, eY, eZ, meta_pesos)
    err_lift = int(
        np.count_nonzero(W_r != W)
        + np.count_nonzero(X_r != X)
        + np.count_nonzero(Y_r != Y)
        + np.count_nonzero(Z_r != Z)
    )
    assert err_lift == 0

    partes_lift = []
    metodos_lift = []
    bits_lift = []
    for ch_arr in (W_c, eX, eY, eZ):
        p, m, b_used = codificar_canal_flow_residuo(ch_arr, rate)
        partes_lift.append(p)
        metodos_lift.append(m)
        bits_lift.append(b_used)

    # Overhead extra: 4 bytes longitud meta_pesos + 1 byte flags bits + meta_pesos
    total_lift_bytes = overhead_foa + 5 + len(meta_pesos) + sum(len(p) for p in partes_lift)

    # 3. Mejora B: Ficha espacial condicional (D3 escalable: base estéreo + ficha predicha desde estéreo)
    _, est_nat = flow_mod.encode(est_blob, profile="enigma-native")
    _, est_pareja = flow_mod.encode(est_blob, profile="enigma-pareja")
    _, ficha_nat = flow_mod.encode(ficha_blob, profile="enigma-native")
    _, ficha_pareja = flow_mod.encode(ficha_blob, profile="enigma-pareja")

    e0, e1, meta_cond, diag_cond = codificar_ficha_condicional(
        est_pcm[:, 0], est_pcm[:, 1], ficha_pcm[:, 0], ficha_pcm[:, 1]
    )
    f0_r, f1_r = decodificar_ficha_condicional(est_pcm[:, 0], est_pcm[:, 1], e0, e1, meta_cond)
    err_cond = int(np.count_nonzero(f0_r != ficha_pcm[:, 0]) + np.count_nonzero(f1_r != ficha_pcm[:, 1]))
    assert err_cond == 0

    meta_f = flow_mod.require_pcm(ficha_blob)
    cont_f = zlib.compress(ficha_blob[:meta_f.start] + ficha_blob[meta_f.end:], 6)
    overhead_f = flow_mod.ARCHIVE_HEADER.size + flow_mod.PCM_HEADER.size + len(cont_f)
    p0, m0, b0 = codificar_canal_flow_residuo(e0, rate)
    p1, m1, b1 = codificar_canal_flow_residuo(e1, rate)
    ficha_cond_bytes = overhead_f + 5 + len(meta_cond) + len(p0) + len(p1)

    # 4. Mejora C: FLAC multicanal 4ch
    flac4 = probar_flac_4ch(foa_blob, rate, bits)

    ahorro_lift_bytes = base_nat["archive_bytes"] - total_lift_bytes
    ahorro_lift_pct = round(100.0 * ahorro_lift_bytes / base_nat["archive_bytes"], 3)
    ahorro_cond_ficha_bytes = ficha_nat["archive_bytes"] - ficha_cond_bytes
    ahorro_cond_ficha_pct = round(100.0 * ahorro_cond_ficha_bytes / ficha_nat["archive_bytes"], 3)
    ahorro_flac4_bytes = base_enigma["archive_bytes"] - flac4["flow_con_flac_4ch_bytes"]
    ahorro_flac4_pct = round(100.0 * ahorro_flac4_bytes / base_enigma["archive_bytes"], 3)

    resumen = {
        "wav_foa_4ch_bytes": len(foa_blob),
        "linea_base_FLOW_actual_4ch": {
            "auto_bytes": base_auto["archive_bytes"],
            "enigma_native_bytes": base_nat["archive_bytes"],
            "enigma_bytes": base_enigma["archive_bytes"],
            "enigma_pareja_bytes": base_pareja["archive_bytes"],
            "storage_actual": base_pareja["storage"],
            "flac_usado_en_4ch": base_enigma["enigma"]["flac_archive_bytes"] is not None,
            "enigma_pareja_usado_en_4ch": base_pareja["storage"] == "pcm_left_difference",
            "channel_methods": base_nat["channel_methods"],
        },
        "mejora_A_lifting_multicanal_nativo_4ch": {
            "bloque_tramas": BLOQUE,
            "errores_recuperacion_en_2880000": err_lift,
            "meta_pesos_bytes": len(meta_pesos),
            "bytes_por_canal_residuo": [len(p) for p in partes_lift],
            "metodos_por_canal": metodos_lift,
            "bits_por_canal": bits_lift,
            "diagnostico_bloques": diag_lift,
            "total_archivo_bytes": total_lift_bytes,
            "ahorro_vs_FLOW_nativo_bytes": ahorro_lift_bytes,
            "ahorro_vs_FLOW_nativo_pct": ahorro_lift_pct,
        },
        "mejora_B_entrega_escalable_D3_ficha_condicional": {
            "estereo_base_nativo_bytes": est_nat["archive_bytes"],
            "estereo_base_enigma_pareja_bytes": est_pareja["archive_bytes"],
            "ficha_independiente_nativo_bytes": ficha_nat["archive_bytes"],
            "ficha_independiente_enigma_pareja_bytes": ficha_pareja["archive_bytes"],
            "ficha_condicional_nativo_bytes": ficha_cond_bytes,
            "errores_ficha_condicional": err_cond,
            "meta_condicional_bytes": len(meta_cond),
            "metodos_ficha_condicional": [m0, m1],
            "bits_ficha_condicional": [b0, b1],
            "diagnostico_bloques": diag_cond,
            "ahorro_ficha_vs_independiente_nativo_bytes": ahorro_cond_ficha_bytes,
            "ahorro_ficha_vs_independiente_nativo_pct": ahorro_cond_ficha_pct,
            "suma_D3_nativo_independiente_bytes": est_nat["archive_bytes"] + ficha_nat["archive_bytes"],
            "suma_D3_nativo_condicional_bytes": est_nat["archive_bytes"] + ficha_cond_bytes,
            "suma_D3_mejor_base_mas_ficha_cond_bytes": est_pareja["archive_bytes"] + ficha_cond_bytes,
        },
        "mejora_C_flac_multicanal_4ch": {
            **flac4,
            "ahorro_vs_FLOW_enigma_actual_bytes": ahorro_flac4_bytes,
            "ahorro_vs_FLOW_enigma_actual_pct": ahorro_flac4_pct,
        },
    }

    (OUT_DIR / "medidas_mejora_flow.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
