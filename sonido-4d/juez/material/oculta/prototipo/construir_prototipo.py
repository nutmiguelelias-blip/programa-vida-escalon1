"""Construcción reproducible y verificación exacta del prototipo de sonido 4D.

Lee únicamente `material/audio/original.pcm` (sin modificar `material/`) y genera en `prototipo/`:
  1. campo_foa_4d.wav       — Campo Ambisonics de 1.er orden FOA (4 canales: W, X, Y, Z; 48 kHz, 16 bits) [D1]
  2. estereo_normal_4d.wav  — Capa base estéreo compatible (2 canales: L, R; 48 kHz, 16 bits) [D3 base]
  3. ficha_espacial.wav     — Ficha espacial mínima (2 canales: X, Z; 48 kHz, 16 bits) [D3 ficha]
  4. binaural_3dt_d2.wav    — Render binaural 3D+t fijo a 0° con ITD/ILD/elevación (2 canales) [D2]
  5. render_rotado_90deg.wav— Render binaural tras rotación 3D (+90° guiñada, +30° cabeceo)
                              del campo reconstruido desde (estereo_normal_4d + ficha_espacial)

La separación (campo_foa_4d) <-> (estereo_normal_4d, ficha_espacial) implementa el lifting entero
exacto demostrado en `pruebas/Teoremas4D.lean` (`lifting4DSenal_exacto`): recuperación 0 errores.
Ningún archivo supera -1.0 dBFS de pico (|muestra| <= 29204).
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
ORIGINAL_PCM = RAIZ / "material" / "audio" / "original.pcm"
SALIDA_DIR = Path(__file__).resolve().parent

RATE = 48000
BITS = 16
MAX_PICO_OBJETIVO = 28500  # -1.212 dBFS (estrictamente <= -1.0 dBFS = 29204)
LIMITE_MINUS_1_DBFS = int(math.floor(32768.0 * (10.0 ** (-1.0 / 20.0))))  # 29204


def dbfs(val: float) -> float:
    return 20.0 * math.log10(max(float(val), 1e-12) / 32768.0)


def escribir_wav_pcm16(path: Path, canales: np.ndarray, rate: int = RATE) -> bytes:
    """Escribe un WAV RIFF PCM16 little-endian estándar. canales tiene forma (N, C) int16."""
    arr = np.ascontiguousarray(canales, dtype="<i2")
    frames, ch = arr.shape
    pcm = arr.tobytes()
    align = ch * 2
    byte_rate = rate * align
    riff_size = 36 + len(pcm)
    header = (
        b"RIFF"
        + struct.pack("<I", riff_size)
        + b"WAVEfmt "
        + struct.pack("<IHHIIHH", 16, 1, ch, rate, byte_rate, align, 16)
        + b"data"
        + struct.pack("<I", len(pcm))
    )
    blob = header + pcm
    path.write_bytes(blob)
    return blob


def leer_wav_pcm16(path: Path) -> tuple[np.ndarray, int]:
    """Lee un WAV PCM16 estándar escrito por escribir_wav_pcm16."""
    blob = path.read_bytes()
    assert blob[:4] == b"RIFF" and blob[8:12] == b"WAVE"
    fmt, ch, rate, _, _, bits = struct.unpack_from("<HHIIHH", blob, 20)
    assert fmt == 1 and bits == 16 and blob[36:40] == b"data"
    data_len, = struct.unpack_from("<I", blob, 40)
    arr = np.frombuffer(blob[44:44 + data_len], dtype="<i2").reshape(-1, ch)
    return arr.astype(np.int64), rate


def filtro_gL_gR(X: np.ndarray, Z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Filtros enteros deterministas (gL, gR) de lifting para incorporar X (frente-atrás) y Z (elevación).

    Opera únicamente con aritmética entera exacta (`int64`, desplazamientos aritméticos).
    - X >> 2 aporta enfoque cardioide frontal (W + 0.25 X).
    - (Z[n] - Z[n-2]) >> 3 aporta brillo/clave espectral de elevación (pabellón) con
      microdesfase de 1 muestra entre oídos para naturalidad espacial.
    """
    X = np.asarray(X, dtype=np.int64)
    Z = np.asarray(Z, dtype=np.int64)
    z_prev2 = np.empty_like(Z)
    z_prev2[:2] = 0
    z_prev2[2:] = Z[:-2]
    z_hi = Z - z_prev2

    z_hi_d1 = np.empty_like(z_hi)
    z_hi_d1[0] = 0
    z_hi_d1[1:] = z_hi[:-1]

    gL = (X >> 2) + (z_hi >> 3)
    gR = (X >> 2) + (z_hi_d1 >> 3)
    return gL, gR


