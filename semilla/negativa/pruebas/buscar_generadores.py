"""Busca recetas exactas; un parecido estadístico nunca se acepta como éxito."""
from pathlib import Path
import json
import math
import sys

import numpy as np

sys.dont_write_bytecode = True
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'material/herramientas'))
import formula

MOD = 65536


def tablas():
    u = np.arange(MOD, dtype=np.uint64)
    ts = [('identidad', u)]
    for c in formula.CONSTANTES_C4:
        ts.append((f'F-{c}', formula.F_familia(u, c, 16)))
        ts.append((f'inversa-F-{c}', formula.deshacer_F_familia(u, c, 16)))
    ts.append(('C4', formula.toroide_C4(u, 16)))
    ts.append(('inversa-C4', formula.deshacer_toroide_C4(u, 16)))
    return ts


def contradiccion_estado(s):
    # Si un mismo estado tiene dos sucesores, ninguna función del estado basta.
    orden = np.argsort(s[:-1], kind='stable')
    actual, siguiente = s[:-1][orden], s[1:][orden]
    fallos = np.flatnonzero((actual[1:] == actual[:-1]) & (siguiente[1:] != siguiente[:-1]))
    if not len(fallos):
        return None
    p = int(fallos[0])
    i, j = int(orden[p]), int(orden[p + 1])
    return {'i': i, 'j': j, 'estado': int(s[i]),
            'sucesor_i': int(s[i + 1]), 'sucesor_j': int(s[j + 1])}


def ejecutar():
    pcm = (RAIZ / 'material/audio/original.pcm').read_bytes()
    a = np.frombuffer(pcm, dtype='<u2').reshape(-1, 2)
    secuencias = [('intercalada', a.reshape(-1)), ('izquierda', a[:, 0]), ('derecha', a[:, 1])]
    tablas_t = tablas()
    c4 = dict(tablas_t)['C4']
    ic4 = dict(tablas_t)['inversa-C4']
    filas, certificados = [], []

    def registrar(nombre, observacion, familia, parametros, objetivo, prediccion):
        errores = np.flatnonzero(objetivo != prediccion)
        filas.append({'secuencia': nombre, 'observacion': observacion, 'familia': familia,
                      'parametros': parametros, 'comparaciones': len(objetivo),
                      'fallos': int(len(errores)),
                      'primera_comparacion_fallida': int(errores[0]) if len(errores) else None,
                      'exacto': len(errores) == 0})

    for nombre, original in secuencias:
        certificado = contradiccion_estado(original)
        certificados.append({'secuencia': nombre, 'certificado': certificado})
        for observacion, tabla in tablas_t:
            inversa = np.empty(MOD, dtype=np.int64)
            inversa[tabla.astype(np.int64)] = np.arange(MOD)
            s = inversa[original]
            x, y = int(s[0]), int(s[1])
            # 2*x+1 es impar: tiene inversa módulo 65536 y determina un único c.
            c = (((y ^ (x >> 1)) - x) * pow(2*x + 1, -1, MOD)) % MOD
            f = (((2*c + 1) * s[:-1] + c) & 65535) ^ (s[:-1] >> 1)
            registrar(nombre, observacion, 'recurrencia-F-c', {'semilla': x, 'c': c}, s[1:], f)
            c = (((x ^ (y >> 1)) - y) * pow(2*y + 1, -1, MOD)) % MOD
            f = (((2*c + 1) * s[1:] + c) & 65535) ^ (s[1:] >> 1)
            registrar(nombre, observacion, 'recurrencia-inversa-F-c', {'semilla': x, 'c': c}, s[:-1], f)
            registrar(nombre, observacion, 'recurrencia-C4', {'semilla': x}, s[1:], c4[s[:-1]])
            registrar(nombre, observacion, 'recurrencia-inversa-C4', {'semilla': x}, s[1:], ic4[s[:-1]])
            for grado in range(5):
                diferencias = s.copy()
                iniciales = []
                for _ in range(grado + 1):
                    iniciales.append(int(diferencias[0]))
                    diferencias = (diferencias[1:] - diferencias[:-1]) & 65535
                registrar(nombre, observacion, f'polinomio-modular-grado-{grado}',
                          {'diferencias_iniciales': iniciales}, diferencias,
                          np.zeros_like(diferencias))
            # LCG general de 16 bits: resolvemos todas las pendientes compatibles.
            d0, d1 = (int(s[1]) - x) % MOD, (int(s[2]) - int(s[1])) % MOD
            divisor = math.gcd(d0, MOD)
            pendientes = []
            if d1 % divisor == 0:
                modulo_reducido = MOD // divisor
                base = (d1 // divisor * pow(d0 // divisor, -1, modulo_reducido)) % modulo_reducido
                pendientes = [base + k*modulo_reducido for k in range(divisor)]
            supervivientes = []
            for pendiente in pendientes:
                sesgo = (y - pendiente*x) % MOD
                if np.array_equal((pendiente*s[:63] + sesgo) & 65535, s[1:64]):
                    supervivientes.append((pendiente, sesgo))
            filas.append({'secuencia': nombre, 'observacion': observacion, 'familia': 'LCG-general',
                          'pendientes_compatibles_con_3_muestras': len(pendientes),
                          'supervivientes_prefijo_64': len(supervivientes), 'exacto': False})
            for pendiente, sesgo in supervivientes:
                registrar(nombre, observacion, 'LCG-validacion-completa',
                          {'semilla': x, 'a': pendiente, 'b': sesgo},
                          s[1:], (pendiente*s[:-1] + sesgo) & 65535)

    exitos = [f for f in filas if f.get('exacto')]
    salida = {'tablas_observacion': [nombre for nombre, _ in tablas_t],
              'certificados_estado_16_bits': certificados, 'pruebas': filas,
              'exitos': exitos, 'numero_pruebas': len(filas),
              'alcance': 'Estado de 16 bits observado con biyección fija; F con cualquier c módulo 65536; C4; polinomios modulares grados 0 a 4; LCG general. Tres secuencias. No excluye estados mayores ni generadores distintos.'}
    (RAIZ / 'pruebas/generadores.json').write_text(
        json.dumps(salida, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'numero_pruebas': len(filas), 'exitos': exitos,
                      'certificados': certificados}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    ejecutar()
