"""Detección y decodificación exacta de semillas paramétricas compactas para PCM16.

Soporta generadores deterministas exactos sobre palabras de 16 bits sin signo (<u2):
  0: constante            (3 bytes: modo, valor)
  1: F_{2c+1,c}           (5 bytes: modo, x0, c)           - intercalado
  2: inversa F_{2c+1,c}   (5 bytes: modo, x0, c)           - intercalado
  3: Toroide C-4          (3 bytes: modo, x0)              - intercalado
  4: inversa Toroide C-4  (3 bytes: modo, x0)              - intercalado
  5: LCG mod 65536        (7 bytes: modo, x0, a, b)        - intercalado
  6: F_{2c+1,c} estéreo   (9 bytes: modo, x0L, cL, x0R, cR)- dos canales independientes
"""
from __future__ import annotations

import math
import struct
import numpy as np

import formula

MOD = 65536

MODE_CONST = 0
MODE_F16 = 1
MODE_INVF16 = 2
MODE_C4 = 3
MODE_INVC4 = 4
MODE_LCG16 = 5
MODE_F16_STEREO = 6

MODE_NAMES = {
    MODE_CONST: "constante",
    MODE_F16: "F16_intercalado",
    MODE_INVF16: "invF16_intercalado",
    MODE_C4: "C4_intercalado",
    MODE_INVC4: "invC4_intercalado",
    MODE_LCG16: "LCG16_intercalado",
    MODE_F16_STEREO: "F16_estereo",
}

_C4_TABLE = None
_INVC4_TABLE = None


def _get_c4_tables() -> tuple[np.ndarray, np.ndarray]:
    global _C4_TABLE, _INVC4_TABLE
    if _C4_TABLE is None:
        u = np.arange(MOD, dtype=np.uint64)
        _C4_TABLE = formula.toroide_C4(u, 16).astype(np.int64)
        _INVC4_TABLE = formula.deshacer_toroide_C4(u, 16).astype(np.int64)
    return _C4_TABLE, _INVC4_TABLE


def _generate_bijection_orbit(table: np.ndarray, x0: int, count: int) -> np.ndarray:
    """Genera exactamente `count` palabras de la órbita de una biyección sobre 0..65535."""
    if count <= 0:
        return np.empty(0, dtype="<u2")
    tbl = table.tolist()
    limit = min(count, MOD)
    cyc = [0] * limit
    st = int(x0) & 0xFFFF
    period = 0
    for i in range(limit):
        cyc[i] = st
        st = tbl[st]
        if st == (int(x0) & 0xFFFF):
            period = i + 1
            break
    if period > 0 and period < count:
        base = np.asarray(cyc[:period], dtype="<u2")
        return np.resize(base, count)
    return np.asarray(cyc[:count], dtype="<u2")


def _generate_lcg_orbit(x0: int, a: int, b: int, count: int) -> np.ndarray:
    """Genera exactamente `count` palabras de s[k+1] = (a * s[k] + b) mod 65536."""
    if count <= 0:
        return np.empty(0, dtype="<u2")
    # Detectar preperíodo + ciclo (siempre <= 65536 pasos) para rapidez exacta
    seen: dict[int, int] = {}
    seq: list[int] = []
    st = int(x0) & 0xFFFF
    a = int(a) & 0xFFFF
    b = int(b) & 0xFFFF
    while len(seq) < count and st not in seen:
        seen[st] = len(seq)
        seq.append(st)
        st = (a * st + b) & 0xFFFF
    if len(seq) == count:
        return np.asarray(seq, dtype="<u2")
    mu = seen[st]
    prefix = np.asarray(seq[:mu], dtype="<u2")
    cycle = np.asarray(seq[mu:], dtype="<u2")
    rem = count - mu
    return np.concatenate([prefix, np.resize(cycle, rem)])


def _infer_f_param(x: int, y: int) -> int:
    return (((y ^ (x >> 1)) - x) * pow(2 * x + 1, -1, MOD)) % MOD


def _check_f_orbit(s: np.ndarray) -> int | None:
    if len(s) < 2:
        return 0
    x, y = int(s[0]), int(s[1])
    c = _infer_f_param(x, y)
    pred = (((2 * c + 1) * s[:-1] + c) & 65535) ^ (s[:-1] >> 1)
    if np.array_equal(s[1:], pred):
        return c
    return None


