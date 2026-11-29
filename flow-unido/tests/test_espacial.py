"""Pruebas de la mejora ESPACIAL (formato JZ4D001): un WAV estéreo normal + una ficha `.jz4d`
que juntos devuelven exactos los 4 canales.

Se comprueba contra la pareja que entregó el juez de la apuesta 4D, contra su programa y contra
la demostración independiente (`demo_ficha.py`), y se prueban la ida y vuelta, la cabecera y
todos los rechazos de la especificación.
"""
from __future__ import annotations

import hashlib
import io
import itertools
import struct
import wave

import numpy as np

import comun
from comun import flow

import espacial


def campo_suave(frames: int = 5000, semilla: int = 1) -> np.ndarray:
    """Campo de 4 canales con poco volumen: su base cabe de sobra en el margen de reproducción."""
    return np.random.default_rng(semilla).integers(-7000, 7001, size=(frames, 4), dtype=np.int64)


def campo_extremo(frames: int = 200000, semilla: int = 4) -> np.ndarray:
    """Tramas al azar que usan TODO el rango de 16 bits (la base da la vuelta muchas veces)."""
    return np.random.default_rng(semilla).integers(-32768, 32768, size=(frames, 4), dtype=np.int64)


class TestEspacialContraElJuez(comun.FlowTestCase):
    """Mismos bytes que la pareja del juez, en los dos sentidos."""

    def test_e1_decode_spatial_de_la_pareja_del_juez_da_el_campo_original(self) -> None:
        self.need(comun.JUDGE_BASE, comun.JUDGE_TOKEN, comun.FIELD_4CH)
        resumen = self.cli_json("decode-spatial", comun.JUDGE_BASE, comun.JUDGE_TOKEN, self.tmp / "campo.wav")
        self.assertEqual((self.tmp / "campo.wav").read_bytes(), comun.FIELD_4CH.read_bytes())
        self.assertEqual(resumen["frames"], 720000)
        self.assertEqual(resumen["field_channels"], 4)

    def test_e2_encode_spatial_da_base_y_ficha_identicas_a_las_del_juez(self) -> None:
        self.need(comun.JUDGE_BASE, comun.JUDGE_TOKEN, comun.FIELD_4CH)
        resumen = self.cli_json("encode-spatial", comun.FIELD_4CH, self.tmp / "base.wav", self.tmp / "ficha.jz4d")
        self.assertEqual((self.tmp / "base.wav").read_bytes(), comun.JUDGE_BASE.read_bytes())
        self.assertEqual((self.tmp / "ficha.jz4d").read_bytes(), comun.JUDGE_TOKEN.read_bytes())
        self.assertEqual((resumen["base_bytes"], resumen["token_bytes"]), (2880044, 2880104))
        self.assertEqual(resumen["base_peak"], 28484)                     # lo mismo que midió el juez
        self.assertEqual(resumen["base_samples_outside_headroom"], 0)
        self.assertEqual(resumen["base_samples_wrapped"], 0)

    def test_e3_mismos_resultados_que_el_programa_del_juez(self) -> None:
        """Función por función, `espacial.py` da lo mismo que el `codec.py` del juez."""
        self.need(comun.JUDGE_SPATIAL_CODEC)
        juez = comun.load_module("codec_del_juez", comun.JUDGE_SPATIAL_CODEC)
        self.assertEqual((espacial.MAGIC, espacial.HEADER.format, espacial.HEADROOM),
                         (juez.MAGIC, juez.HEADER.format, juez.HEADROOM))
        for nombre, campo in (("suave", campo_suave()), ("extremo", campo_extremo(20000)),
                              ("vacio", np.empty((0, 4), dtype=np.int64))):
            with self.subTest(campo=nombre):
                for mio, suyo in zip(espacial.encode(campo), juez.encode(campo)):
                    self.assertTrue(np.array_equal(mio, suyo))
                self.assertEqual(espacial.serialize_pair(campo, 44100), juez.serialize_pair(campo, 44100))
                base_blob, ficha_blob = juez.serialize_pair(campo, 44100)
                recuperado, hz = espacial.deserialize_pair(base_blob, ficha_blob)     # lo suyo se abre aquí
                self.assertTrue(np.array_equal(recuperado, campo))
                self.assertEqual(hz, 44100)
                recuperado, hz = juez.deserialize_pair(*espacial.serialize_pair(campo, 44100))   # y lo de aquí, allí
                self.assertTrue(np.array_equal(recuperado, campo))

    def test_e4_mismos_resultados_que_la_demostracion_independiente(self) -> None:
        """`demo_ficha.py` se escribió aparte, desde la especificación: debe coincidir."""
        self.need(comun.DEMO_FICHA)
        demo = comun.load_module("demo_ficha_independiente", comun.DEMO_FICHA)
        campo = campo_extremo(50000, semilla=9)
        w, x, y, z = campo.T
        base, ficha, _ = espacial.encode(campo)
        izquierda, derecha = demo.codificar(w, x, y, z)
        self.assertTrue(np.array_equal(base[:, 0], izquierda) and np.array_equal(base[:, 1], derecha))
        w2, y2 = demo.decodificar(base[:, 0], base[:, 1], ficha[:, 0], ficha[:, 1])
        self.assertTrue(np.array_equal(w2, w) and np.array_equal(y2, y))


