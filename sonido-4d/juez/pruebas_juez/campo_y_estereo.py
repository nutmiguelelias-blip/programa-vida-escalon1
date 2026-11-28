"""EXACTO: formato, energia no nula y variacion de los WAV entregados.

Solo examina bits PCM. No prueba localizacion perceptiva ni una dimension fisica.
"""
from pathlib import Path
import wave
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]


def comprobar():
    carpeta = RAIZ / "material" / "oculta" / "prototipo"
    archivos = {
        "campo_foa_4d.wav": 4,
        "estereo_normal_4d.wav": 2,
        "ficha_espacial.wav": 2,
        "binaural_3dt_d2.wav": 2,
        "render_rotado_90deg.wav": 2,
    }
    for nombre, canales in archivos.items():
        with wave.open(str(carpeta / nombre), "rb") as wav:
            assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(),
                    wav.getnframes(), wav.getcomptype()) == (canales, 2, 48000, 720000, "NONE")
            datos = wav.readframes(720000)
        assert len(datos) == 720000 * canales * 2
        muestras = np.frombuffer(datos, dtype="<i2").astype(np.int64).reshape(-1, canales)
        assert 0 < np.abs(muestras).max() <= 29204
        assert np.all(np.sum(muestras * muestras, axis=0) > 0)
        assert np.any(muestras[1:] != muestras[:-1])
        # Cuatro ventanas con energias diferentes: variacion temporal exacta.
        energias = [np.sum(v * v, axis=0).tolist() for v in np.array_split(muestras, 4)]
        assert len({tuple(e) for e in energias}) == 4
    return True


if __name__ == "__main__":
    try:
        print(int(comprobar()))
    except Exception:
        print(0)
