"""Códec nativo sin pérdida (puro Python + NumPy) por bloques:
decorrelación estéreo entera reversible + predictor LPC entero + residuos Golomb-Rice.

Separa explícitamente los parámetros del modelo (modo estéreo, orden, desplazamiento,
coeficientes LPC y muestras de arranque) de los residuos exactos codificados con Rice.
"""
from __future__ import annotations

import struct
import numpy as np

MAGIC_LPC = b"LPC1"
STREAM_HEADER = struct.Struct("<4sHBB")   # magic, block_size, max_order, channels
BLOCK_HEADER = struct.Struct("<B")        # stereo_mode (0..3)
CHAN_HEADER = struct.Struct("<BB")        # order, shift
PART_HEADER = struct.Struct("<BH")        # k_rice (0..31, 255=literal int32), unary_bits

DEFAULT_BLOCK_SIZE = 16384
DEFAULT_ORDER = 20
RICE_PART = 256


def _pack_rice_stream(residuals: np.ndarray, part: int = RICE_PART) -> bytes:
    """Empaqueta residuos enteros exactos usando particiones Golomb-Rice (con escape literal)."""
    n = len(residuals)
    out = bytearray()
    for st in range(0, n, part):
        sub = residuals[st:st + part]
        m = len(sub)
        codes = np.where(sub >= 0, sub * 2, (-sub) * 2 - 1).astype(np.int64)
        # Opción de respaldo literal (32 bits con signo) si un bloque tiene valores enormes
        lit_size = PART_HEADER.size + 4 * m
        best = None
        if int(codes.max()) < (1 << 28):
            center = int(int(codes.sum()) // m + 1).bit_length() - 1
            for k in range(max(0, center - 2), min(24, center + 2) + 1):
                q = codes >> k
                ub = m + int(q.sum())
                if ub > 65535:
                    continue
                sz = PART_HEADER.size + (ub + 7) // 8 + (m * k + 7) // 8
                if best is None or sz < best[0]:
                    best = (sz, k, ub, codes)
        if best is None or lit_size <= best[0]:
            out.extend(PART_HEADER.pack(255, 0))
            out.extend(sub.astype("<i4").tobytes())
        else:
            _, k, ub, codes = best
            unary = np.zeros(ub, dtype=np.uint8)
            unary[np.cumsum((codes >> k) + 1) - 1] = 1
            out.extend(PART_HEADER.pack(k, ub))
            out.extend(np.packbits(unary).tobytes())
            if k > 0:
                shifts = np.arange(k - 1, -1, -1, dtype=np.int64)
                lower = ((codes[:, None] >> shifts) & 1).astype(np.uint8)
                out.extend(np.packbits(lower).tobytes())
    return bytes(out)


def _unpack_rice_stream(buf: memoryview, cursor: int, count: int, part: int = RICE_PART) -> tuple[np.ndarray, int]:
    """Desempaqueta exactamente `count` residuos enteros desde `buf[cursor:]`."""
    out = np.empty(count, dtype=np.int64)
    pos = 0
    while pos < count:
        m = min(part, count - pos)
        if cursor + PART_HEADER.size > len(buf):
            raise ValueError("Cabecera de partición Rice truncada")
        k, ub = PART_HEADER.unpack_from(buf, cursor)
        cursor += PART_HEADER.size
        if k == 255:
            end = cursor + 4 * m
            if end > len(buf):
                raise ValueError("Partición literal LPC truncada")
            out[pos:pos + m] = np.frombuffer(buf[cursor:end], dtype="<i4").astype(np.int64)
            cursor = end
        else:
            if k > 24 or ub < m:
                raise ValueError("Parámetros Rice inválidos")
            ub_bytes = (ub + 7) // 8
            lo_bytes = (m * k + 7) // 8
            end = cursor + ub_bytes + lo_bytes
            if end > len(buf):
                raise ValueError("Datos Rice truncados")
            unary = np.unpackbits(np.frombuffer(buf[cursor:cursor + ub_bytes], dtype=np.uint8))
            positions = np.flatnonzero(unary[:ub])
            if len(positions) != m or int(positions[-1]) != ub - 1 or unary[ub:].any():
                raise ValueError("Bits unarios Rice corruptos")
            codes = (np.diff(positions, prepend=-1) - 1) << k
            if k > 0:
                lower = np.unpackbits(np.frombuffer(buf[cursor + ub_bytes:end], dtype=np.uint8))
                if lower[m * k:].any():
                    raise ValueError("Relleno inferior Rice corrupto")
                weights = 1 << np.arange(k - 1, -1, -1, dtype=np.int64)
                codes |= lower[:m * k].reshape(m, k) @ weights
            out[pos:pos + m] = (codes >> 1) ^ -(codes & 1)
            cursor = end
        pos += m
    return out, cursor


def _fit_channel_block(blk: np.ndarray, max_order: int) -> tuple[int, int, np.ndarray, np.ndarray, np.ndarray]:
    """Ajusta un predictor LPC entero sobre un bloque de muestras int64."""
    m = len(blk)
    k = min(max_order, m - 1)
    if k <= 0 or not np.any(blk):
        return 0, 0, np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), blk.copy()
    x = blk.astype(np.float64)
    X = np.empty((m - k, k), dtype=np.float64)
    for j in range(k):
        X[:, j] = x[k - 1 - j: m - 1 - j]
    XtX = X.T @ X
    # Regularización leve proporcional para estabilidad numérica
    diag_scale = max(1e-4, float(np.mean(np.diag(XtX))) * 1e-8)
    XtX[np.arange(k), np.arange(k)] += diag_scale
    try:
        w = np.linalg.solve(XtX, X.T @ x[k:])
    except np.linalg.LinAlgError:
        return 0, 0, np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), blk.copy()
    maxw = float(np.max(np.abs(w)))
    if not np.isfinite(maxw) or maxw > 1e6:
        return 0, 0, np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64), blk.copy()
    shift = 14
    while shift > 0 and maxw * (1 << shift) > 16380.0:
        shift -= 1
    q = np.clip(np.round(w * (1 << shift)), -32768, 32767).astype(np.int64)
    pred = np.zeros(m - k, dtype=np.int64)
    for j in range(k):
        pred += q[j] * blk[k - 1 - j: m - 1 - j]
    res = blk[k:] - (pred >> shift)
    return k, shift, q, blk[:k].copy(), res


