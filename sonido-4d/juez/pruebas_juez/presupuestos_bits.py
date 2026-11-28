"""EXACTO: cardinalidades finitas y presupuestos, sin compresion supuesta."""
from fractions import Fraction


def comprobar():
    assert (1 << 64) > (1 << 32)
    assert Fraction(1 << 64, 1 << 32) == 4294967296
    assert Fraction(1 << 80, 1 << 32) == 281474976710656
    assert 64 - 32 == 32 and 80 - 32 == 48
    assert 4 * 8 == 32 and 4 * 9 > 32
    assert 720000 * 4 * 2 == 5760000
    assert 720000 * 2 * 2 == 2880000
    assert 1500 * 3 * 16 == 72000
    assert 720000 * 32 + 72000 == 23112000
    # Promedio sobre todos los codigos destino, NO igualdad de cada fibra.
    fibras = [3, 1, 0, 0]
    assert Fraction(sum(fibras), len(fibras)) == 1
    assert len(set(fibras)) > 1
    return True


if __name__ == "__main__":
    try:
        print(int(comprobar()))
    except Exception:
        print(0)
