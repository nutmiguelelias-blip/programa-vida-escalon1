"""Motor acústico adaptativo multiplataforma (Windows + macOS) para FLOW V.I.D.A."""
import ctypes
from ctypes import wintypes
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

CODEC_DIR = Path(__file__).resolve().parent / "codec"
if str(CODEC_DIR) not in sys.path:
    sys.path.insert(0, str(CODEC_DIR))

import flow  # noqa: E402
from adaptador_universal import huellas_pcm, leer_a_wav_canonico  # noqa: E402

PERFILES_DISPONIBLES = {
    "auto": "Auto (según tu hardware)",
    "estudio": "Estudio / Bit-Exact (0 DSP)",
    "laptop": "Laptop / Bocina integrada",
    "audifonos": "Audífonos (Crossfeed + AutoEq)",
    "bluetooth": "Bocina Bluetooth portátil",
    "monitor": "Monitor / TV (HDMI / DisplayPort)",
    "mono": "Bocina Mono (seguro de fase)",
    "enhancer": "Enhancer activo (FxSound / Dolby)",
}


def cargar_perfiles_audifonos(ruta=None):
    ruta = Path(ruta) if ruta else Path(__file__).resolve().parent / "perfiles_audifonos.json"
    if not ruta.is_file():
        return {"referencia_hz": 1000, "perfiles": {}}
    return json.loads(ruta.read_text(encoding="utf-8"))


def clasificar_dispositivo(nombre: str, canales: int = 2):
    """Clasifica una salida de audio real en el perfil acústico óptimo."""
    low = (nombre or "").lower()
    if any(k in low for k in ("fxsound", "dolby", "nahimic", "sonar", "voicemeeter", "eqmac", "soundsource", "boom")):
        return "enhancer", "Procesador de audio del sistema detectado: se evita doble ecualización y se protegen picos."
    if any(k in low for k in (
        "focusrite", "scarlett", "motu", "rme", "apollo", "dac", "fiio", "topping",
        "schiit", "steinberg", "audient", "presonus", "interface", "asio", "studio"
    )):
        return "estudio", "Interfaz o DAC de estudio detectado: salida 100 % bit-exacta sin alterar el máster."
    if any(k in low for k in (
        "headphone", "auricular", "audifono", "audífono", "airpods", "buds", "wh-1000",
        "wf-1000", "sennheiser", "bose qc", "beats", "headset", "earpods", "k371",
        "hd 650", "hd 800", "m50x", "k702", "focal", "mdr-7506"
    )):
        return "audifonos", "Audífonos detectados: crossfeed binaural suave para escena natural sin fatiga."
    if any(k in low for k in (
        "bluetooth", "jbl", "soundlink", "marshall", "soundcore", "anker",
        "sony srs", "ue boom", "megaboom", "portable"
    )):
        return "bluetooth", "Bocina Bluetooth detectada: protección sub-grave y techo anti-clipping para SBC/AAC."
    if canales == 1 or "mono" in low:
        return "mono", "Salida monoaural detectada: suma L+R segura en fase con control de saturación."
    if any(k in low for k in (
        "hdmi", "display", "nvidia high definition", "intel(r) para pantallas",
        "intel(r) display", "hp v", "lg ", "dell", "samsung", "benq", "tv", "displayport"
    )):
        return "monitor", "Audio de monitor o pantalla detectado: refuerzo de medios-graves y claridad vocal."
    if any(k in low for k in (
        "realtek", "altavoces", "speakers", "macbook", "built-in", "internal",
        "conexant", "synaptics", "cirrus", "laptop", "high definition audio"
    )):
        return "laptop", "Bocinas integradas detectadas: realce psicoacústico de cuerpo, claridad y nivelación."
    return "laptop", "Salida estéreo estándar: perfil adaptativo equilibrado con limitador suave."


def _frecuencias_winmm(dw_formats):
    soportadas = []
    if dw_formats & 0xF:
        soportadas.append(11025)
    if dw_formats & 0xF0:
        soportadas.append(22050)
    if dw_formats & 0xF00:
        soportadas.append(44100)
    if dw_formats & 0xF000:
        soportadas.append(48000)
    if dw_formats & 0xF0000:
        soportadas.append(96000)
    return soportadas or [44100, 48000]