def _encode_channel_block(blk: np.ndarray, max_order: int) -> tuple[bytes, int, int]:
    """Codifica un canal de un bloque; elige entre orden 0 (sin LPC) y `max_order`."""
    # Candidato LPC
    k, shift, q, warm, res = _fit_channel_block(blk, max_order)
    model_lpc = CHAN_HEADER.pack(k, shift) + q.astype("<i2").tobytes() + warm.astype("<i4").tobytes()
    rice_lpc = _pack_rice_stream(res)
    cand_lpc = model_lpc + rice_lpc

    # Candidato orden 0 (por si la señal es ruido blanco o silencio y LPC no ayuda)
    model_0 = CHAN_HEADER.pack(0, 0)
    rice_0 = _pack_rice_stream(blk)
    cand_0 = model_0 + rice_0

    if len(cand_0) <= len(cand_lpc):
        return cand_0, len(model_0), len(rice_0)
    return cand_lpc, len(model_lpc), len(rice_lpc)


def encode_lpc_pcm16(
    pcm_bytes: bytes,
    channels: int,
    *,
    block_size: int = DEFAULT_BLOCK_SIZE,
    max_order: int = DEFAULT_ORDER,
) -> tuple[bytes, dict]:
    """Codifica PCM16 (mono o estéreo) sin pérdida en puro Python/NumPy.

    Devuelve `(blob, stats)` donde `stats` separa bytes de cabecera, parámetros del modelo LPC
    y residuos Rice exactos.
    """
    if channels not in (1, 2) or len(pcm_bytes) == 0 or len(pcm_bytes) % (2 * channels) != 0:
        raise ValueError("Solo se admite PCM16 no vacío de 1 o 2 canales")
    audio = np.frombuffer(pcm_bytes, dtype="<i2").reshape(-1, channels).astype(np.int64)
    frames = len(audio)
    out = bytearray(STREAM_HEADER.pack(MAGIC_LPC, block_size, max_order, channels))
    header_bytes = STREAM_HEADER.size
    model_bytes = 0
    residual_bytes = 0
    stereo_counts = [0, 0, 0, 0]

    for st in range(0, frames, block_size):
        en = min(st + block_size, frames)
        if channels == 1:
            b0, m0, r0 = _encode_channel_block(audio[st:en, 0], max_order)
            out.extend(BLOCK_HEADER.pack(0))
            out.extend(b0)
            model_bytes += 1 + m0
            residual_bytes += r0
            stereo_counts[0] += 1
        else:
            lb = audio[st:en, 0]
            rb = audio[st:en, 1]
            sb = lb - rb
            mb = rb + (sb >> 1)
            # Evaluar los 4 modos estéreo exactos reversibles:
            # 0: (L, R), 1: (mid, side), 2: (L, side), 3: (side, R)
            # Nota: cada canal único se codifica una sola vez por bloque para máxima velocidad!
            enc_L = _encode_channel_block(lb, max_order)
            enc_R = _encode_channel_block(rb, max_order)
            enc_S = _encode_channel_block(sb, max_order)
            enc_M = _encode_channel_block(mb, max_order)
            opciones = [
                (0, enc_L, enc_R),
                (1, enc_M, enc_S),
                (2, enc_L, enc_S),
                (3, enc_S, enc_R),
            ]
            sm, e0, e1 = min(opciones, key=lambda item: len(item[1][0]) + len(item[2][0]))
            out.extend(BLOCK_HEADER.pack(sm))
            out.extend(e0[0])
            out.extend(e1[0])
            model_bytes += 1 + e0[1] + e1[1]
            residual_bytes += e0[2] + e1[2]
            stereo_counts[sm] += 1

    blob = bytes(out)
    assert len(blob) == header_bytes + model_bytes + residual_bytes
    stats = {
        "total_bytes": len(blob),
        "cabecera_lpc_bytes": header_bytes,
        "parametros_modelo_bytes": model_bytes,
        "residuos_rice_bytes": residual_bytes,
        "block_size": block_size,
        "max_order": max_order,
        "bloques": (frames + block_size - 1) // block_size,
        "modos_estereo": {
            "L_R": stereo_counts[0],
            "mid_side": stereo_counts[1],
            "L_side": stereo_counts[2],
            "side_R": stereo_counts[3],
        },
    }
    return blob, stats


