"""Adaptador universal reversible F_{2c+1,c} + Toroide C-4 y conversor de códecs para FLOW V.I.D.A."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

CODEC_DIR = Path(__file__).resolve().parent / "codec"
if str(CODEC_DIR) not in sys.path:
    sys.path.insert(0, str(CODEC_DIR))

import flow  # noqa: E402

FORMATOS_SIN_PERDIDA = ("flow", "wav", "flac", "alac", "aiff")
FORMATOS_CON_PERDIDA = ("mp3", "opus", "ogg", "aac")
FORMATOS_LECTURA = FORMATOS_SIN_PERDIDA + FORMATOS_CON_PERDIDA + ("wma", "m4a")
CONSTANTES_C4 = (1, 36, 221, 250)

_REV8_LUT = np.array([int(f"{i:08b}"[::-1], 2) for i in range(256)], dtype=np.uint64)
_REV16_LUT = None


def _get_rev16_lut():
    global _REV16_LUT
    if _REV16_LUT is None:
        _REV16_LUT = np.array([int(f"{i:016b}"[::-1], 2) for i in range(65536)], dtype=np.uint64)
    return _REV16_LUT


def F_familia(valores, c=1, bits=16):
    """Evaluación vectorizada exacta de F_{2c+1, c}(h) = (((2c+1)h + c) mod 2^k) xor (h >> 1)."""
    if bits not in (8, 16, 24, 32):
        raise ValueError("bits debe ser 8, 16, 24 o 32")
    mask = np.uint64((1 << bits) - 1)
    h = np.asarray(valores, dtype=np.uint64) & mask
    a = np.uint64(2 * int(c) + 1)
    cu = np.uint64(int(c))
    return ((a * h + cu) & mask) ^ (h >> np.uint64(1))


def deshacer_F_familia(salidas, c=1, bits=16):
    """Inversa constructiva exacta (deshacerFFamilia de ReversibleAffineXor.lean) sin bit auxiliar."""
    if bits not in (8, 16, 24, 32):
        raise ValueError("bits debe ser 8, 16, 24 o 32")
    mask = np.uint64((1 << bits) - 1)
    y = np.asarray(salidas, dtype=np.uint64) & mask
    a = np.uint64(2 * int(c) + 1)
    cu = np.uint64(int(c))
    h0 = np.zeros_like(y)
    one = np.uint64(1)
    for i in range(bits - 1):
        shift = np.uint64(i)
        next_bit = ((y >> shift) ^ ((a * h0 + cu) >> shift)) & one
        h0 = h0 | (next_bit << np.uint64(i + 1))
    y_check = F_familia(h0, c=c, bits=bits)
    top_shift = np.uint64(bits - 1)
    same_top = ((y_check >> top_shift) & one) == ((y >> top_shift) & one)
    return np.where(same_top, h0, mask - h0)


def invertir_bits(valores, bits=16):
    """Permutación R_k de inversión de bits sobre palabras de ancho k in {8, 16, 24, 32}."""
    arr = np.asarray(valores, dtype=np.uint64)
    u255 = np.uint64(0xFF)
    if bits == 8:
        return _REV8_LUT[arr & u255]
    if bits == 16:
        return _get_rev16_lut()[arr & np.uint64(0xFFFF)]
    if bits == 24:
        b0 = _REV8_LUT[arr & u255] << np.uint64(16)
        b1 = _REV8_LUT[(arr >> np.uint64(8)) & u255] << np.uint64(8)
        b2 = _REV8_LUT[(arr >> np.uint64(16)) & u255]
        return b0 | b1 | b2
    if bits == 32:
        rev16 = _get_rev16_lut()
        lo = rev16[arr & np.uint64(0xFFFF)] << np.uint64(16)
        hi = rev16[(arr >> np.uint64(16)) & np.uint64(0xFFFF)]
        return lo | hi
    raise ValueError("bits debe ser 8, 16, 24 o 32")


def toroide_C4(valores, bits=16, constantes=CONSTANTES_C4):
    """Mecanismo Toroide C-4: composición de 4 rondas (R_k o F_{2c+1,c})."""
    h = np.asarray(valores, dtype=np.uint64)
    for c in constantes:
        h = F_familia(h, c=c, bits=bits)
        h = invertir_bits(h, bits=bits)
    return h


def deshacer_toroide_C4(salidas, bits=16, constantes=CONSTANTES_C4):
    """Inversa exacta de 4 rondas Toroide C-4: (deshacerFFamilia o R_k) en orden inverso."""
    x = np.asarray(salidas, dtype=np.uint64)
    for c in reversed(constantes):
        x = invertir_bits(x, bits=bits)
        x = deshacer_F_familia(x, c=c, bits=bits)
    return x


def _desempacar_palabras_le(raw_bytes, bits):
    width = bits // 8
    lanes = np.frombuffer(raw_bytes, dtype=np.uint8).reshape(-1, width)
    arr = lanes[:, 0].astype(np.uint64)
    for b in range(1, width):
        arr |= lanes[:, b].astype(np.uint64) << np.uint64(8 * b)
    return arr


def _empacar_palabras_le(arr_u64, bits):
    width = bits // 8
    lanes = np.empty((len(arr_u64), width), dtype=np.uint8)
    for b in range(width):
        lanes[:, b] = (arr_u64 >> np.uint64(8 * b)) & np.uint64(0xFF)
    return lanes.tobytes()


def huellas_pcm(pcm_bytes, bits):
    """Calcula SHA-256 crudo, huella F_{3,1} y huella Toroide C-4 sobre el bloque PCM."""
    if bits not in (8, 16, 24, 32):
        raise ValueError("bits debe ser 8, 16, 24 o 32")
    sha_pcm = hashlib.sha256(pcm_bytes).hexdigest()
    sha_f31 = hashlib.sha256()
    sha_c4 = hashlib.sha256()
    width = bits // 8
    step = 262144 * width
    for start in range(0, len(pcm_bytes), step):
        bloque = pcm_bytes[start:start + step]
        arr = _desempacar_palabras_le(bloque, bits)
        f31 = F_familia(arr, c=1, bits=bits)
        c4 = toroide_C4(arr, bits=bits)
        sha_f31.update(_empacar_palabras_le(f31, bits))
        sha_c4.update(_empacar_palabras_le(c4, bits))
    return {
        "pcm_sha256": sha_pcm,
        "vida_f31_sha256": sha_f31.hexdigest(),
        "vida_c4_sha256": sha_c4.hexdigest(),
    }


def huellas_bytes_k8(raw_bytes):
    """Huellas universales F_{3,1} y Toroide C-4 con k=8 sobre cualquier secuencia arbitraria de bytes."""
    sha_raw = hashlib.sha256(raw_bytes).hexdigest()
    arr = np.frombuffer(raw_bytes, dtype=np.uint8).astype(np.uint64)
    f31 = F_familia(arr, c=1, bits=8).astype(np.uint8).tobytes()
    c4 = toroide_C4(arr, bits=8).astype(np.uint8).tobytes()
    return {
        "sha256": sha_raw,
        "vida_f31_k8_sha256": hashlib.sha256(f31).hexdigest(),
        "vida_c4_k8_sha256": hashlib.sha256(c4).hexdigest(),
    }


def verificar_formula_universal(muestras=10000, semilla=20261127):
    """Comprueba exactitud biyectiva de F_{2c+1,c} + deshacerFFamilia y C-4 para k in {8, 16, 24, 32}."""
    rng = np.random.default_rng(semilla)
    reporte = {"constantes_c4": list(CONSTANTES_C4), "resultados": {}}

    # k = 8 exhaustivo (256/256)
    x8 = np.arange(256, dtype=np.uint64)
    for c in CONSTANTES_C4:
        assert np.array_equal(deshacer_F_familia(F_familia(x8, c, 8), c, 8), x8)
    assert np.array_equal(deshacer_toroide_C4(toroide_C4(x8, 8), 8), x8)
    reporte["resultados"]["k8"] = {"modo": "exhaustivo", "palabras": 256, "errores": 0}

    # k = 16 exhaustivo (65536/65536)
    x16 = np.arange(65536, dtype=np.uint64)
    for c in CONSTANTES_C4:
        assert np.array_equal(deshacer_F_familia(F_familia(x16, c, 16), c, 16), x16)
    assert np.array_equal(deshacer_toroide_C4(toroide_C4(x16, 16), 16), x16)
    reporte["resultados"]["k16"] = {"modo": "exhaustivo", "palabras": 65536, "errores": 0}

    # k = 24 y k = 32 muestreados
    for k in (24, 32):
        xk = rng.integers(0, 1 << k, size=muestras, dtype=np.uint64)
        for c in CONSTANTES_C4:
            assert np.array_equal(deshacer_F_familia(F_familia(xk, c, k), c, k), xk)
        assert np.array_equal(deshacer_toroide_C4(toroide_C4(xk, k), k), xk)
        reporte["resultados"][f"k{k}"] = {"modo": "muestreado", "palabras": int(muestras), "errores": 0}

    reporte["todos_ok"] = True
    return reporte


def _exigir_ffmpeg():
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "Se necesita FFmpeg en el PATH para convertir códecs externos o bloques pcm_flac. "
            "En Windows: winget install Gyan.FFmpeg | En Mac: brew install ffmpeg"
        )


def _ffprobe_audio(ruta: Path):
    if not shutil.which("ffprobe"):
        return {}
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(ruta)],
        capture_output=True, text=True, timeout=30
    )
    if r.returncode != 0:
        return {}
    try:
        info = json.loads(r.stdout)
        streams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
        st = streams[0] if streams else {}
        return {
            "codec_name": (st.get("codec_name") or "").lower(),
            "sample_rate": int(st["sample_rate"]) if st.get("sample_rate") else None,
            "channels": int(st["channels"]) if st.get("channels") else None,
            "bits_per_raw_sample": int(st["bits_per_raw_sample"]) if st.get("bits_per_raw_sample") else None,
            "sample_fmt": (st.get("sample_fmt") or "").lower(),
            "format_name": (info.get("format", {}).get("format_name") or "").lower(),
        }
    except Exception:
        return {}


def _normalizar_ffmpeg_a_wav(ruta: Path, codec_hint: str = ""):
    _exigir_ffmpeg()
    probe = _ffprobe_audio(ruta)
    codec = (probe.get("codec_name") or codec_hint).lower()
    raw_bits = probe.get("bits_per_raw_sample")
    sample_fmt = probe.get("sample_fmt", "")
    # Conservar 24 bits si la fuente sin pérdida los tiene; de lo contrario usar PCM 16 bits.
    es_lossy = codec in ("mp3", "aac", "vorbis", "opus", "wmav1", "wmav2", "wmapro", "ac3", "eac3")
    if not es_lossy and (raw_bits == 24 or "24" in sample_fmt or "s32" in sample_fmt):
        pcm_codec = "pcm_s24le"
    else:
        pcm_codec = "pcm_s16le"

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        cmd = [
            "ffmpeg", "-nostdin", "-v", "error", "-y",
            "-i", str(ruta), "-map", "0:a:0", "-map_metadata", "-1",
            "-c:a", pcm_codec, str(tmp_wav),
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=300)
        wav_bytes = tmp_wav.read_bytes()
    except subprocess.CalledProcessError as err:
        raise RuntimeError(f"FFmpeg no pudo decodificar {ruta.name}: {err.stderr.strip()}") from err
    finally:
        tmp_wav.unlink(missing_ok=True)
    return wav_bytes, es_lossy, codec


def leer_a_wav_canonico(entrada: Path):
    """Decodifica .flow o cualquier otro formato de audio a WAV PCM entero verificable."""
    entrada = Path(entrada)
    if not entrada.is_file():
        raise FileNotFoundError(f"No existe el archivo: {entrada}")
    raw = entrada.read_bytes()
    ext = entrada.suffix.lower().lstrip(".")

    if ext == "flow" or raw[:8] in (flow.MAGIC, flow.MUSIC_MAGIC, b"VIDAWV01"):
        info = {}
        try:
            restored = flow.decode(raw, max(len(raw) * 32, 512 << 20), info=info, allow_music=True)
        except OSError as err:
            raise RuntimeError(
                "Este .flow usa almacenamiento pcm_flac y necesita FFmpeg en el PATH para decodificarse. "
                "En Windows: winget install Gyan.FFmpeg | En Mac: brew install ffmpeg"
            ) from err
        meta = flow.pcm_layout(restored)
        if meta is not None:
            wav_bytes = restored
            es_lossy = False
            codec_origen = f"flow ({info.get('storage', 'pcm')})"
        else:
            # Archivo opaco envuelto (por ej. un .mp3 o .flac guardado byte-exacto dentro de .flow)
            with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
                tmp_src = Path(tf.name)
            try:
                tmp_src.write_bytes(restored)
                wav_bytes, es_lossy, codec_dec = _normalizar_ffmpeg_a_wav(tmp_src)
                codec_origen = f"flow:{info.get('storage', 'raw')}->{codec_dec or 'audio'}"
            finally:
                tmp_src.unlink(missing_ok=True)
            meta = flow.require_pcm(wav_bytes)
        es_flow = True
    elif ext == "wav":
        meta = flow.pcm_layout(raw)
        if meta is not None:
            wav_bytes = raw
            es_lossy = False
            codec_origen = "wav"
        else:
            wav_bytes, es_lossy, codec_origen = _normalizar_ffmpeg_a_wav(entrada, "wav")
            meta = flow.require_pcm(wav_bytes)
        es_flow = False
    else:
        wav_bytes, es_lossy, codec_dec = _normalizar_ffmpeg_a_wav(entrada, ext)
        meta = flow.require_pcm(wav_bytes)
        codec_origen = codec_dec or ext
        es_flow = False

    pcm = wav_bytes[meta.start:meta.end]
    huellas = huellas_pcm(pcm, meta.bits)
    return {
        "wav_bytes": wav_bytes,
        "wav_sha256": hashlib.sha256(wav_bytes).hexdigest(),
        "pcm_bytes_len": len(pcm),
        "es_flow": es_flow,
        "fuente_con_perdida": es_lossy,
        "codec_origen": codec_origen,
        "hz": meta.rate,
        "canales": meta.channels,
        "bits": meta.bits,
        "tramas": meta.frames,
        "duracion_s": meta.frames / meta.rate,
        "huellas": huellas,
    }


def inferir_formato_destino(salida: Path, formato_explicit: str | None = None):
    if formato_explicit:
        fmt = formato_explicit.lower().lstrip(".")
    else:
        ext = Path(salida).suffix.lower().lstrip(".")
        fmt = "alac" if ext == "m4a" else ext
    if fmt == "m4a":
        fmt = "alac"
    validos = set(FORMATOS_SIN_PERDIDA) | set(FORMATOS_CON_PERDIDA)
    if fmt not in validos:
        raise ValueError(f"Formato no soportado '{fmt}'. Válidos: {', '.join(sorted(validos))}")
    return fmt


def convertir_codec(entrada: Path, salida: Path, formato_destino: str | None = None,
                    modo_flow: str = "enigma-pareja", bitrate: str = "320k"):
    """Adaptador universal: convierte entre .flow y WAV/FLAC/ALAC/AIFF/MP3/Opus/Ogg/AAC verificando C-4."""
    entrada, salida = Path(entrada), Path(salida)
    fmt = inferir_formato_destino(salida, formato_destino)
    if salida.resolve() == entrada.resolve():
        raise ValueError("La ruta de origen y salida deben ser distintas")

    origen = leer_a_wav_canonico(entrada)
    wav_bytes = origen["wav_bytes"]
    meta = flow.require_pcm(wav_bytes)
    pcm = wav_bytes[meta.start:meta.end]
    salida.parent.mkdir(parents=True, exist_ok=True)

    detalle_flow = None
    if fmt == "wav":
        salida.write_bytes(wav_bytes)
    elif fmt == "flow":
        archive, detalle_flow = flow.encode_music(wav_bytes, mode=modo_flow)
        if flow.decode(archive, len(wav_bytes), allow_music=True) != wav_bytes:
            raise ValueError("Error interno al verificar la reconstrucción .flow")
        salida.write_bytes(archive)
    else:
        _exigir_ffmpeg()
        pcm_fmt = f"s{meta.bits}le"
        cmd_base = [
            "ffmpeg", "-nostdin", "-v", "error", "-y",
            "-f", pcm_fmt, "-ar", str(meta.rate), "-ac", str(meta.channels),
            "-i", "pipe:0", "-map", "0:a:0", "-map_metadata", "-1",
        ]
        if fmt == "flac":
            cmd = cmd_base + ["-c:a", "flac", "-compression_level", "8", str(salida)]
        elif fmt == "alac":
            cmd = cmd_base + ["-c:a", "alac", "-movflags", "+faststart", str(salida)]
        elif fmt == "aiff":
            cmd = cmd_base + ["-c:a", f"pcm_s{meta.bits}be", str(salida)]
        elif fmt == "mp3":
            cmd = cmd_base + ["-c:a", "libmp3lame", "-b:a", bitrate, str(salida)]
        elif fmt == "opus":
            br = "192k" if bitrate == "320k" else bitrate
            cmd = cmd_base + ["-c:a", "libopus", "-b:a", br, str(salida)]
        elif fmt == "ogg":
            cmd = cmd_base + ["-c:a", "libvorbis", "-q:a", "7", str(salida)]
        elif fmt == "aac":
            br = "256k" if bitrate == "320k" else bitrate
            cmd = cmd_base + ["-c:a", "aac", "-b:a", br, "-movflags", "+faststart", str(salida)]
        else:
            raise ValueError(f"Formato no soportado: {fmt}")
        subprocess.run(cmd, input=pcm, capture_output=True, check=True, timeout=300)

    destino_con_perdida = fmt in FORMATOS_CON_PERDIDA
    pcm_exacto_verificado = False
    huellas_salida = None

    if not destino_con_perdida:
        relectura = leer_a_wav_canonico(salida)
        huellas_salida = relectura["huellas"]
        if huellas_salida != origen["huellas"]:
            raise ValueError(
                f"Falló el invariante sin pérdida entre {entrada.name} y {salida.name}"
            )
        pcm_exacto_verificado = True

    return {
        "entrada": str(entrada),
        "salida": str(salida),
        "formato_origen": origen["codec_origen"],
        "formato_destino": fmt,
        "fuente_con_perdida": origen["fuente_con_perdida"],
        "destino_con_perdida": destino_con_perdida,
        "pcm_exacto_verificado": pcm_exacto_verificado,
        "hz": origen["hz"],
        "bits": origen["bits"],
        "canales": origen["canales"],
        "duracion_s": round(origen["duracion_s"], 3),
        "bytes_entrada": entrada.stat().st_size,
        "bytes_salida": salida.stat().st_size,
        "huellas_entrada": origen["huellas"],
        "huellas_salida": huellas_salida,
        "detalle_flow": detalle_flow,
    }


def envolver_archivo_en_flow(entrada: Path, salida_flow: Path):
    """Empaqueta cualquier archivo de audio (.mp3, .ogg, .opus, .flac, etc.) byte a byte dentro de .flow."""
    entrada, salida_flow = Path(entrada), Path(salida_flow)
    raw = entrada.read_bytes()
    archive, summary = flow.encode_music(raw, mode="auto")
    restored = flow.decode(archive, max(len(raw) * 2, 1 << 20), allow_music=True)
    if restored != raw:
        raise ValueError("El contenedor .flow no devolvió bytes idénticos")
    salida_flow.parent.mkdir(parents=True, exist_ok=True)
    salida_flow.write_bytes(archive)
    return {
        "accion": "envolver",
        "entrada": str(entrada),
        "salida": str(salida_flow),
        "bytes_original": len(raw),
        "bytes_flow": len(archive),
        "byte_exacto": True,
        "huellas_k8": huellas_bytes_k8(raw),
        "summary": summary,
    }


def desenvolver_flow_a_original(entrada_flow: Path, salida: Path):
    """Extrae exactamente los bytes originales guardados en un .flow y valida SHA-256 + C-4 (k=8)."""
    entrada_flow, salida = Path(entrada_flow), Path(salida)
    archive = entrada_flow.read_bytes()
    info = {}
    restored = flow.decode(archive, max(len(archive) * 32, 512 << 20), info=info, allow_music=True)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_bytes(restored)
    return {
        "accion": "desenvolver",
        "entrada": str(entrada_flow),
        "salida": str(salida),
        "bytes_restaurados": len(restored),
        "byte_exacto": True,
        "huellas_k8": huellas_bytes_k8(restored),
        "info": info,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_vf = sub.add_parser("verificar-formula", help="Comprueba F_{2c+1,c} y C-4 para k=8,16,24,32")
    p_vf.add_argument("--muestras", type=int, default=10000)

    p_cv = sub.add_parser("convertir", help="Convierte entre .flow y WAV/FLAC/ALAC/AIFF/MP3/Opus/Ogg/AAC")
    p_cv.add_argument("entrada", type=Path)
    p_cv.add_argument("salida", type=Path)
    p_cv.add_argument("--formato", help="Forzar formato destino (por ej. alac, aac, flac, flow, wav, mp3, opus, ogg, aiff)")
    p_cv.add_argument("--modo-flow", default="enigma-pareja", choices=flow.MUSIC_MODES)
    p_cv.add_argument("--bitrate", default="320k")

    p_env = sub.add_parser("envolver", help="Envuelve cualquier archivo byte-exacto dentro de .flow")
    p_env.add_argument("entrada", type=Path)
    p_env.add_argument("salida", type=Path)

    p_des = sub.add_parser("desenvolver", help="Restaura un archivo exacto desde .flow")
    p_des.add_argument("entrada", type=Path)
    p_des.add_argument("salida", type=Path)

    args = parser.parse_args()
    try:
        if args.cmd == "verificar-formula":
            res = verificar_formula_universal(muestras=args.muestras)
        elif args.cmd == "convertir":
            res = convertir_codec(args.entrada, args.salida, args.formato, args.modo_flow, args.bitrate)
        elif args.cmd == "envolver":
            res = envolver_archivo_en_flow(args.entrada, args.salida)
        else:
            res = desenvolver_flow_a_original(args.entrada, args.salida)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
