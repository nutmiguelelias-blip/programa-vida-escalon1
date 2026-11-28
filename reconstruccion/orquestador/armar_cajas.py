# -*- coding: utf-8 -*-
"""Arma las cajas ciegas de la apuesta. Se corre UNA sola vez, desde el lado del orquestador.

Cada caja recibe: encargo.txt (sin la hipótesis), PACTO.md, material/ y SELLO-entrada.sha256.
Los secretos (los tramos originales y dónde se cortaron) quedan en lado-claude/secreto, fuera de las cajas.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
PLANTILLAS = AQUI / "plantillas"
SECRETO = AQUI.parent / "lado-claude" / "secreto"
RAIZ = Path(r"D:\antigravity-trabajo\apuesta-reconstruccion")
SHOW = Path(r"D:\antigravity-trabajo\showcase-flow-canciones")
WAV = SHOW / "04_Regalo_VIDA_Humanidad_Original.wav"
MP3_FUENTE = SHOW / "04_Regalo_VIDA_Humanidad_fuente.mp3"
PACTO = Path(r"D:\antigravity-trabajo\avalancha-enigma-completo\E1-lean-completitud\PACTO.md")

HZ, CANALES, TRAMAS = 48000, 2, 720000
INICIO_S = 101 * HZ        # tramo de las cajas S: segundos 101 a 116
INICIO_R = 2_718_281       # tramo de las cajas R: otro lugar, para que su respuesta no exista en ninguna caja
CODIFICAR = ["-c:a", "libmp3lame", "-b:a", "64k", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact"]

RECETA = """Codificar (determinista: misma entrada, mismo archivo):
  ffmpeg -v error -y -f s16le -ar 48000 -ac 2 -i ENTRADA.pcm -c:a libmp3lame -b:a 64k -map_metadata -1 -fflags +bitexact -flags:a +bitexact SALIDA.mp3

Decodificar:
  ffmpeg -v error -y -i ENTRADA.mp3 -f s16le -c:a pcm_s16le SALIDA.pcm

