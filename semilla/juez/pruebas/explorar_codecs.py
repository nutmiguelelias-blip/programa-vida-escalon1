"""Exploración experimental de perfiles FLAC estándar, otros códecs sin pérdida de FFmpeg
y predictores nativos Python/NumPy sobre material/audio/original.pcm.

Todo se guarda en pruebas/exploracion_codecs/ y se valida byte a byte + SHA-256 contra original.pcm.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import lzma
import os
import subprocess
import sys
from time import perf_counter

import numpy as np

sys.dont_write_bytecode = True

RAIZ = Path(__file__).resolve().parent.parent
MAT = RAIZ / "material"
OUT = RAIZ / "pruebas" / "exploracion_codecs"
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(MAT / "herramientas" / "flow"))
import verbatim_flac  # noqa: E402


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run_ff(args: list[str], *, input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["TMP"] = str(OUT)
    env["TEMP"] = str(OUT)
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", *args],
        input=input_bytes,
        capture_output=True,
        env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def decode_flac_bytes(blob: bytes) -> bytes:
    r = run_ff(
        ["-xerror", "-err_detect", "explode", "-f", "flac", "-i", "pipe:0",
         "-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"],
        input_bytes=blob,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", errors="replace"))
    return r.stdout


def probar_flac_perfiles(pcm: bytes) -> list[dict]:
    perfiles = [
        ("flac-b-ref-12-exact", ["-compression_level", "12", "-exact_rice_parameters", "1"]),
        ("flac-12-cholesky-p2-search", [
            "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "2",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
        ]),
        ("flac-12-cholesky-p4-search", [
            "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
        ]),
        ("flac-12-cholesky-p4-fs4096", [
            "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
            "-frame_size", "4096",
        ]),
        ("flac-12-cholesky-p4-fs8192", [
            "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
            "-frame_size", "8192",
        ]),
        ("flac-12-cholesky-p4-fs16384", [
            "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
            "-frame_size", "16384",
        ]),
        ("flac-12-cholesky-p4-fs2048", [
            "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
            "-frame_size", "2048",
        ]),
        ("flac-12-lpc32-cholesky-p4-fs8192", [
            "-strict", "-2", "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-min_prediction_order", "1", "-max_prediction_order", "32",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
            "-frame_size", "8192",
        ]),
        ("flac-12-lpc32-cholesky-p4-fs16384", [
            "-strict", "-2", "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-min_prediction_order", "1", "-max_prediction_order", "32",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
            "-frame_size", "16384",
        ]),
        ("flac-12-lpc32-cholesky-p4-fs4608", [
            "-strict", "-2", "-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
            "-min_prediction_order", "1", "-max_prediction_order", "32",
            "-prediction_order_method", "search", "-exact_rice_parameters", "1",
            "-frame_size", "4608",
        ]),
    ]
    resultados = []
    for nombre, opts in perfiles:
        t0 = perf_counter()
        target = OUT / f"{nombre}.flac"
        r = run_ff([
            "-y", "-f", "s16le", "-ar", "48000", "-ac", "2",
            "-i", str(MAT / "audio/original.pcm"),
            "-map", "0:a:0", "-map_metadata", "-1",
            "-c:a", "flac", *opts, "-metadata_header_padding", "0", str(target),
        ])
        if r.returncode != 0:
            resultados.append({"nombre": nombre, "ok": False, "error": r.stderr.decode(errors="replace")})
            continue
        bruto = target.read_bytes()
        compacto = verbatim_flac._packed_stream(bruto)
        assert compacto is not None
        (OUT / f"{nombre}.compacto.flac").write_bytes(compacto)
        dec = decode_flac_bytes(compacto)
        ok = dec == pcm
        fila = {
            "nombre": nombre,
            "ok": ok,
            "bytes_bruto": len(bruto),
            "bytes_compacto": len(compacto),
            "ahorro_vs_B_1325629": 1325629 - len(compacto),
            "sha256_compacto": sha256(compacto),
            "opciones": opts,
            "segundos": round(perf_counter() - t0, 3),
        }
        resultados.append(fila)
        print(f"FLAC {nombre:34s}: {len(compacto):9d} B (delta vs B: {1325629 - len(compacto):+7d} B) ok={ok}", flush=True)
    return resultados


def probar_otros_ffmpeg(pcm: bytes) -> list[dict]:
    """Prueba otros códecs sin pérdida nativos de FFmpeg 9.0.2 (WavPack, ALAC, TTA)."""
    codecs = [
        ("wavpack-default", "wv", ["-c:a", "wavpack"]),
        ("wavpack-high-x6", "wv", ["-c:a", "wavpack", "-compression_level", "8"]),
        ("tta", "tta", ["-c:a", "tta"]),
        ("alac", "m4a", ["-c:a", "alac"]),
    ]
    resultados = []
    for nombre, ext, opts in codecs:
        t0 = perf_counter()
        target = OUT / f"{nombre}.{ext}"
        r = run_ff([
            "-y", "-f", "s16le", "-ar", "48000", "-ac", "2",
            "-i", str(MAT / "audio/original.pcm"),
            "-map", "0:a:0", "-map_metadata", "-1", *opts, str(target),
        ])
        if r.returncode != 0:
            resultados.append({"nombre": nombre, "ok": False, "error": r.stderr.decode(errors="replace").strip()})
            print(f"FF   {nombre:20s}: ERROR", flush=True)
            continue
        blob = target.read_bytes()
        rd = run_ff(["-i", str(target), "-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"])
        ok = rd.returncode == 0 and rd.stdout == pcm
        fila = {
            "nombre": nombre,
            "archivo": target.name,
            "ok": ok,
            "bytes": len(blob),
            "ahorro_vs_B_1325629": 1325629 - len(blob),
            "sha256": sha256(blob),
            "segundos": round(perf_counter() - t0, 3),
        }
        resultados.append(fila)
        print(f"FF   {nombre:20s}: {len(blob):9d} B (delta vs B: {1325629 - len(blob):+7d} B) ok={ok}", flush=True)
    return resultados


def encode_lpc_int_channel(samples: np.ndarray, block: int = 4096, order: int = 8, shift: int = 12) -> tuple[bytes, np.ndarray]:
    """Predictor LPC entero reversible por bloques (aritmética exacta int64, 100% lossless)."""
    n = len(samples)
    s = samples.astype(np.int64)
    coefs_all = []
    residuals = np.empty(n, dtype=np.int64)
    for start in range(0, n, block):
        end = min(start + block, n)
        blk = s[start:end]
        m = len(blk)
        k = min(order, m - 1)
        if k <= 0:
            coefs_all.append(np.zeros(order, dtype=np.int16))
            residuals[start:end] = blk
            continue
        # Autocorrelación / mínimos cuadrados sobre el bloque
        x = blk.astype(np.float64)
        # Matriz de Toeplitz/covarianza rápida
        X = np.empty((m - k, k), dtype=np.float64)
        for j in range(k):
            X[:, j] = x[k - 1 - j: m - 1 - j]
        y = x[k:]
        # Resolver (X^T X + eps I) w = X^T y
        XtX = X.T @ X + 1e-6 * np.eye(k)
        Xty = X.T @ y
        try:
            w = np.linalg.solve(XtX, Xty)
        except np.linalg.LinAlgError:
            w = np.zeros(k)
        q = np.clip(np.round(w * (1 << shift)), -32768, 32767).astype(np.int64)
        q_pad = np.zeros(order, dtype=np.int16)
        q_pad[:k] = q.astype(np.int16)
        coefs_all.append(q_pad)
        # Primeras k muestras verbatim, resto residuo entero exacto
        residuals[start:start + k] = blk[:k]
        pred = np.zeros(m - k, dtype=np.int64)
        for j in range(k):
            pred += q[j] * blk[k - 1 - j: m - 1 - j]
        pred = pred >> shift
        residuals[start + k:end] = blk[k:] - pred
    return np.vstack(coefs_all).astype("<i2").tobytes(), residuals


def decode_lpc_int_channel(coef_bytes: bytes, residuals: np.ndarray, n: int, block: int = 4096, order: int = 8, shift: int = 12) -> np.ndarray:
    coefs = np.frombuffer(coef_bytes, dtype="<i2").reshape(-1, order).astype(np.int64)
    out = np.empty(n, dtype=np.int64)
    for bi, start in enumerate(range(0, n, block)):
        end = min(start + block, n)
        m = end - start
        k = min(order, m - 1)
        if k <= 0:
            out[start:end] = residuals[start:end]
            continue
        q = coefs[bi, :k]
        out[start:start + k] = residuals[start:start + k]
        # Reconstrucción causal exacta
        for i in range(k, m):
            acc = 0
            idx = start + i
            for j in range(k):
                acc += int(q[j]) * int(out[idx - 1 - j])
            out[idx] = int(residuals[idx]) + (acc >> shift)
    return out


def zigzag_encode(r: np.ndarray) -> np.ndarray:
    return np.where(r >= 0, r * 2, (-r) * 2 - 1).astype(np.uint64)


def probar_nativo_lpc(pcm: bytes) -> list[dict]:
    """Prueba predictor LPC entero + estéreo L/(R-L) o mid-side + LZMA (puro Python/NumPy)."""
    audio = np.frombuffer(pcm, dtype="<i2").reshape(-1, 2).astype(np.int64)
    L = audio[:, 0]
    R = audio[:, 1]
    # Mid-side exacto (reversible entero: side = L - R, mid = R + (side >> 1))
    side = L - R
    mid = R + (side >> 1)
    assert np.array_equal(mid - (side >> 1), R)
    assert np.array_equal((mid - (side >> 1)) + side, L)

    resultados = []
    for modo_st, c0, c1 in [("mid_side", mid, side), ("L_R", L, R)]:
        for order in (4, 8, 12):
            t0 = perf_counter()
            cb0, r0 = encode_lpc_int_channel(c0, block=4096, order=order, shift=12)
            cb1, r1 = encode_lpc_int_channel(c1, block=4096, order=order, shift=12)
            # Empaquetar residuos en zigzag int32 -> separación de planos de bytes (solo planos no nulos)
            z = np.concatenate([zigzag_encode(r0), zigzag_encode(r1)])
            max_z = int(z.max())
            nbytes = 2 if max_z < 65536 else 3
            raw_planes = bytearray()
            for p in range(nbytes):
                raw_planes.extend(((z >> (8 * p)) & 255).astype(np.uint8).tobytes())
            payload = cb0 + cb1 + bytes(raw_planes)
            comp = lzma.compress(payload, preset=6)
            total = 24 + len(comp)  # 24 bytes cabecera estimada
            dt = perf_counter() - t0
            fila = {
                "modo": f"nativo-lpc-{modo_st}-ord{order}-lzma",
                "bytes_estimados_con_cabecera": total,
                "ahorro_vs_flow_nativo_1624921": 1624921 - total,
                "ahorro_vs_bse1_1658191": 1658191 - total,
                "nbytes_zigzag": nbytes,
                "segundos_encode": round(dt, 3),
            }
            resultados.append(fila)
            print(f"NAT  {fila['modo']:34s}: {total:9d} B (vs FLOW-nat: {1624921-total:+7d} B)", flush=True)
    return resultados


def main() -> None:
    pcm = (MAT / "audio/original.pcm").read_bytes()
    res = {
        "pcm_bytes": len(pcm),
        "pcm_sha256": sha256(pcm),
        "flac_perfiles": probar_flac_perfiles(pcm),
        "otros_ffmpeg": probar_otros_ffmpeg(pcm),
        "nativo_lpc": probar_nativo_lpc(pcm),
    }
    (OUT / "resultados_exploracion.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("EXPLORACION TERMINADA", flush=True)


if __name__ == "__main__":
    main()
