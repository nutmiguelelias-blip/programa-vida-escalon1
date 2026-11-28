# -*- coding: utf-8 -*-
r"""
Prepara la sala de escucha: todas las versiones del mismo tramo de 15 segundos,
alineadas muestra por muestra y con el volumen igualado, para oírlas lado a lado.

Grupos:
  base              el original y FLOW puro (ida y vuelta por el modo nativo de FLOW)
  codecs            códecs con pérdida: MP3, Opus, AAC y Vorbis a varias calidades
  reconstrucciones  lo que se recupera EXACTO: MP3 + ficha FLOW, y el WAV regenerado desde su MP3 fuente
  volumen           subir el volumen: la subida exacta, el limitador del FLOW nuevo y el normalizador de ffmpeg
  espacial          la misma música colocada en el espacio: estéreo compatible, para audífonos y con la cabeza girada
  entender          lo que cada MP3 tiró, hecho sonido, y la fórmula aplicada a la copia (ruido)

Uso:  python preparar_sala.py
"""
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "prueba-de-oido"))
sys.path.insert(0, str(AQUI.parents[1] / "flor-que-regresa"))
import preparar as P    # noqa: E402  medidas ya probadas en la prueba de oído (alinear, medir, corte de agudos...)
import formula          # noqa: E402  F_{2c+1,c} y Toroide C-4

DATOS = AQUI / "datos"
TRABAJO = AQUI / "trabajo"
SHOW = Path(r"D:\antigravity-trabajo\showcase-flow-canciones")
WAV = SHOW / "04_Regalo_VIDA_Humanidad_Original.wav"
MP3_FUENTE = SHOW / "04_Regalo_VIDA_Humanidad_fuente.mp3"
CAJA_S = Path(r"D:\antigravity-trabajo\apuesta-reconstruccion\G-S\material")   # mismo tramo y mismo MP3 de 64 kbps que la apuesta
FLOW = Path(os.environ.get("FLOW_PY", str(Path(__file__).resolve().parents[2] / "musica-flow" / "reproductor" / "codec" / "flow.py")))
CAJA_V = Path(r"D:\antigravity-trabajo\apuesta-volumen\G-JUEZ")                    # audios de la apuesta del volumen
AUDITORIA_V = AQUI.parents[1] / "volumen" / "lado-claude" / "auditoria-volumen.json"   # lo que pesa cada forma, ya auditado
PROTO_4D = Path(r"D:\antigravity-trabajo\apuesta-4d\JUEZ\material\oculta\prototipo")       # audios de la apuesta 4D

HZ, CANALES, TRAMAS = 48000, 2, 720000
INICIO = 101 * HZ          # segundos 101 a 116 de la pista 04

# Códec, codificador de ffmpeg, extensión del archivo y calidades (kbps).
CODECS = [
    ("MP3", "libmp3lame", "mp3", [32, 64, 96, 128, 192]),
    ("Opus", "libopus", "opus", [32, 64, 96]),
    ("AAC", "aac", "m4a", [64, 128]),
    ("Vorbis", "libvorbis", "ogg", [64, 128]),
]


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def flow(*orden, limite=900) -> str:
    """Llama a tu flow.py sin escribir nada en su carpeta."""
    entorno = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    r = subprocess.run([sys.executable, "-B", str(FLOW), *[str(a) for a in orden]],
                       capture_output=True, timeout=limite, env=entorno)
    if r.returncode:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[-500:])
    return r.stdout.decode("utf-8", "replace")