def _detectar_windows():
    winmm = ctypes.windll.winmm

    class WAVEOUTCAPSW(ctypes.Structure):
        _fields_ = [
            ("wMid", wintypes.WORD),
            ("wPid", wintypes.WORD),
            ("vDriverVersion", wintypes.UINT),
            ("szPname", wintypes.WCHAR * 32),
            ("dwFormats", wintypes.DWORD),
            ("wChannels", wintypes.WORD),
            ("wReserved1", wintypes.WORD),
            ("dwSupport", wintypes.DWORD),
        ]

    # Recuperar nombres completos sin truncamiento de 31 caracteres via AudioEndpoint
    nombres_largos = []
    try:
        ps = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-PnpDevice -Class AudioEndpoint -Status OK | Select-Object -ExpandProperty FriendlyName | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=6
        )
        if ps.returncode == 0 and ps.stdout.strip():
            parsed = json.loads(ps.stdout.strip())
            if isinstance(parsed, str):
                nombres_largos = [parsed]
            elif isinstance(parsed, list):
                nombres_largos = [str(x) for x in parsed]
    except Exception:
        pass

    num = int(winmm.waveOutGetNumDevs())
    dispositivos = []
    for idx in range(num):
        caps = WAVEOUTCAPSW()
        if winmm.waveOutGetDevCapsW(idx, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
            corto = caps.szPname.strip()
            completo = corto
            for largo in nombres_largos:
                if largo.startswith(corto) or corto[:20].lower() in largo.lower():
                    completo = largo
                    break
            ch = int(caps.wChannels) if caps.wChannels in (1, 2, 4, 6, 8) else 2
            soportadas = _frecuencias_winmm(int(caps.dwFormats))
            dispositivos.append({
                "indice": idx,
                "nombre": completo,
                "nombre_winmm": corto,
                "canales": ch,
                "hz_max": max(soportadas),
                "activo": idx == 0,
            })

    activo = dispositivos[0] if dispositivos else {"indice": -1, "nombre": "Audio Windows genérico", "canales": 2, "hz_max": 48000, "activo": True}
    perfil, motivo = clasificar_dispositivo(activo["nombre"], activo["canales"])
    return {
        "so": "Windows",
        "dispositivo_activo": activo,
        "dispositivos": dispositivos,
        "perfil_recomendado": perfil,
        "motivo_recomendacion": motivo,
    }


def _detectar_macos():
    dispositivos = []
    activo = None
    try:
        r = subprocess.run(["system_profiler", "SPAudioDataType", "-json"], capture_output=True, text=True, timeout=6)
        if r.returncode == 0 and r.stdout.strip():
            data = json.loads(r.stdout)
            for root in data.get("SPAudioDataType", []):
                for item in root.get("_items", []):
                    out_ch = item.get("coreaudio_device_output")
                    if not out_ch:
                        continue
                    nombre = item.get("_name", "CoreAudio Output")
                    ch = int(out_ch)
                    hz = int(float(item.get("coreaudio_device_srate", 48000)))
                    es_def = item.get("coreaudio_default_audio_output_device") == "spaudio_yes"
                    entry = {"indice": len(dispositivos), "nombre": nombre, "canales": ch, "hz_max": hz, "activo": es_def}
                    dispositivos.append(entry)
                    if es_def:
                        activo = entry
    except Exception:
        pass
    if activo is None:
        activo = dispositivos[0] if dispositivos else {"indice": 0, "nombre": "CoreAudio Default", "canales": 2, "hz_max": 48000, "activo": True}
    perfil, motivo = clasificar_dispositivo(activo["nombre"], activo["canales"])
    return {
        "so": "macOS",
        "dispositivo_activo": activo,
        "dispositivos": dispositivos or [activo],
        "perfil_recomendado": perfil,
        "motivo_recomendacion": motivo,
    }


def detectar_hardware_audio():
    """Detecta la salida de audio activa y recomienda el perfil adaptativo óptimo."""
    if sys.platform == "win32":
        return _detectar_windows()
    if sys.platform == "darwin":
        return _detectar_macos()
    activo = {"indice": 0, "nombre": "Salida estéreo estándar", "canales": 2, "hz_max": 48000, "activo": True}
    perfil, motivo = clasificar_dispositivo(activo["nombre"], 2)
    return {
        "so": sys.platform,
        "dispositivo_activo": activo,
        "dispositivos": [activo],
        "perfil_recomendado": perfil,
        "motivo_recomendacion": motivo,
    }


def _wav_a_float(wav_bytes: bytes):
    meta = flow.require_pcm(wav_bytes)
    pcm = wav_bytes[meta.start:meta.end]
    if meta.bits == 8:
        arr = (np.frombuffer(pcm, dtype=np.uint8).astype(np.float64) - 128.0) / 128.0
    elif meta.bits == 16:
        arr = np.frombuffer(pcm, dtype="<i2").astype(np.float64) / 32768.0
    elif meta.bits == 24:
        lanes = np.frombuffer(pcm, dtype=np.uint8).reshape(-1, 3)
        raw = (lanes[:, 0].astype(np.int32)
               | (lanes[:, 1].astype(np.int32) << 8)
               | (lanes[:, 2].astype(np.int32) << 16))
        raw = (raw ^ 0x800000) - 0x800000
        arr = raw.astype(np.float64) / 8388608.0
    elif meta.bits == 32:
        arr = np.frombuffer(pcm, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError(f"Profundidad PCM no soportada: {meta.bits}")
    return arr.reshape(meta.frames, meta.channels), meta


def _float_a_wav16(sig: np.ndarray, rate: int):
    sig = np.nan_to_num(sig, nan=0.0, posinf=0.912, neginf=-0.912)
    pcm16 = np.clip(np.rint(sig * 32767.0), -32767, 32767).astype("<i2")
    return flow.wrap_pcm(pcm16.tobytes(), "s16le", rate, sig.shape[1])


def _metricas_db(sig: np.ndarray):
    rms = float(np.sqrt(np.mean(sig * sig) + 1e-18))
    pico = float(np.max(np.abs(sig)) + 1e-18)
    return round(20.0 * math.log10(rms), 2), round(20.0 * math.log10(pico), 2)


def _curva_eq_perfil(freqs: np.ndarray, perfil: str, auricular_ficha: dict | None):
    f_safe = np.maximum(freqs, 10.0)
    logf = np.log2(f_safe)

    if perfil == "laptop":
        pts_f = [20, 45, 75, 95, 160, 240, 500, 1200, 3200, 8000, 16000, 24000]
        pts_g = [-22.0, -10.5, -5.0, -2.5, +2.4, +1.8, 0.0, 0.0, +1.6, +0.9, +0.4, 0.0]
    elif perfil == "monitor":
        pts_f = [20, 55, 85, 105, 190, 280, 600, 1400, 3000, 7500, 18000, 24000]
        pts_g = [-22.0, -10.0, -4.5, -2.2, +2.8, +1.8, 0.0, 0.0, +1.5, +0.6, 0.0, 0.0]
    elif perfil == "bluetooth":
        pts_f = [20, 40, 65, 105, 180, 500, 1500, 4000, 10000, 24000]
        pts_g = [-16.0, -6.5, -2.2, +1.8, +0.8, 0.0, 0.0, +1.1, +0.5, 0.0]
    elif perfil == "mono":
        pts_f = [20, 50, 85, 140, 450, 1200, 2600, 8000, 24000]
        pts_g = [-20.0, -8.0, -2.5, +1.2, 0.0, 0.0, +1.6, +0.5, 0.0]
    else:
        pts_f = [20, 24000]
        pts_g = [0.0, 0.0]

    db_curve = np.interp(logf, np.log2(pts_f), pts_g)

    if auricular_ficha and "bandas_db" in auricular_ficha:
        bandas = auricular_ficha["bandas_db"]
        ae_f = [20.0, 60.0, 250.0, 1000.0, 3000.0, 6000.0, 16000.0]
        v60 = float(np.clip(-0.42 * bandas["60_hz"], -4.2, 4.2))
        v250 = float(np.clip(-0.42 * bandas["250_hz"], -4.2, 4.2))
        v1k = float(np.clip(-0.42 * bandas["1000_hz"], -4.2, 4.2))
        v3k = float(np.clip(-0.42 * bandas["3000_hz"], -4.2, 4.2))
        v6k = float(np.clip(-0.42 * bandas["6000_hz"], -4.2, 4.2))
        ae_g = [v60 * 0.6, v60, v250, v1k, v3k, v6k, v6k * 0.4]
        db_curve = db_curve + np.interp(logf, np.log2(ae_f), ae_g)

    db_curve = np.where(freqs < 1.0, 0.0, db_curve)
    return np.power(10.0, db_curve / 20.0)


def _siguiente_suave(n: int) -> int:
    """Devuelve el menor entero 5-suave (2^a * 3^b * 5^c >= n) para FFT instantánea."""
    if n <= 1:
        return 1
    mejor = 1 << n.bit_length()
    p2 = 1
    while p2 < mejor:
        p3 = p2
        while p3 < mejor:
            p5 = p3
            while p5 < n:
                p5 *= 5
            if p5 < mejor:
                mejor = p5
            p3 *= 3
        p2 *= 2
    return mejor


def _aplicar_crossfeed_y_eq(sig: np.ndarray, rate: int, perfil: str, auricular_ficha: dict | None):
    n = sig.shape[0]
    n_fft = _siguiente_suave(n)
    sig32 = sig.astype(np.float32, copy=False)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / rate)
    gain = _curva_eq_perfil(freqs, perfil, auricular_ficha).astype(np.float32)

    specs = [np.fft.rfft(sig32[:, ch], n=n_fft) for ch in range(sig32.shape[1])]

    # Calidez armónica sutil en 55-120 Hz para bocinas pequeñas (laptop / monitor)
    arm_extra = None
    if perfil in ("laptop", "monitor"):
        bp = np.where((freqs >= 55.0) & (freqs <= 120.0), 1.0, 0.0).astype(np.float32)
        hi_bp = np.where((freqs >= 110.0) & (freqs <= 320.0), 1.0, 0.0).astype(np.float32)
        arm_extra = []
        for sp in specs:
            sub = np.fft.irfft(sp * bp, n=n_fft)[:n]
            harm = np.tanh(sub * 3.0) * 0.045 - sub * 0.045
            arm_extra.append(np.fft.rfft(harm, n=n_fft) * hi_bp)

    if perfil == "audifonos" and sig32.shape[1] == 2:
        # Crossfeed binaural de Bauer: retardo 0.28 ms, pasa-bajos <= 700 Hz a -11 dB
        delay_s = 0.00028
        xf_lpf = (1.0 / np.sqrt(1.0 + (freqs / 700.0) ** 4)) * (10.0 ** (-11.0 / 20.0))
        xf_transfer = (xf_lpf * np.exp(-1j * 2.0 * np.pi * freqs * delay_s)).astype(np.complex64)
        l_spec, r_spec = specs[0], specs[1]
        norm_dc = np.float32(1.0 / (1.0 + 10.0 ** (-11.0 / 20.0)))
        specs[0] = (l_spec + r_spec * xf_transfer) * norm_dc
        specs[1] = (r_spec + l_spec * xf_transfer) * norm_dc

    out = np.empty((n, sig32.shape[1]), dtype=np.float64)
    for ch in range(sig32.shape[1]):
        sp = specs[ch] * gain
        if arm_extra is not None:
            sp = sp + arm_extra[ch]
        out[:, ch] = np.fft.irfft(sp, n=n_fft)[:n]
    return out


def _limitador_suave(sig: np.ndarray, umbral=0.75, techo=0.905):
    """Limitador tanh suave: garantiza pico <= -0.86 dBFS sin recorte duro."""
    abs_x = np.abs(sig)
    over = np.maximum(abs_x - umbral, 0.0)
    span = techo - umbral
    comp = umbral + span * np.tanh(over / span)
    return np.where(abs_x > umbral, np.sign(sig) * comp, sig)


def adaptar_audio_pcm(wav_bytes: bytes, perfil: str = "auto", auricular: str | None = None,
                      ganancia_db: float = 0.0, dispositivo_info: dict | None = None):
    """Adapta el audio en tiempo de reproducción sin modificar nunca el archivo maestro."""
    if perfil not in PERFILES_DISPONIBLES:
        raise ValueError(f"Perfil desconocido '{perfil}'. Opciones: {', '.join(PERFILES_DISPONIBLES)}")

    hw = dispositivo_info if dispositivo_info is not None else detectar_hardware_audio()
    perfil_efectivo = hw["perfil_recomendado"] if perfil == "auto" else perfil

    curvas = cargar_perfiles_audifonos()
    auricular_ficha = None
    if auricular and auricular != "ninguno":
        if auricular not in curvas.get("perfiles", {}):
            raise ValueError(f"Auricular '{auricular}' no encontrado en perfiles_audifonos.json")
        auricular_ficha = curvas["perfiles"][auricular]

    wav_in_sha = huellas_pcm(wav_bytes[flow.require_pcm(wav_bytes).start:flow.require_pcm(wav_bytes).end],
                             flow.require_pcm(wav_bytes).bits)["pcm_sha256"]

    sig, meta = _wav_a_float(wav_bytes)
    rms_antes_db, pico_antes_db = _metricas_db(sig)

    # Bypass 100 % bit-exacto en modo estudio puro
    if perfil_efectivo == "estudio" and auricular_ficha is None and abs(float(ganancia_db)) < 1e-6:
        return {
            "wav_salida": wav_bytes,
            "wav_salida_sha256": __import__("hashlib").sha256(wav_bytes).hexdigest(),
            "bit_exact_bypass": True,
            "perfil_solicitado": perfil,
            "perfil_aplicado": "estudio",
            "auricular_aplicado": None,
            "hardware": hw,
            "rms_antes_db": rms_antes_db,
            "pico_antes_db": pico_antes_db,
            "rms_despues_db": rms_antes_db,
            "pico_despues_db": pico_antes_db,
            "ganancia_aplicada_db": 0.0,
            "hz": meta.rate,
            "bits": meta.bits,
            "canales": meta.channels,
            "pcm_in_sha256": wav_in_sha,
        }

    proc = sig.copy()

    # Plegado monoaural seguro en fase
    if perfil_efectivo == "mono" and proc.shape[1] == 2:
        l, r = proc[:, 0], proc[:, 1]
        corr = float(np.dot(l, r) / (np.linalg.norm(l) * np.linalg.norm(r) + 1e-18))
        mono = 0.5 * (l - r) if corr < -0.35 else 0.5 * (l + r)
        proc = np.column_stack((mono, mono))

    # EQ lineal en fase + Crossfeed + Calidez armónica
    if perfil_efectivo in ("laptop", "monitor", "bluetooth", "mono", "audifonos") or auricular_ficha is not None:
        proc = _aplicar_crossfeed_y_eq(proc, meta.rate, perfil_efectivo, auricular_ficha)

    # Nivelación psicoacústica objetivo según altavoz
    objetivo_rms = {
        "laptop": -14.0,
        "monitor": -14.0,
        "bluetooth": -14.0,
        "mono": -14.0,
        "audifonos": -16.0,
        "enhancer": None,
        "estudio": None,
    }[perfil_efectivo]
    tope_makeup = 10.0 if perfil_efectivo in ("laptop", "monitor", "bluetooth", "mono") else 6.0

    rms_actual_db, _ = _metricas_db(proc)
    makeup_db = 0.0
    if objetivo_rms is not None and rms_actual_db > -60.0 and rms_actual_db < objetivo_rms:
        makeup_db = min(objetivo_rms - rms_actual_db, tope_makeup)

    total_gain_db = makeup_db + float(ganancia_db)
    proc = proc * (10.0 ** (total_gain_db / 20.0))

    # Guardián suave de picos (siempre por debajo de -0.8 dBFS)
    proc = _limitador_suave(proc, umbral=0.74, techo=0.905)
    rms_despues_db, pico_despues_db = _metricas_db(proc)

    wav_out = _float_a_wav16(proc, meta.rate)
    return {
        "wav_salida": wav_out,
        "wav_salida_sha256": __import__("hashlib").sha256(wav_out).hexdigest(),
        "bit_exact_bypass": False,
        "perfil_solicitado": perfil,
        "perfil_aplicado": perfil_efectivo,
        "auricular_aplicado": auricular_ficha["modelo"] if auricular_ficha else None,
        "hardware": hw,
        "rms_antes_db": rms_antes_db,
        "pico_antes_db": pico_antes_db,
        "rms_despues_db": rms_despues_db,
        "pico_despues_db": pico_despues_db,
        "ganancia_aplicada_db": round(total_gain_db, 2),
        "hz": meta.rate,
        "bits": 16,
        "canales": proc.shape[1],
        "pcm_in_sha256": wav_in_sha,
    }


def abrir_y_adaptar(ruta: Path, perfil: str = "auto", auricular: str | None = None,
                    ganancia_db: float = 0.0, dispositivo_info: dict | None = None):
    """Abre .flow o cualquier otro códec, verifica integridad y adapta al hardware."""
    origen = leer_a_wav_canonico(Path(ruta))
    adaptado = adaptar_audio_pcm(
        origen["wav_bytes"],
        perfil=perfil,
        auricular=auricular,
        ganancia_db=ganancia_db,
        dispositivo_info=dispositivo_info,
    )
    adaptado["origen"] = {k: v for k, v in origen.items() if k != "wav_bytes"}
    return adaptado