class TestEspacialIdaYVuelta(comun.FlowTestCase):
    """Los 4 canales regresan exactos, también cuando la base no cabe en 16 bits."""

    def test_e5_tramas_al_azar_de_todo_el_rango_de_16_bits(self) -> None:
        campo = campo_extremo()
        base, ficha, sin_vuelta = espacial.encode(campo)
        self.assertGreater(int(np.count_nonzero(base != sin_vuelta)), 1000, "la prueba debe forzar vueltas")
        self.assertTrue(np.array_equal(espacial.decode(base, ficha), campo))
        recuperado, hz = espacial.deserialize_pair(*espacial.serialize_pair(campo, 48000))
        self.assertTrue(np.array_equal(recuperado, campo))
        self.assertEqual(hz, 48000)
        self.assertEqual((int(campo.min()), int(campo.max())), (-32768, 32767))   # de verdad todo el rango

    def test_e6_el_caso_que_rompia_el_esquema_original(self) -> None:
        """(32767, 0, 32767, 0): la base pediría un 49 151, que no cabe en 16 bits. Aun así regresa."""
        campo = np.array([[32767, 0, 32767, 0]], dtype=np.int64)
        base, ficha, sin_vuelta = espacial.encode(campo)
        self.assertEqual(sin_vuelta.tolist(), [[49151, 16384]])
        self.assertEqual(base.tolist(), [[49151 - 65536, 16384]])                # dio la vuelta
        self.assertEqual(espacial.decode(base, ficha).tolist(), campo.tolist())
        recuperado, _ = espacial.deserialize_pair(*espacial.serialize_pair(campo, 48000))
        self.assertEqual(recuperado.tolist(), campo.tolist())

    def test_e7_casos_limite_de_la_especificacion(self) -> None:
        extremos = (-32768, -32767, -1, 0, 1, 32766, 32767)
        todas = np.arange(-32768, 32768, dtype=np.int64)
        casos = {
            "vacio": np.empty((0, 4), dtype=np.int64),
            "una trama": np.array([[-32768, -32768, -32768, -32768]], dtype=np.int64),
            "2401 combinaciones de extremos": np.array(list(itertools.product(extremos, repeat=4)), dtype=np.int64),
            "los 65536 valores de Y": np.column_stack((todas[::-1], espacial.signed16(todas * 3), todas,
                                                       espacial.signed16(todas * 5 + 17))),
        }
        for nombre, campo in casos.items():
            with self.subTest(caso=nombre):
                base, ficha, _ = espacial.encode(campo)
                self.assertTrue(np.array_equal(espacial.decode(base, ficha), campo))
                base_blob, ficha_blob = espacial.serialize_pair(campo, 48000)
                self.assertEqual((len(base_blob), len(ficha_blob)), (44 + 4 * len(campo), 104 + 4 * len(campo)))
                self.assertTrue(np.array_equal(espacial.deserialize_pair(base_blob, ficha_blob)[0], campo))

    def test_e8_por_linea_de_comandos_con_todo_el_rango(self) -> None:
        """La orden se niega si la base no cabe en el margen; con --allow-wrap escribe y regresa exacto."""
        campo = campo_extremo(30000, semilla=12)
        campo[0] = (32767, 0, 32767, 0)
        campo_wav = espacial.wav_bytes(campo, 48000)
        (self.tmp / "campo.wav").write_bytes(campo_wav)

        negado = self.cli("encode-spatial", "campo.wav", "base.wav", "ficha.jz4d", check=False)
        self.assertNotEqual(negado.returncode, 0)
        self.assertIn("margen de reproducción", negado.stderr)
        self.assertFalse((self.tmp / "base.wav").exists() or (self.tmp / "ficha.jz4d").exists())

        resumen = self.cli_json("encode-spatial", "campo.wav", "base.wav", "ficha.jz4d", "--allow-wrap")
        self.assertGreater(resumen["base_samples_wrapped"], 0)
        self.assertEqual(len(resumen["warnings"]), 1)
        self.cli("decode-spatial", "base.wav", "ficha.jz4d", "vuelta.wav")
        self.assertEqual((self.tmp / "vuelta.wav").read_bytes(), campo_wav)

    def test_e9_sin_la_ficha_no_hay_regreso(self) -> None:
        """Dos campos distintos dan la misma base: con el estéreo solo no se sabe cuál era."""
        campo_a = np.array([[100, 0, 50, 0]], dtype=np.int64)
        campo_b = np.array([[99, 4, 50, 0]], dtype=np.int64)
        base_a, ficha_a, _ = espacial.encode(campo_a)
        base_b, ficha_b, _ = espacial.encode(campo_b)
        self.assertTrue(np.array_equal(base_a, base_b))
        self.assertFalse(np.array_equal(ficha_a, ficha_b))