def ida_y_vuelta_flow(wav: Path, modos):
    """Codifica con FLOW en cada modo, vuelve a abrir y comprueba que regresa el archivo idéntico."""
    original = wav.read_bytes()
    salida = {}
    for modo in modos:
        arch = TRABAJO / f"{wav.stem}-{modo}.flow"
        vuelta = TRABAJO / f"{wav.stem}-{modo}-vuelta.wav"
        try:
            flow("encode-music", "--mode", modo, wav, arch)
            flow("decode-music", arch, vuelta)
            salida[modo] = {"bytes": arch.stat().st_size, "exacto": vuelta.read_bytes() == original}
            try:
                salida[modo]["inspeccion"] = " ".join(flow("inspect", arch).split())[:400]
            except Exception:  # noqa: BLE001
                pass
        except Exception as e:  # noqa: BLE001
            salida[modo] = {"error": str(e)[:200]}
    return salida


def main():
    if TRABAJO.exists():
        shutil.rmtree(TRABAJO)
    TRABAJO.mkdir()
    DATOS.mkdir(exist_ok=True)
    for viejo in list(DATOS.glob("audio-*.js")) + list(DATOS.glob("manifiesto.js")):
        viejo.unlink()

    # ---------------------------------------------------------------- el original
    import wave
    w = wave.open(str(WAV), "rb")
    w.setpos(INICIO)
    X = np.frombuffer(w.readframes(TRAMAS), dtype="<i2").reshape(-1, CANALES).copy()
    w.close()
    assert X.tobytes() == (CAJA_S / "original.pcm").read_bytes(), "el tramo no coincide con el de la apuesta"
    ref = (X / 32768.0).astype(np.float32)
    ref_mono = ref.mean(axis=1)
    ref_bytes, _ = P.wav_entero(ref, HZ, 16)
    ref_wav = TRABAJO / "ref.wav"
    ref_wav.write_bytes(ref_bytes)
    huella_x = sha(X.tobytes())
    versiones = []

    def exacta(ident, grupo, nombre, enteros, nota, **mas):
        igual = enteros.tobytes() == X.tobytes()
        versiones.append(dict(id=ident, grupo=grupo, nombre=nombre, exacta=bool(igual), sha256_pcm=sha(enteros.tobytes()),
                              nota=nota, formato="i16", datos=(enteros / 32768.0).astype(np.float32), **mas))
        print(f"  {nombre}: {'mismos números que el original' if igual else 'DISTINTA del original'}")

    exacta("original", "base", "Original (WAV)", X, "Los números de partida: el tramo tal como está en tu WAV.",
           bytes=len(ref_bytes))

    # ----------------------------------------------------------------- FLOW puro
    modos = ida_y_vuelta_flow(ref_wav, ["enigma-native", "enigma-pareja", "auto"])
    print("  FLOW:", {k: v.get("bytes", v.get("error")) for k, v in modos.items()})
    puro = modos.get("enigma-native", {})
    if puro.get("exacto"):
        vuelta = (TRABAJO / "ref-enigma-native-vuelta.wav").read_bytes()
        enteros = np.frombuffer(vuelta[44:], dtype="<i2").reshape(-1, CANALES)
        mejor = min((v["bytes"] for v in modos.values() if v.get("exacto")), default=puro["bytes"])
        exacta("flow", "base", "FLOW puro", enteros,
               f"Codificado con el modo nativo de FLOW y vuelto a abrir. Pesa el {100 * puro['bytes'] / len(ref_bytes):.0f} % del WAV. "
               f"Cuando FLOW elige solo su mejor opción, este tramo queda en {mejor / 1e6:.2f} MB.",
               bytes=puro["bytes"], modos_flow=modos)
    else:
        print("  AVISO: el modo nativo de FLOW no regresó idéntico o falló:", puro)

    # ------------------------------------------------------- códecs con pérdida
    abiertos = {}
    for codec, codificador, ext, calidades in CODECS:
        for kbps in calidades:
            ident = f"{codec.lower()}-{kbps}"
            arch = TRABAJO / f"{ident}.{ext}"
            if ident == "mp3-64":
                shutil.copyfile(CAJA_S / "pista.mp3", arch)      # el mismo MP3 de la apuesta
            else:
                P.correr(["ffmpeg", "-v", "error", "-y", "-i", ref_wav, "-c:a", codificador,
                          "-b:a", f"{kbps}k", "-map_metadata", "-1", arch])
            v = P.leer_f32(arch, CANALES)
            atraso = P.desfase(ref_mono, v.mean(axis=1))
            v = P.alinear(v, atraso, len(ref))
            if P.desfase(ref_mono, v.mean(axis=1)) != 0:
                raise SystemExit(f"No pude alinear {ident}.")
            escala, _ = P.medir(ref, v, HZ)
            compensacion = -P.a_db(escala)
            if abs(compensacion) > 0.1:                       # solo si el codificador cambió el volumen de verdad
                v = (v / escala).astype(np.float32)
            else:
                compensacion = 0.0
            _, dif_db = P.medir(ref, v, HZ)
            corte, _ = P.corte_de_agudos(ref_mono, v.mean(axis=1), HZ)
            abiertos[ident] = v
            versiones.append(dict(id=ident, grupo="codecs", nombre=f"{codec} a {kbps} kbps", codec=codec, kbps=kbps,
                                  exacta=False, bytes=arch.stat().st_size,
                                  veces_menos=round(len(ref_bytes) / arch.stat().st_size, 1),
                                  atraso_corregido=int(atraso), compensacion_db=round(compensacion, 2),
                                  error_db=None if dif_db is None else round(dif_db, 1),
                                  corte_hz=corte, nota="", formato="f32", datos=v))
            print(f"  {codec} {kbps} kbps: {arch.stat().st_size} bytes, atraso {atraso}, volumen {compensacion:+.2f} dB, "
                  f"corte {corte}, error {dif_db:.1f} dB")

    # ---------------------------------------------------------- reconstrucciones
    # 1) MP3 de 64 kbps + ficha FLOW. La ficha es lo que le falta al MP3 para volver a ser el original.
    mp3_64 = TRABAJO / "mp3-64.mp3"
    Y = np.frombuffer(P.correr(["ffmpeg", "-v", "error", "-i", mp3_64, "-f", "s16le", "-c:a", "pcm_s16le", "-"])[0],
                      dtype="<i2").reshape(-1, CANALES)
    assert Y.tobytes() == (CAJA_S / "decodificada.pcm").read_bytes(), "la decodificación cambió"
    resto = X.astype(np.int32) - Y.astype(np.int32)
    assert int(np.abs(resto).max()) <= 32767
    resto_bytes, _ = P.wav_entero(resto / 32768.0, HZ, 16)
    resto_wav = TRABAJO / "ficha.wav"
    resto_wav.write_bytes(resto_bytes)
    fichas = ida_y_vuelta_flow(resto_wav, ["enigma-pareja", "enigma-native"])
    buenas = {k: v for k, v in fichas.items() if v.get("exacto")}
    if buenas:
        modo = min(buenas, key=lambda k: buenas[k]["bytes"])
        vuelta = (TRABAJO / f"ficha-{modo}-vuelta.wav").read_bytes()
        resto2 = np.frombuffer(vuelta[44:], dtype="<i2").reshape(-1, CANALES).astype(np.int32)
        X2 = (Y.astype(np.int32) + resto2).astype(np.int16)
        ficha_bytes, mp3_bytes = buenas[modo]["bytes"], mp3_64.stat().st_size
        directo = min((v["bytes"] for v in modos.values() if v.get("exacto")), default=0)
        exacta("mp3-64-ficha", "reconstrucciones", "MP3 de 64 kbps + ficha FLOW", X2,
               f"El MP3 pesa {mp3_bytes / 1e3:.0f} kB y la ficha {ficha_bytes / 1e6:.2f} MB. Juntos devuelven el original exacto. "
               f"FLOW directo sobre el original pesa {directo / 1e6:.2f} MB.",
               bytes=mp3_bytes + ficha_bytes, partes={"mp3": mp3_bytes, "ficha": ficha_bytes}, modos_flow=fichas)
    else:
        print("  AVISO: FLOW no pudo guardar la ficha:", fichas)

    # 2) Caso derivado: el WAV se regenera desde el MP3 del que salió.
    pcm = P.correr(["ffmpeg", "-v", "error", "-i", MP3_FUENTE, "-ar", "48000", "-c:a", "pcm_s16le", "-f", "s16le", "-"])[0]
    derivado = np.frombuffer(pcm[INICIO * 4:(INICIO + TRAMAS) * 4], dtype="<i2").reshape(-1, CANALES)
    exacta("derivado", "reconstrucciones", "Regenerado desde el MP3 fuente", derivado,
           f"La pista completa se regenera desde su MP3 de 128 kbps ({MP3_FUENTE.stat().st_size / 1e6:.2f} MB) con una sola orden de ffmpeg. "
           "Este es el mismo tramo, cortado de esa regeneración.",
           bytes=MP3_FUENTE.stat().st_size, pista_completa=True)

    # ------------------------------------------------------------ subir el volumen
    # Los audios salen de la caja del juez de la apuesta del volumen (se auditaron aparte).
    # En este grupo el volumen NO se iguala: es justo lo que se quiere oír. Para juzgar si el sonido
    # cambió de carácter, cada limitador lleva además una copia bajada hasta sonar igual que el original.
    if (CAJA_V / "audios").is_dir():
        def leer_caja(nombre):
            with wave.open(str(CAJA_V / "audios" / nombre), "rb") as wv:
                return np.frombuffer(wv.readframes(wv.getnframes()), dtype="<i2").reshape(-1, CANALES)

        assert leer_caja("01_original_sin_cambio.wav").tobytes() == X.tobytes(), "la caja del volumen usa otro tramo"
        pasos = {}
        if AUDITORIA_V.is_file():
            pasos = json.loads(AUDITORIA_V.read_text(encoding="utf-8")).get("C_codec_nuevo", {}).get("pasos", {})
        subidas = [
            ("vol-exacto", "02_lineal_exacto_0dbfs.wav", "Subida exacta", pasos.get("lineal_exacto", {}).get("bytes"), False,
             "Cada número se multiplicó por 32767/30081 y se redondeó: es todo lo que cabe en 16 bits sin saturar. "
             "Se deshace exacto, no se pierde ningún número del original."),
            ("vol-limitador", "03_limitador_flow_techo_m1dbfs.wav", "Limitador del FLOW nuevo",
             pasos.get("limitador_con_original_guardado", {}).get("bytes"), True,
             "El códec nuevo sube 3 dB y solo redondea los picos para que nada pase de -1 dBFS. Este audio solo ya no se puede "
             "deshacer; por eso el archivo FLOW guarda el original más una receta de 24 bytes, y así sí regresa exacto."),
            ("vol-loudnorm", "04_loudnorm_ffmpeg_techo_m1dbfs.wav", "Normalizador de ffmpeg", None, True,
             "La herramienta de siempre (loudnorm de ffmpeg, dos pasadas), para comparar. No se puede deshacer."),
        ]
        for ident, archivo, nombre, peso_flow, con_copia, nota in subidas:
            enteros = leer_caja(archivo)
            datos = (enteros / 32768.0).astype(np.float32)
            extra = {"bytes": peso_flow} if peso_flow else {}
            versiones.append(dict(id=ident, grupo="volumen", nombre=nombre, exacta=False, nota=nota, formato="i16", datos=datos, **extra))
            if con_copia:
                versiones.append(dict(id=ident + "-igual", grupo="volumen", nombre=nombre + ", al mismo volumen", exacta=False, igualar=True,
                                      nota="El mismo audio de la tecla anterior, bajado hasta sonar igual de fuerte que el original. Sirve para "
                                           "oír si cambió el carácter del sonido sin que el volumen engañe: lo más fuerte casi siempre parece mejor.",
                                      formato="f32", datos=datos.copy()))
            print(f"  {nombre}: pico {int(np.abs(enteros.astype(np.int32)).max())} de 32767")
    else:
        print("  AVISO: no encontré la caja de la apuesta del volumen; ese grupo no se arma.")

    # ------------------------------------------------------------- sonido espacial
    # Salen de las cajas de la apuesta 4D (se auditaron aparte). No son los mismos números que el original:
    # es la misma música colocada en el espacio. Se igualan en volumen al original para comparar el
    # carácter del sonido y no qué tan fuerte suena.
    if PROTO_4D.is_dir():
        espaciales = [
            ("esp-base", "estereo_normal_4d.wav", "Estéreo compatible", "en cualquier equipo",
             "Lo que suena en un reproductor normal: la mezcla estéreo que acompaña al campo de 4 canales. Junto con su ficha, "
             "el campo completo regresa exacto, número por número."),
            ("esp-audifonos", "binaural_3dt_d2.wav", "Espacial para audífonos", "con audífonos",
             "El campo de 4 canales convertido a dos oídos con un modelo sencillo de cabeza. Un halo da una vuelta completa en los "
             "15 segundos y hay una capa de sonido arriba. Es un efecto calculado: nadie ha comprobado todavía que se perciba así."),
            ("esp-girado", "render_rotado_90deg.wav", "Espacial, con la cabeza girada", "con audífonos",
             "El mismo campo, como si giraras la cabeza 90 grados y miraras 30 grados hacia arriba. Esto solo se puede calcular "
             "teniendo el campo de 4 canales; con el estéreo solo, no."),
        ]
        for ident, archivo, nombre, dato, nota in espaciales:
            with wave.open(str(PROTO_4D / archivo), "rb") as wv:
                enteros = np.frombuffer(wv.readframes(wv.getnframes()), dtype="<i2").reshape(-1, CANALES)
            assert len(enteros) == TRAMAS, "el audio espacial no mide lo mismo que el tramo"
            versiones.append(dict(id=ident, grupo="espacial", nombre=nombre, exacta=False, igualar=True, dato=dato, nota=nota,
                                  formato="f32", datos=(enteros / 32768.0).astype(np.float32)))
            print(f"  {nombre}: pico {int(np.abs(enteros.astype(np.int32)).max())} de 32767")
    else:
        print("  AVISO: no encontré la caja de la apuesta 4D; el grupo espacial no se arma.")

    # ------------------------------------------------- para entender qué se pierde
    for kbps in (64, 128):
        d = (ref.astype(np.float64) - abiertos[f"mp3-{kbps}"].astype(np.float64)).astype(np.float32)
        nivel = 10 * float(np.log10(np.mean(d.astype(np.float64) ** 2) / np.mean(ref.astype(np.float64) ** 2)))
        versiones.append(dict(id=f"resto-{kbps}", grupo="entender", nombre=f"Lo que tiró el MP3 de {kbps} kbps", exacta=False,
                              nota=f"El original menos la copia: lo que el MP3 no guardó. Suena {abs(nivel):.0f} dB más bajo que la música. "
                                   "Esto es lo que tiene que cargar la ficha.",
                              nivel_db=round(nivel, 1), formato="f32", datos=d))
    revuelto = formula.toroide_C4(Y.astype(np.uint16).ravel(), 16).astype(np.uint16).view(np.int16).reshape(-1, CANALES)
    versiones.append(dict(id="formula", grupo="entender", nombre="La fórmula aplicada a la copia", exacta=False, ganancia_db=-24.0,
                          nota="El Toroide C-4 aplicado directo a las muestras del MP3 de 64 kbps. Sale ruido, porque la fórmula revuelve "
                               "los números sin perder ninguno: no puede traer de vuelta lo que el MP3 tiró. Va bajado 24 dB para cuidar "
                               "tus oídos. No es así como FLOW usa la fórmula.",
                          muestras_iguales_al_original=int(np.count_nonzero(revuelto == X)),
                          formato="f32", datos=(revuelto / 32768.0).astype(np.float32)))

    # --------------------------------------------- sonoridad, margen común y archivos
    def a_wav(v):
        return P.wav_entero(v["datos"], HZ, 16)[0] if v["formato"] == "i16" else P.wav_f32(v["datos"], HZ)

    lufs_ref = None
    for v in versiones:
        final = TRABAJO / f"final-{v['id']}.wav"
        final.write_bytes(a_wav(v))
        lufs, _ = P.sonoridad(final)
        if v["id"] == "original":
            lufs_ref = lufs
        dif = lufs - lufs_ref
        # Ajuste fino: si una copia quedó a más de 0,05 LU del original, se le corrige justo esa diferencia.
        if (v["grupo"] == "codecs" or v.get("igualar")) and abs(dif) > 0.05:
            v["datos"] = (v["datos"] * 10 ** (-dif / 20)).astype(np.float32)
            v["compensacion_db"] = round(v.get("compensacion_db", 0.0) - dif, 2)
            dif = 0.0
        v["sonoridad_dif_lu"] = round(dif, 2)
        coma = lambda n: f"{n:.1f}".replace(".", ",")             # noqa: E731  en español el decimal va con coma
        if v["grupo"] == "espacial" and v.get("compensacion_db"):
            c = v["compensacion_db"]
            v["nota"] += f" Se le {'subieron' if c > 0 else 'bajaron'} {coma(abs(c))} dB para igualar el volumen."
            print(f"  {v['nombre']}: {c:+.2f} dB para igualar")
        if v["grupo"] == "volumen":                               # el letrero corto de cada tecla de este grupo
            if v.get("igualar"):
                v["dato"] = "igualado al original"
                v["nota"] += f" Se bajó {coma(abs(v.get('compensacion_db', 0.0)))} dB."
            else:
                v["dato"] = f"+{coma(dif)} LU más fuerte"
            print(f"  {v['nombre']}: {v['dato']}")

    pico = max(float(np.max(np.abs(v["datos"]))) * 10 ** (v.get("ganancia_db", 0.0) / 20) for v in versiones)
    margen_db = round(-(max(0.0, P.a_db(pico)) + 1.0), 2)
    megas = 0.0
    for v in versiones:
        wav = a_wav(v)
        v.pop("datos")
        v.pop("formato")
        texto = base64.b64encode(wav).decode("ascii")
        destino = DATOS / f"audio-{v['id']}.js"
        destino.write_text(f'(window.__audioSala = window.__audioSala || {{}})[{json.dumps(v["id"])}] = "{texto}";\n', encoding="ascii")
        megas += destino.stat().st_size / 1e6

    manifiesto = {
        "version": 1, "creado": datetime.now().isoformat(timespec="seconds"),
        "cancion": WAV.name, "tramo": {"inicio_s": INICIO / HZ, "duracion_s": TRAMAS / HZ},
        "hz": HZ, "canales": CANALES, "muestras": TRAMAS, "margen_db": margen_db,
        "wav_bytes": len(ref_bytes), "sha256_original": huella_x, "sonoridad_lufs": lufs_ref,
        "calidades": sorted({k for _, _, _, ks in CODECS for k in ks}), "codecs": [c[0] for c in CODECS],
        "versiones": versiones,
    }
    (DATOS / "manifiesto.js").write_text("window.__sala = " + json.dumps(manifiesto, ensure_ascii=False, indent=2) + ";\n",
                                         encoding="utf-8")
    shutil.rmtree(TRABAJO)
    print(f"\nListo: {len(versiones)} versiones, {megas:.0f} MB en 'datos'. Margen común {margen_db} dB. Abre index.html.")


if __name__ == "__main__":
    main()
