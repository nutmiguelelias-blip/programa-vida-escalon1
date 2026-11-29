"""Pruebas de la mejora de VOLUMEN, adaptadas de `volumen/codec_nuevo/tests/test_flow_volume.py`.

Son las 7 pruebas del juez de la apuesta del volumen, con dos cambios: las rutas apuntan al
material de solo lectura y todo se escribe en una carpeta temporal del sistema.
"""
from __future__ import annotations

import warnings

import numpy as np

import comun
from comun import flow as new_flow, volume


class TestFlowVolume(comun.FlowTestCase):
    def test_01_normal_mode_bit_exact_vs_original_flow(self) -> None:
        """El modo normal del códec unido es idéntico byte a byte al FLOW original (encode-pcm)."""
        self.need(comun.ORIGINAL_FLOW, comun.ORIGINAL_PCM)
        self.assertEqual(comun.sha256(comun.ORIGINAL_PCM.read_bytes()), comun.ORIGINAL_PCM_SHA256)
        pcm_args = ("--format", "s16le", "--rate", "48000", "--channels", "2")

        original = comun.run_flow(comun.ORIGINAL_FLOW, "encode-pcm", comun.ORIGINAL_PCM,
                                  self.tmp / "orig.flow", *pcm_args, cwd=self.tmp)
        self.assertEqual(original.returncode, 0, original.stderr)
        self.cli("encode-pcm", comun.ORIGINAL_PCM, self.tmp / "new.flow", *pcm_args)
        self.assertEqual((self.tmp / "new.flow").read_bytes(), (self.tmp / "orig.flow").read_bytes(),
                         "El archivo .flow en modo normal debe ser idéntico al bit")

        self.cli("decode-pcm", self.tmp / "new.flow", self.tmp / "restored.pcm")
        self.assertEqual(comun.sha256((self.tmp / "restored.pcm").read_bytes()), comun.ORIGINAL_PCM_SHA256)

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
        wav = comun.sine_wav(amp=8000)  # pico ≈ -12.25 dBFS
        sha_orig = comun.sha256(wav)

        # +6 dB (g = 2/1): pico ≈ -6.23 dBFS <= -1 dBFS -> permitido por defecto y reversible exacto
        arch, summary = new_flow.encode_with_volume(wav, gain_ratio="2/1", volume_mode="linear-exact")
        self.assertTrue(summary["volume"]["reversible_exact"])
        self.assertEqual(summary["volume"]["clipped_samples"], 0)
        self.assertLessEqual(summary["volume"]["output_peak_dbfs"], -1.0)

        scaled_wav = new_flow.decode_with_volume(arch)
        self.assertEqual(int(np.max(np.abs(comun.wav_matrix(scaled_wav)))), 16000)

        restored_wav = new_flow.decode_with_volume(arch, undo_gain=True)
        self.assertEqual(comun.sha256(restored_wav), sha_orig)

        # +11.5 dB: pico ≈ -0.75 dBFS > -1 dBFS -> rechazado salvo --allow-above-minus1db
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.encode_with_volume(wav, gain_db=11.5, volume_mode="linear-exact")

        arch_hi, sum_hi = new_flow.encode_with_volume(
            wav, gain_db=11.5, volume_mode="linear-exact", allow_above_minus1db=True
        )
        self.assertTrue(sum_hi["volume"]["reversible_exact"])
        self.assertGreater(sum_hi["volume"]["output_peak_dbfs"], -1.0)
        self.assertEqual(comun.sha256(new_flow.decode_with_volume(arch_hi, undo_gain=True)), sha_orig)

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
        wav = comun.sine_wav(amp=8000)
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
        wav = comun.sine_wav(amp=8000)
        sha_orig = comun.sha256(wav)
        base_arch, _ = new_flow.encode(wav)

        arch, summary = new_flow.encode_with_volume(wav, gain_ratio="3/2", volume_mode="metadata")
        self.assertEqual(len(arch) - len(base_arch), 24)
        self.assertTrue(summary["volume"]["reversible_exact"])
        self.assertTrue(summary["volume"]["stores_original"])

        # Decodificación normal y --undo-gain devuelven el original exacto
        self.assertEqual(comun.sha256(new_flow.decode_with_volume(arch)), sha_orig)
        self.assertEqual(comun.sha256(new_flow.decode_with_volume(arch, undo_gain=True)), sha_orig)

        # --apply-gain sube exactamente por 3/2 (pico 12000 <= 29204)
        louder = new_flow.decode_with_volume(arch, apply_gain=True)
        self.assertEqual(int(np.max(np.abs(comun.wav_matrix(louder)))), 12000)

        # Metadato con +11.5 dB: archivar sí es seguro, pero --apply-gain rechaza sin allow_above_minus1db
        arch_over, sum_over = new_flow.encode_with_volume(wav, gain_db=11.5, volume_mode="metadata")
        self.assertFalse(sum_over["volume"]["can_apply_linear_under_ceiling"])
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.decode_with_volume(arch_over, apply_gain=True)
        louder_over = new_flow.decode_with_volume(arch_over, apply_gain=True, allow_above_minus1db=True)
        self.assertEqual(len(louder_over), len(wav))

    def test_06_limiter_policy_keep_original_vs_irreversible(self) -> None:
        """El modo limiter exige --keep-original (reversible exacto) o --allow-irreversible (aviso)."""
        wav = comun.sine_wav(amp=26000)  # pico ≈ -2.0 dBFS
        sha_orig = comun.sha256(wav)

        # Sin ninguna de las dos banderas: se niega
        with self.assertRaises(volume.VolumePolicyError):
            new_flow.encode_with_volume(wav, gain_db=6.0, volume_mode="limiter")

        # Con --keep-original: reversible exacto (+24 B), salida con --apply-gain <= -1.0 dBFS y mayor RMS
        base_arch, _ = new_flow.encode(wav)
        arch_ko, sum_ko = new_flow.encode_with_volume(wav, gain_db=6.0, volume_mode="limiter", keep_original=True)
        self.assertEqual(len(arch_ko) - len(base_arch), 24)
        self.assertTrue(sum_ko["volume"]["reversible_exact"])
        self.assertLessEqual(sum_ko["volume"]["output_peak_dbfs"], -1.0)
        self.assertLessEqual(sum_ko["volume"]["output_true_peak_dbfs"], -1.0)   # nuevo: también el pico real

        restored = new_flow.decode_with_volume(arch_ko, undo_gain=True)
        self.assertEqual(comun.sha256(restored), sha_orig)

        rendered = new_flow.decode_with_volume(arch_ko, apply_gain=True)
        mat_orig = comun.wav_matrix(wav)
        mat_ren = comun.wav_matrix(rendered)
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
        """Prueba de línea de comandos de extremo a extremo sobre los 15 s reales (original.pcm)."""
        self.need(comun.ORIGINAL_PCM)
        pcm_args = ("--format", "s16le", "--rate", "48000", "--channels", "2")

        # 1. Subcomando headroom sobre original.pcm
        hr = self.cli_json("headroom", comun.ORIGINAL_PCM, *pcm_args)
        self.assertEqual(hr["max_sample"], 30081)
        self.assertEqual(hr["min_sample"], -28249)
        self.assertEqual(hr["exceeds_ceiling_samples"], 8)
        self.assertAlmostEqual(hr["headroom_0db_db"], 0.742888, places=4)
        self.assertLess(hr["headroom_ceiling_db"], 0.0)
        self.assertGreaterEqual(hr["true_peak_dbfs"], hr["peak_dbfs"])          # nuevo: pico real

        # 2. linear-exact 32767/30081 SIN --allow-above-minus1db -> debe fallar (código != 0)
        bad_flow = self.tmp / "should_fail.flow"
        r_fail = self.cli("encode-pcm", comun.ORIGINAL_PCM, bad_flow, *pcm_args,
                          "--volume-mode", "linear-exact", "--gain-ratio", "32767/30081", check=False)
        self.assertNotEqual(r_fail.returncode, 0)
        self.assertFalse(bad_flow.exists())

        # 3. linear-exact 32767/30081 CON --allow-above-minus1db -> éxito y --undo-gain exacto al bit
        lin_flow = self.tmp / "lin_0db.flow"
        lin_sum = self.cli_json("encode-pcm", comun.ORIGINAL_PCM, lin_flow, *pcm_args,
                                "--volume-mode", "linear-exact", "--gain-ratio", "32767/30081",
                                "--allow-above-minus1db")
        self.assertTrue(lin_sum["volume"]["reversible_exact"])
        self.assertEqual(lin_sum["volume"]["clipped_samples"], 0)

        self.cli("decode-pcm", lin_flow, self.tmp / "undone_lin.pcm", "--undo-gain")
        self.assertEqual(comun.sha256((self.tmp / "undone_lin.pcm").read_bytes()), comun.ORIGINAL_PCM_SHA256)

        # 4. limiter +3.0 dB con --keep-original -> verify, inspect, apply-gain (<= -1 dBFS), undo-gain exacto
        lim_flow = self.tmp / "lim_3db.flow"
        lim_sum = self.cli_json("encode-pcm", comun.ORIGINAL_PCM, lim_flow, *pcm_args,
                                "--volume-mode", "limiter", "--gain-db", "3.0", "--keep-original")
        self.assertTrue(lim_sum["volume"]["reversible_exact"])
        self.assertEqual(lim_sum["volume"]["volume_header_bytes"], 24)
        self.assertLessEqual(lim_sum["volume"]["output_peak_dbfs"], -1.0)
        self.assertLessEqual(lim_sum["volume"]["output_true_peak_dbfs"], -1.0)   # nuevo: también el pico real

        self.cli("verify", lim_flow)
        insp = self.cli_json("inspect", lim_flow)
        self.assertEqual(insp["volume"]["volume_mode"], "limiter")
        self.assertTrue(insp["volume"]["reversible_exact"])

        lim_wav = self.tmp / "lim_out.wav"
        self.cli("decode", lim_flow, lim_wav, "--apply-gain")
        self.assertLessEqual(int(np.max(np.abs(comun.wav_matrix(lim_wav.read_bytes())))), 29204)

        self.cli("decode-pcm", lim_flow, self.tmp / "undone_lim.pcm", "--undo-gain")
        self.assertEqual(comun.sha256((self.tmp / "undone_lim.pcm").read_bytes()), comun.ORIGINAL_PCM_SHA256)
