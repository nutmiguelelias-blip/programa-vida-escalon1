"""Optional native FFmpeg FLAC coding of interleaved integer PCM.

The returned bytes are ordinary FLAC with a single STREAMINFO metadata block.
The calling FLOW container keeps its own original WAVE header and trailing data.
"""

import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile


STREAMINFO_HEADER = b"fLaC\x80\x00\x00\x22"
HEADER_BYTES = 42
PROFILES = (
    ("-compression_level", "12", "-exact_rice_parameters", "1"),
    ("-compression_level", "8", "-lpc_type", "cholesky", "-lpc_passes", "2",
     "-prediction_order_method", "search", "-exact_rice_parameters", "1"),
)
SEED_PROFILES = (
    # Perfil estándar FLAC Subset (bloque <= 4608, Cholesky 4 pasadas)
    ("-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "4",
     "-prediction_order_method", "search", "-exact_rice_parameters", "1"),
    # Perfiles estándar FLAC completos (bloques grandes para señales largas)
    ("-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "6",
     "-prediction_order_method", "search", "-exact_rice_parameters", "1",
     "-frame_size", "24576"),
    ("-compression_level", "12", "-lpc_type", "cholesky", "-lpc_passes", "6",
     "-prediction_order_method", "search", "-exact_rice_parameters", "1",
     "-frame_size", "36000"),
)
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _supported(rate, channels, bits):
    return 1 <= rate <= 655350 and channels in (1, 2) and bits in (16, 24)


def _stream_geometry(payload):
    # STREAMINFO packs rate (20 bits), channels−1 (3), depth−1 (5), and count (36).
    geometry = int.from_bytes(payload[18:26], "big")
    return (geometry >> 44, ((geometry >> 41) & 7) + 1,
            ((geometry >> 36) & 31) + 1, geometry & ((1 << 36) - 1))


def _packed_stream(encoded):
    """Discard optional encoder metadata without changing any audio frame."""
    if len(encoded) <= HEADER_BYTES or encoded[:4] != b"fLaC":
        return None
    if encoded[4] & 127 or encoded[5:8] != b"\x00\x00\x22":
        return None
    cursor = 4
    while cursor + 4 <= len(encoded):
        final = bool(encoded[cursor] & 128)
        size = int.from_bytes(encoded[cursor + 1:cursor + 4], "big")
        cursor += 4 + size
        if final:
            if cursor < len(encoded):
                return STREAMINFO_HEADER + encoded[8:HEADER_BYTES] + encoded[cursor:]
            return None
    return None


def encode_flac(pcm_bytes, rate, channels, bits, budget, *, profiles=None):
    """Return a standard FLAC stream strictly smaller than budget, if available."""
    if not _supported(rate, channels, bits):
        return None
    alignment = channels * (bits // 8)
    frames, extra = divmod(len(pcm_bytes), alignment)
    if extra or not 0 < frames < 1 << 36:
        return None
    # Even the largest FLAC blocks require a frame header and footer.
    if budget <= HEADER_BYTES + 8 * ((frames + 65534) // 65535):
        return None
    binary = shutil.which("ffmpeg")
    if binary is None:
        return None
    digest = hashlib.md5(pcm_bytes, usedforsecurity=False).digest()
    best = None
    active_profiles = PROFILES if profiles is None else profiles
    # El candidato FLAC se escribe en la carpeta temporal del sistema, como hace el FLOW original
    # (la copia de semilla creaba una carpeta `_tmp_flac` junto al código; aquí no hace falta).
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory) / "candidate.flac"
        for profile in active_profiles:
            limit = len(best) if best is not None else budget
            # Use a seekable file so FFmpeg records sample count and the PCM MD5.
            # A small allowance covers the optional metadata stripped below.
            command = [
                binary, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                "-f", f"s{bits}le", "-ar", str(rate), "-ac", str(channels), "-i", "pipe:0",
                "-map", "0:a:0", "-map_metadata", "-1", "-c:a", "flac", *profile,
                "-metadata_header_padding", "0", "-fs", str(limit + 4096), str(target),
            ]
            try:
                result = subprocess.run(command, input=pcm_bytes, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, timeout=120,
                                        creationflags=_NO_WINDOW)
            except (OSError, subprocess.TimeoutExpired):
                continue
            if result.returncode or not target.is_file() or target.stat().st_size > limit + 4096:
                continue
            candidate = _packed_stream(target.read_bytes())
            if (candidate is not None and len(candidate) < limit
                    and _stream_geometry(candidate) == (rate, channels, bits, frames)
                    and candidate[26:42] == digest):
                best = candidate
    return best


def decode_flac(payload, rate, channels, bits, frames):
    """Restore the declared PCM geometry; fail closed on truncated or damaged FLAC."""
    if not _supported(rate, channels, bits) or not 0 < frames < 1 << 36:
        raise ValueError("Unsupported FLAC PCM geometry")
    if (len(payload) <= HEADER_BYTES or bytes(payload[:8]) != STREAMINFO_HEADER
            or _stream_geometry(payload) != (rate, channels, bits, frames)):
        raise ValueError("FLAC stream does not match the declared sample geometry")
    binary = shutil.which("ffmpeg")
    if binary is None:
        raise ValueError("This archive uses embedded FLAC; install FFmpeg for decoding")
    length = frames * channels * (bits // 8)
    command = [
        binary, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
        "-err_detect", "explode", "-f", "flac", "-i", "pipe:0", "-map", "0:a:0",
        "-c:a", f"pcm_s{bits}le", "-f", f"s{bits}le", "-fs", str(length + 1), "pipe:1",
    ]
    try:
        result = subprocess.run(command, input=bytes(payload), capture_output=True,
                                timeout=120, creationflags=_NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError("FFmpeg could not decode the embedded FLAC stream") from error
    if result.returncode or len(result.stdout) != length:
        raise ValueError("Embedded FLAC failed to restore the complete PCM")
    pcm = result.stdout
    if hashlib.md5(pcm, usedforsecurity=False).digest() != payload[26:42]:
        raise ValueError("Embedded FLAC failed its PCM checksum")
    return pcm
