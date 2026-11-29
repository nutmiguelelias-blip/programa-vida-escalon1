"""Pruebas de COMPATIBILIDAD del códec unido con el FLOW original y con las tres copias.

  1. Sin opciones nuevas escribe archivos idénticos, byte a byte, a los del FLOW original.
  2. Abre y devuelve exacto lo que escribieron el original, la copia de volumen y la de semilla.
  3. Con las mismas órdenes produce los mismos tamaños que las copias.

Todas usan el tramo de música de 15 s (material externo de solo lectura): si falta, se saltan.
"""
from __future__ import annotations

import comun

PCM_ARGS = ("--format", "s16le", "--rate", "48000", "--channels", "2")


class TestIdenticoAlFlowOriginal(comun.FlowTestCase):
    """1. Modo normal: mismos bytes que el FLOW original."""

    def test_k1_wav_en_modos_auto_enigma_native_y_enigma(self) -> None:
        self.need(comun.ORIGINAL_FLOW, comun.ORIGINAL_WAV)
        for modo in ("auto", "enigma-native", "enigma", "store"):
            with self.subTest(modo=modo):
                del_original = self.tmp / f"original-{modo}.flow"
                del_unido = self.tmp / f"unido-{modo}.flow"
                r = comun.run_flow(comun.ORIGINAL_FLOW, "encode-music", comun.ORIGINAL_WAV, del_original,
                                   "--mode", modo, cwd=self.tmp)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.cli("encode-music", comun.ORIGINAL_WAV, del_unido, "--mode", modo)
                self.assertEqual(del_unido.read_bytes(), del_original.read_bytes(),
                                 f"en modo {modo} el códec unido no escribe lo mismo que el original")
                if modo == "enigma":
                    self.assertEqual(del_unido.stat().st_size, comun.SIZE_ENIGMA)
                # Y lo que escribe se vuelve a abrir: sale el WAV de partida.
                self.cli("decode-music", del_unido, self.tmp / f"vuelta-{modo}.wav")
                self.assertEqual((self.tmp / f"vuelta-{modo}.wav").read_bytes(), comun.ORIGINAL_WAV.read_bytes())

    def test_k2_orden_encode_sin_opciones(self) -> None:
        self.need(comun.ORIGINAL_FLOW, comun.ORIGINAL_WAV)
        r = comun.run_flow(comun.ORIGINAL_FLOW, "encode", comun.ORIGINAL_WAV, self.tmp / "original.flow", cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.cli("encode", comun.ORIGINAL_WAV, self.tmp / "unido.flow")
        self.assertEqual((self.tmp / "unido.flow").read_bytes(), (self.tmp / "original.flow").read_bytes())

    def test_k3_los_modulos_que_no_cambiaron_son_los_mismos_archivos(self) -> None:
        """bands, rice, tone, words y la licencia son los del original; los tres módulos de semilla, los de su copia."""
        iguales = [(nombre, comun.ORIGINAL_CODEC_DIR) for nombre in ("bands.py", "rice.py", "tone.py", "words.py", "LICENSE")]
        iguales += [(nombre, comun.SEED_CODEC_DIR) for nombre in ("semilla_param.py", "semilla_lpc.py", "formula.py")]
        self.need(*(carpeta / nombre for nombre, carpeta in iguales))
        for nombre, carpeta in iguales:
            with self.subTest(archivo=nombre):
                self.assertEqual((comun.CODEC_DIR / nombre).read_bytes(), (carpeta / nombre).read_bytes())


class TestAbreLosArchivosDeAntes(comun.FlowTestCase):
    """2. Abre lo que escribieron el FLOW original y las copias de volumen y de semilla."""

    def decode_pcm(self, archivo, *opciones) -> bytes:
        salida = self.tmp / "salida.pcm"
        self.cli("decode-pcm", archivo, salida, *opciones)
        return salida.read_bytes()

    def test_k4_archivos_del_flow_original(self) -> None:
        self.need(comun.ORIGINAL_PCM, comun.ENIGMA_FLOW, comun.ENIGMA_PAIR_FLOW)
        tramo = comun.ORIGINAL_PCM.read_bytes()
        for archivo in (comun.ENIGMA_FLOW, comun.ENIGMA_PAIR_FLOW):
            with self.subTest(archivo=archivo.name):
                self.cli("verify", archivo)
                self.assertEqual(self.decode_pcm(archivo), tramo)

    def test_k5_archivos_de_la_copia_de_volumen(self) -> None:
        self.need(comun.ORIGINAL_PCM, comun.EXAMPLE_02, comun.EXAMPLE_03, comun.AUDIO_03)
        tramo = comun.ORIGINAL_PCM.read_bytes()
        # Con --undo-gain los dos ejemplos devuelven el tramo original.
        self.assertEqual(self.decode_pcm(comun.EXAMPLE_02, "--undo-gain"), tramo)
        self.assertEqual(self.decode_pcm(comun.EXAMPLE_03, "--undo-gain"), tramo)
        # El ejemplo 03 con --apply-gain da EXACTAMENTE el audio 03 (el limitador corregido no lo cambió).
        self.cli("decode", comun.EXAMPLE_03, self.tmp / "aplicado.wav", "--apply-gain")
        self.assertEqual((self.tmp / "aplicado.wav").read_bytes(), comun.AUDIO_03.read_bytes())
        # El ejemplo 02 guarda el audio ya subido: tal cual sale el audio 02 (si está a mano).
        if comun.AUDIO_02.exists():
            self.cli("decode", comun.EXAMPLE_02, self.tmp / "subido.wav")
            self.assertEqual((self.tmp / "subido.wav").read_bytes(), comun.AUDIO_02.read_bytes())
        for archivo in (comun.EXAMPLE_02, comun.EXAMPLE_03):
            self.cli("verify", archivo)

    def test_k6_archivos_de_la_copia_de_semilla(self) -> None:
        self.need(comun.ORIGINAL_PCM, comun.SEED_FLOW, comun.SEED_NATIVE_FLOW, comun.SYNTH_FLOW, comun.SYNTH_PCM)
        tramo = comun.ORIGINAL_PCM.read_bytes()
        self.assertEqual(self.decode_pcm(comun.SEED_FLOW), tramo)
        self.assertEqual(self.decode_pcm(comun.SEED_NATIVE_FLOW), tramo)
        self.assertEqual(self.decode_pcm(comun.SYNTH_FLOW), comun.SYNTH_PCM.read_bytes())


class TestMismosTamanosQueLasCopias(comun.FlowTestCase):
    """3. Mismas órdenes, mismos tamaños (y, donde hay archivo de la copia a mano, mismos bytes)."""

    def comprobar(self, tamano: int, archivo_de_la_copia, *orden) -> None:
        salida = self.tmp / "salida.flow"
        resumen = self.cli_json(*orden[:2], salida, *orden[2:])
        self.assertEqual(resumen["archive_bytes"], tamano)
        self.assertEqual(salida.stat().st_size, tamano)
        if archivo_de_la_copia is not None and archivo_de_la_copia.exists():
            self.assertEqual(salida.read_bytes(), archivo_de_la_copia.read_bytes(),
                             f"mismo tamaño pero bytes distintos a {archivo_de_la_copia.name}")

    def test_k7_volumen_limitador_con_el_original_guardado(self) -> None:
        self.need(comun.ORIGINAL_WAV)
        self.comprobar(comun.SIZE_LIMITER_KEEP_ORIGINAL, comun.EXAMPLE_03,
                       "encode-music", comun.ORIGINAL_WAV, "--mode", "enigma",
                       "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original")

    def test_k8_volumen_subida_exacta_hasta_el_tope(self) -> None:
        self.need(comun.ORIGINAL_WAV)
        self.comprobar(comun.SIZE_LINEAR_EXACT, comun.EXAMPLE_02,
                       "encode-music", comun.ORIGINAL_WAV, "--mode", "enigma",
                       "--gain-ratio", "32767/30081", "--volume-mode", "linear-exact", "--allow-above-minus1db")

    def test_k9_semilla_y_semilla_nativa(self) -> None:
        self.need(comun.ORIGINAL_PCM)
        self.comprobar(comun.SIZE_SEED, comun.SEED_FLOW,
                       "encode-pcm", comun.ORIGINAL_PCM, *PCM_ARGS, "--mode", "semilla")
        self.comprobar(comun.SIZE_SEED_NATIVE, comun.SEED_NATIVE_FLOW,
                       "encode-pcm", comun.ORIGINAL_PCM, *PCM_ARGS, "--mode", "semilla-nativa")

    def test_k10_senal_sintetica_en_modo_semilla(self) -> None:
        self.need(comun.SYNTH_PCM)
        self.comprobar(comun.SIZE_SYNTH_SEED, comun.SYNTH_FLOW,
                       "encode-pcm", comun.SYNTH_PCM, *PCM_ARGS, "--mode", "semilla")
