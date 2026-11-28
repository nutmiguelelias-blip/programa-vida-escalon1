# -*- coding: utf-8 -*-
"""Auditoría de la apuesta de la semilla (causa c: auditoría formal).

Al juez no se le cree: se vuelve a calcular. Este programa
  A) recompila las demostraciones de la negativa y del juez,
  B) comprueba con MI fórmula que los archivos grandes de prueba salen de verdad de la fórmula,
     y corre el reconstructor del juez en una carpeta aislada (sin el original a la vista),
  C) reconstruye la música real desde sus semillas, también con un decodificador ajeno (ffmpeg),
  D) revisa el control que no se puede encoger,
  E) prueba el códec nuevo desde la línea de comandos y repite las pruebas del juez.
Todo se hace sobre copias: las cajas son evidencia y no se tocan.
"""
import hashlib
import importlib.util
import json
import lzma
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
import zlib
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True                      # para no dejar archivos nuevos dentro de las cajas

JUEZ = Path(r"D:\antigravity-trabajo\apuesta-semilla\G-JUEZ")
NEGATIVA = Path(r"D:\antigravity-trabajo\apuesta-semilla\C-NEGATIVA")
FLOW_VIEJO = Path(r"D:\antigravity-trabajo\apuesta-volumen\G-JUEZ\material\herramientas\flow\flow.py")   # el FLOW de antes, sin tocar
WAV_ORIGINAL = Path(r"D:\antigravity-trabajo\apuesta-volumen\G-JUEZ\audios\01_original_sin_cambio.wav")
LEAN = r"D:\elan\toolchains\leanprover--lean4---v4.36.0\bin\lean.exe"
AQUI = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix="auditoria-semilla-"))
CASOS = JUEZ / "pruebas" / "reconstructor_casos"
ORIGINAL = (JUEZ / "material" / "audio" / "original.pcm").read_bytes()

informe = {}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def correr(orden, carpeta, espera=1500):
    r = subprocess.run([str(a) for a in orden], cwd=carpeta, capture_output=True, timeout=espera)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace")


# ------------------------------------------------------------------ A) las demostraciones
def compilar(origen: Path):
    carpeta = TMP / "lean"
    carpeta.mkdir(exist_ok=True)
    shutil.copyfile(origen, carpeta / origen.name)
    codigo, salida = correr([LEAN, origen.name], carpeta)
    texto = origen.read_text(encoding="utf-8")
    limpio = re.sub(r"--.*", "", re.sub(r"/-.*?-/", "", texto, flags=re.S))     # sin comentarios
    return {"codigo_de_salida": codigo,
            "axiomas": sorted(set(re.findall(r"propext|Classical\.choice|Quot\.sound|sorryAx|\w*ofReduceBool\w*|\w*trustCompiler\w*", salida))),
            "respuestas_de_axiomas": len(re.findall(r"depends on axioms|does not depend on any axioms", salida)),
            "sin_ningun_axioma": len(re.findall(r"does not depend on any axioms", salida)),
            "atajos_prohibidos": len(re.findall(r"\b(sorry|admit|native_decide|bv_decide)\b|^\s*axiom\b", limpio, re.M)),
            "errores": len(re.findall(r"\berror\b", salida)), "lineas": texto.count("\n") + 1}, texto


norm = lambda s: re.sub(r"\s+", " ", s).strip()
base = (JUEZ / "material" / "herramientas" / "Teoremas.lean").read_text(encoding="utf-8")
enunciados_base = [(n, norm(n + c)) for n, c in re.findall(r"^(?:def|theorem) (\S+)(.*?):=", base, re.S | re.M)]
lean = {}
for nombre, ruta in (("negativa", NEGATIVA / "pruebas" / "Negativa.lean"), ("juez", JUEZ / "pruebas" / "Dictamen.lean")):
    fila, texto = compilar(ruta)
    fila["enunciados_base_intactos"] = f"{sum(e in norm(texto) for _, e in enunciados_base)} de {len(enunciados_base)}"
    lean[nombre] = fila
CITADOS = ["semilla_sin_cota_cubre_todo", "cuenta_exacta_bytes", "imposible_acortar_todos_bytes_parcial", "imposible_acortar_todos_bits_parcial",
           "una_semilla_no_reconstruye_dos_distintos", "enumerador_constructivo_sobreyectivo", "enumListaBytes_sobreyectiva",
           "indice_catalogo_no_acorta_bytes", "familia_generadora_si_reconstruye", "reconstruccion_con_ficha_sii", "biyeccion_no_crea_semillas",
           "no_recurrencia_un_estado_con_biyeccion", "diagonal_infinita_bytes", "semilla_finita_define_secuencia_concreta",
           "conteo_no_refuta_objeto_concreto", "contar_decodificador_y_semilla", "contar_decodificador_y_semilla_bits", "contingencia_sin_definiciones"]
