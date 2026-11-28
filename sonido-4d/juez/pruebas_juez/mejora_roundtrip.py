"""Imprime 1 si las afirmaciones exactas de la mejora se reproducen; si no, 0."""
from __future__ import annotations

import importlib.util
import itertools
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def check() -> bool:
    spec = importlib.util.spec_from_file_location("codec_juez", ROOT / "mejora_juez/codec.py")
    codec = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(codec)
    source, rate = codec.read_wav(ROOT / "material/oculta/prototipo/campo_foa_4d.wav", 4)
    cases = [source, np.empty((0, 4), dtype=np.int64),
             np.array(list(itertools.product((-32768, -32767, -1, 0, 1, 32766, 32767), repeat=4)), dtype=np.int64)]
    all_words = np.arange(-32768, 32768, dtype=np.int64)
    # Todos los valores posibles de Y pasan por //2; los otros canales varían.
    cases.append(np.column_stack((all_words[::-1], codec.signed16(all_words * 3),
                                  all_words, codec.signed16(all_words * 5 + 17))))
    # Extremo concreto donde el cálculo entero se sale de PCM16 pero el modular vuelve.
    cases.append(np.array([[32767, 0, 32767, 0], [-32768, -32768, -32768, -32768]], dtype=np.int64))
    if not all(np.array_equal(codec.decode(*codec.encode(case)[:2]), case) for case in cases):
        return False
    base, _, raw = codec.encode(source)
    if np.any(np.abs(raw) > codec.HEADROOM) or not np.array_equal(base, raw):
        return False
    if not np.any(np.abs(codec.encode(cases[-1])[2]) > 32767):
        return False
    base_blob, ficha_blob = codec.serialize_pair(source, rate)
    restored, restored_rate = codec.deserialize_pair(base_blob, ficha_blob)
    if not np.array_equal(restored, source) or restored_rate != rate:
        return False
    if len(base_blob) != 44 + 4 * len(source) or len(ficha_blob) != 104 + 4 * len(source):
        return False
    delivered = ROOT / "mejora_juez"
    if (delivered / "base_estereo.wav").read_bytes() != base_blob:
        return False
    if (delivered / "ficha_exacta.jz4d").read_bytes() != ficha_blob:
        return False
    if (delivered / "campo_recuperado.wav").read_bytes() != codec.wav_bytes(source, rate):
        return False
    # La huella de pareja, la longitud y los campos reservados impiden mezclas silenciosas.
    corruptions = [(base_blob, ficha_blob[:-1]), (base_blob[:-1], ficha_blob)]
    for offset in (0, 8, 10, 12, 16, 20, 28, 30, 32, 36, 40, 72, 104):
        altered = bytearray(ficha_blob)
        altered[offset] ^= 1
        corruptions.append((base_blob, bytes(altered)))
    for wrong_base, wrong_ficha in corruptions:
        try:
            codec.deserialize_pair(wrong_base, wrong_ficha)
        except (ValueError, OverflowError):
            continue
        return False
    # Verificar las salidas FLOW ya producidas y decodificar otra vez en memoria.
    import sys
    sys.path.insert(0, str(delivered / "flow_copia"))
    import flow
    for name in ("base_estereo.wav", "ficha_exacta.jz4d"):
        original = (delivered / name).read_bytes()
        archived = (delivered / (name + ".flow")).read_bytes()
        if len(archived) != len(original) + 49:
            return False
        if flow.decode(archived, allow_music=True) != original:
            return False
    return True


if __name__ == "__main__":
    try:
        print(1 if check() else 0)
    except Exception:
        print(0)
