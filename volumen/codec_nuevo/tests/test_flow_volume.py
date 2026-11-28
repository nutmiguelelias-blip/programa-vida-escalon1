"""Pruebas automáticas exhaustivas para codec_nuevo (FLOW con volumen limpio y verificable)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings

import numpy as np


CODEC_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = CODEC_DIR.parent
ORIG_FLOW_DIR = ROOT_DIR / "material" / "herramientas" / "flow"
ORIG_PCM_PATH = ROOT_DIR / "material" / "audio" / "original.pcm"
EXPECTED_ORIG_PCM_SHA256 = "d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05"

if str(CODEC_DIR) not in sys.path:
    sys.path.insert(0, str(CODEC_DIR))

import flow as new_flow  # noqa: E402
import volume  # noqa: E402


def _make_sine_wav(rate: int = 48000, frames: int = 4800, amp: int = 8000) -> bytes:
    """Genera un WAV estéreo PCM16 determinista con amplitud pico `amp`."""
    t = np.arange(frames, dtype=np.float64) / rate
    left = np.rint(amp * np.sin(2.0 * math.pi * 440.0 * t)).astype("<i2")
    right = np.rint(amp * np.sin(2.0 * math.pi * 660.0 * t + 0.3)).astype("<i2")
    interleaved = np.column_stack((left, right)).ravel().tobytes()
    return new_flow.wrap_pcm(interleaved, "s16le", rate, 2)


class TestFlowVolume(unittest.TestCase):
    def test_01_normal_mode_bit_exact_vs_original_flow(self) -> None:
        """El modo normal de codec_nuevo es idéntico byte a byte al FLOW original (probado con SHA-256)."""
        raw_pcm = ORIG_PCM_PATH.read_bytes()
        self.assertEqual(hashlib.sha256(raw_pcm).hexdigest(), EXPECTED_ORIG_PCM_SHA256)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            orig_archive = tmp_path / "orig.flow"
            new_archive = tmp_path / "new.flow"
            restored_pcm = tmp_path / "restored.pcm"

            subprocess.run(
                [sys.executable, str(ORIG_FLOW_DIR / "flow.py"), "encode-pcm",
                 str(ORIG_PCM_PATH), str(orig_archive), "--format", "s16le", "--rate", "48000", "--channels", "2"],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "encode-pcm",
                 str(ORIG_PCM_PATH), str(new_archive), "--format", "s16le", "--rate", "48000", "--channels", "2"],
                check=True, capture_output=True, text=True,
            )
            sha_orig_flow = hashlib.sha256(orig_archive.read_bytes()).hexdigest()
            sha_new_flow = hashlib.sha256(new_archive.read_bytes()).hexdigest()
            self.assertEqual(sha_new_flow, sha_orig_flow, "El archivo .flow en modo normal debe ser idéntico al bit")

            subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "decode-pcm", str(new_archive), str(restored_pcm)],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(hashlib.sha256(restored_pcm.read_bytes()).hexdigest(), EXPECTED_ORIG_PCM_SHA256)

    def test_02_redondear_invariants_g_ge_1_and_g_lt_1(self) -> None:
        """Verifica numéricamente V1 (g >= 1 sin gemelos) y V2 (g < 1 con gemelos) sobre todo int16."""
        all_int16 = np.arange(-32768, 32768, dtype=np.int64)
        for p, q in ((1, 1), (1001, 1000), (32767, 30081), (5, 4), (3, 2), (2, 1)):
            y = volume.redondear_int64(all_int16, p, q)
            rec = volume.redondear_int64(y, q, p)
            self.assertTrue(np.array_equal(rec, all_int16), f"Falló reversibilidad para {p}/{q}")

        for p, q in ((1, 2), (9, 10), (29204, 30081), (999, 1000)):
            y = volume.redondear_int64(all_int16, p, q)
            self.assertLess(len(np.unique(y)), len(all_int16), f"Debe haber gemelos para {p}/{q} < 1")

    def test_03_linear_exact_quiet_audio_and_ceiling_guard(self) -> None:
        """Con margen libre suficiente, linear-exact sube volumen, respeta -1 dBFS y deshace exacto."""
        wav = _make_sine_wav(amp=8000)  # pico ≈ -12.25 dBFS
        sha_orig = hashlib.sha256(wav).hexdigest()

        # +6 dB (g = 2/1): pico ≈ -6.23 dBFS <= -1 dBFS -> permitido por defecto y reversible exacto
        arch, summary = new_flow.encode_with_volume(wav, gain_ratio="2/1", volume_mode="linear-exact")
        self.assertTrue(summary["volume"]["reversible_exact"])
        self.assertEqual(summary["volume"]["clipped_samples"], 0)
        self.assertLessEqual(summary["volume"]["output_peak_dbfs"], -1.0)

        scaled_wav = new_flow.decode_with_volume(arch)
        scaled_mat, meta = new_flow.extract_pcm_matrix(scaled_wav)
        self.assertEqual(int(np.max(np.abs(scaled_mat))), 16000)

        restored_wav = new_flow.decode_with_volume(arch, undo_gain=True)
        self.assertEqual(hashlib.sha256(restored_wav).hexdigest(), sha_orig)

        # +11.5 dB: pico ≈ -0.75 dBFS > -1 dBFS -> rechazado salvo --allow-above-minus1db
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.encode_with_volume(wav, gain_db=11.5, volume_mode="linear-exact")

        arch_hi, sum_hi = new_flow.encode_with_volume(
            wav, gain_db=11.5, volume_mode="linear-exact", allow_above_minus1db=True
        )
        self.assertTrue(sum_hi["volume"]["reversible_exact"])
        self.assertGreater(sum_hi["volume"]["output_peak_dbfs"], -1.0)
        self.assertEqual(
            hashlib.sha256(new_flow.decode_with_volume(arch_hi, undo_gain=True)).hexdigest(), sha_orig
        )

        # +15 dB: satura int16 -> rechazado incluso con allow_above_minus1db
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.encode_with_volume(
                wav, gain_db=15.0, volume_mode="linear-exact", allow_above_minus1db=True
            )

        # Con allow_irreversible + allow_above_minus1db: avisa, guarda, y luego rechaza --undo-gain
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            arch_clip, sum_clip = new_flow.encode_with_volume(
                wav, gain_db=15.0, volume_mode="linear-exact",
                allow_above_minus1db=True, allow_irreversible=True,
            )
            self.assertFalse(sum_clip["volume"]["reversible_exact"])
            self.assertGreater(sum_clip["volume"]["clipped_samples"], 0)
            self.assertTrue(len(sum_clip["volume"]["warnings"]) > 0 or len(caught) > 0)

        with self.assertRaises(volume.VolumePolicyError):
            new_flow.decode_with_volume(arch_clip, undo_gain=True)

    def test_04_g_lt_1_rejected_unless_allow_irreversible(self) -> None:
        """g < 1 en linear-exact crea gemelos: debe rechazarse por defecto."""
        wav = _make_sine_wav(amp=8000)
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.encode_with_volume(wav, gain_ratio="9/10", volume_mode="linear-exact")

        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            arch, summary = new_flow.encode_with_volume(
                wav, gain_ratio="9/10", volume_mode="linear-exact", allow_irreversible=True
            )
        self.assertFalse(summary["volume"]["reversible_exact"])
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.decode_with_volume(arch, undo_gain=True)

    def test_05_metadata_mode_overhead_and_policies(self) -> None:
        """El modo metadata añade exactamente 24 bytes, conserva el original exacto y vigila -1 dBFS al aplicar."""
        wav = _make_sine_wav(amp=8000)
        sha_orig = hashlib.sha256(wav).hexdigest()
        base_arch, _ = new_flow.encode(wav)

        arch, summary = new_flow.encode_with_volume(wav, gain_ratio="3/2", volume_mode="metadata")
        self.assertEqual(len(arch) - len(base_arch), 24)
        self.assertTrue(summary["volume"]["reversible_exact"])
        self.assertTrue(summary["volume"]["stores_original"])

        # Decodificación normal y --undo-gain devuelven el original exacto
        self.assertEqual(hashlib.sha256(new_flow.decode_with_volume(arch)).hexdigest(), sha_orig)
        self.assertEqual(hashlib.sha256(new_flow.decode_with_volume(arch, undo_gain=True)).hexdigest(), sha_orig)

        # --apply-gain sube exactamente por 3/2 (pico 12000 <= 29204)
        louder = new_flow.decode_with_volume(arch, apply_gain=True)
        mat, _ = new_flow.extract_pcm_matrix(louder)
        self.assertEqual(int(np.max(np.abs(mat))), 12000)

        # Metadato con +11.5 dB: archivar sí es seguro, pero --apply-gain rechaza sin allow_above_minus1db
        arch_over, sum_over = new_flow.encode_with_volume(wav, gain_db=11.5, volume_mode="metadata")
        self.assertFalse(sum_over["volume"]["can_apply_linear_under_ceiling"])
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.decode_with_volume(arch_over, apply_gain=True)
        louder_over = new_flow.decode_with_volume(arch_over, apply_gain=True, allow_above_minus1db=True)
        self.assertEqual(len(louder_over), len(wav))

    def test_06_limiter_policy_keep_original_vs_irreversible(self) -> None:
        """El modo limiter exige --keep-original (reversible exacto) o --allow-irreversible (aviso)."""
        wav = _make_sine_wav(amp=26000)  # pico ≈ -2.0 dBFS
        sha_orig = hashlib.sha256(wav).hexdigest()

        # Sin ninguna de las dos banderas: se niega
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.encode_with_volume(wav, gain_db=6.0, volume_mode="limiter")

        # Con --keep-original: reversible exacto (+24 B), salida con --apply-gain <= -1.0 dBFS y mayor RMS
        base_arch, _ = new_flow.encode(wav)
        arch_ko, sum_ko = new_flow.encode_with_volume(wav, gain_db=6.0, volume_mode="limiter", keep_original=True)
        self.assertEqual(len(arch_ko) - len(base_arch), 24)
        self.assertTrue(sum_ko["volume"]["reversible_exact"])
        self.assertLessEqual(sum_ko["volume"]["output_peak_dbfs"], -1.0)

        restored = new_flow.decode_with_volume(arch_ko, undo_gain=True)
        self.assertEqual(hashlib.sha256(restored).hexdigest(), sha_orig)

        rendered = new_flow.decode_with_volume(arch_ko, apply_gain=True)
        mat_orig, meta = new_flow.extract_pcm_matrix(wav)
        mat_ren, _ = new_flow.extract_pcm_matrix(rendered)
        self.assertLessEqual(int(np.max(np.abs(mat_ren))), 29204)
        self.assertGreater(float(np.sqrt(np.mean(mat_ren.astype(float) ** 2))),
                           float(np.sqrt(np.mean(mat_orig.astype(float) ** 2))))

        # Con --allow-irreversible: avisa, salida <= -1.0 dBFS, y rechaza --undo-gain
        arch_irr, sum_irr = new_flow.encode_with_volume(
            wav, gain_db=6.0, volume_mode="limiter", allow_irreversible=True
        )
        self.assertFalse(sum_irr["volume"]["reversible_exact"])
        self.assertTrue(len(sum_irr["volume"]["warnings"]) > 0)
        self.assertLessEqual(sum_irr["volume"]["output_peak_dbfs"], -1.0)
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.decode_with_volume(arch_irr, undo_gain=True)

    def test_07_real_audio_original_pcm_end_to_end_cli(self) -> None:
        """Prueba CLI de extremo a extremo sobre material/audio/original.pcm (15 s reales)."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # 1. Subcomando headroom sobre original.pcm
            r_hr = subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "headroom", str(ORIG_PCM_PATH),
                 "--format", "s16le", "--rate", "48000", "--channels", "2"],
                check=True, capture_output=True, text=True,
            )
            hr = json.loads(r_hr.stdout)
            self.assertEqual(hr["max_sample"], 30081)
            self.assertEqual(hr["min_sample"], -28249)
            self.assertEqual(hr["exceeds_ceiling_samples"], 8)
            self.assertAlmostEqual(hr["headroom_0db_db"], 0.742888, places=4)
            self.assertLess(hr["headroom_ceiling_db"], 0.0)

            # 2. linear-exact 32767/30081 SIN --allow-above-minus1db -> debe fallar (código != 0)
            bad_flow = tmp_path / "should_fail.flow"
            r_fail = subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "encode-pcm", str(ORIG_PCM_PATH), str(bad_flow),
                 "--format", "s16le", "--rate", "48000", "--channels", "2",
                 "--volume-mode", "linear-exact", "--gain-ratio", "32767/30081"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(r_fail.returncode, 0)
            self.assertFalse(bad_flow.exists())

            # 3. linear-exact 32767/30081 CON --allow-above-minus1db -> éxito y --undo-gain exacto al bit
            lin_flow = tmp_path / "lin_0db.flow"
            r_lin = subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "encode-pcm", str(ORIG_PCM_PATH), str(lin_flow),
                 "--format", "s16le", "--rate", "48000", "--channels", "2",
                 "--volume-mode", "linear-exact", "--gain-ratio", "32767/30081", "--allow-above-minus1db"],
                check=True, capture_output=True, text=True,
            )
            lin_sum = json.loads(r_lin.stdout)
            self.assertTrue(lin_sum["volume"]["reversible_exact"])
            self.assertEqual(lin_sum["volume"]["clipped_samples"], 0)

            undone_pcm = tmp_path / "undone_lin.pcm"
            subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "decode-pcm", str(lin_flow), str(undone_pcm),
                 "--undo-gain"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(hashlib.sha256(undone_pcm.read_bytes()).hexdigest(), EXPECTED_ORIG_PCM_SHA256)

            # 4. limiter +3.0 dB con --keep-original -> verify, inspect, apply-gain (<= -1 dBFS), undo-gain exacto
            lim_flow = tmp_path / "lim_3db.flow"
            r_lim = subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "encode-pcm", str(ORIG_PCM_PATH), str(lim_flow),
                 "--format", "s16le", "--rate", "48000", "--channels", "2",
                 "--volume-mode", "limiter", "--gain-db", "3.0", "--keep-original"],
                check=True, capture_output=True, text=True,
            )
            lim_sum = json.loads(r_lim.stdout)
            self.assertTrue(lim_sum["volume"]["reversible_exact"])
            self.assertEqual(lim_sum["volume"]["volume_header_bytes"], 24)
            self.assertLessEqual(lim_sum["volume"]["output_peak_dbfs"], -1.0)

            r_insp = subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "inspect", str(lim_flow)],
                check=True, capture_output=True, text=True,
            )
            insp = json.loads(r_insp.stdout)
            self.assertEqual(insp["volume"]["volume_mode"], "limiter")
            self.assertTrue(insp["volume"]["reversible_exact"])

            lim_wav = tmp_path / "lim_out.wav"
            subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "decode", str(lim_flow), str(lim_wav), "--apply-gain"],
                check=True, capture_output=True, text=True,
            )
            mat_lim, _ = new_flow.extract_pcm_matrix(lim_wav.read_bytes())
            self.assertLessEqual(int(np.max(np.abs(mat_lim))), 29204)

            undone_lim_pcm = tmp_path / "undone_lim.pcm"
            subprocess.run(
                [sys.executable, str(CODEC_DIR / "flow.py"), "decode-pcm", str(lim_flow), str(undone_lim_pcm),
                 "--undo-gain"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(hashlib.sha256(undone_lim_pcm.read_bytes()).hexdigest(), EXPECTED_ORIG_PCM_SHA256)


if __name__ == "__main__":
    unittest.main(verbosity=2)