def codificar_lifting_4d(
    W: np.ndarray, X: np.ndarray, Y: np.ndarray, Z: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Implementación exacta de `codificarLifting4DSenal` (pruebas/Teoremas4D.lean)."""
    W = np.asarray(W, dtype=np.int64)
    X = np.asarray(X, dtype=np.int64)
    Y = np.asarray(Y, dtype=np.int64)
    Z = np.asarray(Z, dtype=np.int64)
    gL, gR = filtro_gL_gR(X, Z)
    R0 = W - (Y >> 1)
    L0 = R0 + Y
    L = L0 + gL
    R = R0 + gR
    return L, R, X.copy(), Z.copy()


def decodificar_lifting_4d(
    L: np.ndarray, R: np.ndarray, F0: np.ndarray, F1: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Implementación exacta de `decodificarLifting4DSenal` (pruebas/Teoremas4D.lean)."""
    L = np.asarray(L, dtype=np.int64)
    R = np.asarray(R, dtype=np.int64)
    X = np.asarray(F0, dtype=np.int64)
    Z = np.asarray(F1, dtype=np.int64)
    gL, gR = filtro_gL_gR(X, Z)
    L0 = L - gL
    R0 = R - gR
    Y = L0 - R0
    W = R0 + (Y >> 1)
    return W, X, Y, Z


def retardar_entero(x: np.ndarray, muestras: int) -> np.ndarray:
    if muestras == 0:
        return x.copy()
    out = np.zeros_like(x)
    out[muestras:] = x[:-muestras]
    return out


def paso_alto_simple(x: np.ndarray, alpha: float = 0.975) -> np.ndarray:
    """Filtro paso alto suave de 1.er orden (~190 Hz a 48 kHz) en coma flotante para la capa ambiental."""
    # y[n] = alpha * (y[n-1] + x[n] - x[n-1]) vectorizado vía convolución exponencial truncada (exacto a <1e-7)
    dx = np.diff(x, prepend=0.0)
    k = np.arange(0, 1024, dtype=np.float64)
    h = alpha * (alpha ** k)
    y = np.convolve(dx, h, mode="full")[: len(x)]
    return y


def construir_campo_foa(L_orig: np.ndarray, R_orig: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construye un campo Ambisonics de 1.er orden FOA (W, X, Y, Z) en 3D+t a partir del estéreo original.

    Escena acústica 3D+t (15 s):
    - Escenario frontal directo: L_orig en +38° ± 10° (izquierda-frente) y R_orig en -38° ∓ 10°
      (derecha-frente), con suave respiración vertical (±12° en elevación).
    - Halo espacial envolvente 3D+t: reflexiones tempranas limpias (11 ms y 17 ms, paso alto ~190 Hz
      para mantener graves sólidos) orbitando 360° en acimut durante los 15 s y modulando elevación.
    - Dosel superior (elevación +62°): reflexión temprana lateral (23 ms) para altura real en Z.
    """
    n = len(L_orig)
    t = np.arange(n, dtype=np.float64) / RATE

    M = 0.5 * (L_orig + R_orig)
    S = 0.5 * (L_orig - R_orig)

    # Capas de reflexión temprana limpias y sin retumbe en graves
    halo_base = paso_alto_simple(0.65 * retardar_entero(S, int(0.011 * RATE)) + 0.35 * retardar_entero(M, int(0.017 * RATE)))
    canopy_base = paso_alto_simple(retardar_entero(S, int(0.023 * RATE)))

    # Trayectorias 3D suaves dependientes del tiempo (3D + t = 4D)
    az_L = np.deg2rad(55.0 + 10.0 * np.sin(2.0 * np.pi * t / 15.0))
    az_R = -az_L
    el_L = np.deg2rad(20.0 * np.sin(2.0 * np.pi * t / 7.5))
    el_R = -el_L

    # Halo orbitando 360° en 15 s con elevación dinámica
    az_H = 2.0 * np.pi * t / 15.0
    el_H = np.deg2rad(18.0 + 35.0 * np.cos(2.0 * np.pi * t / 7.5))

    # Dosel elevado contrarrotando (altura real en el eje Z)
    az_C = -2.0 * np.pi * t / 15.0 + np.pi / 2.0
    el_C = np.full(n, np.deg2rad(68.0), dtype=np.float64)

    # Ganancias musicales equilibradas
    g_dir = 0.85
    g_halo = 0.34
    g_canopy = 0.32

    uL = g_dir * L_orig
    uR = g_dir * R_orig
    uH = g_halo * halo_base
    uC = g_canopy * canopy_base

    # Codificación Ambisonics FOA (W = presión media 0.5*suma; X,Y,Z = dipolos unitarios 3D)
    W_f = 0.5 * (uL + uR + uH + uC)
    X_f = (
        uL * np.cos(az_L) * np.cos(el_L)
        + uR * np.cos(az_R) * np.cos(el_R)
        + uH * np.cos(az_H) * np.cos(el_H)
        + uC * np.cos(az_C) * np.cos(el_C)
    )
    Y_f = (
        uL * np.sin(az_L) * np.cos(el_L)
        + uR * np.sin(az_R) * np.cos(el_R)
        + uH * np.sin(az_H) * np.cos(el_H)
        + uC * np.sin(az_C) * np.cos(el_C)
    )
    Z_f = (
        uL * np.sin(el_L)
        + uR * np.sin(el_R)
        + uH * np.sin(el_H)
        + uC * np.sin(el_C)
    )

    # Escalado global uniforme para garantizar que tanto (W,X,Y,Z) como (L,R) del lifting
    # queden estrictamente por debajo de MAX_PICO_OBJETIVO (-1.21 dBFS < -1.0 dBFS).
    # Probamos la cota exacta sobre enteros con una búsqueda simple de factor global.
    pico_foa = max(np.max(np.abs(W_f)), np.max(np.abs(X_f)), np.max(np.abs(Y_f)), np.max(np.abs(Z_f)))
    escala = MAX_PICO_OBJETIVO / max(pico_foa, 1.0)

    for _ in range(5):
        W_i = np.rint(W_f * escala).astype(np.int64)
        X_i = np.rint(X_f * escala).astype(np.int64)
        Y_i = np.rint(Y_f * escala).astype(np.int64)
        Z_i = np.rint(Z_f * escala).astype(np.int64)
        L_i, R_i, _, _ = codificar_lifting_4d(W_i, X_i, Y_i, Z_i)
        pico_total = int(max(
            np.max(np.abs(W_i)), np.max(np.abs(X_i)),
            np.max(np.abs(Y_i)), np.max(np.abs(Z_i)),
            np.max(np.abs(L_i)), np.max(np.abs(R_i)),
        ))
        if pico_total <= MAX_PICO_OBJETIVO:
            break
        escala *= (MAX_PICO_OBJETIVO - 16) / pico_total

    return W_i, X_i, Y_i, Z_i


def rotar_foa_so3(
    W: np.ndarray, X: np.ndarray, Y: np.ndarray, Z: np.ndarray,
    yaw_deg: float, pitch_deg: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Rotación 3D exacta en SO(3) del campo FOA ante giro de cabeza (guiñada yaw, cabeceo pitch).

    Si la cabeza gira +yaw hacia la izquierda, la escena gira -yaw respecto a la cabeza:
      X1 =  X cos(yaw) + Y sin(yaw)
      Y1 = -X sin(yaw) + Y cos(yaw)
    Si la cabeza mira +pitch hacia arriba, la escena gira -pitch respecto a la cabeza:
      X2 =  X1 cos(pitch) + Z sin(pitch)
      Z2 = -X1 sin(pitch) + Z cos(pitch)
    W (omnidireccional) es estrictamente invariante bajo SO(3).
    """
    psi = math.radians(yaw_deg)
    th = math.radians(pitch_deg)
    Wf = W.astype(np.float64)
    Xf = X.astype(np.float64)
    Yf = Y.astype(np.float64)
    Zf = Z.astype(np.float64)

    X1 = Xf * math.cos(psi) + Yf * math.sin(psi)
    Y1 = -Xf * math.sin(psi) + Yf * math.cos(psi)
    X2 = X1 * math.cos(th) + Zf * math.sin(th)
    Z2 = -X1 * math.sin(th) + Zf * math.cos(th)
    return Wf, X2, Y1, Z2


def render_binaural_desde_foa(
    W: np.ndarray, X: np.ndarray, Y: np.ndarray, Z: np.ndarray,
    escala_fija: float | None = None,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Decodificador binaural sintético (HRIR virtual 4 micrófonos cardinales + ITD + elevación).

    Modela dos oídos separados ~18 cm (ITD máximo ~0.55 ms = 26 muestras a 48 kHz):
    - Oído izquierdo recibe señal frontal-izquierda directa (0.55 W + 0.25 X + 0.55 Y)
      más sombra cefálica retardada del lado derecho (0.20 ms = 10 muestras) y clave de
      elevación (filtro paso alto en Z con brillo en agudos).
    - Oído derecho es simétrico con signo opuesto en Y.
    """
    Wf = np.asarray(W, dtype=np.float64)
    Xf = np.asarray(X, dtype=np.float64)
    Yf = np.asarray(Y, dtype=np.float64)
    Zf = np.asarray(Z, dtype=np.float64)

    # Micrófonos virtuales izquierdo (+90°), derecho (-90°), frente (0°) y arriba (+90° el)
    # Coherentes con W = 0.5 * suma y dipolos unitarios (X, Y, Z).
    card_L = 1.00 * Wf + 0.30 * Xf + 0.52 * Yf
    card_R = 1.00 * Wf + 0.30 * Xf - 0.52 * Yf

    # Sombra cefálica y retardo interaural (ITD = 12 muestras = 0.25 ms a 48 kHz)
    itd = 12
    # Filtro paso bajo simple para onda difractada al oído contralateral
    cruz_L_a_R = 0.5 * (retardar_entero(card_L, itd) + retardar_entero(card_L, itd + 1))
    cruz_R_a_L = 0.5 * (retardar_entero(card_R, itd) + retardar_entero(card_R, itd + 1))

    # Clave espectral de elevación (pabellón): énfasis suave en frecuencias altas de Z
    z_hi = Zf - retardar_entero(Zf, 3)

    L_f = 0.86 * card_L + 0.16 * cruz_R_a_L + 0.14 * z_hi
    R_f = 0.86 * card_R + 0.16 * cruz_L_a_R + 0.14 * retardar_entero(z_hi, 1)

    if escala_fija is None:
        pico = max(np.max(np.abs(L_f)), np.max(np.abs(R_f)), 1.0)
        escala_fija = min(1.0, (MAX_PICO_OBJETIVO * 0.92) / pico)

    L_i = np.rint(L_f * escala_fija).astype(np.int64)
    R_i = np.rint(R_f * escala_fija).astype(np.int64)
    # Seguridad absoluta contra cualquier pico > MAX_PICO_OBJETIVO
    pico_i = int(max(np.max(np.abs(L_i)), np.max(np.abs(R_i))))
    if pico_i > MAX_PICO_OBJETIVO:
        escala_fija *= (MAX_PICO_OBJETIVO - 16) / pico_i
        L_i = np.rint(L_f * escala_fija).astype(np.int64)
        R_i = np.rint(R_f * escala_fija).astype(np.int64)
    return L_i, R_i, escala_fija


def estadisticas_wav(path: Path, nombres_canales: list[str]) -> dict:
    arr, rate = leer_wav_pcm16(path)
    blob = path.read_bytes()
    picos = [int(np.max(np.abs(arr[:, c]))) for c in range(arr.shape[1])]
    picos_dbfs = [round(dbfs(p), 4) for p in picos]
    rms_dbfs = [round(dbfs(np.sqrt(np.mean(arr[:, c].astype(np.float64) ** 2))), 4) for c in range(arr.shape[1])]
    info = {
        "archivo": str(path.relative_to(RAIZ)).replace("\\", "/"),
        "bytes": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest(),
        "rate_hz": rate,
        "bits": 16,
        "canales": int(arr.shape[1]),
        "nombres_canales": nombres_canales,
        "tramas": int(arr.shape[0]),
        "duracion_s": round(arr.shape[0] / rate, 6),
        "pico_entero_por_canal": picos,
        "pico_dbfs_por_canal": picos_dbfs,
        "pico_max_dbfs": round(max(picos_dbfs), 4),
        "cumple_menos_1_dbfs": bool(max(picos) <= LIMITE_MINUS_1_DBFS),
        "rms_dbfs_por_canal": rms_dbfs,
    }
    if arr.shape[1] == 2:
        L = arr[:, 0].astype(np.float64)
        R = arr[:, 1].astype(np.float64)
        rms_L = float(np.sqrt(np.mean(L ** 2)))
        rms_R = float(np.sqrt(np.mean(R ** 2)))
        info["ild_L_menos_R_db"] = round(20.0 * math.log10(max(rms_L, 1e-12) / max(rms_R, 1e-12)), 4)
        info["correlacion_LR"] = round(float(np.corrcoef(L, R)[0, 1]), 6)
        M = 0.5 * (L + R)
        S = 0.5 * (L - R)
        info["mid_rms_dbfs"] = round(dbfs(np.sqrt(np.mean(M ** 2))), 4)
        info["side_rms_dbfs"] = round(dbfs(np.sqrt(np.mean(S ** 2))), 4)
    return info


def main() -> None:
    raw = ORIGINAL_PCM.read_bytes()
    orig = np.frombuffer(raw, dtype="<i2").reshape(-1, 2).astype(np.float64)
    L_orig, R_orig = orig[:, 0], orig[:, 1]

    # 1. Construir campo FOA de 4 canales (W, X, Y, Z)
    W, X, Y, Z = construir_campo_foa(L_orig, R_orig)
    foa_path = SALIDA_DIR / "campo_foa_4d.wav"
    foa_blob = escribir_wav_pcm16(foa_path, np.stack([W, X, Y, Z], axis=1))

    # 2. Separación reversible en capa base estéreo + ficha espacial mínima
    L_base, R_base, F0, F1 = codificar_lifting_4d(W, X, Y, Z)
    est_path = SALIDA_DIR / "estereo_normal_4d.wav"
    ficha_path = SALIDA_DIR / "ficha_espacial.wav"
    escribir_wav_pcm16(est_path, np.stack([L_base, R_base], axis=1))
    escribir_wav_pcm16(ficha_path, np.stack([F0, F1], axis=1))

    # 3. Reconstruir desde disco (estereo_normal_4d.wav + ficha_espacial.wav) y verificar 0 errores
    est_disk, _ = leer_wav_pcm16(est_path)
    ficha_disk, _ = leer_wav_pcm16(ficha_path)
    W_rec, X_rec, Y_rec, Z_rec = decodificar_lifting_4d(
        est_disk[:, 0], est_disk[:, 1], ficha_disk[:, 0], ficha_disk[:, 1]
    )
    errores_muestras = int(
        np.count_nonzero(W_rec != W)
        + np.count_nonzero(X_rec != X)
        + np.count_nonzero(Y_rec != Y)
        + np.count_nonzero(Z_rec != Z)
    )
    rec_arr = np.ascontiguousarray(np.stack([W_rec, X_rec, Y_rec, Z_rec], axis=1), dtype="<i2")
    rec_header = foa_blob[:44]
    rec_blob = rec_header + rec_arr.tobytes()
    sha_foa = hashlib.sha256(foa_blob).hexdigest()
    sha_rec = hashlib.sha256(rec_blob).hexdigest()
    assert errores_muestras == 0 and sha_foa == sha_rec, "La reconstrucción D3 no fue exacta"

    # 4. Render D2 binaural fijo (0°, 0°) y render rotado 3D (+90° yaw, +30° pitch) desde campo reconstruido
    L_bin0, R_bin0, escala_bin = render_binaural_desde_foa(W_rec, X_rec, Y_rec, Z_rec)
    W_rot, X_rot, Y_rot, Z_rot = rotar_foa_so3(W_rec, X_rec, Y_rec, Z_rec, yaw_deg=90.0, pitch_deg=30.0)
    L_rot, R_rot, _ = render_binaural_desde_foa(W_rot, X_rot, Y_rot, Z_rot, escala_fija=escala_bin)

    # También medimos el efecto aislado del canal Z (elevación) en la rotación +30° cabeceo
    W_rot_noZ, X_rot_noZ, Y_rot_noZ, Z_rot_noZ = rotar_foa_so3(
        W_rec, X_rec, Y_rec, np.zeros_like(Z_rec), yaw_deg=90.0, pitch_deg=30.0
    )
    L_rot_noZ, R_rot_noZ, _ = render_binaural_desde_foa(
        W_rot_noZ, X_rot_noZ, Y_rot_noZ, Z_rot_noZ, escala_fija=escala_bin
    )
    diff_Z_rms_dbfs = dbfs(np.sqrt(np.mean(
        0.5 * ((L_rot - L_rot_noZ).astype(np.float64) ** 2 + (R_rot - R_rot_noZ).astype(np.float64) ** 2)
    )))

    bin0_path = SALIDA_DIR / "binaural_3dt_d2.wav"
    rot_path = SALIDA_DIR / "render_rotado_90deg.wav"
    escribir_wav_pcm16(bin0_path, np.stack([L_bin0, R_bin0], axis=1))
    escribir_wav_pcm16(rot_path, np.stack([L_rot, R_rot], axis=1))

    # 5. Mediciones cuantitativas detalladas
    stats_foa = estadisticas_wav(foa_path, ["W", "X", "Y", "Z"])
    stats_est = estadisticas_wav(est_path, ["L", "R"])
    stats_ficha = estadisticas_wav(ficha_path, ["X", "Z"])
    stats_bin0 = estadisticas_wav(bin0_path, ["L_binaural_0deg", "R_binaural_0deg"])
    stats_rot = estadisticas_wav(rot_path, ["L_rot_yaw90_pitch30", "R_rot_yaw90_pitch30"])

    # Fidelidad de estereo_normal_4d frente al original.pcm (correlación por canal)
    corr_est_orig_L = round(float(np.corrcoef(L_base.astype(np.float64), L_orig)[0, 1]), 6)
    corr_est_orig_R = round(float(np.corrcoef(R_base.astype(np.float64), R_orig)[0, 1]), 6)

    # Evolución temporal de la energía espacial (4 ventanas de 3.75 s) demostrando el carácter +t (4D)
    evolucion_4d = []
    vent = len(W) // 4
    for i in range(4):
        sl = slice(i * vent, (i + 1) * vent)
        eW = float(np.mean(W[sl].astype(np.float64) ** 2))
        eX = float(np.mean(X[sl].astype(np.float64) ** 2))
        eY = float(np.mean(Y[sl].astype(np.float64) ** 2))
        eZ = float(np.mean(Z[sl].astype(np.float64) ** 2))
        # Vector intensidad acústica promedio (I_x = <W*X>, I_y = <W*Y>, I_z = <W*Z>)
        Ix = float(np.mean(W[sl].astype(np.float64) * X[sl].astype(np.float64)))
        Iy = float(np.mean(W[sl].astype(np.float64) * Y[sl].astype(np.float64)))
        Iz = float(np.mean(W[sl].astype(np.float64) * Z[sl].astype(np.float64)))
        az_dom = math.degrees(math.atan2(Iy, Ix))
        el_dom = math.degrees(math.atan2(Iz, math.hypot(Ix, Iy)))
        evolucion_4d.append({
            "tramo_s": f"{i*3.75:.2f}-{(i+1)*3.75:.2f}",
            "ratio_energia_X_sobre_W": round(eX / eW, 4),
            "ratio_energia_Y_sobre_W": round(eY / eW, 4),
            "ratio_energia_Z_sobre_W": round(eZ / eW, 4),
            "acimut_dominante_deg": round(az_dom, 2),
            "elevacion_dominante_deg": round(el_dom, 2),
        })

    # Comprobación de que sin ficha (poniendo X=0, Z=0) la reconstrucción del campo 4D falla gravemente
    W_sin, X_sin, Y_sin, Z_sin = decodificar_lifting_4d(
        L_base, R_base, np.zeros_like(F0), np.zeros_like(F1)
    )
    err_sin_ficha_rms_dbfs = dbfs(np.sqrt(np.mean(
        0.25 * (
            (W_sin - W).astype(np.float64) ** 2
            + (X_sin - X).astype(np.float64) ** 2
            + (Y_sin - Y).astype(np.float64) ** 2
            + (Z_sin - Z).astype(np.float64) ** 2
        )
    )))
    muestras_erroneas_sin_ficha = int(
        np.count_nonzero(W_sin != W) + np.count_nonzero(X_sin != X)
        + np.count_nonzero(Y_sin != Y) + np.count_nonzero(Z_sin != Z)
    )

    resumen = {
        "limite_pico_menos_1_dbfs_entero": LIMITE_MINUS_1_DBFS,
        "archivos": {
            "campo_foa_4d": stats_foa,
            "estereo_normal_4d": stats_est,
            "ficha_espacial": stats_ficha,
            "binaural_3dt_d2": stats_bin0,
            "render_rotado_90deg": stats_rot,
        },
        "reconstruccion_D3_exacta": {
            "muestras_totales_4ch": int(4 * len(W)),
            "errores_de_muestra": errores_muestras,
            "sha256_campo_foa_4d": sha_foa,
            "sha256_reconstruido": sha_rec,
            "identico_bit_a_bit": bool(errores_muestras == 0 and sha_foa == sha_rec),
        },
        "reconstruccion_sin_ficha_control_negativo": {
            "muestras_erroneas": muestras_erroneas_sin_ficha,
            "error_rms_dbfs": round(err_sin_ficha_rms_dbfs, 4),
        },
        "compatibilidad_estereo": {
            "correlacion_L_con_original": corr_est_orig_L,
            "correlacion_R_con_original": corr_est_orig_R,
        },
        "rotacion_3d_medida": {
            "ild_binaural_0deg_db": stats_bin0["ild_L_menos_R_db"],
            "ild_rotado_yaw90_pitch30_db": stats_rot["ild_L_menos_R_db"],
            "desplazamiento_ild_db": round(stats_rot["ild_L_menos_R_db"] - stats_bin0["ild_L_menos_R_db"], 4),
            "correlacion_LR_0deg": stats_bin0["correlacion_LR"],
            "correlacion_LR_rotado": stats_rot["correlacion_LR"],
            "diferencia_rms_contribucion_Z_en_rotacion_dbfs": round(diff_Z_rms_dbfs, 4),
        },
        "evolucion_temporal_4d": evolucion_4d,
        "todos_cumplen_menos_1_dbfs": all(
            s["cumple_menos_1_dbfs"]
            for s in (stats_foa, stats_est, stats_ficha, stats_bin0, stats_rot)
        ),
    }

    (SALIDA_DIR / "medidas_prototipo.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
