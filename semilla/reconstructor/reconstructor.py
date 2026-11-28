"""Reconstructor de audio exacto desde semilla (formato SEM1) con verificación SHA-256
y contabilidad explícita de parámetros, residuos y código genérico declarado aparte.

Aislamiento: al decodificar o verificar, instala un audit hook que bloquea cualquier
lectura dentro de material/audio/, demostrando que la reconstrucción nunca consulta
el archivo original ni su geometría externa.
"""
from __future__ import annotations

from pathlib import Path
import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import semilla_lpc  # noqa: E402
import semilla_param  # noqa: E402
import verbatim_flac  # noqa: E402

MAGIC = b"SEM1"
HEADER = struct.Struct("<4sBIBBIB")  # magic(4), flags(1), hz(4), ch(1), bits(1), frames(4), mode(1) = 16 B
FLAG_EMBED_SHA256 = 0x01

MODE_NATIVO_LPC = 7
MODE_FLAC_COMPACTO = 8
MODE_IDENTIDAD = 9

MODE_LABELS = {
    **semilla_param.MODE_NAMES,
    MODE_NATIVO_LPC: "nativo_lpc_residuo",
    MODE_FLAC_COMPACTO: "flac_compacto",
    MODE_IDENTIDAD: "identidad",
}

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_HOOK_INSTALLED = False


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def instalar_bloqueo_audio() -> None:
    """Impide abrir cualquier archivo dentro de material/audio/ durante la decodificación."""
    global _HOOK_INSTALLED
    if _HOOK_INSTALLED:
        return
    audio_dir = (RAIZ / "material" / "audio").resolve()

    def _hook(evento: str, args: tuple) -> None:
        if evento == "open" and args and isinstance(args[0], (str, bytes)):
            nombre = args[0].decode("utf-8", errors="ignore") if isinstance(args[0], bytes) else args[0]
            try:
                ruta = Path(nombre).resolve()
            except OSError:
                return
            if ruta.is_relative_to(audio_dir):
                raise PermissionError(
                    "Acceso bloqueado: el decodificador no puede leer material/audio/."
                )

    sys.addaudithook(_hook)
    _HOOK_INSTALLED = True


