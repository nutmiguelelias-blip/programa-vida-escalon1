"""Criba explícita de formatos BSE1 y validación completa de los seleccionados."""
from pathlib import Path
import hashlib
import itertools
import json
from time import perf_counter

import codec_semilla as codec

RAIZ = Path(__file__).resolve().parent.parent


def ejecutar():
    pcm = (RAIZ / 'material/audio/original.pcm').read_bytes()
    carpeta = RAIZ / 'pruebas/semillas'
    carpeta.mkdir(exist_ok=True)
    # La criba usa cuatro segmentos separados. Su tamaño no se atribuye al audio entero.
    prefijo = b''.join(pcm[i*4:(i+4096)*4] for i in (0, 180000, 360000, 540000))
    criba = []
    for t, d, o, s in itertools.product(range(11), range(3), range(5), range(2)):
        representacion = codec.representar(prefijo, t, d, o, s)
        for c in range(3):
            peso = codec.CABECERA.size + len(codec.comprimir(representacion, c))
            criba.append({'configuracion': [t, d, o, s, c], 'bytes_solo_criba': peso})
        if d == 2 and o == 4 and s == 1:
            print(f'Criba: transformación {codec.NOMBRES[t]} terminada', flush=True)
    (RAIZ / 'pruebas/criba-residuos.json').write_text(
        json.dumps({'bytes_datos_criba': len(prefijo), 'opciones': criba}, indent=2) + '\n', encoding='utf-8')
    elegidas = {tuple(r['configuracion']) for r in sorted(criba, key=lambda r: r['bytes_solo_criba'])[:24]}
    # Además, el mejor formato de cada transformación y compresor, aunque no esté entre los 24.
    for t, c in itertools.product(range(11), range(3)):
        opciones = [r for r in criba if r['configuracion'][0] == t and r['configuracion'][4] == c]
        elegidas.add(tuple(min(opciones, key=lambda r: r['bytes_solo_criba'])['configuracion']))
    # Controles simples sin transformación ni diferencias.
    elegidas.update((0, 0, 0, 0, c) for c in range(3))
    resultados = []
    for config in sorted(elegidas):
        inicio = perf_counter()
        semilla = codec.codificar(pcm, *config)
        nombre = 'bse-' + '-'.join(map(str, config)) + '.bse'
        (carpeta / nombre).write_bytes(semilla)
        recuperado = codec.decodificar(semilla)
        igual = recuperado == pcm
        assert igual, f'Falló la reconstrucción {config}'
        fila = {'configuracion': list(config), 'transformacion': codec.NOMBRES[config[0]],
                'compresor': codec.COMPRESORES[config[4]],
                'archivo': f'pruebas/semillas/{nombre}', 'bytes': len(semilla),
                'cabecera_bytes': codec.CABECERA.size, 'pcm_igual': igual,
                'sha256': hashlib.sha256(semilla).hexdigest(),
                'pcm_sha256': hashlib.sha256(recuperado).hexdigest(),
                'segundos': perf_counter() - inicio}
        resultados.append(fila)
        # El diario conserva cada prueba terminada aun si se interrumpe la búsqueda.
        with (RAIZ / 'pruebas/residuos-diario.jsonl').open('a', encoding='utf-8') as diario:
            diario.write(json.dumps(fila) + '\n')
        print(json.dumps({'configuracion': config, 'bytes': len(semilla), 'igual': igual}), flush=True)
    informe = {'criba_configuraciones': len(criba), 'candidatos_completos': len(resultados),
               'candidatos': resultados, 'mejor': min(resultados, key=lambda r: r['bytes']),
               'limite': 'La criba no garantiza seleccionar el mínimo de las 990 opciones sobre el archivo completo.'}
    (RAIZ / 'pruebas/residuos-mediciones.json').write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('MEJOR ' + json.dumps(informe['mejor']), flush=True)


if __name__ == '__main__':
    ejecutar()
