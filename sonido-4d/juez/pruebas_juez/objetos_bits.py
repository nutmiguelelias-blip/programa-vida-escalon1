"""EXACTO: construye y recupera un objeto s,x,y,z de 16 bits por campo."""
import struct


def triangular(n, periodo, amplitud):
    # Subir y bajar en enteros evita errores de redondeo en la prueba.
    medio = periodo // 2
    return ((medio - abs(n % periodo - medio)) * 2 * amplitud // medio) - amplitud


def comprobar():
    tramas = [(triangular(n, 240, 8000),
               triangular(n, 48000, 16000),
               triangular(n + 12000, 48000, 16000),
               triangular(n, 24000, 4000)) for n in range(48000)]
    paquete = b"".join(struct.pack("<hhhh", *trama) for trama in tramas)
    recuperadas = list(struct.iter_unpack("<hhhh", paquete))
    assert recuperadas == tramas
    assert len(paquete) == 48000 * 8
    assert len(paquete) * 8 == 48000 * 64
    assert all(len({trama[i] for trama in tramas}) > 1 for i in range(4))
    # La representacion existe; no se deduce que todas sus coordenadas se oigan.
    return True


if __name__ == "__main__":
    try:
        print(int(comprobar()))
    except Exception:
        print(0)
