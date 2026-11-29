"""Pruebas de los TRES DEFECTOS corregidos del códec de volumen.

Los defectos están descritos en `VEREDICTO-VOLUMEN.md` («Tres defectos del códec nuevo»):
  (a) el techo del limitador solo miraba las muestras, no la onda entre muestras;
  (b) una receta que BAJA el volumen se guardaba y se deshacía, pero no se podía aplicar;
  (c) las ganancias por debajo de -80 dB se convertían en -80 dB sin avisar.
"""
from __future__ import annotations

import math

import numpy as np

import comun
from comun import flow, volume


def old_volume_or_skip(test):
    """Carga el volume.py de la copia de volumen (el de ANTES de corregir) o salta la prueba."""
    comun.need_files(test, comun.OLD_VOLUME)
    return comun.load_module("volume_antes_de_corregir", comun.OLD_VOLUME)


class TestDefectoA_PicoRealDelLimitador(comun.FlowTestCase):
    """(a) El limitador ahora cumple el techo también en el pico real (entre muestras)."""

    def test_a1_el_patron_agudo_ya_no_rebasa_el_techo(self) -> None:
        """a, a, -a, -a con +3 dB: antes la onda llegaba a +1,72 dBFS; ahora no pasa de -1 dBFS."""
        wav = comun.stereo_wav(comun.sharp_pattern(a=20000))
        (self.tmp / "agudo.wav").write_bytes(wav)
        resumen = self.cli_json("encode-music", "agudo.wav", "agudo.flow", "--mode", "auto",
                                "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original")
        self.assertLessEqual(resumen["volume"]["output_true_peak_dbfs"], -1.0)
        self.assertGreater(resumen["volume"]["limiter_passes"], 1, "aquí hacía falta una pasada de corrección")

        self.cli("decode-music", "agudo.flow", "agudo-limitado.wav", "--apply-gain")
        y = comun.wav_matrix((self.tmp / "agudo-limitado.wav").read_bytes())
        self.assertLessEqual(volume.true_peak_dbfs(y, 16), -1.0)        # con el medidor del códec
        self.assertLessEqual(comun.fft_peak_dbfs(y[:, 0]), -1.0)        # y por un camino independiente (FFT)
        self.assertLess(volume.sample_peak_dbfs(y, 16), -3.5)           # bajó de verdad (antes: -1,29 dBFS)

        # Deshacer sigue devolviendo el original exacto.
        self.cli("decode-music", "agudo.flow", "agudo-deshecho.wav", "--undo-gain")
        self.assertEqual((self.tmp / "agudo-deshecho.wav").read_bytes(), wav)

    def test_a2_el_limitador_de_antes_si_rebasaba(self) -> None:
        """Deja constancia del defecto: con el volume.py de antes, el mismo caso rebasa el techo."""
        viejo = old_volume_or_skip(self)
        canal = comun.sharp_pattern(a=20000)
        x = np.stack([canal, canal], axis=1)
        y_antes, info_antes = viejo.apply_clean_limiter(x, 48000, 16, 113 / 80)
        self.assertAlmostEqual(info_antes["output_peak_dbfs"], -1.29, places=2)     # las muestras cumplían...
        self.assertGreater(comun.fft_peak_dbfs(y_antes[:, 0]), 1.5)                 # ...la onda no (+1,72 dBFS)
        self.assertGreater(volume.true_peak_dbfs(y_antes, 16), 1.5)                 # el medidor nuevo lo ve

        y_ahora, info_ahora = volume.apply_clean_limiter(x, 48000, 16, 113 / 80)
        self.assertLessEqual(info_ahora["output_true_peak_dbfs"], -1.0)
        self.assertFalse(np.array_equal(y_antes, y_ahora))

    def test_a3_si_ya_cumplia_la_salida_es_identica_bit_a_bit(self) -> None:
        """Cuando la salida del limitador de antes ya cumple en pico real, la nueva es idéntica."""
        viejo = old_volume_or_skip(self)
        t = np.arange(48000)
        casos = {
            "tono de 997 Hz muy fuerte": np.rint(30000 * np.sin(2 * math.pi * 997 * t / 48000)),
            "dos tonos suaves": np.rint(9000 * np.sin(2 * math.pi * 440 * t / 48000)
                                        + 7000 * np.sin(2 * math.pi * 3100 * t / 48000 + 1.0)),
            "silencio": np.zeros(48000),
        }
        for nombre, canal in casos.items():
            for ganancia in (1.0, 113 / 80, 4.0):
                with self.subTest(caso=nombre, ganancia=ganancia):
                    x = np.stack([canal, canal[::-1]], axis=1).astype(np.int64)
                    y_antes, _ = viejo.apply_clean_limiter(x, 48000, 16, ganancia)
                    self.assertLessEqual(volume.true_peak_dbfs(y_antes, 16), -1.0, "caso mal elegido")
                    y_ahora, info = volume.apply_clean_limiter(x, 48000, 16, ganancia)
                    self.assertTrue(np.array_equal(y_antes, y_ahora))
                    self.assertEqual(info["limiter_passes"], 1)

    def test_a4_tramo_real_identico_al_limitador_de_antes(self) -> None:
        """En los 15 s de música (+3 dB) el limitador nuevo da lo mismo que el de antes y que el audio 03."""
        viejo = old_volume_or_skip(self)
        self.need(comun.ORIGINAL_PCM, comun.AUDIO_03)
        x = np.frombuffer(comun.ORIGINAL_PCM.read_bytes(), dtype="<i2").reshape(-1, 2).astype(np.int64)
        y_antes, _ = viejo.apply_clean_limiter(x, 48000, 16, 113 / 80)
        y_ahora, info = volume.apply_clean_limiter(x, 48000, 16, 113 / 80)
        self.assertTrue(np.array_equal(y_antes, y_ahora))
        self.assertTrue(np.array_equal(y_ahora, comun.wav_matrix(comun.AUDIO_03.read_bytes())))
        self.assertEqual(info["limiter_passes"], 1)
        self.assertLessEqual(info["output_true_peak_dbfs"], -1.0)
        # El medidor coincide con la estimación independiente de la auditoría (-1,04 dBFS).
        self.assertAlmostEqual(info["output_true_peak_dbfs"], -1.04, delta=0.01)

    def test_a5_otros_techos_y_formatos(self) -> None:
        """El techo se cumple en pico real con otros techos, con 8 y 24 bits, mono y a 44,1 kHz."""
        rng = np.random.default_rng(2026)
        for bits in (8, 16, 24):
            tope = (1 << (bits - 1)) - 1
            casos = {
                "ruido": rng.integers(-tope, tope + 1, size=(6000, 2)),
                "agudo": np.stack([comun.sharp_pattern(a=tope * 6 // 10, repeats=1500)] * 2, axis=1),
                "mono": rng.integers(-tope, tope + 1, size=6000),
                "signos al azar": rng.choice([-tope, tope], size=(6000, 2)),
            }
            techos = [(-1.0, False), (-0.2, True)]
            if bits == 16:
                techos += [(-3.0, False), (-1.0, True)]
            for nombre, x in casos.items():
                for techo, permitir in techos:
                    with self.subTest(bits=bits, caso=nombre, techo=techo, permitir=permitir):
                        y, info = volume.apply_clean_limiter(x, 44100, bits, 2.0, ceiling_dbfs=techo,
                                                             allow_above_minus1db=permitir)
                        efectivo = info["peak_ceiling_dbfs"]            # -1 con permiso pasa a ser 0 dBFS
                        medido = volume.true_peak_dbfs(y, bits)         # medido otra vez, por fuera del limitador
                        self.assertEqual(y.shape, x.shape)
                        self.assertLessEqual(medido, efectivo)
                        self.assertEqual(info["output_true_peak_dbfs"], medido)

    def test_a6_si_no_logra_cumplir_se_niega(self) -> None:
        """El limitador nunca entrega un audio que incumpla: si se le acaban las pasadas, rechaza."""
        canal = comun.sharp_pattern(a=20000, repeats=2000)
        x = np.stack([canal, canal], axis=1)
        pasadas = volume.LIMITER_MAX_PASSES
        self.addCleanup(setattr, volume, "LIMITER_MAX_PASSES", pasadas)
        volume.LIMITER_MAX_PASSES = 1                                    # solo la pasada de siempre
        with self.assertRaises(volume.VolumePolicyError) as error:
            volume.apply_clean_limiter(x, 48000, 16, 113 / 80)
        self.assertIn("pico real", str(error.exception))

    def test_a7_comprobacion_de_techo_al_abrir_un_archivo_limitado(self) -> None:
        """Abrir un archivo del modo limitador comprueba el techo con el medidor de pico real."""
        # Un archivo «limitado» como los que podía escribir el códec de antes: sus muestras cumplen
        # (-2,7 dBFS) pero la onda entre muestras no (+0,3 dBFS).
        wav = comun.stereo_wav(comun.sharp_pattern(a=24000, repeats=3000))
        inner, _ = flow.encode(wav)
        opciones = dict(gain_num=1, gain_den=1, ceiling_dbfs=-1.0, gain_db=0.0, reversible_exact=False,
                        allow_above_minus1db=False, stores_original=False)
        limitado = volume.pack_volume_archive(inner, mode="limiter", **opciones)

        with self.assertRaises(volume.VolumePolicyError) as error:
            flow.decode_with_volume(limitado)
        self.assertIn("pico real", str(error.exception))
        with self.assertRaises(volume.VolumePolicyError):
            flow.decode_with_volume(limitado, apply_gain=True)
        # Con permiso explícito sí se abre, y verificar el archivo no depende del techo.
        self.assertEqual(flow.decode_with_volume(limitado, allow_above_minus1db=True), wav)
        self.assertEqual(flow.decode_with_volume(limitado, verify_mode=True), wav)

        # Lo mismo guardado como modo lineal: ahí el techo se sigue mirando solo en las muestras
        # (límite documentado en el LEEME), así que este archivo se abre sin queja.
        lineal = volume.pack_volume_archive(inner, mode="linear-exact", **opciones)
        self.assertEqual(flow.decode_with_volume(lineal), wav)

    def test_a8_los_modos_lineales_siguen_mirando_solo_las_muestras(self) -> None:
        """`linear-exact` y `metadata` comprueban el techo por muestras (lo dice el LEEME)."""
        wav = comun.stereo_wav(comun.sharp_pattern(a=12000, repeats=3000))
        archivo, resumen = flow.encode_with_volume(wav, gain_ratio="2/1", volume_mode="linear-exact")
        self.assertLessEqual(resumen["volume"]["output_peak_dbfs"], -1.0)       # muestras: -2,7 dBFS
        subido = comun.wav_matrix(flow.decode_with_volume(archivo))
        self.assertGreater(volume.true_peak_dbfs(subido, 16), -1.0)             # la onda: +0,3 dBFS
        self.assertEqual(flow.decode_with_volume(archivo, undo_gain=True), wav)

        receta, _ = flow.encode_with_volume(wav, gain_ratio="2/1", volume_mode="metadata")
        aplicado = comun.wav_matrix(flow.decode_with_volume(receta, apply_gain=True))
        self.assertTrue(np.array_equal(aplicado, subido))


    def test_a9_siete_senales_dificiles_medidas_con_la_reconstruccion_ideal(self) -> None:
        """Ruido blanco, patrones agudos, senos altos y golpes: tras el limitador (+3 dB), la
        reconstrucción ideal de TODA la señal (FFT x8, sin 0,1 s de cada borde) no pasa de -0,95 dBFS."""
        for nombre, canal in comun.hard_signals().items():
            with self.subTest(caso=nombre):
                x = np.stack([canal, canal], axis=1)
                y, info = volume.apply_clean_limiter(x, 48000, 16, 113 / 80)
                self.assertLessEqual(info["output_true_peak_dbfs"], -1.0)           # el medidor del códec
                self.assertLessEqual(comun.fft_peak_dbfs(y[:, 0]), -0.95)           # la vara independiente
                self.assertLessEqual(info["limiter_passes"], 3)

    def test_a10_ruido_blanco_por_linea_de_comandos(self) -> None:
        """El caso que destapó que un filtro corto no bastaba: ruido blanco fuerte, de punta a punta."""
        canal = comun.hard_signals()["ruido blanco fuerte"]
        wav = comun.stereo_wav(canal)
        (self.tmp / "ruido.wav").write_bytes(wav)
        resumen = self.cli_json("encode-music", "ruido.wav", "ruido.flow", "--mode", "auto",
                                "--gain-db", "3.0", "--volume-mode", "limiter", "--keep-original")
        self.assertLessEqual(resumen["volume"]["output_true_peak_dbfs"], -1.0)
        self.cli("decode-music", "ruido.flow", "ruido-limitado.wav", "--apply-gain")
        y = comun.wav_matrix((self.tmp / "ruido-limitado.wav").read_bytes())
        ideal = comun.fft_peak_dbfs(y[:, 0])
        self.assertLessEqual(ideal, -0.95, f"la reconstrucción ideal lee {ideal:.3f} dBFS")
        self.assertAlmostEqual(ideal, volume.true_peak_dbfs(y, 16), delta=0.05)     # las dos varas coinciden
        self.assertLess(volume.sample_peak_dbfs(y, 16), -3.0)                       # las muestras quedan muy abajo
        self.cli("decode-music", "ruido.flow", "ruido-original.wav", "--undo-gain")
        self.assertEqual((self.tmp / "ruido-original.wav").read_bytes(), wav)

class TestMedidorDePicoReal(comun.FlowTestCase):
    """El medidor nuevo: reconstrucción ideal x8 (por transformada de Fourier), calculada por bloques."""

    @staticmethod
    def referencia_de_una_pieza(canal: np.ndarray, total: int = 131072, factor: int = 64) -> float:
        """Vara independiente: TODA la señal de una pieza, con silencio antes y después, reconstruida
        64 veces más fina con una sola transformada. Gasta mucha memoria (unos 130 MB para poco más
        de un segundo de audio); por eso el códec lo hace por bloques."""
        canal = np.asarray(canal, dtype=np.float64)
        antes = (total - len(canal)) // 2
        relleno = np.concatenate([np.zeros(antes), canal, np.zeros(total - len(canal) - antes)])
        tonos = np.fft.rfft(relleno)
        tonos[-1] *= 0.5                # el tono más agudo se reparte a medias (si no, contaría doble)
        fina = np.fft.irfft(tonos, total * factor) * factor
        return float(np.abs(fina).max())

    def test_m1_coincide_con_la_teoria_en_el_patron_agudo(self) -> None:
        """En a, a, -a, -a la cresta de la onda vale a·√2 (3,01 dB por encima de las muestras)."""
        a = 20000
        canal = comun.sharp_pattern(a=a, repeats=6000).astype(np.float64)
        # Entrada y salida suaves para medir solo el tramo estable (un arranque brusco añade su propio pico).
        rampa = np.minimum(1.0, np.minimum(np.arange(len(canal)), np.arange(len(canal))[::-1]) / 4000.0)
        medido = volume.true_peak_abs(canal * rampa)
        self.assertAlmostEqual(20 * math.log10(medido / (a * math.sqrt(2))), 0.0, delta=0.005)
        self.assertEqual(float(np.max(np.abs(canal * rampa))), float(a))        # las muestras solo ven «a»

    def test_m2_coincide_con_la_reconstruccion_ideal_de_una_pieza(self) -> None:
        """Por bloques da lo mismo (±0,02 dB) que reconstruir toda la señal de una vez y 64 veces
        más fina, también con ruido de banda completa, que es donde un filtro corto no bastaba."""
        rng = np.random.default_rng(7)
        n = 60000                                                         # más largo que un bloque
        t = np.arange(n)
        mezcla = np.zeros(n)
        for _ in range(12):
            frecuencia = rng.uniform(0.01, 0.99) * math.pi                # radianes por muestra
            mezcla += rng.uniform(0.2, 1.0) * np.sin(frecuencia * t + rng.uniform(0, 2 * math.pi))
        casos = {
            "doce tonos mezclados": np.rint(mezcla * 3000.0),
            "ruido blanco": rng.integers(-24000, 24001, size=n),
            "signos al azar": rng.choice([-20000, 20000], size=n),
            "tono al 97 % de la frecuencia maxima": np.rint(20000 * np.sin(0.97 * math.pi * t + 0.3)),
            "tono al 99,9 % de la frecuencia maxima": np.rint(20000 * np.sin(0.999 * math.pi * t + 0.3)),
            "golpes sueltos": comun.hard_signals(n)["golpes sueltos"],
        }
        self.assertGreater(len(list(volume._gap_peak_blocks(np.zeros((n, 1))))), 1)   # de verdad hay varios bloques
        for nombre, canal in casos.items():
            with self.subTest(caso=nombre):
                medido = volume.true_peak_abs(canal)
                referencia = self.referencia_de_una_pieza(canal)
                self.assertAlmostEqual(20 * math.log10(medido / referencia), 0.0, delta=0.02)
                self.assertGreaterEqual(medido, float(np.max(np.abs(canal))))

    def test_m6_limite_conocido_tono_justo_en_la_frecuencia_maxima(self) -> None:
        """LÍMITE DOCUMENTADO (no es una virtud): con muestras que alternan +a, -a de forma sostenida,
        la curva ideal depende de toda la señal y el medidor por bloques lee de menos. Si algún día
        se corrige, esta prueba fallará y habrá que actualizar el LEEME."""
        alternante = np.tile([20000, -20000], 30000)
        medido = volume.true_peak_abs(alternante)
        referencia = self.referencia_de_una_pieza(alternante)
        self.assertLess(20 * math.log10(medido / referencia), -0.3)       # lee de menos (unos 0,6 dB aquí)
        self.assertGreater(medido, 20000.0)                               # aunque más que las muestras

    def test_m3_se_calcula_por_bloques_y_el_tamano_casi_no_influye(self) -> None:
        """El audio se recorre en trozos de tamaño fijo (la memoria no crece con el archivo), y
        cambiar el tamaño del trozo apenas mueve el resultado."""
        canal = np.random.default_rng(3).integers(-24000, 24001, size=150000)
        x = np.stack([canal, canal[::-1]], axis=1)
        util = volume.TRUE_PEAK_SEGMENT - 2 * volume.TRUE_PEAK_CONTEXT
        bloques = list(volume._gap_peak_blocks(x))
        self.assertGreater(len(bloques), 1)
        self.assertTrue(all(len(picos) <= util for _, picos in bloques))
        self.assertEqual(sum(len(picos) for _, picos in bloques), len(x) + 1)   # un hueco más que muestras

        pico = volume.true_peak_abs(x)
        self.assertEqual(float(volume.true_peak_per_frame(x).max()), pico)
        self.addCleanup(setattr, volume, "TRUE_PEAK_SEGMENT", volume.TRUE_PEAK_SEGMENT)
        self.addCleanup(setattr, volume, "TRUE_PEAK_CONTEXT", volume.TRUE_PEAK_CONTEXT)
        for trozo, traslape, tolerancia in ((524288, 131072, 0.02), (131072, 32768, 0.02), (16384, 4096, 0.10)):
            volume.TRUE_PEAK_SEGMENT, volume.TRUE_PEAK_CONTEXT = trozo, traslape
            with self.subTest(trozo=trozo, traslape=traslape):
                self.assertAlmostEqual(20 * math.log10(volume.true_peak_abs(x) / pico), 0.0, delta=tolerancia)
        volume.TRUE_PEAK_SEGMENT, volume.TRUE_PEAK_CONTEXT = 1001, 100           # tamaño impar: no vale
        with self.assertRaises(ValueError):
            volume.true_peak_abs(x)

    def test_m4_propiedades_basicas(self) -> None:
        """Nunca mide menos que el pico de muestra; escala con el volumen; acepta mono y vacío."""
        rng = np.random.default_rng(5)
        x = rng.integers(-20000, 20001, size=(5000, 2))
        self.assertGreaterEqual(volume.true_peak_dbfs(x, 16), volume.sample_peak_dbfs(x, 16))
        self.assertAlmostEqual(volume.true_peak_abs(2 * x), 2 * volume.true_peak_abs(x), delta=1e-6)
        self.assertEqual(volume.true_peak_abs(x[:, 0]), volume.true_peak_abs(x[:, :1]))
        self.assertEqual(volume.true_peak_dbfs(np.zeros((100, 2), dtype=np.int64), 16), float("-inf"))
        self.assertEqual(volume.true_peak_dbfs(np.zeros((0, 2), dtype=np.int64), 16), float("-inf"))
        self.assertGreaterEqual(volume.TRUE_PEAK_OVERSAMPLE, 4)
        # Un pulso aislado: la onda nunca sube más que la propia muestra.
        pulso = np.zeros(200, dtype=np.int64)
        pulso[100] = 32767
        self.assertAlmostEqual(volume.true_peak_abs(pulso), 32767.0, delta=1e-6)
        # Un tono lento y suave: la onda casi no sube más que sus muestras.
        lento = np.rint(20000 * np.sin(2 * math.pi * 100 * np.arange(48000) / 48000) * np.hanning(48000))
        self.assertAlmostEqual(volume.true_peak_abs(lento), float(np.max(np.abs(lento))), delta=1.0)

    def test_m5_headroom_muestra_el_pico_real(self) -> None:
        """La orden `headroom` enseña el pico real junto al pico de muestra."""
        (self.tmp / "agudo.wav").write_bytes(comun.stereo_wav(comun.sharp_pattern(a=20000, repeats=3000)))
        datos = self.cli_json("headroom", "agudo.wav")
        self.assertEqual(datos["max_sample"], 20000)
        self.assertEqual(datos["true_peak_oversample"], 8)
        self.assertGreater(datos["true_peak_dbfs"], datos["peak_dbfs"] + 2.9)   # unos 3 dB más que las muestras


class TestDefectoB_RecetaQueBajaElVolumen(comun.FlowTestCase):
    """(b) Una receta `metadata` que baja el volumen ahora se puede aplicar."""

    def test_b1_guardar_aplicar_y_deshacer_por_linea_de_comandos(self) -> None:
        t = np.arange(48000) / 48000.0
        wav = comun.stereo_wav(np.rint(8000 * np.sin(2 * math.pi * 440 * t)))
        (self.tmp / "tono.wav").write_bytes(wav)
        sin_receta = self.cli_json("encode-music", "tono.wav", "tono-normal.flow", "--mode", "auto")
        resumen = self.cli_json("encode-music", "tono.wav", "tono.flow", "--mode", "auto",
                                "--gain-ratio", "1/2", "--volume-mode", "metadata")
        self.assertEqual(resumen["archive_bytes"] - sin_receta["archive_bytes"], 24)
        self.assertTrue(resumen["volume"]["can_apply_linear_under_ceiling"])
        self.assertEqual(resumen["volume"]["warnings"], [])

        aplicar = self.cli("decode-music", "tono.flow", "tono-aplicado.wav", "--apply-gain", check=False)
        self.assertEqual(aplicar.returncode, 0, f"antes aquí se negaba: {aplicar.stderr}")
        original = comun.wav_matrix(wav)
        aplicado = comun.wav_matrix((self.tmp / "tono-aplicado.wav").read_bytes())
        # Cada muestra es la original por 1/2, redondeada con la misma regla de siempre.
        self.assertTrue(np.array_equal(aplicado, volume.redondear_int64(original, 1, 2)))
        self.assertEqual(int(np.max(np.abs(aplicado))), 4000)

        self.cli("decode-music", "tono.flow", "tono-deshecho.wav", "--undo-gain")
        self.assertEqual((self.tmp / "tono-deshecho.wav").read_bytes(), wav)
        self.cli("decode-music", "tono.flow", "tono-tal-cual.wav")
        self.assertEqual((self.tmp / "tono-tal-cual.wav").read_bytes(), wav)

    def test_b2_al_aplicar_se_sigue_vigilando_el_techo(self) -> None:
        """Bajar 0,009 dB un audio que pasa de -1 dBFS sigue pasando: se rechaza salvo permiso."""
        wav = comun.sine_wav(amp=31000)                                   # pico ≈ -0,48 dBFS
        receta, resumen = flow.encode_with_volume(wav, gain_ratio="999/1000", volume_mode="metadata")
        self.assertFalse(resumen["volume"]["can_apply_linear_under_ceiling"])
        with self.assertRaises(volume.VolumePolicyError) as error:
            flow.decode_with_volume(receta, apply_gain=True)
        self.assertIn("techo de pico", str(error.exception))
        permitido = comun.wav_matrix(flow.decode_with_volume(receta, apply_gain=True, allow_above_minus1db=True))
        self.assertEqual(int(np.max(np.abs(permitido))), 30969)           # 31000 x 999/1000
        self.assertEqual(flow.decode_with_volume(receta, undo_gain=True), wav)

        # La misma señal bajada a la mitad sí cabe bajo el techo.
        mitad, _ = flow.encode_with_volume(wav, gain_ratio="1/2", volume_mode="metadata")
        info = {}
        bajado = comun.wav_matrix(flow.decode_with_volume(mitad, apply_gain=True, info=info))
        self.assertEqual(int(np.max(np.abs(bajado))), 15500)
        self.assertEqual(info["volume"]["decode_action"], "apply_linear_from_metadata")
        self.assertFalse(info["volume"]["render"]["reversible_exact"])    # el audio rebajado solo no regresa...
        self.assertIn("--undo-gain", info["volume"]["render"]["warnings"][0])   # ...y se explica cómo volver

    def test_b3_en_linear_exact_bajar_sigue_rechazado(self) -> None:
        """En `linear-exact` no hay original guardado: bajar el volumen se sigue negando."""
        wav = comun.sine_wav(amp=8000)
        with self.assertRaises(volume.VolumePolicyError):
            flow.encode_with_volume(wav, gain_ratio="1/2", volume_mode="linear-exact")
        with self.assertRaises(volume.VolumePolicyError):
            volume.apply_linear_gain(comun.wav_matrix(wav), 16, 1, 2)
        (self.tmp / "tono.wav").write_bytes(wav)
        rechazo = self.cli("encode-music", "tono.wav", "no.flow", "--gain-ratio", "1/2",
                           "--volume-mode", "linear-exact", check=False)
        self.assertNotEqual(rechazo.returncode, 0)
        self.assertFalse((self.tmp / "no.flow").exists())

    def test_b4_la_receta_que_sube_no_cambio(self) -> None:
        """Subir con receta sigue igual: se aplica exacto y, si satura, se niega."""
        wav = comun.sine_wav(amp=8000)
        receta, _ = flow.encode_with_volume(wav, gain_ratio="3/2", volume_mode="metadata")
        info = {}
        subido = comun.wav_matrix(flow.decode_with_volume(receta, apply_gain=True, info=info))
        self.assertEqual(int(np.max(np.abs(subido))), 12000)
        self.assertTrue(info["volume"]["render"]["reversible_exact"])
        satura, _ = flow.encode_with_volume(wav, gain_ratio="5/1", volume_mode="metadata")
        with self.assertRaises(volume.VolumePolicyError):
            flow.decode_with_volume(satura, apply_gain=True, allow_above_minus1db=True)


class TestDefectoC_GananciasMuyBajas(comun.FlowTestCase):
    """(c) `gain_db_to_ratio` ya no convierte todo lo que está bajo -80 dB en -80 dB."""

    @staticmethod
    def formula_de_antes(gain_db: float) -> tuple[int, int]:
        """La cuenta tal como estaba en la copia de volumen (denominador fijo de 10 000)."""
        num = max(1, int(round(10.0 ** (gain_db / 20.0) * 10000)))
        comun_divisor = math.gcd(num, 10000)
        return num // comun_divisor, 10000 // comun_divisor

    def test_c1_de_menos_80_hacia_arriba_no_cambia_nada(self) -> None:
        self.assertEqual(volume.gain_db_to_ratio(3.0), (113, 80))
        self.assertEqual(volume.gain_db_to_ratio(-80.0), (1, 10000))
        self.assertEqual(volume.gain_db_to_ratio(0.0), (1, 1))
        self.assertEqual(volume.gain_db_to_ratio(60.0), (1000, 1))
        self.assertEqual(volume.gain_db_to_ratio(-60.0), (1, 1000))
        for gain_db in np.arange(-80.0, 60.0001, 0.01):
            gain_db = float(min(gain_db, 60.0))
            self.assertEqual(volume.gain_db_to_ratio(gain_db), self.formula_de_antes(gain_db), gain_db)

    def test_c2_igual_que_el_modulo_de_antes_de_menos_80_hacia_arriba(self) -> None:
        viejo = old_volume_or_skip(self)
        for gain_db in (-80.0, -79.99, -75.0, -40.0, -12.3, -6.0, -0.01, 0.0, 0.7429, 3.0, 6.0, 11.5, 59.99, 60.0):
            self.assertEqual(volume.gain_db_to_ratio(gain_db), viejo.gain_db_to_ratio(gain_db), gain_db)
        # Y deja constancia del defecto: antes todo lo de abajo de -80 dB salía igual.
        self.assertEqual(viejo.gain_db_to_ratio(-120.0), (1, 10000))
        self.assertEqual(viejo.gain_db_to_ratio(-90.0), (1, 10000))

    def test_c3_por_debajo_de_menos_80_ahora_es_preciso(self) -> None:
        self.assertEqual(volume.gain_db_to_ratio(-100.0), (1, 100000))
        self.assertEqual(volume.gain_db_to_ratio(-120.0), (1, 1000000))
        self.assertNotEqual(volume.gain_db_to_ratio(-90.0), volume.gain_db_to_ratio(-80.0))
        anterior = None
        for gain_db in np.arange(-120.0, -80.0, 0.0371):
            p, q = volume.gain_db_to_ratio(float(gain_db))
            self.assertTrue(1 <= p <= 0xFFFFFFFF and 1 <= q <= 0xFFFFFFFF, (gain_db, p, q))
            self.assertEqual(math.gcd(p, q), 1)
            self.assertAlmostEqual(20 * math.log10(p / q), float(gain_db), delta=0.005)
            if anterior is not None:
                self.assertGreater(p / q, anterior)                       # más dB, fracción más grande
            anterior = p / q

    def test_c4_lo_que_no_se_puede_representar_se_rechaza(self) -> None:
        for malo in (-120.01, -200.0, 60.01, float("nan"), float("inf"), float("-inf")):
            with self.subTest(gain_db=malo), self.assertRaises(ValueError) as error:
                volume.gain_db_to_ratio(malo)
            self.assertIn("[-120, +60]", str(error.exception))
        # Con un denominador que no alcanza, antes se recortaba a 1/100 (-40 dB) sin avisar.
        with self.assertRaises(ValueError) as error:
            volume.gain_db_to_ratio(-50.0, denominator=100)
        self.assertIn("no se puede guardar", str(error.exception))
        # Razones escritas a mano que no caben en 32 bits (o no son razones) también se rechazan.
        for texto in ("0.00000000001", "99999999999", "1/0", "abc", "-1/2", "0"):
            with self.subTest(razon=texto), self.assertRaises(ValueError):
                volume.parse_gain_ratio(texto)
        self.assertEqual(volume.parse_gain_ratio("32767/30081"), (32767, 30081))
        self.assertEqual(volume.parse_gain_ratio(" 1.5 "), (3, 2))

    def test_c5_por_linea_de_comandos_menos_100_db_es_menos_100_db(self) -> None:
        wav = comun.sine_wav(amp=20000)
        (self.tmp / "tono.wav").write_bytes(wav)
        resumen = self.cli_json("encode", "tono.wav", "tono.flow", "--gain-db", "-100", "--volume-mode", "metadata")
        self.assertEqual(resumen["volume"]["gain_ratio"], "1/100000")          # antes: 1/10000
        self.assertAlmostEqual(resumen["volume"]["gain_db"], -100.0, places=6)  # antes: -80 dB
        self.assertEqual(resumen["volume"]["warnings"], [])
        insp = self.cli_json("inspect", "tono.flow")
        self.assertEqual((insp["volume"]["gain_num"], insp["volume"]["gain_den"]), (1, 100000))
        # Aplicar -100 dB a 16 bits deja silencio; deshacer devuelve el original.
        self.cli("decode", "tono.flow", "casi-silencio.wav", "--apply-gain")
        self.assertEqual(int(np.max(np.abs(comun.wav_matrix((self.tmp / "casi-silencio.wav").read_bytes())))), 0)
        self.cli("decode", "tono.flow", "vuelta.wav", "--undo-gain")
        self.assertEqual((self.tmp / "vuelta.wav").read_bytes(), wav)
        fuera = self.cli("encode", "tono.wav", "no.flow", "--gain-db", "-130", check=False)
        self.assertNotEqual(fuera.returncode, 0)
        self.assertIn("[-120, +60]", fuera.stderr)

    def test_c6_si_la_fraccion_se_aleja_de_lo_pedido_se_avisa(self) -> None:
        """Entre -80 y -40 dB la fracción antigua es tosca: se conserva, pero ahora se avisa."""
        wav = comun.sine_wav(amp=20000)
        _, resumen = flow.encode_with_volume(wav, gain_db=-79.0, volume_mode="metadata")
        self.assertEqual(resumen["volume"]["gain_ratio"], "1/10000")           # la misma fracción de antes
        self.assertTrue(any("pediste -79 dB" in aviso for aviso in resumen["volume"]["warnings"]))
        for gain_db, modo, extra in ((3.0, "metadata", {}), (3.0, "limiter", {"keep_original": True}),
                                     (-100.0, "metadata", {}), (6.0, "linear-exact", {})):
            _, resumen = flow.encode_with_volume(comun.sine_wav(amp=8000), gain_db=gain_db, volume_mode=modo, **extra)
            self.assertEqual(resumen["volume"]["warnings"], [], (gain_db, modo))