def _reconstruct_single_channel(k: int, shift: int, q: np.ndarray, warm: np.ndarray, res: np.ndarray) -> np.ndarray:
    """Reconstruye un bloque de un canal (ruta escalar para bloques parciales o cortos)."""
    if k == 0:
        return res
    m = k + len(res)
    out = np.empty(m, dtype=np.int64)
    out[:k] = warm
    ql = q.tolist()
    rl = res.tolist()
    ol = out.tolist()
    for i in range(k, m):
        acc = 0
        for j in range(k):
            acc += ql[j] * ol[i - 1 - j]
        ol[i] = rl[i - k] + (acc >> shift)
    return np.asarray(ol, dtype=np.int64)


def decode_lpc_pcm16(blob: bytes, frames: int, channels: int) -> bytes:
    """Decodifica un flujo `LPC1` en puro Python/NumPy (con reconstrucción LPC vectorizada por bloques)."""
    buf = memoryview(blob)
    if len(buf) < STREAM_HEADER.size:
        raise ValueError("Flujo LPC1 truncado")
    magic, block_size, max_order, ch = STREAM_HEADER.unpack_from(buf, 0)
    if magic != MAGIC_LPC or ch != channels or block_size < 1 or channels not in (1, 2):
        raise ValueError("Cabecera LPC1 inválida")
    cursor = STREAM_HEADER.size

    # Paso 1: desempaquetar todos los bloques y separar los de longitud completa para vectorización
    block_meta = []  # lista de (st, en, stereo_mode, [(k, shift, q, warm, res), ...])
    for st in range(0, frames, block_size):
        en = min(st + block_size, frames)
        m = en - st
        if cursor + BLOCK_HEADER.size > len(buf):
            raise ValueError("Cabecera de bloque LPC1 truncada")
        (sm,) = BLOCK_HEADER.unpack_from(buf, cursor)
        cursor += BLOCK_HEADER.size
        if (channels == 1 and sm != 0) or (channels == 2 and sm not in (0, 1, 2, 3)):
            raise ValueError("Modo estéreo LPC1 inválido")
        ch_data = []
        for _ in range(channels):
            if cursor + CHAN_HEADER.size > len(buf):
                raise ValueError("Cabecera de canal LPC1 truncada")
            k, shift = CHAN_HEADER.unpack_from(buf, cursor)
            cursor += CHAN_HEADER.size
            if k > max_order or k >= m or shift > 30:
                raise ValueError("Orden o desplazamiento LPC1 inválido")
            q_end = cursor + 2 * k
            w_end = q_end + 4 * k
            if w_end > len(buf):
                raise ValueError("Coeficientes o arranque LPC1 truncados")
            q = np.frombuffer(buf[cursor:q_end], dtype="<i2").astype(np.int64) if k else np.zeros(0, dtype=np.int64)
            warm = np.frombuffer(buf[q_end:w_end], dtype="<i4").astype(np.int64) if k else np.zeros(0, dtype=np.int64)
            cursor = w_end
            res, cursor = _unpack_rice_stream(buf, cursor, m - k)
            ch_data.append((k, shift, q, warm, res))
        block_meta.append((st, en, sm, ch_data))

    if cursor != len(buf):
        raise ValueError("Bytes sobrantes tras el flujo LPC1")

    # Paso 2: reconstruir LPC vectorizando simultáneamente todos los bloques completos del mismo orden k>0
    reconstructed: dict[tuple[int, int], np.ndarray] = {}
    groups: dict[tuple[int, int], list[tuple[int, int, int, np.ndarray, np.ndarray, np.ndarray]]] = {}
    for bi, (st, en, _sm, ch_data) in enumerate(block_meta):
        m = en - st
        for ci, (k, shift, q, warm, res) in enumerate(ch_data):
            if k == 0:
                reconstructed[(bi, ci)] = res
            else:
                groups.setdefault((m, k), []).append((bi, ci, shift, q, warm, res))

    for (m, k), items in groups.items():
        if len(items) == 1:
            bi, ci, shift, q, warm, res = items[0]
            reconstructed[(bi, ci)] = _reconstruct_single_channel(k, shift, q, warm, res)
        else:
            B = len(items)
            mat = np.empty((B, m), dtype=np.int64)
            Q_rev = np.empty((B, k), dtype=np.int64)  # coeficientes invertidos para producto directo en ventana [i-k : i]
            shifts = np.empty(B, dtype=np.int64)
            R = np.empty((B, m - k), dtype=np.int64)
            for idx, (_bi, _ci, shift, q, warm, res) in enumerate(items):
                mat[idx, :k] = warm
                Q_rev[idx] = q[::-1]
                shifts[idx] = shift
                R[idx] = res
            for i in range(k, m):
                acc = np.einsum("ij,ij->i", mat[:, i - k:i], Q_rev)
                mat[:, i] = R[:, i - k] + (acc >> shifts)
            for idx, (bi, ci, *_rest) in enumerate(items):
                reconstructed[(bi, ci)] = mat[idx]

    # Paso 3: deshacer decorrelación estéreo exacta y empaquetar PCM16 little-endian
    out = np.empty((frames, channels), dtype=np.int64)
    for bi, (st, en, sm, _ch_data) in enumerate(block_meta):
        if channels == 1:
            out[st:en, 0] = reconstructed[(bi, 0)]
        else:
            c0 = reconstructed[(bi, 0)]
            c1 = reconstructed[(bi, 1)]
            if sm == 0:      # (L, R)
                L, R = c0, c1
            elif sm == 1:    # (mid, side) -> R = mid - (side >> 1), L = R + side
                R = c0 - (c1 >> 1)
                L = R + c1
            elif sm == 2:    # (L, side) -> R = L - side
                L = c0
                R = c0 - c1
            else:            # (side, R) -> L = R + side
                R = c1
                L = c1 + c0
            out[st:en, 0] = L
            out[st:en, 1] = R

    if int(out.min()) < -32768 or int(out.max()) > 32767:
        raise ValueError("Muestra reconstruida fuera de rango int16")
    return out.astype("<i2").tobytes()