Formato PCM: enteros de 16 bits con signo, little-endian, 2 canales intercalados (izquierda, derecha),
48000 Hz, 720000 tramas (2 880 000 bytes).
{nota}"""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def correr(*orden) -> bytes:
    r = subprocess.run([str(x) for x in orden], capture_output=True)
    if r.returncode:
        sys.exit(f"Falló: {orden}\n{r.stderr.decode('utf-8', 'replace')[-600:]}")
    return r.stdout


def sellar(caja: Path) -> None:
    """Huella de todo lo que recibe el agente, para saber después que no lo cambió."""
    archivos = [caja / "encargo.txt", caja / "PACTO.md"] + sorted(f for f in (caja / "material").rglob("*") if f.is_file())
    lineas = [f"{sha(f.read_bytes())}  {f.relative_to(caja).as_posix()}" for f in archivos]
    (caja / "SELLO-entrada.sha256").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main() -> None:
    if RAIZ.exists():
        sys.exit(f"Ya existe {RAIZ}. No se sobrescribe evidencia.")
    w = wave.open(str(WAV), "rb")
    assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (HZ, CANALES, 2), "formato inesperado"
    total = w.getnframes()
    todo = w.readframes(total)
    w.close()

    tmp = AQUI / "_tmp"
    tmp.mkdir(exist_ok=True)
    SECRETO.mkdir(parents=True, exist_ok=True)
    material = {}
    for nombre, inicio in (("S", INICIO_S), ("R", INICIO_R)):
        x = todo[inicio * 4:(inicio + TRAMAS) * 4]
        assert len(x) == TRAMAS * 4
        pcm = tmp / f"orig_{nombre}.pcm"
        pcm.write_bytes(x)
        uno, dos = tmp / f"{nombre}_1.mp3", tmp / f"{nombre}_2.mp3"
        for salida in (uno, dos):
            correr("ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", HZ, "-ac", CANALES, "-i", pcm, *CODIFICAR, salida)
        assert uno.read_bytes() == dos.read_bytes(), "la codificación no es determinista"
        dec = correr("ffmpeg", "-v", "error", "-y", "-i", uno, "-f", "s16le", "-c:a", "pcm_s16le", "-")
        nota = ""
        if len(dec) != len(x):
            nota = (f"\nNota: la decodificación entrega {len(dec) // 4} tramas; decodificada.pcm contiene las primeras "
                    f"{TRAMAS} (rellenando con ceros si faltan).\n")
            dec = (dec + b"\0" * len(x))[:len(x)]
        rms = float(np.sqrt(np.mean(np.frombuffer(x, dtype="<i2").astype(np.float64) ** 2)))
        material[nombre] = {"x": x, "mp3": uno.read_bytes(), "dec": dec, "nota": nota, "rms": rms}
        (SECRETO / f"original_{nombre}.pcm").write_bytes(x)

    entorno = (correr("ffmpeg", "-version").decode("utf-8", "replace").splitlines()[0] + "\n"
               + f"python {sys.version.split()[0]}, numpy {np.__version__}\n")
    geometria = {"formato": "PCM entero con signo, 16 bits, little-endian, canales intercalados",
                 "hz": HZ, "canales": CANALES, "bits": 16, "tramas": TRAMAS, "bytes": TRAMAS * 4}

    encargos = []
    for equipo in ("G", "C"):
        for tipo in ("D", "M", "S", "R"):
            caja = RAIZ / f"{equipo}-{tipo}"
            m = caja / "material"
            m.mkdir(parents=True)
            shutil.copyfile(PLANTILLAS / f"encargo-{tipo}.txt", caja / "encargo.txt")
            shutil.copyfile(PACTO, caja / "PACTO.md")
            if tipo == "D":
                shutil.copyfile(MP3_FUENTE, m / "fuente.mp3")
                objetivo = {"formato": geometria["formato"], "hz": HZ, "canales": CANALES, "bits": 16,
                            "tramas": total, "bytes": len(todo), "sha256_pcm": sha(todo)}
                (m / "objetivo.json").write_text(json.dumps(objetivo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                (m / "entorno.txt").write_text(entorno, encoding="utf-8")
            elif tipo == "M":
                shutil.copyfile(PLANTILLAS / "Enunciado.lean", m / "Enunciado.lean")
                (m / "entorno.txt").write_text(
                    "Lean 4.36.0: D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe\n", encoding="utf-8")
            else:
                d = material[tipo]
                (m / "pista.mp3").write_bytes(d["mp3"])
                (m / "decodificada.pcm").write_bytes(d["dec"])
                (m / "receta.txt").write_text(RECETA.format(nota=d["nota"]), encoding="utf-8")
                (m / "entorno.txt").write_text(entorno, encoding="utf-8")
                shutil.copyfile(PLANTILLAS / "formula.py", m / "formula.py")
                if tipo == "S":
                    (m / "original.pcm").write_bytes(d["x"])
                    (m / "geometria.json").write_text(json.dumps(geometria, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                else:
                    objetivo = dict(geometria, sha256_pcm=sha(d["x"]))
                    (m / "objetivo.json").write_text(json.dumps(objetivo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            sellar(caja)
            encargos.append(f"{sha((caja / 'encargo.txt').read_bytes())}  {caja.name}/encargo.txt")

    (RAIZ / "ENCARGOS.sha256").write_text("\n".join(encargos) + "\n", encoding="utf-8")
    (RAIZ / "registro.txt").write_text("", encoding="utf-8")
    shutil.copyfile(AQUI / "lanzar.sh", RAIZ / "lanzar.sh")

    claves = {
        "pista": WAV.name, "tramas_totales": total, "sha256_pcm_completo": sha(todo),
        "S": {"inicio_trama": INICIO_S, "sha256_original": sha(material["S"]["x"]), "sha256_mp3": sha(material["S"]["mp3"]),
              "mp3_bytes": len(material["S"]["mp3"]), "rms": round(material["S"]["rms"], 1)},
        "R": {"inicio_trama": INICIO_R, "sha256_original": sha(material["R"]["x"]), "sha256_mp3": sha(material["R"]["mp3"]),
              "mp3_bytes": len(material["R"]["mp3"]), "rms": round(material["R"]["rms"], 1)},
        "fuente_mp3_bytes": MP3_FUENTE.stat().st_size, "entorno": entorno.strip(),
    }
    (SECRETO / "claves.json").write_text(json.dumps(claves, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.rmtree(tmp)

    print("Cajas armadas en", RAIZ)
    for k in ("S", "R"):
        print(f"  tramo {k}: MP3 de {claves[k]['mp3_bytes']} bytes, volumen RMS {claves[k]['rms']}"
              + (" | " + material[k]["nota"].strip() if material[k]["nota"] else " | decodifica con el mismo largo"))
    print("  huella del PCM completo de la pista 04:", claves["sha256_pcm_completo"])
    print("  cajas:", ", ".join(sorted(p.name for p in RAIZ.iterdir() if p.is_dir())))


if __name__ == "__main__":
    main()