texto_juez = (JUEZ / "pruebas" / "Dictamen.lean").read_text(encoding="utf-8")
faltan = [n for n in CITADOS if not re.search(r"^\s*theorem\s+(?:Dictamen\.)?" + re.escape(n) + r"\b", texto_juez, re.M)]
lean["teoremas_que_cita_el_dictamen"] = {"citados": len(CITADOS), "no_encontrados": faltan}
informe["A_demostraciones"] = lean

# ------------------------------------------------------------------ B) semillas diminutas
spec = importlib.util.spec_from_file_location("formula", JUEZ / "material" / "herramientas" / "formula.py")
formula = importlib.util.module_from_spec(spec)
spec.loader.exec_module(formula)                    # mi fórmula, la que se entregó sellada como material

AISLADO = TMP / "aislado"                           # aquí NO hay carpeta material: el decodificador no puede mirar el original
shutil.copytree(JUEZ / "reconstructor", AISLADO / "reconstructor", ignore=shutil.ignore_patterns("_tmp_flac", "__pycache__"))
shutil.copytree(JUEZ / "codec_nuevo", AISLADO / "codec_nuevo", ignore=shutil.ignore_patterns("__pycache__"))


def leer_semilla(b: bytes):
    """Cabecera de 16 bytes (formato, tamaño y modo) + la carga: los números de la semilla."""
    magia, banderas, hz, canales, bits, tramas, modo = struct.unpack("<4sBIBBIB", b[:16])
    return {"magia": magia.decode("ascii", "replace"), "banderas": banderas, "hz": hz, "canales": canales, "bits": bits,
            "tramas": tramas, "modo": modo, "carga": b[16:]}


def reconstruir(semilla: Path, nombre: str):
    """Corre el reconstructor del juez en la carpeta aislada y devuelve los bytes que salieron."""
    shutil.copyfile(semilla, AISLADO / (nombre + ".sem"))
    codigo, salida = correr([sys.executable, "-B", "reconstructor/reconstructor.py", "decode", nombre + ".sem", nombre + ".pcm"], AISLADO)
    f = AISLADO / (nombre + ".pcm")
    return (f.read_bytes() if codigo == 0 and f.is_file() else None), salida[-200:]


def periodo(w):
    """Cada cuántas palabras se repite la órbita (0 si no se repite dentro del archivo)."""
    donde = np.flatnonzero(w[1:] == w[0])
    for i in donde[:50] + 1:
        if np.array_equal(w[i:], w[:-i]):
            return int(i)
    return 0


sinteticos = {}
for nombre in ("C4_2880k", "F16_2880k", "F16_8k", "F16_estereo", "LCG16"):
    objetivo = (CASOS / (nombre + ".orig.pcm")).read_bytes()
    semilla = (CASOS / (nombre + ".sem")).read_bytes()
    s = leer_semilla(semilla)
    w = np.frombuffer(objetivo, dtype="<u2").astype(np.int64)
    carga = s["carga"]
    if nombre == "C4_2880k":
        (x0,) = struct.unpack("<H", carga)
        regla = f"Toroide C-4 desde {x0}"
        fallos = int(np.count_nonzero(np.asarray(formula.toroide_C4(w[:-1])).astype(np.int64) != w[1:])) + int(w[0] != x0)
    elif nombre in ("F16_2880k", "F16_8k"):
        x0, c = struct.unpack("<HH", carga)
        regla = f"F con c = {c} desde {x0}"
        fallos = int(np.count_nonzero(np.asarray(formula.F_familia(w[:-1], c=c)).astype(np.int64) != w[1:])) + int(w[0] != x0)
    elif nombre == "F16_estereo":
        x0i, ci, x0d, cd = struct.unpack("<HHHH", carga)
        regla = f"F con c = {ci} desde {x0i} (izquierda) y c = {cd} desde {x0d} (derecha)"
        izq, der = w[0::2], w[1::2]
        fallos = (int(np.count_nonzero(np.asarray(formula.F_familia(izq[:-1], c=ci)).astype(np.int64) != izq[1:])) + int(izq[0] != x0i)
                  + int(np.count_nonzero(np.asarray(formula.F_familia(der[:-1], c=cd)).astype(np.int64) != der[1:])) + int(der[0] != x0d))
    else:
        x0, a, b = struct.unpack("<HHH", carga)
        regla = f"generador lineal: siguiente = ({a} x actual + {b}) mod 65536, desde {x0}"
        fallos = int(np.count_nonzero((a * w[:-1] + b) % 65536 != w[1:])) + int(w[0] != x0)
    salida, aviso = reconstruir(CASOS / (nombre + ".sem"), nombre)
    sinteticos[nombre] = {
        "bytes_de_la_semilla": len(semilla), "de_ellos_cabecera": 16, "de_ellos_numeros": len(carga), "bytes_que_reconstruye": len(objetivo),
        "regla": regla, "pasos_que_no_cumplen_mi_formula": fallos,
        "el_reconstructor_devuelve_el_objetivo_exacto": salida == objetivo, "aviso": "" if salida == objetivo else aviso,
        "se_repite_cada_palabras": periodo(w),
        "con_zlib_9": len(zlib.compress(objetivo, 9)),
        "con_xz_maximo": len(lzma.compress(objetivo, preset=9 | lzma.PRESET_EXTREME)),
    }
