# -*- coding: utf-8 -*-
r"""
Prepara el audio para la prueba de oído a ciegas (ABX).

Qué hace, en orden:
  1. Recorta un tramo de tu canción. Ese tramo es la «referencia» (la A de la prueba).
  2. Crea copias con pérdida (MP3 a varias calidades) y las vuelve a abrir.
  3. Comprueba que cada copia quedó alineada con la referencia, muestra por muestra.
  4. Iguala el volumen (el codificador de MP3 suele bajar un poco el nivel) y mide qué cambió.
  5. Hace una copia exacta pasando por tu códec FLOW (o por FLAC si no lo encuentra).
  6. Guarda todo en la carpeta «datos», que es lo que lee la página index.html.

Uso (desde esta carpeta):
    python preparar.py "D:\ruta\mi_cancion.wav"
    python preparar.py "D:\ruta\mi_cancion.wav" --inicio 85 --duracion 15

Necesita Python con NumPy y tener ffmpeg instalado.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
DATOS = AQUI / "datos"        # lo que lee la página
TRABAJO = AQUI / "trabajo"    # archivos intermedios (se borran al terminar)

# Tu códec. Si esta ruta deja de existir, la copia exacta se hace con FLAC.
FLOW_POR_DEFECTO = Path(os.environ.get("FLOW_PY", str(Path(__file__).resolve().parents[2] / "musica-flow" / "reproductor" / "codec" / "flow.py")))

KBPS_CALENTAMIENTO = 32             # se nota mucho: sirve para practicar
KBPS_SOBRES = [64, 96, 128, 192]    # las copias que van en sobres sellados
TASAS_MP3 = (32000, 44100, 48000)   # frecuencias de muestreo que acepta el MP3


# ---------------------------------------------------------------- utilidades

def correr(orden):
    """Ejecuta un programa. Si falla, se detiene y enseña el mensaje de error."""
    r = subprocess.run([str(x) for x in orden], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        cola = r.stderr.decode("utf-8", "replace")[-900:]
        raise SystemExit(f"\nFalló este paso: {' '.join(str(x) for x in orden[:6])} ...\n{cola}")
    return r.stdout, r.stderr


def sondear(ruta):
    """Pregunta a ffprobe qué clase de audio es el archivo."""
    out, _ = correr(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                     "stream=codec_name,sample_rate,channels,bits_per_sample,bits_per_raw_sample:format=duration",
                     "-of", "json", ruta])
    d = json.loads(out)
    if not d.get("streams"):
        raise SystemExit("Ese archivo no tiene audio que ffmpeg pueda leer.")
    s = d["streams"][0]
    bits = int(s.get("bits_per_raw_sample") or s.get("bits_per_sample") or 0)
    return {"codec": s["codec_name"], "hz": int(s["sample_rate"]), "canales": int(s["channels"]),
            "bits": bits, "segundos": float(d["format"]["duration"])}


def leer_f32(ruta, canales, opciones=()):
    """Abre cualquier audio con ffmpeg y lo devuelve como tabla de números: filas = muestras, columnas = canales."""
    out, _ = correr(["ffmpeg", "-v", "error", "-i", ruta, *opciones, "-f", "f32le", "-c:a", "pcm_f32le", "-"])
    return np.frombuffer(out, dtype="<f4").reshape(-1, canales)


def wav_entero(x, hz, bits):
    """Arma un WAV normal (números enteros de 16 o 24 bits). Devuelve los bytes y los enteros."""
    tope = 1 << (bits - 1)
    enteros = np.clip(np.round(x.astype(np.float64) * tope), -tope, tope - 1).astype(np.int32)
    if bits == 16:
        datos = enteros.astype("<i2").tobytes()
    else:  # 24 bits: se guardan 3 bytes por número
        cuatro = np.frombuffer(enteros.astype("<i4").tobytes(), dtype=np.uint8).reshape(-1, 4)
        datos = cuatro[:, :3].tobytes()
    canales, ancho = x.shape[1], bits // 8
    fmt = struct.pack("<HHIIHH", 1, canales, hz, hz * canales * ancho, canales * ancho, bits)
    cabecera = (b"RIFF" + struct.pack("<I", 36 + len(datos)) + b"WAVE"
                + b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", len(datos)))
    return cabecera + datos, enteros


def wav_f32(x, hz):
    """Arma un WAV de 32 bits flotantes: guarda los números tal cual, sin redondear ni recortar."""
    datos = np.ascontiguousarray(x, dtype="<f4").tobytes()
    canales = x.shape[1]
    fmt = struct.pack("<HHIIHHH", 3, canales, hz, hz * canales * 4, canales * 4, 32, 0)
    cuerpo = (b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt
              + b"fact" + struct.pack("<II", 4, x.shape[0])
              + b"data" + struct.pack("<I", len(datos)) + datos)
    return b"RIFF" + struct.pack("<I", len(cuerpo)) + cuerpo


def a_db(x):
    return 20 * math.log10(x) if x > 0 else float("-inf")


# ------------------------------------------------------------------ medidas

def elegir_tramo(mono, hz, duracion):
    """Elige el tramo con más agudos, que es donde la compresión se nota más."""
    bloques = len(mono) // hz
    k = int(round(duracion))
    if bloques <= k:
        return 0.0
    recorte = mono[: bloques * hz].astype(np.float64)
    cambio = np.diff(recorte, prepend=recorte[0])           # la diferencia entre muestras vecinas resalta los agudos
    agudos = (cambio.reshape(bloques, hz) ** 2).mean(axis=1)
    sumas = np.convolve(agudos, np.ones(k), mode="valid")   # total de cada ventana de k segundos
    return float(int(np.argmax(sumas)))


def desfase(ref_mono, ver_mono):
    """Cuántas muestras va atrasada la copia respecto a la referencia (0 = alineada).

    Usa la «correlación cruzada»: desliza una señal sobre la otra y busca dónde encajan mejor.
    """
    largo = min(len(ref_mono), len(ver_mono))
    n = 1 << int(math.floor(math.log2(min(largo, 1 << 17))))
    m = (largo - n) // 2
    a = ref_mono[m:m + n].astype(np.float64)
    b = ver_mono[m:m + n].astype(np.float64)
    cruce = np.fft.irfft(np.fft.rfft(a) * np.conj(np.fft.rfft(b)), n)
    k = int(np.argmax(cruce))
    if k > n // 2:
        k -= n
    return -k


def alinear(v, atraso, largo):
    """Recorre la copia para quitarle el atraso y la deja del mismo largo que la referencia."""
    if atraso > 0:
        v = v[atraso:]
    elif atraso < 0:
        v = np.concatenate([np.zeros((-atraso, v.shape[1]), np.float32), v])
    if len(v) < largo:
        v = np.concatenate([v, np.zeros((largo - len(v), v.shape[1]), np.float32)])
    return v[:largo]


def medir(ref, ver, hz):
    """Compara una copia contra la referencia.

    escala: por cuánto multiplicó el volumen el codificador. Se mide entre 100 y 2000 Hz, la zona
            que cualquier MP3 conserva, para no confundir «bajó el volumen» con «quitó agudos».
            Esa zona se parte en 8 franjas. Un MP3 muy comprimido tira pedacitos de música, y en
            las franjas donde tiró más la medida sale más baja de lo real. Por eso se toma la
            franja más alta (la que menos perdió), sin contar las que casi no tienen energía.
    dif_db: qué tan grande es lo que cambió, comparado con la música (más negativo = cambió menos).
    """
    r = ref.astype(np.float64)
    v = ver.astype(np.float64)
    R = np.fft.rfft(r, axis=0)
    V = np.fft.rfft(v, axis=0)
    f = np.fft.rfftfreq(len(r), 1 / hz)
    banda = (f >= 100) & (f <= 2000)
    total = float(np.sum(np.abs(R[banda]) ** 2))
    pendientes = []
    bordes = np.geomspace(100.0, 2000.0, 9)
    for a, b in zip(bordes[:-1], bordes[1:]):
        franja = (f >= a) & (f < b)
        energia_franja = float(np.sum(np.abs(R[franja]) ** 2))
        if total > 0 and energia_franja >= 0.02 * total:
            pendientes.append(float(np.sum((np.conj(R[franja]) * V[franja]).real) / energia_franja))
    escala = max(pendientes) if pendientes else 1.0
    resto = r - v
    energia = float(np.sum(resto ** 2))
    dif_db = 10 * math.log10(energia / float(np.sum(r ** 2))) if energia > 0 else None
    return escala, dif_db


def energia_por_franjas(mono, hz, n=4096, ancho=250.0):
    """Reparte la energía del sonido en franjas de 250 Hz, de graves a agudos."""
    k = len(mono) // n
    bloques = mono[: k * n].reshape(k, n).astype(np.float64) * np.hanning(n)
    espectro = np.mean(np.abs(np.fft.rfft(bloques, axis=1)) ** 2, axis=0)
    f = np.fft.rfftfreq(n, 1 / hz)
    bordes = np.arange(0.0, hz / 2 + ancho, ancho)
    energia = np.array([espectro[(f >= a) & (f < b)].sum() for a, b in zip(bordes[:-1], bordes[1:])])
    return bordes, energia


def franjas_con_musica(energia):
    """Marca las franjas donde la referencia tiene música de verdad y no solo su ruido de fondo.

    Una franja cuenta si está a menos de 90 dB de la más fuerte y al menos 10 dB por encima
    del ruido de fondo (el nivel de las franjas más calladas).
    """
    nivel = 10 * np.log10(energia + 1e-300)
    piso = np.percentile(nivel, 5)
    return (nivel >= nivel.max() - 90) & (nivel >= piso + 10)


def corte_de_agudos(ref_mono, ver_mono, hz):
    """Desde qué frecuencia la copia ya no conserva casi nada de lo que tenía la referencia.

    Devuelve (corte, tope). «corte» es None si la copia conserva todo. «tope» es hasta dónde
    llega la música de la propia referencia.

    Solo se comparan las franjas donde la referencia tiene música. En las demás solo hay ruido
    de fondo: ahí no hay nada que perder, y compararlas hacía creer que ninguna copia recortaba.
    """
    largo = min(len(ref_mono), len(ver_mono))
    if largo < 4 * 4096:
        return None, None
    bordes, e_ref = energia_por_franjas(ref_mono[:largo], hz)
    _, e_ver = energia_por_franjas(ver_mono[:largo], hz)
    musica = franjas_con_musica(e_ref)
    if not musica.any():
        return None, None
    tope = float(bordes[int(np.max(np.nonzero(musica)[0])) + 1])
    vivas = musica & (e_ver >= 0.01 * e_ref)      # la copia conserva al menos el 1 % de la energía
    if not vivas.any():
        return None, tope
    ultima = float(bordes[int(np.max(np.nonzero(vivas)[0])) + 1])
    return (None if ultima >= tope else ultima), tope


def sonoridad(wav):
    """Sonoridad en LUFS (qué tan fuerte se percibe) y pico real, medidos por ffmpeg."""
    _, err = correr(["ffmpeg", "-hide_banner", "-nostats", "-i", wav,
                     "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    texto = err.decode("utf-8", "replace")
    j = json.loads(texto[texto.rindex("{"): texto.rindex("}") + 1])
    return float(j["input_i"]), float(j["input_tp"])


# ------------------------------------------------------------- copia exacta

def copia_exacta(ref_wav, ref, canales, flow_py):
    """Pasa la referencia por un códec sin pérdida y comprueba que regresa idéntica."""
    original = ref_wav.read_bytes()
    if flow_py and Path(flow_py).is_file():
        try:
            archivo = TRABAJO / "ref.flow"
            vuelta = TRABAJO / "ref_vuelta_flow.wav"
            entorno = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")   # no escribir nada en la carpeta de FLOW
            for paso, origen, destino in (("encode", ref_wav, archivo), ("decode", archivo, vuelta)):
                subprocess.run([sys.executable, "-B", str(flow_py), paso, str(origen), str(destino)],
                               check=True, capture_output=True, timeout=900, env=entorno)
            if vuelta.read_bytes() == original:
                return {"via": "flow", "via_nombre": "tu códec FLOW", "bytes": archivo.stat().st_size}
            print("  AVISO: FLOW no devolvió el mismo archivo. Uso FLAC para la copia exacta.")
        except Exception as e:  # noqa: BLE001 (queremos seguir con FLAC pase lo que pase)
            print(f"  Aviso: no pude usar FLOW ({type(e).__name__}). Uso FLAC para la copia exacta.")
    flac = TRABAJO / "ref.flac"
    correr(["ffmpeg", "-v", "error", "-y", "-i", ref_wav, "-c:a", "flac", flac])
    if not np.array_equal(leer_f32(flac, canales), ref):
        raise SystemExit("La copia FLAC no salió idéntica. Algo anda mal; no sigo.")
    return {"via": "flac", "via_nombre": "FLAC", "bytes": flac.stat().st_size}


# -------------------------------------------------------------------- flujo

def leer_argumentos():
    p = argparse.ArgumentParser(description="Prepara el audio para la prueba de oído a ciegas.")
    p.add_argument("cancion", help="Ruta de tu canción (de preferencia WAV o FLAC)")
    p.add_argument("--inicio", default="auto", help="Segundo donde empieza el tramo, o 'auto' para elegir el más exigente")
    p.add_argument("--duracion", type=float, default=15.0, help="Segundos del tramo (entre 5 y 30; por defecto 15)")
    p.add_argument("--flow", default=str(FLOW_POR_DEFECTO), help="Ruta de tu flow.py, para la copia exacta")
    p.add_argument("--nota", default="", help="Aviso sobre esta canción que quieras ver en la página")
    p.add_argument("--conservar", action="store_true", help="No borrar la carpeta 'trabajo' al terminar")
    return p.parse_args()


def main():
    a = leer_argumentos()
    fuente = Path(a.cancion).expanduser()
    if not fuente.is_file():
        raise SystemExit(f"No encuentro el archivo: {fuente}")
    for programa in ("ffmpeg", "ffprobe"):
        if shutil.which(programa) is None:
            raise SystemExit(f"Falta {programa} en este equipo.")

    # Carpetas limpias (solo se tocan las de esta herramienta).
    if TRABAJO.exists():
        shutil.rmtree(TRABAJO)
    TRABAJO.mkdir()
    DATOS.mkdir(exist_ok=True)
    for viejo in list(DATOS.glob("audio-*.js")) + list(DATOS.glob("manifiesto.js")):
        viejo.unlink()

    # 1. Leer la canción y escoger el tramo --------------------------------
    info = sondear(fuente)
    print(f"Canción: {fuente.name}")
    print(f"  {info['codec']}, {info['hz']} Hz, {info['canales']} canal(es), {info['bits'] or '?'} bits, {info['segundos']:.1f} s")
    hz = info["hz"] if info["hz"] in TASAS_MP3 else 48000
    canales = min(info["canales"], 2)
    bits = 24 if info["bits"] > 16 else 16
    opciones = []
    if hz != info["hz"]:
        opciones += ["-af", f"aresample={hz}"]
        print(f"  Aviso: el MP3 no acepta {info['hz']} Hz; trabajo a {hz} Hz.")
    if info["canales"] > 2:
        opciones += ["-ac", "2"]
        print("  Aviso: mezclo a dos canales (estéreo).")

    completa = leer_f32(fuente, canales, opciones)
    total = len(completa) / hz
    dur = min(max(a.duracion, 5.0), 30.0, total)
    if a.inicio == "auto":
        inicio, eleccion = elegir_tramo(completa.mean(axis=1), hz, dur), "auto"
    else:
        inicio, eleccion = float(a.inicio.replace(",", ".")), "manual"
    inicio = max(0.0, min(inicio, total - dur))
    i0 = int(round(inicio * hz))
    tramo = completa[i0: i0 + int(round(dur * hz))]
    del completa
    print(f"  Tramo: del segundo {inicio:.0f} al {inicio + dur:.0f}"
          + (" (elegido solo: es el que tiene más agudos)" if eleccion == "auto" else ""))

    ref_bytes, enteros = wav_entero(tramo, hz, bits)
    ref_wav = TRABAJO / "ref.wav"
    ref_wav.write_bytes(ref_bytes)
    ref = (enteros / float(1 << (bits - 1))).astype(np.float32)   # la referencia, como números entre -1 y 1
    ref_mono = ref.mean(axis=1)
    _, musica_hasta = corte_de_agudos(ref_mono, ref_mono, hz)     # hasta dónde llegan los agudos del original

    # 2 a 4. Copias con pérdida: crear, alinear, igualar volumen, medir ------
    versiones = []
    for kbps in [KBPS_CALENTAMIENTO] + KBPS_SOBRES:
        mp3 = TRABAJO / f"mp3-{kbps}.mp3"
        correr(["ffmpeg", "-v", "error", "-y", "-i", ref_wav, "-c:a", "libmp3lame",
                "-b:a", f"{kbps}k", "-map_metadata", "-1", mp3])
        v = leer_f32(mp3, canales)
        atraso = desfase(ref_mono, v.mean(axis=1))
        v = alinear(v, atraso, len(ref))
        if desfase(ref_mono, v.mean(axis=1)) != 0:
            raise SystemExit(f"No pude alinear la copia de {kbps} kbps. No sigo: la prueba no sería justa.")
        escala, _ = medir(ref, v, hz)
        if not 0.5 < escala < 2.0:
            raise SystemExit(f"La copia de {kbps} kbps salió con un volumen rarísimo (x{escala:.3f}). No sigo.")
        compensacion = -a_db(escala)
        if abs(compensacion) > 0.02:
            v = (v / escala).astype(np.float32)        # se le devuelve el volumen que le quitó el codificador
        else:
            compensacion = 0.0
        _, dif_db = medir(ref, v, hz)
        versiones.append({
            "id": f"mp3-{kbps}",
            "papel": "calentamiento" if kbps == KBPS_CALENTAMIENTO else "sobre",
            "nombre": f"MP3 a {kbps} kbps",
            "kbps": kbps,
            "exacta": False,
            "bytes": mp3.stat().st_size,
            "veces_menos": round(len(ref_bytes) / mp3.stat().st_size, 1),
            "atraso_corregido": int(atraso),
            "compensacion_db": round(compensacion, 2),
            "diferencia_db": None if dif_db is None else round(dif_db, 1),
            "corte_hz": corte_de_agudos(ref_mono, v.mean(axis=1), hz)[0],
            "datos": v,
        })
        print(f"  MP3 {kbps:>3} kbps: atraso corregido {atraso} muestras, volumen ajustado {compensacion:+.2f} dB")

    # 5. Copia exacta ------------------------------------------------------
    exacta = copia_exacta(ref_wav, ref, canales, a.flow)
    versiones.append({
        "id": "exacta", "papel": "sobre", "exacta": True,
        "nombre": f"Copia exacta (pasó por {exacta['via_nombre']})",
        "via": exacta["via"], "via_nombre": exacta["via_nombre"],
        "bytes": exacta["bytes"],
        "porcentaje_del_wav": round(100 * exacta["bytes"] / len(ref_bytes), 1),
        "atraso_corregido": 0, "compensacion_db": 0.0, "diferencia_db": None, "corte_hz": None,
        "datos": ref.copy(),
    })
    print(f"  Copia exacta por {exacta['via_nombre']}: regresó idéntica "
          f"({100 * exacta['bytes'] / len(ref_bytes):.0f} % del tamaño del WAV)")

    # Margen común: se baja todo por igual para que ningún pico sature al reproducir.
    pico = max(float(np.max(np.abs(v["datos"]))) for v in versiones)
    pico = max(pico, float(np.max(np.abs(ref))))
    margen_db = round(-(max(0.0, a_db(pico)) + 1.0), 2)

    # 6. Sonoridad y archivos para la página --------------------------------
    def guardar(ident, datos):
        wav = wav_f32(datos, hz)
        (TRABAJO / f"final-{ident}.wav").write_bytes(wav)
        texto = base64.b64encode(wav).decode("ascii")
        (DATOS / f"audio-{ident}.js").write_text(
            f'(window.__audioPrueba = window.__audioPrueba || {{}})[{json.dumps(ident)}] = "{texto}";\n',
            encoding="ascii")
        return sonoridad(TRABAJO / f"final-{ident}.wav")

    lufs_ref, pico_real_ref = guardar("ref", ref)
    for v in versiones:
        lufs, _ = guardar(v["id"], v.pop("datos"))
        v["sonoridad_dif_lu"] = round(lufs - lufs_ref, 2)

    creado = datetime.now().isoformat(timespec="seconds")
    sha_ref = hashlib.sha256(ref_bytes[44:]).hexdigest()
    manifiesto = {
        "version": 1,
        "creado": creado,
        "huella": hashlib.sha256((sha_ref + creado).encode()).hexdigest()[:16],
        "cancion": fuente.name,
        "nota": a.nota,
        "fuente": {"codec": info["codec"], "hz": info["hz"], "canales": info["canales"], "bits": info["bits"]},
        "tramo": {"inicio_s": inicio, "duracion_s": len(ref) / hz, "eleccion": eleccion},
        "hz": hz, "canales": canales, "bits": bits, "muestras": int(len(ref)),
        "margen_db": margen_db,
        "referencia": {"id": "ref", "sha256_pcm": sha_ref, "bytes_wav": len(ref_bytes),
                       "sonoridad_lufs": lufs_ref, "pico_real_db": pico_real_ref,
                       "musica_hasta_hz": musica_hasta},
        "condiciones": versiones,
    }
    (DATOS / "manifiesto.js").write_text(
        "window.__manifiestoPrueba = " + json.dumps(manifiesto, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")

    if not a.conservar:
        shutil.rmtree(TRABAJO)

    # Resumen --------------------------------------------------------------
    print()
    print(f"Referencia: {lufs_ref:.1f} LUFS, pico real {pico_real_ref:.1f} dB. Margen común al reproducir: {margen_db} dB")
    print(f"{'Copia':<34}{'Volumen vs. original':>22}{'Recorta agudos desde':>24}{'Tamaño':>12}")
    for v in versiones:
        corte = f"{v['corte_hz'] / 1000:.2f} kHz" if v["corte_hz"] else "no recorta"
        peso = f"1/{v['veces_menos']:.0f}" if not v["exacta"] else f"{v['porcentaje_del_wav']:.0f} %"
        print(f"{v['nombre']:<34}{v['sonoridad_dif_lu']:>+19.2f} LU{corte:>24}{peso:>12}")
    if musica_hasta:
        print(f"El original tiene música hasta unos {musica_hasta / 1000:.2f} kHz.")
    # La regla de una prueba justa: ninguna copia debe sonar más de 0.1 LU más fuerte o más bajo.
    fuera = [v for v in versiones if abs(v["sonoridad_dif_lu"]) > 0.1]
    for v in fuera:
        print(f"AVISO: {v['nombre']} quedó a {v['sonoridad_dif_lu']:+.2f} LU del original; la regla es 0.1 como máximo.")
    if not fuera:
        print("Volumen: todas las copias quedaron a 0.1 LU o menos del original.")
    megas = sum(f.stat().st_size for f in DATOS.iterdir()) / 1e6
    print(f"\nListo: {megas:.0f} MB en la carpeta 'datos'. Ahora abre index.html.")


if __name__ == "__main__":
    main()
