"""Pruebas de que las mejoras conviven en UN solo códec.

  - La línea de comandos conserva todas las órdenes y opciones, con sus nombres de siempre.
  - Volumen y semilla se pueden combinar en una misma orden.
  - La pareja espacial (base + ficha) se puede guardar con FLOW y recuperar entera.
"""
from __future__ import annotations

import numpy as np

import comun
from comun import flow

import espacial

PCM_ARGS = ("--format", "s16le", "--rate", "48000", "--channels", "2")


class TestLineaDeComandos(comun.FlowTestCase):
    def test_u1_estan_todas_las_ordenes_y_opciones(self) -> None:
        ayuda = self.cli("--help").stdout
        for orden in ("encode", "decode", "encode-pcm", "decode-pcm", "encode-music", "decode-music",
                      "verify", "inspect", "sample", "headroom", "encode-spatial", "decode-spatial"):
            self.assertIn(orden, ayuda)
        volumen = ("--gain-db", "--gain-ratio", "--volume-mode", "--peak-ceiling-dbfs",
                   "--allow-above-minus1db", "--keep-original", "--allow-irreversible")
        esperado = {
            "encode": volumen,
            "encode-pcm": volumen + ("--format", "--rate", "--channels", "--mode", "semilla-nativa", "semilla",
                                     "enigma-native", "enigma-pareja"),
            "encode-music": volumen + ("--mode", "auto", "store", "enigma-native", "enigma-pareja",
                                       "semilla-nativa", "metadata", "linear-exact", "limiter"),
            "decode": ("--apply-gain", "--undo-gain", "--peak-ceiling-dbfs", "--allow-above-minus1db", "--expect-sha256"),
            "decode-pcm": ("--apply-gain", "--undo-gain"),
            "decode-music": ("--apply-gain", "--undo-gain", "--expect-sha256"),
            "verify": ("--expect-sha256",),
            "sample": ("--frame", "--channel"),
            "headroom": ("--format", "--rate", "--channels", "--peak-ceiling-dbfs"),
            "encode-spatial": ("field", "base", "token", "--allow-wrap"),
            "decode-spatial": ("base", "token", "field"),
        }
        for orden, opciones in esperado.items():
            texto = self.cli(orden, "--help").stdout
            for opcion in opciones:
                with self.subTest(orden=orden, opcion=opcion):
                    self.assertIn(opcion, texto)

    def test_u2_las_ordenes_de_siempre_siguen_funcionando(self) -> None:
        """encode, verify, inspect, sample, decode y decode-pcm sobre un WAV pequeño, sin opciones nuevas."""
        wav = comun.sine_wav(amp=12000)
        (self.tmp / "tono.wav").write_bytes(wav)
        resumen = self.cli_json("encode", "tono.wav", "tono.flow")
        self.assertEqual(resumen["sha256"], comun.sha256(wav))
        self.cli("verify", "tono.flow", "--expect-sha256", comun.sha256(wav))
        self.assertEqual(self.cli_json("inspect", "tono.flow")["pcm"]["frames"], 4800)
        muestra = self.cli_json("sample", "tono.flow", "--frame", "900", "--channel", "0")
        self.assertEqual(muestra["value"], 12000)
        self.cli("decode", "tono.flow", "vuelta.wav")
        self.assertEqual((self.tmp / "vuelta.wav").read_bytes(), wav)
        self.cli("decode-pcm", "tono.flow", "vuelta.pcm")
        self.assertEqual((self.tmp / "vuelta.pcm").read_bytes(), wav[44:])
        # Un archivo que no es WAV se guarda entero con encode-music y regresa igual.
        (self.tmp / "notas.txt").write_bytes(b"no soy audio\n" * 50)
        self.cli("encode-music", "notas.txt", "notas.flow")
        self.cli("decode-music", "notas.flow", "notas-vuelta.txt")
        self.assertEqual((self.tmp / "notas-vuelta.txt").read_bytes(), b"no soy audio\n" * 50)