def _check_invf_orbit(s: np.ndarray) -> int | None:
    if len(s) < 2:
        return 0
    x, y = int(s[0]), int(s[1])
    c = _infer_f_param(y, x)
    pred = (((2 * c + 1) * s[1:] + c) & 65535) ^ (s[1:] >> 1)
    if np.array_equal(s[:-1], pred):
        return c
    return None


def detect_parametric(pcm_bytes: bytes, channels: int, bits: int) -> tuple[bytes, dict] | None:
    """Devuelve `(payload, meta)` si `pcm_bytes` coincide exactamente con un generador paramétrico."""
    if bits != 16 or len(pcm_bytes) == 0 or len(pcm_bytes) % (2 * channels) != 0:
        return None
    s = np.frombuffer(pcm_bytes, dtype="<u2").astype(np.int64)
    if len(s) == 0:
        return None

    # 0. Constante
    if np.all(s == s[0]):
        val = int(s[0])
        return struct.pack("<BH", MODE_CONST, val), {
            "parametric_mode": MODE_NAMES[MODE_CONST],
            "val": val,
        }

    # 3 y 4. Toroide C-4 y su inversa (3 bytes)
    c4, ic4 = _get_c4_tables()
    if len(s) >= 2:
        if np.array_equal(s[1:], c4[s[:-1]]):
            x0 = int(s[0])
            return struct.pack("<BH", MODE_C4, x0), {
                "parametric_mode": MODE_NAMES[MODE_C4],
                "x0": x0,
            }
        if np.array_equal(s[1:], ic4[s[:-1]]):
            x0 = int(s[0])
            return struct.pack("<BH", MODE_INVC4, x0), {
                "parametric_mode": MODE_NAMES[MODE_INVC4],
                "x0": x0,
            }

    # 1 y 2. F_{2c+1,c} y su inversa (5 bytes)
    c = _check_f_orbit(s)
    if c is not None:
        x0 = int(s[0])
        return struct.pack("<BHH", MODE_F16, x0, c), {
            "parametric_mode": MODE_NAMES[MODE_F16],
            "x0": x0,
            "c": c,
        }

    ci = _check_invf_orbit(s)
    if ci is not None:
        x0 = int(s[0])
        return struct.pack("<BHH", MODE_INVF16, x0, ci), {
            "parametric_mode": MODE_NAMES[MODE_INVF16],
            "x0": x0,
            "c": ci,
        }

    # 5. LCG general mod 65536 (7 bytes)
    if len(s) >= 3:
        x0, x1, x2 = int(s[0]), int(s[1]), int(s[2])
        d0 = (x1 - x0) % MOD
        d1 = (x2 - x1) % MOD
        g = math.gcd(d0, MOD)
        if d1 % g == 0:
            m_red = MOD // g
            base = ((d1 // g) * pow(d0 // g, -1, m_red)) % m_red
            pref_len = min(len(s), 64)
            for k in range(g):
                a = base + k * m_red
                b = (x1 - a * x0) % MOD
                if np.array_equal((a * s[:pref_len - 1] + b) & 65535, s[1:pref_len]):
                    if np.array_equal((a * s[:-1] + b) & 65535, s[1:]):
                        return struct.pack("<BHHH", MODE_LCG16, x0, a, b), {
                            "parametric_mode": MODE_NAMES[MODE_LCG16],
                            "x0": x0,
                            "a": a,
                            "b": b,
                        }

    # 6. F_{2c+1,c} por canal estéreo independiente (9 bytes)
    if channels == 2 and len(s) >= 4:
        st = s.reshape(-1, 2)
        cL = _check_f_orbit(st[:, 0])
        if cL is not None:
            cR = _check_f_orbit(st[:, 1])
            if cR is not None:
                x0L, x0R = int(st[0, 0]), int(st[0, 1])
                return struct.pack("<BHHHH", MODE_F16_STEREO, x0L, cL, x0R, cR), {
                    "parametric_mode": MODE_NAMES[MODE_F16_STEREO],
                    "x0L": x0L,
                    "cL": cL,
                    "x0R": x0R,
                    "cR": cR,
                }

    return None


def decode_parametric(payload: bytes, frames: int, channels: int, bits: int) -> bytes:
    """Reconstruye exactamente `frames * channels * 2` bytes desde un payload paramétrico."""
    if bits != 16 or frames < 1 or channels < 1 or len(payload) < 1:
        raise ValueError("Geometría o payload paramétrico inválido")
    mode = payload[0]
    total = frames * channels
    if mode == MODE_CONST:
        if len(payload) != 3:
            raise ValueError("Longitud inválida para modo constante")
        _, val = struct.unpack("<BH", payload)
        return np.full(total, val, dtype="<u2").tobytes()
    if mode == MODE_F16:
        if len(payload) != 5:
            raise ValueError("Longitud inválida para modo F16")
        _, x0, c = struct.unpack("<BHH", payload)
        u = np.arange(MOD, dtype=np.uint64)
        tbl = formula.F_familia(u, c, 16).astype(np.int64)
        return _generate_bijection_orbit(tbl, x0, total).tobytes()
    if mode == MODE_INVF16:
        if len(payload) != 5:
            raise ValueError("Longitud inválida para modo invF16")
        _, x0, c = struct.unpack("<BHH", payload)
        u = np.arange(MOD, dtype=np.uint64)
        tbl = formula.deshacer_F_familia(u, c, 16).astype(np.int64)
        return _generate_bijection_orbit(tbl, x0, total).tobytes()
    if mode == MODE_C4:
        if len(payload) != 3:
            raise ValueError("Longitud inválida para modo C4")
        _, x0 = struct.unpack("<BH", payload)
        c4, _ = _get_c4_tables()
        return _generate_bijection_orbit(c4, x0, total).tobytes()
    if mode == MODE_INVC4:
        if len(payload) != 3:
            raise ValueError("Longitud inválida para modo invC4")
        _, x0 = struct.unpack("<BH", payload)
        _, ic4 = _get_c4_tables()
        return _generate_bijection_orbit(ic4, x0, total).tobytes()
    if mode == MODE_LCG16:
        if len(payload) != 7:
            raise ValueError("Longitud inválida para modo LCG16")
        _, x0, a, b = struct.unpack("<BHHH", payload)
        return _generate_lcg_orbit(x0, a, b, total).tobytes()
    if mode == MODE_F16_STEREO:
        if len(payload) != 9 or channels != 2:
            raise ValueError("Longitud o canales inválidos para modo F16_estereo")
        _, x0L, cL, x0R, cR = struct.unpack("<BHHHH", payload)
        u = np.arange(MOD, dtype=np.uint64)
        tblL = formula.F_familia(u, cL, 16).astype(np.int64)
        tblR = formula.F_familia(u, cR, 16).astype(np.int64)
        out = np.empty((frames, 2), dtype="<u2")
        out[:, 0] = _generate_bijection_orbit(tblL, x0L, frames)
        out[:, 1] = _generate_bijection_orbit(tblR, x0R, frames)
        return out.tobytes()
    raise ValueError(f"Modo paramétrico desconocido: {mode}")


def describe_parametric(payload: bytes) -> dict:
    if not payload:
        return {"error": "empty"}
    mode = payload[0]
    name = MODE_NAMES.get(mode, f"desconocido({mode})")
    info = {"parametric_mode": name, "payload_bytes": len(payload)}
    if mode == MODE_CONST and len(payload) == 3:
        _, val = struct.unpack("<BH", payload)
        info["val"] = val
    elif mode in (MODE_F16, MODE_INVF16) and len(payload) == 5:
        _, x0, c = struct.unpack("<BHH", payload)
        info.update(x0=x0, c=c)
    elif mode in (MODE_C4, MODE_INVC4) and len(payload) == 3:
        _, x0 = struct.unpack("<BH", payload)
        info["x0"] = x0
    elif mode == MODE_LCG16 and len(payload) == 7:
        _, x0, a, b = struct.unpack("<BHHH", payload)
        info.update(x0=x0, a=a, b=b)
    elif mode == MODE_F16_STEREO and len(payload) == 9:
        _, x0L, cL, x0R, cR = struct.unpack("<BHHHH", payload)
        info.update(x0L=x0L, cL=cL, x0R=x0R, cR=cR)
    return info
