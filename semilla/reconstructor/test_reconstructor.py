"""Pruebas automáticas exhaustivas del reconstructor SEM1."""
from __future__ import annotations

from pathlib import Path
import hashlib
import importlib.util
import json
import struct
import subprocess
import sys
import unittest

import numpy as np

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
RAIZ = HERE.parent
OUT = RAIZ / "pruebas" / "reconstructor_casos"
OUT.mkdir(parents=True, exist_ok=True)

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import formula  # noqa: E402
import semilla_param  # noqa: E402

_spec = importlib.util.spec_from_file_location("sem1_reconstructor", HERE / "reconstructor.py")
assert _spec is not None and _spec.loader is not None
rec = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rec)

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(HERE / "reconstructor.py"), *args],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        creationflags=_NO_WINDOW,
    )


class TestReconstructorSEM1(unittest.TestCase):
    def test_01_orbitas_rapidas_equivalen_a_bucle_ingenuo(self) -> None:
        """Verifica que la detección de ciclos en semilla_param coincide exactamente con iteración paso a paso."""
        u = np.arange(65536, dtype=np.uint64)
        for c in (0, 1, 36, 221, 250):
            tbl = formula.F_familia(u, c, 16).astype(np.int64)
            rapido = semilla_param._generate_bijection_orbit(tbl, 12345, 70000)
            lento = np.empty(70000, dtype="<u2")
            st = 12345
            for i in range(70000):
                lento[i] = st
                st = int(tbl[st])
            self.assertTrue(np.array_equal(rapido, lento))

        # LCG no biyectivo (a par, con preperíodo + ciclo)
        rapido_lcg = semilla_param._generate_lcg_orbit(17, 256, 13, 1000)
        lento_lcg = np.empty(1000, dtype="<u2")
        st = 17
        for i in range(1000):
            lento_lcg[i] = st
            st = (256 * st + 13) & 0xFFFF
        self.assertTrue(np.array_equal(rapido_lcg, lento_lcg))

    def test_02_semillas_diminutas_funcionan_y_verifican_sha256(self) -> None:
        """Semillas de 18 a 24 bytes reconstruyen hasta 2 880 000 bytes exactos con SHA-256."""
        especificaciones = [
            ("C4_2880k", 720000, 18),
            ("F16_2880k", 720000, 20),
            ("F16_8k", 2048, 20),
            ("LCG16", 16384, 22),
            ("F16_estereo", 16384, 24),
        ]
        for tipo, tramas, bytes_esperados in especificaciones:
            with self.subTest(tipo=tipo):
                pcm, _meta = rec.generar_control(tipo, tramas)
                pcm_path = OUT / f"{tipo}.orig.pcm"
                sem_path = OUT / f"{tipo}.sem"
                sha_path = OUT / f"{tipo}.pcm.sha256"
                dec_path = OUT / f"{tipo}.restaurado.pcm"
                pcm_path.write_bytes(pcm)

                r_enc = run_cli(
                    "encode", str(pcm_path), str(sem_path),
                    "--mode", "auto", "--write-sha256", str(sha_path),
                )
                self.assertEqual(r_enc.returncode, 0, r_enc.stderr)
                enc_info = json.loads(r_enc.stdout)
                self.assertEqual(enc_info["semilla_bytes"], bytes_esperados)
                self.assertEqual(enc_info["salida_bytes"], tramas * 4)
                self.assertEqual(enc_info["residuos_o_carga_bytes"], 0)
                self.assertTrue(enc_info["exacto"])

                # Decodificar en proceso separado (con material/audio/ bloqueado) + SHA-256
                r_dec = run_cli("decode", str(sem_path), str(dec_path), "--sha256-file", str(sha_path))
                self.assertEqual(r_dec.returncode, 0, r_dec.stderr)
                dec_info = json.loads(r_dec.stdout)
                self.assertTrue(dec_info["acceso_material_audio_bloqueado"])
                self.assertTrue(dec_info["sha256_externo_verificado"])
                self.assertEqual(dec_path.read_bytes(), pcm)

    def test_03_semilla_diminuta_autoverificable_embed_sha256(self) -> None:
        """Semilla de 52 bytes (20 B + 32 B SHA-256 embebido) reconstruye 2 880 000 bytes exactos."""
        pcm, _ = rec.generar_control("F16_2880k", 720000)
        sem, info = rec.codificar(pcm, mode="auto", embed_sha256=True)
        self.assertEqual(len(sem), 52)
        self.assertEqual(info["sha256_embebido_bytes"], 32)
        dec, dinfo = rec.decodificar(sem)
        self.assertTrue(dinfo["sha256_embebido_verificado"])
        self.assertEqual(dec, pcm)

    def test_04_original_pcm_flac_y_nativo_aislados(self) -> None:
        """Reconstruye material/audio/original.pcm exactamente con FLAC full, FLAC subset y LPC nativo."""
        orig_path = RAIZ / "material/audio/original.pcm"
        orig_bytes = orig_path.read_bytes()
        orig_sha = hashlib.sha256(orig_bytes).hexdigest()
        self.assertEqual(len(orig_bytes), 2880000)
        self.assertEqual(orig_sha, "d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05")

        casos = [
            ("original_flac_full", ["--mode", "flac", "--flac-scope", "full"]),
            ("original_flac_subset", ["--mode", "flac", "--flac-scope", "subset"]),
            ("original_nativo_lpc", ["--mode", "nativo"]),
        ]
        for nombre, flags in casos:
            with self.subTest(nombre=nombre):
                sem_path = OUT / f"{nombre}.sem"
                sha_path = OUT / f"{nombre}.pcm.sha256"
                dec_path = OUT / f"{nombre}.restaurado.pcm"
                r_enc = run_cli(
                    "encode", str(orig_path), str(sem_path),
                    *flags, "--embed-sha256", "--write-sha256", str(sha_path),
                )
                self.assertEqual(r_enc.returncode, 0, r_enc.stderr)
                info = json.loads(r_enc.stdout)
                self.assertTrue(info["exacto"])
                self.assertEqual(info["salida_bytes"], 2880000)
                self.assertEqual(info["pcm_sha256"], orig_sha)
                self.assertLess(info["semilla_bytes"], 2880000)

                # Decodificar en proceso separado con material/audio/ bloqueado
                r_dec = run_cli("decode", str(sem_path), str(dec_path), "--expect-sha256", orig_sha)
                self.assertEqual(r_dec.returncode, 0, r_dec.stderr)
                dinfo = json.loads(r_dec.stdout)
                self.assertTrue(dinfo["acceso_material_audio_bloqueado"])
                self.assertTrue(dinfo["sha256_embebido_verificado"])
                self.assertTrue(dinfo["sha256_externo_verificado"])
                self.assertEqual(dec_path.read_bytes(), orig_bytes)

    def test_05_control_incompresible_cae_en_identidad(self) -> None:
        """Una señal de alta entropía sin generador registrado cae al modo identidad (> salida)."""
        pcm, _ = rec.generar_control("incompresible_sha256", 16384)
        sem_path = OUT / "incompresible_sha256.sem"
        pcm_path = OUT / "incompresible_sha256.orig.pcm"
        pcm_path.write_bytes(pcm)
        r_enc = run_cli("encode", str(pcm_path), str(sem_path), "--mode", "auto")
        self.assertEqual(r_enc.returncode, 0, r_enc.stderr)
        info = json.loads(r_enc.stdout)
        self.assertEqual(info["modo"], "identidad")
        self.assertEqual(info["semilla_bytes"], len(pcm) + rec.HEADER.size)
        self.assertGreater(info["semilla_bytes"], len(pcm))

    def test_06_original_pcm_rechaza_modo_parametrico(self) -> None:
        """Confirma que original.pcm no coincide con ninguna familia paramétrica registrada."""
        r = run_cli(
            "encode", "material/audio/original.pcm", str(OUT / "fallo_param.sem"),
            "--mode", "parametrico",
        )
        self.assertNotEqual(r.returncode, 0)

    def test_07_fallo_cerrado_por_corrupcion_y_sha256(self) -> None:
        """Corromper un byte o dar un SHA-256 incorrecto hace fallar la verificación en cerrado."""
        pcm, _ = rec.generar_control("F16_8k", 2048)
        sem, info = rec.codificar(pcm, mode="auto", embed_sha256=True)
        # 1. Corromper un byte de parámetro (posición 17)
        corrupta = bytearray(sem)
        corrupta[17] ^= 0x01
        with self.assertRaises(ValueError):
            rec.decodificar(bytes(corrupta))
        # 2. SHA-256 externo incorrecto
        with self.assertRaises(ValueError):
            rec.decodificar(sem, expected_sha256="0" * 64)

    def test_08_bloqueo_material_audio_es_real(self) -> None:
        """Demuestra en un proceso aparte que el audit hook bloquea abrir material/audio/original.pcm."""
        codigo = (
            "import importlib.util; "
            "sp = importlib.util.spec_from_file_location('sem1', 'reconstructor/reconstructor.py'); "
            "m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); "
            "m.instalar_bloqueo_audio(); "
            "open('material/audio/original.pcm', 'rb').read(1)"
        )
        r = subprocess.run(
            [sys.executable, "-B", "-c", codigo],
            cwd=RAIZ,
            capture_output=True,
            text=True,
            creationflags=_NO_WINDOW,
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("PermissionError", r.stderr)


if __name__ == "__main__":
    unittest.main()