informe["B_semillas_diminutas"] = sinteticos

# ------------------------------------------------------------------ C) la música real
musica = {"original_sha256": sha(ORIGINAL), "original_bytes": len(ORIGINAL),
          "es_el_mismo_tramo_que_el_de_la_apuesta_del_volumen": ORIGINAL == Path(r"D:\antigravity-trabajo\apuesta-volumen\G-JUEZ\material\audio\original.pcm").read_bytes()}
for nombre in ("entrega_original_pcm_flac_full", "entrega_original_pcm_flac_subset", "entrega_original_pcm_nativo_lpc"):
    semilla = (CASOS / (nombre + ".sem")).read_bytes()
    s = leer_semilla(semilla)
    salida, aviso = reconstruir(CASOS / (nombre + ".sem"), nombre)
    fila = {"bytes_de_la_semilla": len(semilla), "porcentaje_del_original": round(100 * len(semilla) / len(ORIGINAL), 4), "modo": s["modo"],
            "el_reconstructor_devuelve_el_original_exacto": salida == ORIGINAL, "aviso": "" if salida == ORIGINAL else aviso}
    if s["carga"][:4] == b"fLaC":                    # la carga es un FLAC normal: lo puede abrir un programa ajeno
        (TMP / "carga.flac").write_bytes(s["carga"])
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(TMP / "carga.flac"), "-f", "s16le", "-c:a", "pcm_s16le", "-"], capture_output=True)
        fila["la_carga_es_un_flac_que_ffmpeg_abre_y_da_el_original"] = r.returncode == 0 and r.stdout == ORIGINAL
    musica[nombre] = fila
informe["C_musica_real"] = musica

# ------------------------------------------------------------------ D) el control que no se puede encoger
duro = (CASOS / "incompresible_sha256.orig.pcm").read_bytes()
sem = (CASOS / "incompresible_sha256.sem").read_bytes()
informe["D_control_incompresible"] = {"bytes_originales": len(duro), "bytes_de_la_semilla": len(sem), "la_semilla_es_el_archivo_mas_16_de_cabecera": sem[16:] == duro,
                                      "con_zlib_9": len(zlib.compress(duro, 9)), "con_xz_maximo": len(lzma.compress(duro, preset=9 | lzma.PRESET_EXTREME))}

# ------------------------------------------------------------------ E) el códec nuevo
T = TMP / "trabajo"          # aquí sí está el original: es donde se codifica
L = TMP / "limpio"           # aquí no: es donde se decodifica
T.mkdir()
L.mkdir()
NUEVO = AISLADO / "codec_nuevo" / "flow.py"
(T / "original.pcm").write_bytes(ORIGINAL)
shutil.copyfile(CASOS.parent / "codec_nuevo_casos" / "sint_F16_2880k.pcm", T / "sintetico.pcm")
SINTETICO = (T / "sintetico.pcm").read_bytes()
GEOMETRIA = ["--format", "s16le", "--rate", "48000", "--channels", "2"]
codec = {}


def ida_y_vuelta(entrada: str, modo: str, esperado: bytes):
    nombre = f"{Path(entrada).stem}-{modo}.flow"
    c, s = correr([sys.executable, "-B", NUEVO, "encode-pcm", entrada, nombre, *GEOMETRIA, "--mode", modo], T)
    if c != 0:
        return {"error_al_codificar": s[-220:]}
    shutil.copyfile(T / nombre, L / nombre)
    c, s = correr([sys.executable, "-B", NUEVO, "decode-pcm", nombre, nombre + ".pcm"], L)
    return {"bytes": (T / nombre).stat().st_size, "vuelve_exacto_en_carpeta_limpia": c == 0 and (L / (nombre + ".pcm")).read_bytes() == esperado,
            "aviso": "" if c == 0 else s[-220:]}


