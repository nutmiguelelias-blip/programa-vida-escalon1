"""EXACTO: el lifting de C sobre enteros no garantiza salida PCM16.

1 significa que EXISTE el contraejemplo descrito, no que C sea universal.
La entrada es una sola trama; X=Z=0 anula ambos filtros de C.
"""
from pathlib import Path
import runpy
import numpy as np


def pcm16(x):
    return (x + 32768) % 65536 - 32768


def comprobar():
    w, x, y, z = 32767, 0, 32767, 0
    r = w - (y >> 1)
    l = r + y
    assert (l, r) == (49151, 16384)
    assert l > 32767
    l_disk, r_disk = pcm16(l), pcm16(r)
    y_rec = l_disk - r_disk
    w_rec = r_disk + (y_rec >> 1)
    assert (l_disk, r_disk) == (-16385, 16384)
    assert (w_rec, x, y_rec, z) == (-1, 0, -32769, 0)
    assert tuple(map(pcm16, (w_rec, x, y_rec, z))) == (-1, 0, 32767, 0)
    assert w_rec != w
    # Recortar tampoco es una solucion sin perdidas.
    l_clip = min(32767, max(-32768, l))
    y_clip = l_clip - r
    w_clip = r + (y_clip >> 1)
    assert (w_clip, y_clip) != (w, y)
    # Repetir con las funciones originales copiadas, sin ejecutar su main.
    raiz = Path(__file__).resolve().parents[1]
    copia = raiz / "evidencia_juez/construir_prototipo_copia.py"
    original = raiz / "material/oculta/prototipo/construir_prototipo.py"
    assert copia.read_bytes() == original.read_bytes()
    codigo = runpy.run_path(str(copia))
    entrada = [np.array([valor], dtype=np.int64) for valor in (w, x, y, z)]
    salida = codigo["codificar_lifting_4d"](*entrada)
    assert tuple(int(v[0]) for v in salida) == (49151, 16384, 0, 0)
    en_disco = [v.astype("<i2").astype(np.int64) for v in salida]
    restaurado = codigo["decodificar_lifting_4d"](*en_disco)
    assert tuple(int(v[0]) for v in restaurado) == (-1, 0, -32769, 0)
    return True


if __name__ == "__main__":
    try:
        print(int(comprobar()))
    except Exception:
        print(0)