class TestMejorasCombinadas(comun.FlowTestCase):
    def test_u3_volumen_y_semilla_en_la_misma_orden(self) -> None:
        """`encode-pcm --mode semilla-nativa` con limitador: el modo se respeta y cuesta 24 bytes más."""
        self.need(comun.ORIGINAL_PCM, comun.AUDIO_03)
        tramo = comun.ORIGINAL_PCM.read_bytes()
        resumen = self.cli_json("encode-pcm", comun.ORIGINAL_PCM, "junto.flow", *PCM_ARGS, "--mode", "semilla-nativa",
                                "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original")
        self.assertEqual(resumen["storage"], "seed_lpc_native")
        self.assertEqual(resumen["archive_bytes"], comun.SIZE_SEED_NATIVE + 24)
        insp = self.cli_json("inspect", "junto.flow")
        self.assertEqual((insp["storage"], insp["volume"]["volume_mode"]), ("seed_lpc_native", "limiter"))
        self.cli("decode-pcm", "junto.flow", "original.pcm", "--undo-gain")
        self.assertEqual((self.tmp / "original.pcm").read_bytes(), tramo)
        # Aplicar la receta da el mismo audio 03, se haya guardado como se haya guardado el original.
        self.cli("decode", "junto.flow", "limitado.wav", "--apply-gain")
        self.assertEqual((self.tmp / "limitado.wav").read_bytes(), comun.AUDIO_03.read_bytes())

    def test_u4_receta_de_volumen_sobre_una_semilla_diminuta(self) -> None:
        """Una señal que cabe en una semilla sigue cabiendo con una receta de volumen encima."""
        import struct
        import semilla_param
        pcm = semilla_param.decode_parametric(struct.pack("<BH", semilla_param.MODE_C4, 4242), 4096, 2, 16)
        (self.tmp / "c4.pcm").write_bytes(pcm)
        simple = self.cli_json("encode-pcm", "c4.pcm", "c4.flow", *PCM_ARGS, "--mode", "semilla")
        con_receta = self.cli_json("encode-pcm", "c4.pcm", "c4-receta.flow", *PCM_ARGS, "--mode", "semilla",
                                   "--gain-ratio", "1/2", "--volume-mode", "metadata")
        self.assertEqual(simple["storage"], "seed_parametric")
        self.assertEqual(con_receta["storage"], "seed_parametric")
        self.assertEqual(con_receta["archive_bytes"], simple["archive_bytes"] + 24)
        self.cli("decode-pcm", "c4-receta.flow", "c4-vuelta.pcm", "--undo-gain")
        self.assertEqual((self.tmp / "c4-vuelta.pcm").read_bytes(), pcm)
        self.cli("decode-pcm", "c4-receta.flow", "c4-mitad.pcm", "--apply-gain")
        mitad = np.frombuffer((self.tmp / "c4-mitad.pcm").read_bytes(), dtype="<i2").astype(np.int64)
        original = np.frombuffer(pcm, dtype="<i2").astype(np.int64)
        self.assertTrue(np.array_equal(mitad, comun.volume.redondear_int64(original, 1, 2)))

    def test_u5_pareja_espacial_guardada_con_flow(self) -> None:
        """Campo de 4 canales -> base + ficha -> cada pieza a un .flow -> de vuelta el campo exacto."""
        campo = np.random.default_rng(11).integers(-6000, 6001, size=(24000, 4), dtype=np.int64)
        campo_wav = espacial.wav_bytes(campo, 48000)
        (self.tmp / "campo.wav").write_bytes(campo_wav)
        self.cli("encode-spatial", "campo.wav", "base.wav", "ficha.jz4d")
        base = self.cli_json("encode-music", "base.wav", "base.flow", "--mode", "semilla-nativa")   # la base es un WAV normal
        ficha = self.cli_json("encode-music", "ficha.jz4d", "ficha.flow")                           # la ficha, tal cual
        self.assertEqual(base["wav_bytes"], 44 + 4 * 24000)
        self.assertEqual(ficha["type"], "original_file")
        self.cli("decode-music", "base.flow", "base2.wav")
        self.cli("decode-music", "ficha.flow", "ficha2.jz4d")
        self.cli("decode-spatial", "base2.wav", "ficha2.jz4d", "campo2.wav")
        self.assertEqual((self.tmp / "campo2.wav").read_bytes(), campo_wav)
        # La base, además, se puede subir de volumen como cualquier estéreo.
        receta = self.cli_json("encode-music", "base.wav", "base-receta.flow", "--gain-db", "3.0",
                               "--volume-mode", "limiter", "--keep-original")
        self.assertLessEqual(receta["volume"]["output_true_peak_dbfs"], -1.0)
        self.cli("decode-music", "base-receta.flow", "base3.wav", "--undo-gain")
        self.assertEqual((self.tmp / "base3.wav").read_bytes(), (self.tmp / "base.wav").read_bytes())
        self.assertEqual(flow.require_pcm((self.tmp / "base.wav").read_bytes()).channels, 2)