codec["musica_modo_semilla"] = ida_y_vuelta("original.pcm", "semilla", ORIGINAL)
codec["musica_modo_semilla_nativa"] = ida_y_vuelta("original.pcm", "semilla-nativa", ORIGINAL)
codec["sintetico_modo_semilla"] = ida_y_vuelta("sintetico.pcm", "semilla", SINTETICO)

for nombre, esperado in (("original-semilla.flow", ORIGINAL), ("original-semilla-nativa.flow", ORIGINAL), ("sint_F16_2880k.flow", SINTETICO)):
    shutil.copyfile(CASOS.parent / "codec_nuevo_casos" / nombre, L / ("juez-" + nombre))
    c, s = correr([sys.executable, "-B", NUEVO, "decode-pcm", "juez-" + nombre, "juez-" + nombre + ".pcm"], L)
    codec["ejemplo_del_juez_" + nombre] = {"bytes": (L / ("juez-" + nombre)).stat().st_size,
                                           "vuelve_exacto": c == 0 and (L / ("juez-" + nombre + ".pcm")).read_bytes() == esperado, "aviso": "" if c == 0 else s[-220:]}

# ¿Sigue siendo el mismo FLOW de antes cuando no se le pide semilla?
c1, s1 = correr([sys.executable, "-B", FLOW_VIEJO, "encode-music", WAV_ORIGINAL, "viejo.flow", "--mode", "enigma"], T)
c2, s2 = correr([sys.executable, "-B", NUEVO, "encode-music", WAV_ORIGINAL, "nuevo.flow", "--mode", "enigma"], T)
if c1 == 0 and c2 == 0:
    a, b = (T / "viejo.flow").read_bytes(), (T / "nuevo.flow").read_bytes()
    shutil.copyfile(T / "viejo.flow", L / "viejo.flow")
    c, s = correr([sys.executable, "-B", NUEVO, "decode-music", "viejo.flow", "viejo.wav"], L)
    vuelve = False
    if c == 0:
        with wave.open(str(L / "viejo.wav"), "rb") as wv:
            vuelve = wv.readframes(wv.getnframes()) == ORIGINAL
    codec["compatibilidad_con_el_flow_de_antes"] = {"bytes_viejo": len(a), "bytes_nuevo": len(b), "escriben_lo_mismo_byte_a_byte": a == b,
                                                    "el_nuevo_abre_un_archivo_del_viejo_y_da_el_original": vuelve}
else:
    codec["compatibilidad_con_el_flow_de_antes"] = {"error": (c1, s1[-200:], c2, s2[-200:])}

# Las pruebas automáticas del juez, repetidas sobre una copia con lo que necesitan.
COPIA = TMP / "caja"
shutil.copytree(JUEZ / "reconstructor", COPIA / "reconstructor", ignore=shutil.ignore_patterns("_tmp_flac", "__pycache__"))
shutil.copytree(JUEZ / "codec_nuevo", COPIA / "codec_nuevo", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copytree(JUEZ / "material" / "audio", COPIA / "material" / "audio")
shutil.copytree(JUEZ / "material" / "herramientas", COPIA / "material" / "herramientas")
for relativo in ("flow/auto.flow", "flow/enigma-native.flow", "flow-hibrido/enigma.flow", "flow-hibrido/enigma-pareja.flow"):
    origen = JUEZ / "material" / "negativa" / "pruebas" / relativo
    if origen.is_file():
        destino = COPIA / "material" / "negativa" / "pruebas" / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origen, destino)
for nombre, archivo in (("pruebas_del_reconstructor", "reconstructor/test_reconstructor.py"), ("pruebas_del_codec", "codec_nuevo/test_codec_nuevo.py")):
    try:
        c, s = correr([sys.executable, "-B", "-m", "unittest", archivo, "-v"], COPIA)
        codec[nombre] = {"codigo_de_salida": c, "resumen": (re.findall(r"Ran \d+ tests? in [\d.]+s", s) or ["?"])[-1],
                         "ok": len(re.findall(r"\.\.\. ok", s)), "fallos": len(re.findall(r"\.\.\. (?:FAIL|ERROR)", s)),
                         "final": "" if c == 0 else s[-400:]}
    except Exception as e:                           # si algo truena, se anota y se sigue
        codec[nombre] = {"error": repr(e)[:200]}
informe["E_codec_nuevo"] = codec

(AQUI / "auditoria-semilla.json").write_text(json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
shutil.rmtree(TMP, ignore_errors=True)
print(json.dumps(informe, indent=1, ensure_ascii=False))
