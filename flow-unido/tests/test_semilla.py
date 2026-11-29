"""Pruebas de la mejora de SEMILLA, adaptadas de `semilla/codec_nuevo/test_codec_nuevo.py`.

Son las 4 pruebas del juez de la apuesta de la semilla. Cambios: las rutas apuntan al material
de solo lectura y los archivos se escriben en una carpeta temporal del sistema (el original los
dejaba dentro de la caja del juez).
"""
from __future__ import annotations

import struct

import comun
from comun import flow

import semilla_param


class TestCodecNuevoFlow(comun.FlowTestCase):
    def test_01_semilla_diminuta_en_flow_2880k(self) -> None:
        """Una señal F_{2c+1,c} de 2 880 000 B ocupa ~136 B en FLOW --mode semilla (con SHA-256 y WAV)."""
        payload = struct.pack("<BHH", semilla_param.MODE_F16, 12345, 36)
        pcm = semilla_param.decode_parametric(payload, 720000, 2, 16)
        self.assertEqual(len(pcm), 2880000)
        pcm_in = self.tmp / "sint_F16_2880k.pcm"
        flw = self.tmp / "sint_F16_2880k.flow"
        pcm_out = self.tmp / "sint_F16_2880k.restaurado.pcm"
        pcm_in.write_bytes(pcm)

        info = self.cli_json("encode-pcm", pcm_in, flw,
                             "--format", "s16le", "--rate", "48000", "--channels", "2", "--mode", "semilla")
        self.assertEqual(info["storage"], "seed_parametric")
        self.assertLess(info["archive_bytes"], 200)

        ins = self.cli_json("inspect", flw)
        self.assertEqual(ins["storage"], "seed_parametric")
        self.assertEqual(ins["channels"][0]["parametric_mode"], "F16_intercalado")

        self.cli("decode-pcm", flw, pcm_out)
        self.assertEqual(pcm_out.read_bytes(), pcm)

    def test_02_original_pcm_modo_semilla_y_semilla_nativa(self) -> None:
        """Prueba original.pcm en --mode semilla-nativa (sin FFmpeg) y --mode semilla (FLAC mejorado)."""
        self.need(comun.ORIGINAL_PCM)
        orig = comun.ORIGINAL_PCM.read_bytes()
        orig_sha = comun.sha256(orig)

        for mode, expected_storage, max_bytes in [
            ("semilla-nativa", "seed_lpc_native", 1400000),
            ("semilla", "pcm_flac", 1310000),
        ]:
            with self.subTest(mode=mode):
                flw = self.tmp / f"original-{mode}.flow"
                pcm_out = self.tmp / f"original-{mode}.restaurado.pcm"
                info = self.cli_json("encode-pcm", comun.ORIGINAL_PCM, flw,
                                     "--format", "s16le", "--rate", "48000", "--channels", "2", "--mode", mode)
                self.assertEqual(info["storage"], expected_storage)
                self.assertLess(info["archive_bytes"], max_bytes)
                self.assertEqual(info["pcm_sha256"], orig_sha)

                self.cli("verify", flw)

                dinfo = self.cli_json("decode-pcm", flw, pcm_out)
                self.assertEqual(dinfo["pcm_sha256"], orig_sha)
                self.assertEqual(pcm_out.read_bytes(), orig)

    def test_03_compatibilidad_hacia_atras_con_archivos_flow_originales(self) -> None:
        """El códec unido sigue decodificando exactamente los .flow producidos por el FLOW original."""
        self.need(comun.ORIGINAL_PCM, comun.ENIGMA_FLOW, comun.ENIGMA_PAIR_FLOW)
        orig = comun.ORIGINAL_PCM.read_bytes()
        # Los dos primeros son los de la lista de archivos de prueba; los otros dos, si existen.
        archivos = [comun.ENIGMA_FLOW, comun.ENIGMA_PAIR_FLOW]
        archivos += [extra for extra in (comun.AUTO_FLOW, comun.ENIGMA_NATIVE_FLOW) if extra.exists()]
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
        wav_sha = comun.sha256(wav)
        wav_in = self.tmp / "c4_music.wav"
        flw = self.tmp / "c4_music.flow"
        wav_out = self.tmp / "c4_music.restaurado.wav"
        wav_in.write_bytes(wav)

        info = self.cli_json("encode-music", wav_in, flw, "--mode", "semilla")
        self.assertEqual(info["storage"], "seed_parametric")
        self.assertLess(info["archive_bytes"], 200)

        self.cli("decode-music", flw, wav_out, "--expect-sha256", wav_sha)
        self.assertEqual(wav_out.read_bytes(), wav)