def _decode_flac_pipe(payload: bytes, hz: int, ch: int, bits: int, frames: int) -> bytes:
    if bits != 16 or bytes(payload[:8]) != verbatim_flac.STREAMINFO_HEADER:
        raise ValueError("Flujo FLAC compacto inválido")
    if verbatim_flac._stream_geometry(payload) != (hz, ch, bits, frames):
        raise ValueError("Geometría FLAC incompatible con la cabecera SEM1")
    r = subprocess.run(
        [
            "ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror",
            "-err_detect", "explode", "-f", "flac", "-i", "pipe:0",
            "-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1",
        ],
        input=payload,
        capture_output=True,
        timeout=120,
        creationflags=_NO_WINDOW,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", errors="replace"))
    pcm = r.stdout
    expected_len = frames * ch * (bits // 8)
    if len(pcm) != expected_len:
        raise ValueError("Longitud PCM decodificada por FLAC no coincide con SEM1")
    if hashlib.md5(pcm, usedforsecurity=False).digest() != payload[26:42]:
        raise ValueError("MD5 interno de FLAC no coincide")
    return pcm


def _encode_flac_best(pcm: bytes, hz: int, ch: int, bits: int, *, flac_scope: str = "full") -> tuple[bytes, str]:
    """Codifica PCM16 a FLAC compacto eligiendo el perfil más pequeño (subset o full)."""
    if flac_scope == "subset":
        profiles = [
            ("flac-subset-cholesky-p4", verbatim_flac.SEED_PROFILES[0]),
            ("flac-subset-12-exact", verbatim_flac.PROFILES[0]),
        ]
    else:
        profiles = [
            ("flac-subset-cholesky-p4", verbatim_flac.SEED_PROFILES[0]),
            ("flac-full-cholesky-p6-fs24576", verbatim_flac.SEED_PROFILES[1]),
            ("flac-full-cholesky-p6-fs36000", verbatim_flac.SEED_PROFILES[2]),
        ]
    best_blob = None
    best_name = ""
    for name, prof in profiles:
        limit = len(best_blob) if best_blob is not None else len(pcm) + 4096
        cand = verbatim_flac.encode_flac(pcm, hz, ch, bits, limit, profiles=(prof,))
        if cand is not None and (best_blob is None or len(cand) < len(best_blob)):
            best_blob = cand
            best_name = name
    if best_blob is None:
        raise RuntimeError("No se pudo generar un flujo FLAC válido")
    return best_blob, best_name


def _declarado_aparte(mode: int) -> dict:
    base_files = ["reconstructor/reconstructor.py", "reconstructor/formula.py", "reconstructor/semilla_param.py"]
    if mode == MODE_NATIVO_LPC:
        base_files.append("reconstructor/semilla_lpc.py")
    elif mode == MODE_FLAC_COMPACTO:
        base_files.append("reconstructor/verbatim_flac.py")
    codigo_bytes = sum((RAIZ / f).stat().st_size for f in base_files if (RAIZ / f).is_file())
    dependencias = ["Python 3.11 (stdlib)", "NumPy"]
    if mode == MODE_FLAC_COMPACTO:
        dependencias.append("FFmpeg (decodificador FLAC estándar)")
    return {
        "codigo_generico_archivos": base_files,
        "codigo_generico_bytes": codigo_bytes,
        "entorno_compartido": dependencias,
        "nota": "Código genérico compartido independiente del audio; no contiene muestras ni tablas del original.",
    }


def codificar(
    pcm: bytes,
    *,
    hz: int = 48000,
    channels: int = 2,
    bits: int = 16,
    mode: str = "auto",
    embed_sha256: bool = False,
    flac_scope: str = "full",
) -> tuple[bytes, dict]:
    """Codifica PCM16 crudo en una semilla `SEM1`, la verifica ida y vuelta y devuelve `(semilla, informe)`."""
    if bits != 16 or channels not in (1, 2) or hz < 1:
        raise ValueError("Solo se admite PCM16 mono o estéreo con hz >= 1")
    align = channels * (bits // 8)
    if len(pcm) == 0 or len(pcm) % align != 0:
        raise ValueError("Longitud PCM inválida o vacía")
    frames = len(pcm) // align
    pcm_digest = hashlib.sha256(pcm).digest()
    flags = FLAG_EMBED_SHA256 if embed_sha256 else 0
    tail = pcm_digest if embed_sha256 else b""

    candidatos: list[tuple[int, bytes, dict]] = []

    # 1. Semilla paramétrica exacta
    if mode in ("auto", "parametrico"):
        hit = semilla_param.detect_parametric(pcm, channels, bits)
        if hit is not None:
            param_payload, param_meta = hit
            pmode = param_payload[0]
            raw_params = param_payload[1:]  # el modo ya va en la cabecera SEM1
            candidatos.append((pmode, raw_params, {
                "parametros_modelo_bytes": len(raw_params),
                "residuos_o_carga_bytes": 0,
                "detalle_modo": param_meta,
            }))
        elif mode == "parametrico":
            raise ValueError("El PCM no coincide con ninguna familia paramétrica exacta registrada")

    # Si estamos en auto y ya hallamos una semilla paramétrica diminuta, no hace falta correr LPC/FLAC
    if not (mode == "auto" and candidatos):
        # 2. Nativo Python/NumPy LPC + Rice (semilla de parámetros + residuos exactos)
        if mode in ("auto", "nativo"):
            lpc_blob, lpc_stats = semilla_lpc.encode_lpc_pcm16(pcm, channels)
            candidatos.append((MODE_NATIVO_LPC, lpc_blob, {
                "parametros_modelo_bytes": lpc_stats["cabecera_lpc_bytes"] + lpc_stats["parametros_modelo_bytes"],
                "residuos_o_carga_bytes": lpc_stats["residuos_rice_bytes"],
                "detalle_modo": lpc_stats,
            }))

        # 3. FLAC compacto (decodificador genérico FFmpeg)
        if mode in ("auto", "flac"):
            flac_blob, flac_name = _encode_flac_best(pcm, hz, channels, bits, flac_scope=flac_scope)
            candidatos.append((MODE_FLAC_COMPACTO, flac_blob, {
                "parametros_modelo_bytes": verbatim_flac.HEADER_BYTES,
                "residuos_o_carga_bytes": len(flac_blob) - verbatim_flac.HEADER_BYTES,
                "detalle_modo": {"flac_perfil": flac_name, "streaminfo_bytes": verbatim_flac.HEADER_BYTES},
            }))

        # 4. Identidad (respaldo universal para datos incompresibles)
        if mode in ("auto", "identidad"):
            candidatos.append((MODE_IDENTIDAD, pcm, {
                "parametros_modelo_bytes": 0,
                "residuos_o_carga_bytes": len(pcm),
                "detalle_modo": {"nota": "Respaldo verbatim (identidad): los datos son la propia semilla."},
            }))

    chosen_mode, chosen_payload, chosen_meta = min(candidatos, key=lambda item: len(item[1]))
    header = HEADER.pack(MAGIC, flags, hz, channels, bits, frames, chosen_mode)
    semilla = header + chosen_payload + tail

    # Verificación obligatoria ida y vuelta (igualdad directa + SHA-256)
    reconstruido, dec_info = decodificar(semilla, expected_sha256=pcm_digest.hex())
    if reconstruido != pcm:
        raise RuntimeError("Error interno: la reconstrucción no coincide byte a byte con el original")

    informe = {
        "modo_id": chosen_mode,
        "modo": MODE_LABELS[chosen_mode],
        "semilla_bytes": len(semilla),
        "cabecera_bytes": HEADER.size,
        "parametros_modelo_bytes": chosen_meta["parametros_modelo_bytes"],
        "residuos_o_carga_bytes": chosen_meta["residuos_o_carga_bytes"],
        "sha256_embebido_bytes": len(tail),
        "salida_bytes": len(pcm),
        "ratio_compresion": round(len(semilla) / len(pcm), 8),
        "factor_expansion": round(len(pcm) / len(semilla), 4),
        "semilla_sha256": sha256_bytes(semilla),
        "pcm_sha256": pcm_digest.hex(),
        "geometria": {"hz": hz, "canales": channels, "bits": bits, "tramas": frames},
        "exacto": True,
        "verificacion_decodificacion": dec_info,
        "detalle_modo": chosen_meta["detalle_modo"],
        "declarado_aparte": _declarado_aparte(chosen_mode),
    }
    return semilla, informe


def decodificar(semilla: bytes, *, expected_sha256: str | None = None) -> tuple[bytes, dict]:
    """Decodifica una semilla `SEM1` y comprueba su integridad por SHA-256."""
    if len(semilla) < HEADER.size:
        raise ValueError("Semilla SEM1 truncada")
    magic, flags, hz, ch, bits, frames, mode = HEADER.unpack_from(semilla, 0)
    if magic != MAGIC or (flags & ~FLAG_EMBED_SHA256) != 0:
        raise ValueError("Cabecera o banderas SEM1 inválidas")
    if bits != 16 or ch not in (1, 2) or hz < 1 or frames < 1:
        raise ValueError("Geometría SEM1 inválida")
    if mode not in MODE_LABELS:
        raise ValueError(f"Modo SEM1 desconocido: {mode}")

    has_embed = bool(flags & FLAG_EMBED_SHA256)
    end = len(semilla) - (32 if has_embed else 0)
    if end < HEADER.size:
        raise ValueError("Semilla SEM1 truncada en el bloque SHA-256")
    payload = semilla[HEADER.size:end]
    embedded_digest = semilla[end:].hex() if has_embed else None

    if mode in semilla_param.MODE_NAMES:
        pcm = semilla_param.decode_parametric(bytes([mode]) + payload, frames, ch, bits)
    elif mode == MODE_NATIVO_LPC:
        pcm = semilla_lpc.decode_lpc_pcm16(payload, frames, ch)
    elif mode == MODE_FLAC_COMPACTO:
        pcm = _decode_flac_pipe(payload, hz, ch, bits, frames)
    elif mode == MODE_IDENTIDAD:
        if len(payload) != frames * ch * 2:
            raise ValueError("Longitud de carga identidad no coincide con la geometría")
        pcm = payload
    else:
        raise ValueError(f"Modo no soportado: {mode}")

    expected_len = frames * ch * (bits // 8)
    if len(pcm) != expected_len:
        raise ValueError("Longitud PCM reconstruida incorrecta")

    actual_sha = sha256_bytes(pcm)
    if embedded_digest is not None and actual_sha != embedded_digest:
        raise ValueError(
            f"Fallo de integridad SHA-256 embebido: esperado {embedded_digest}, obtenido {actual_sha}"
        )
    if expected_sha256 is not None:
        exp_norm = expected_sha256.strip().lower()
        if actual_sha != exp_norm:
            raise ValueError(
                f"Fallo de integridad SHA-256 externo: esperado {exp_norm}, obtenido {actual_sha}"
            )

    info = {
        "modo_id": mode,
        "modo": MODE_LABELS[mode],
        "semilla_bytes": len(semilla),
        "salida_bytes": len(pcm),
        "pcm_sha256": actual_sha,
        "sha256_embebido_verificado": embedded_digest is not None,
        "sha256_externo_verificado": expected_sha256 is not None,
        "geometria": {"hz": hz, "canales": ch, "bits": bits, "tramas": frames},
    }
    return pcm, info


def generar_control(tipo: str, frames: int) -> tuple[bytes, dict]:
    """Genera señales sintéticas deterministas para validar todos los regímenes del fallo."""
    if tipo == "F16_2880k":
        # Mismo tamaño exacto que material/audio/original.pcm (720000 tramas = 2,880,000 bytes)
        payload = struct.pack("<BHH", semilla_param.MODE_F16, 12345, 36)
        pcm = semilla_param.decode_parametric(payload, frames, 2, 16)
        return pcm, {"familia": "F_{2c+1,c}", "x0": 12345, "c": 36, "tramas": frames}
    if tipo == "C4_2880k":
        payload = struct.pack("<BH", semilla_param.MODE_C4, 4242)
        pcm = semilla_param.decode_parametric(payload, frames, 2, 16)
        return pcm, {"familia": "Toroide_C4", "x0": 4242, "tramas": frames}
    if tipo == "F16_8k":
        payload = struct.pack("<BHH", semilla_param.MODE_F16, 12345, 221)
        pcm = semilla_param.decode_parametric(payload, frames, 2, 16)
        return pcm, {"familia": "F_{2c+1,c}", "x0": 12345, "c": 221, "tramas": frames}
    if tipo == "F16_estereo":
        payload = struct.pack("<BHHHH", semilla_param.MODE_F16_STEREO, 1111, 1, 2222, 250)
        pcm = semilla_param.decode_parametric(payload, frames, 2, 16)
        return pcm, {"familia": "F16_estereo", "x0L": 1111, "cL": 1, "x0R": 2222, "cR": 250, "tramas": frames}
    if tipo == "LCG16":
        payload = struct.pack("<BHHH", semilla_param.MODE_LCG16, 777, 25173, 13849)
        pcm = semilla_param.decode_parametric(payload, frames, 2, 16)
        return pcm, {"familia": "LCG16", "x0": 777, "a": 25173, "b": 13849, "tramas": frames}
    if tipo == "incompresible_sha256":
        # Flujo determinista de alta entropía generado con SHA-256 en modo contador (fuera de los generadores del códec)
        nbytes = frames * 4
        out = bytearray()
        ctr = 0
        while len(out) < nbytes:
            out.extend(hashlib.sha256(b"JUEZ-SEMILLA-CONTROL-INCOMPRESIBLE|" + struct.pack("<Q", ctr)).digest())
            ctr += 1
        return bytes(out[:nbytes]), {"familia": "alta_entropia_sha256_ctr_no_registrada", "tramas": frames}
    raise ValueError(f"Tipo de control desconocido: {tipo}")


def _leer_sha256_esperado(expect_hex: str | None, sha_file: Path | None) -> str | None:
    if expect_hex:
        return expect_hex.strip().lower()
    if sha_file:
        text = sha_file.read_text(encoding="utf-8-sig").strip()
        return text.split()[0].lower()
    return None


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)

    p_enc = sub.add_parser("encode", help="Codifica PCM16 en una semilla SEM1 y verifica SHA-256.")
    p_enc.add_argument("entrada", type=Path)
    p_enc.add_argument("salida", type=Path)
    p_enc.add_argument("--hz", type=int, default=48000)
    p_enc.add_argument("--canales", type=int, default=2)
    p_enc.add_argument("--bits", type=int, default=16)
    p_enc.add_argument("--mode", choices=("auto", "parametrico", "nativo", "flac", "identidad"), default="auto")
    p_enc.add_argument("--flac-scope", choices=("full", "subset"), default="full")
    p_enc.add_argument("--embed-sha256", action="store_true")
    p_enc.add_argument("--write-sha256", type=Path, default=None)

    p_dec = sub.add_parser("decode", help="Reconstruye PCM desde SEM1 (con material/audio/ bloqueado) y valida SHA-256.")
    p_dec.add_argument("semilla", type=Path)
    p_dec.add_argument("salida", type=Path)
    p_dec.add_argument("--expect-sha256", type=str, default=None)
    p_dec.add_argument("--sha256-file", type=Path, default=None)

    p_ver = sub.add_parser("verify", help="Verifica una semilla SEM1 en memoria (con material/audio/ bloqueado).")
    p_ver.add_argument("semilla", type=Path)
    p_ver.add_argument("--expect-sha256", type=str, default=None)
    p_ver.add_argument("--sha256-file", type=Path, default=None)

    p_gen = sub.add_parser("generar-control", help="Genera una señal PCM de control determinista.")
    p_gen.add_argument("tipo", choices=("F16_2880k", "C4_2880k", "F16_8k", "F16_estereo", "LCG16", "incompresible_sha256"))
    p_gen.add_argument("salida", type=Path)
    p_gen.add_argument("--tramas", type=int, default=2048)

    args = cli.parse_args()

    if args.cmd == "encode":
        pcm = args.entrada.read_bytes()
        semilla, info = codificar(
            pcm,
            hz=args.hz,
            channels=args.canales,
            bits=args.bits,
            mode=args.mode,
            embed_sha256=args.embed_sha256,
            flac_scope=args.flac_scope,
        )
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_bytes(semilla)
        if args.write_sha256:
            args.write_sha256.parent.mkdir(parents=True, exist_ok=True)
            args.write_sha256.write_text(f"{info['pcm_sha256']}  {args.entrada.name}\n", encoding="utf-8")
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    if args.cmd in ("decode", "verify"):
        instalar_bloqueo_audio()
        exp = _leer_sha256_esperado(args.expect_sha256, args.sha256_file)
        pcm, info = decodificar(args.semilla.read_bytes(), expected_sha256=exp)
        info["acceso_material_audio_bloqueado"] = True
        if args.cmd == "decode":
            args.salida.parent.mkdir(parents=True, exist_ok=True)
            args.salida.write_bytes(pcm)
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "generar-control":
        pcm, meta = generar_control(args.tipo, args.tramas)
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_bytes(pcm)
        print(json.dumps({
            "tipo": args.tipo,
            "bytes": len(pcm),
            "sha256": sha256_bytes(pcm),
            "meta": meta,
        }, ensure_ascii=False, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
