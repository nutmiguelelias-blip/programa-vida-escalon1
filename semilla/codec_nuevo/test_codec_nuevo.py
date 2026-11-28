"""Pruebas automáticas de codec_nuevo/ (copia de FLOW con --mode semilla y --mode semilla-nativa)."""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import struct
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parent
OUT = RAIZ / "pruebas" / "codec_nuevo_casos"
OUT.mkdir(parents=True, exist_ok=True)

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import flow  # noqa: E402
import semilla_param  # noqa: E402

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run_flow(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(HERE / "flow.py"), *args],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        creationflags=_NO_WINDOW,
    )


class TestCodecNuevoFlow(unittest.TestCase):
    def test_01_semilla_diminuta_en_flow_2880k(self) -> None:
        """Una señal F_{2c+1,c} de 2 880 000 B ocupa ~136 B en FLOW --mode semilla (con SHA-256 y WAV)."""
        payload = struct.pack("<BHH", semilla_param.MODE_F16, 12345, 36)
        pcm = semilla_param.decode_parametric(payload, 720000, 2, 16)
        self.assertEqual(len(pcm), 2880000)
        pcm_in = OUT / "sint_F16_2880k.pcm"
        flw = OUT / "sint_F16_2880k.flow"
        pcm_out = OUT / "sint_F16_2880k.restaurado.pcm"
        pcm_in.write_bytes(pcm)

        r = run_flow(
            "encode-pcm", str(pcm_in), str(flw),
            "--format", "s16le", "--rate", "48000", "--channels", "2", "--mode", "semilla",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info["storage"], "seed_parametric")
        self.assertLess(info["archive_bytes"], 200)

        r_ins = run_flow("inspect", str(flw))
        self.assertEqual(r_ins.returncode, 0, r_ins.stderr)
        ins = json.loads(r_ins.stdout)
        self.assertEqual(ins["storage"], "seed_parametric")
        self.assertEqual(ins["channels"][0]["parametric_mode"], "F16_intercalado")

        r_dec = run_flow("decode-pcm", str(flw), str(pcm_out))
        self.assertEqual(r_dec.returncode, 0, r_dec.stderr)
        self.assertEqual(pcm_out.read_bytes(), pcm)

    def test_02_original_pcm_modo_semilla_y_semilla_nativa(self) -> None:
        """Prueba original.pcm en --mode semilla-nativa (sin FFmpeg) y --mode semilla (FLAC mejorado)."""
        orig = (RAIZ / "material/audio/original.pcm").read_bytes()
        orig_sha = hashlib.sha256(orig).hexdigest()

        for mode, expected_storage, max_bytes in [
            ("semilla-nativa", "seed_lpc_native", 1400000),
            ("semilla", "pcm_flac", 1310000),
        ]:
            with self.subTest(mode=mode):
                flw = OUT / f"original-{mode}.flow"
                pcm_out = OUT / f"original-{mode}.restaurado.pcm"
                r = run_flow(
                    "encode-pcm", "material/audio/original.pcm", str(flw),
                    "--format", "s16le", "--rate", "48000", "--channels", "2", "--mode", mode,
                )
                self.assertEqual(r.returncode, 0, r.stderr)
                info = json.loads(r.stdout)
                self.assertEqual(info["storage"], expected_storage)
                self.assertLess(info["archive_bytes"], max_bytes)
                self.assertEqual(info["pcm_sha256"], orig_sha)

                r_ver = run_flow("verify", str(flw))
                self.assertEqual(r_ver.returncode, 0, r_ver.stderr)

                r_dec = run_flow("decode-pcm", str(flw), str(pcm_out))
                self.assertEqual(r_dec.returncode, 0, r_dec.stderr)
                dinfo = json.loads(r_dec.stdout)
                self.assertEqual(dinfo["pcm_sha256"], orig_sha)
                self.assertEqual(pcm_out.read_bytes(), orig)

    def test_03_compatibilidad_hacia_atras_con_archivos_flow_originales(self) -> None:
        """codec_nuevo/flow.py sigue decodificando exactamente todos los .flow producidos por FLOW original."""
        orig = (RAIZ / "material/audio/original.pcm").read_bytes()
        archivos = [
            RAIZ / "material/negativa/pruebas/flow/auto.flow",
            RAIZ / "material/negativa/pruebas/flow/enigma-native.flow",
            RAIZ / "material/negativa/pruebas/flow-hibrido/enigma.flow",
            RAIZ / "material/negativa/pruebas/flow-hibrido/enigma-pareja.flow",
        ]
        for arch in archivos:
            with self.subTest(archivo=arch.name):
                wav = flow.decode(arch.read_bytes())
                meta = flow.require_pcm(wav)
                self.assertEqual(wav[meta.start:meta.end], orig)

    def test_04_encode_music_con_wav_y_expect_sha256(self) -> None:
        """encode-music --mode semilla y decode-music --expect-sha256 funcionan en WAV completo."""
        payload = struct.pack("<BH", semilla_param.MODE_C4, 4242)
        pcm = semilla_param.decode_parametric(payload, 4096, 2, 16)
        wav = flow.wrap_pcm(pcm, "s16le", 48000, 2)
        wav_sha = hashlib.sha256(wav).hexdigest()
        wav_in = OUT / "c4_music.wav"
        flw = OUT / "c4_music.flow"
        wav_out = OUT / "c4_music.restaurado.wav"
        wav_in.write_bytes(wav)

        r = run_flow("encode-music", str(wav_in), str(flw), "--mode", "semilla")
        self.assertEqual(r.returncode, 0, r.stderr)
        info = json.loads(r.stdout)
        self.assertEqual(info["storage"], "seed_parametric")
        self.assertLess(info["archive_bytes"], 200)

        r_dec = run_flow("decode-music", str(flw), str(wav_out), "--expect-sha256", wav_sha)
        self.assertEqual(r_dec.returncode, 0, r_dec.stderr)
        self.assertEqual(wav_out.read_bytes(), wav)


if __name__ == "__main__":
    unittest.main()