class TestEspacialFormato(comun.FlowTestCase):
    """La cabecera de 104 bytes, las huellas y los rechazos, tal como los fija la especificación."""

    def setUp(self) -> None:
        super().setUp()
        self.campo = campo_suave(3000, semilla=3)
        self.base_blob, self.ficha_blob = espacial.serialize_pair(self.campo, 44100)

    def test_f1_cabecera_de_la_ficha_campo_por_campo(self) -> None:
        self.assertEqual(espacial.HEADER.size, 104)
        ficha = self.ficha_blob
        self.assertEqual(ficha[0:8], bytes.fromhex("4a5a344430303100"))               # «JZ4D001» + cero
        self.assertEqual(struct.unpack_from("<H", ficha, 8)[0], 1)                     # versión
        self.assertEqual(struct.unpack_from("<H", ficha, 10)[0], 104)                  # tamaño de cabecera
        self.assertEqual(struct.unpack_from("<I", ficha, 12)[0], 0)                    # banderas
        self.assertEqual(struct.unpack_from("<I", ficha, 16)[0], 44100)                # frecuencia
        self.assertEqual(struct.unpack_from("<Q", ficha, 20)[0], 3000)                 # tramas
        self.assertEqual(struct.unpack_from("<H", ficha, 28)[0], 16)                   # bits por muestra
        self.assertEqual(struct.unpack_from("<H", ficha, 30)[0], 2)                    # canales de la ficha
        self.assertEqual(struct.unpack_from("<I", ficha, 32)[0], 1)                    # transformación
        self.assertEqual(struct.unpack_from("<I", ficha, 36)[0], 0)                    # reservado
        self.assertEqual(ficha[40:72], hashlib.sha256(self.base_blob).digest())        # huella de la base
        pcm_original = self.campo.astype("<i2").tobytes()
        self.assertEqual(ficha[72:104], hashlib.sha256(pcm_original).digest())         # huella del original
        self.assertEqual(ficha[104:], self.campo[:, [1, 3]].astype("<i2").tobytes())   # X0,Z0,X1,Z1...
        self.assertEqual(len(ficha), 104 + 4 * 3000)

    def test_f2_la_base_es_un_wav_estereo_corriente(self) -> None:
        self.assertEqual(len(self.base_blob), 44 + 4 * 3000)
        with wave.open(io.BytesIO(self.base_blob), "rb") as lector:                    # lo lee cualquier programa
            self.assertEqual((lector.getnchannels(), lector.getsampwidth(), lector.getframerate(),
                              lector.getnframes()), (2, 2, 44100, 3000))
        capa = flow.require_pcm(self.base_blob)                                        # y también el propio FLOW
        self.assertEqual((capa.rate, capa.channels, capa.bits, capa.start, capa.frames), (44100, 2, 16, 44, 3000))
        # Aquí la base cabe en el margen: coincide con la mezcla sin dar la vuelta.
        base, _, sin_vuelta = espacial.encode(self.campo)
        self.assertTrue(np.array_equal(base, sin_vuelta))
        self.assertLessEqual(int(np.max(np.abs(sin_vuelta))), espacial.HEADROOM)

    def test_f3_una_ficha_o_una_base_estropeada_se_rechaza(self) -> None:
        estropeadas = {"ficha sin el último byte": (self.base_blob, self.ficha_blob[:-1]),
                       "ficha con un byte de más": (self.base_blob, self.ficha_blob + b"\x00"),
                       "ficha más corta que su cabecera": (self.base_blob, self.ficha_blob[:50]),
                       "base sin el último byte": (self.base_blob[:-1], self.ficha_blob),
                       "base de otra pareja": (espacial.serialize_pair(campo_suave(3000, 8), 44100)[0], self.ficha_blob)}
        # Un bit cambiado en cada campo de la cabecera y en el primer dato (mismos lugares que probó el juez).
        for lugar in (0, 8, 10, 12, 16, 20, 28, 30, 32, 36, 40, 72, 104):
            tocada = bytearray(self.ficha_blob)
            tocada[lugar] ^= 1
            estropeadas[f"bit cambiado en el byte {lugar} de la ficha"] = (self.base_blob, bytes(tocada))
        tocada = bytearray(self.base_blob)
        tocada[100] ^= 1
        estropeadas["bit cambiado en una muestra de la base"] = (bytes(tocada), self.ficha_blob)
        for nombre, (base_blob, ficha_blob) in estropeadas.items():
            with self.subTest(caso=nombre), self.assertRaises(ValueError):
                espacial.deserialize_pair(base_blob, ficha_blob)
        # La pareja sana sí se abre.
        self.assertTrue(np.array_equal(espacial.deserialize_pair(self.base_blob, self.ficha_blob)[0], self.campo))

    def test_f4_solo_se_acepta_wav_canonico_de_16_bits(self) -> None:
        bueno = espacial.wav_bytes(self.campo, 44100)
        self.assertTrue(np.array_equal(espacial.read_wav_bytes(bueno, 4)[0], self.campo))

        def con_cabecera(**cambios) -> bytes:
            """El mismo WAV con algún campo de la cabecera cambiado."""
            campos = dict(fmt=1, canales=4, hz=44100, bits=16)
            campos.update(cambios)
            alineacion = campos["canales"] * campos["bits"] // 8
            return (bueno[:20] + struct.pack("<HHIIHH", campos["fmt"], campos["canales"], campos["hz"],
                                            campos["hz"] * alineacion, alineacion, campos["bits"]) + bueno[36:])

        extra = b"LIST" + struct.pack("<I", 4) + b"INFO"                               # metadatos añadidos
        con_metadatos = bueno[:4] + struct.pack("<I", len(bueno) - 8 + len(extra)) + bueno[8:] + extra
        malos = {
            "estéreo donde se esperan 4 canales": espacial.wav_bytes(self.campo[:, :2], 44100),
            "con metadatos extra": con_metadatos,
            "RF64": b"RF64" + bueno[4:],
            "coma flotante": con_cabecera(fmt=3),
            "24 bits": con_cabecera(bits=24),
            "frecuencia cero": con_cabecera(hz=0),
            "frecuencia mayor que 192 000": con_cabecera(hz=192001),
            "le falta un byte": bueno[:-1],
            "trama incompleta": bueno[:4] + struct.pack("<I", len(bueno) - 10) + bueno[8:40]
                                + struct.pack("<I", len(bueno) - 46) + bueno[44:-2],
            "demasiado corto": bueno[:30],
        }
        for nombre, blob in malos.items():
            with self.subTest(caso=nombre), self.assertRaises(ValueError):
                espacial.read_wav_bytes(blob, 4)
        with self.assertRaises(ValueError):
            espacial.wav_bytes(self.campo, 192001)
        with self.assertRaises(ValueError):
            espacial.encode(self.campo[:, :3])                                         # faltan canales
        with self.assertRaises(ValueError):
            espacial.encode(self.campo + 40000)                                        # no cabe en 16 bits

    def test_f5_la_linea_de_comandos_rechaza_y_no_escribe(self) -> None:
        (self.tmp / "base.wav").write_bytes(self.base_blob)
        tocada = bytearray(self.ficha_blob)
        tocada[200] ^= 1                                                               # un bit de la ficha
        (self.tmp / "ficha.jz4d").write_bytes(bytes(tocada))
        rechazo = self.cli("decode-spatial", "base.wav", "ficha.jz4d", "campo.wav", check=False)
        self.assertNotEqual(rechazo.returncode, 0)
        self.assertIn("huella de origen", rechazo.stderr)
        self.assertFalse((self.tmp / "campo.wav").exists())
        # Rutas repetidas: tampoco.
        repetida = self.cli("decode-spatial", "base.wav", "ficha.jz4d", "base.wav", check=False)
        self.assertNotEqual(repetida.returncode, 0)
        self.assertEqual((self.tmp / "base.wav").read_bytes(), self.base_blob)
        # Y un estéreo no sirve como campo de 4 canales.
        estereo = self.cli("encode-spatial", "base.wav", "b2.wav", "f2.jz4d", check=False)
        self.assertNotEqual(estereo.returncode, 0)
        self.assertIn("4 canales", estereo.stderr)
