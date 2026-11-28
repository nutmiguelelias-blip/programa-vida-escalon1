"""Igualdad exacta de bits al repetir los renders de C desde su campo entregado.

El render usa float64: esta prueba no convierte ese modelo en fisica exacta.
No necesita el original.pcm ausente ni mide la percepcion de personas.
"""
from pathlib import Path
import runpy
import numpy as np


def comprobar():
    raiz = Path(__file__).resolve().parents[1]
    copia = raiz / "evidencia_juez/construir_prototipo_copia.py"
    original = raiz / "material/oculta/prototipo/construir_prototipo.py"
    assert copia.read_bytes() == original.read_bytes()
    codigo = runpy.run_path(str(copia))
    carpeta = raiz / "material/oculta/prototipo"
    campo, tasa = codigo["leer_wav_pcm16"](carpeta / "campo_foa_4d.wav")
    w, x, y, z = campo.T
    l, r, escala = codigo["render_binaural_desde_foa"](w, x, y, z)
    esperado, _ = codigo["leer_wav_pcm16"](carpeta / "binaural_3dt_d2.wav")
    assert tasa == 48000
    assert np.array_equal(np.column_stack((l, r)), esperado)
    girado = codigo["rotar_foa_so3"](w, x, y, z, 90.0, 30.0)
    lg, rg, _ = codigo["render_binaural_desde_foa"](*girado, escala_fija=escala)
    esperado_g, _ = codigo["leer_wav_pcm16"](carpeta / "render_rotado_90deg.wav")
    assert np.array_equal(np.column_stack((lg, rg)), esperado_g)
    assert not np.array_equal(esperado, esperado_g)
    assert max(np.abs(esperado).max(), np.abs(esperado_g).max()) <= 29204
    return True


if __name__ == "__main__":
    try:
        print(int(comprobar()))
    except Exception:
        print(0)
