"""Suite completa de pruebas para reproductor nativo adaptativo y adaptador universal FLOW."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import numpy as np

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adaptador_universal import (  # noqa: E402
    convertir_codec,
    desenvolver_flow_a_original,
    envolver_archivo_en_flow,
    huellas_pcm,
    verificar_formula_universal,
)
from motor_adaptativo import (  # noqa: E402
    PERFILES_DISPONIBLES,
    abrir_y_adaptar,
    clasificar_dispositivo,
    detectar_hardware_audio,
)


def main():
    print("[1/6] Verificando fórmula universal F_{2c+1,c}, deshacerFFamilia y Toroide C-4 (k=8,16,24,32)...")
    rep_f = verificar_formula_universal(muestras=10000)
    assert rep_f["todos_ok"] is True
    for k, info in rep_f["resultados"].items():
        assert info["errores"] == 0, f"Error en {k}: {info}"
        print(f"  OK {k} ({info['modo']}): {info['palabras']:,} palabras -> 0 errores")

    print("[2/6] Verificando saltos de terminación de línea (LF estricto en scripts macOS .command)...")
    for name in ("Abrir_FLOW_Mac.command", "Instalar_FLOW_Mac.command"):
        raw = (HERE / name).read_bytes()
        assert b"\r" not in raw, f"CR detectado en {name}"
        print(f"  OK {name}: LF puro ({len(raw)} B)")

    print("[3/6] Verificando detección de hardware y clasificador de las 7 clases...")
    hw = detectar_hardware_audio()
    assert hw["dispositivo_activo"]["nombre"]
    assert hw["perfil_recomendado"] in PERFILES_DISPONIBLES
    print(f"  OK hardware activo ({hw['so']}): {hw['dispositivo_activo']['nombre']} -> {hw['perfil_recomendado']}")
    casos = [
        ("FxSound Speakers (FxSound Audio Enhancer)", 2, "enhancer"),
        ("Focusrite Scarlett 2i2 USB", 2, "estudio"),
        ("Sony WH-1000XM4 Headphones", 2, "audifonos"),
        ("JBL Flip 6 Bluetooth", 2, "bluetooth"),
        ("HP V194 (NVIDIA High Definition Audio)", 2, "monitor"),
        ("Altavoces (Realtek(R) Audio)", 2, "laptop"),
        ("Speaker Mono USB", 1, "mono"),
    ]
    for nom, ch, esp in casos:
        got, _ = clasificar_dispositivo(nom, ch)
        assert got == esp, f"Clasificador falló para {nom}: obtuvo {got}, esperaba {esp}"
    print("  OK las 7 categorías de hardware clasificadas exactamente.")

    print("[4/6] Verificando adaptador universal sin pérdida (FLOW <-> WAV/FLAC/ALAC/AIFF -> FLOW)...")
    flow_demo = HERE.parent / "02_Original_Toroide_VIDA.flow"
    assert flow_demo.is_file(), f"Falta {flow_demo}"
    with tempfile.TemporaryDirectory(prefix="test_flow_uni_") as td:
        tmp = Path(td)
        base_info = abrir_y_adaptar(flow_demo, perfil="estudio")["origen"]
        huellas_ref = base_info["huellas"]

        rutas = {}
        for ext in ("wav", "flac", "m4a", "aiff"):
            out = tmp / f"conv.{ext}"
            cert = convertir_codec(flow_demo, out)
            assert cert["pcm_exacto_verificado"] is True
            assert cert["destino_con_perdida"] is False
            assert cert["huellas_salida"] == huellas_ref
            rutas[ext] = out
            print(f"  OK .flow -> .{ext}: {cert['bytes_salida']:,} B | C-4 idéntica (0 errores)")

        # Reconvertir FLAC de vuelta a .flow verificando isomorfismo exacto
        re_flow = tmp / "reconvertida.flow"
        cert_back = convertir_codec(rutas["flac"], re_flow)
        assert cert_back["pcm_exacto_verificado"] is True
        assert cert_back["huellas_salida"] == huellas_ref
        print(f"  OK .flac -> .flow reconversión inversa: {cert_back['bytes_salida']:,} B | C-4 idéntica (0 errores)")

        # Probar exportación con pérdida transparente (mp3 / opus)
        out_mp3 = tmp / "export.mp3"
        cert_mp3 = convertir_codec(flow_demo, out_mp3)
        assert cert_mp3["destino_con_perdida"] is True
        assert out_mp3.stat().st_size > 10000
        out_opus = tmp / "export.opus"
        cert_opus = convertir_codec(flow_demo, out_opus)
        assert cert_opus["destino_con_perdida"] is True
        assert out_opus.stat().st_size > 5000
        print(f"  OK exportación transparente con pérdida: mp3={cert_mp3['bytes_salida']:,} B, opus={cert_opus['bytes_salida']:,} B")

        # Probar envoltura universal byte-exacta k=8 sobre MP3 real si existe en showcase
        mp3_real = Path("D:/antigravity-trabajo/showcase-flow-canciones/04_Regalo_VIDA_Humanidad_fuente.mp3")
        src_env = mp3_real if mp3_real.is_file() else out_mp3
        env_flow = tmp / "envuelto.flow"
        desenv = tmp / "recuperado.mp3"
        r_env = envolver_archivo_en_flow(src_env, env_flow)
        r_des = desenvolver_flow_a_original(env_flow, desenv)
        assert r_env["huellas_k8"] == r_des["huellas_k8"]
        assert hashlib.sha256(src_env.read_bytes()).hexdigest() == hashlib.sha256(desenv.read_bytes()).hexdigest()
        print(f"  OK envoltura universal byte-exacta k=8 ({src_env.name}): 0 bytes de diferencia")

    print("[5/6] Verificando motor adaptativo acústico (bypass bit-exacto + 6 perfiles + AutoEq)...")
    # Estudio bit-exacto en 02_Original_Toroide_VIDA.flow vs WAV original
    r_est = abrir_y_adaptar(flow_demo, perfil="estudio")
    assert r_est["bit_exact_bypass"] is True
    assert r_est["wav_salida_sha256"] == r_est["origen"]["wav_sha256"]
    print(f"  OK estudio bypass bit-exacto: SHA-256 WAV idéntico ({r_est['wav_salida_sha256'][:16]}...)")

    # Todos los perfiles DSP sobre pistas reales si existen en local
    sc = Path("D:/antigravity-trabajo/showcase-flow-canciones")
    clair = sc / "03_ObraMaestra_ClairDeLune.flow"
    regalo = sc / "04_Regalo_VIDA_Humanidad.flow"
    pista_dsp = regalo if regalo.is_file() else flow_demo
    for perf in ("enhancer", "laptop", "audifonos", "bluetooth", "monitor", "mono"):
        r_dsp = abrir_y_adaptar(pista_dsp, perfil=perf)
        assert r_dsp["pico_despues_db"] <= -0.7, f"Pico muy alto en {perf}: {r_dsp['pico_despues_db']}"
        print(f"  OK perfil={perf:9s}: RMS {r_dsp['rms_antes_db']:+.2f}->{r_dsp['rms_despues_db']:+.2f} dB, Pico={r_dsp['pico_despues_db']:+.2f} dBFS")

    r_ae = abrir_y_adaptar(pista_dsp, perfil="audifonos", auricular="sony-wh-1000xm4")
    assert r_ae["auricular_aplicado"] == "Sony WH-1000XM4"
    assert r_ae["pico_despues_db"] <= -0.7
    print(f"  OK AutoEq {r_ae['auricular_aplicado']}: Pico={r_ae['pico_despues_db']:+.2f} dBFS")

    if clair.is_file():
        r_cl = abrir_y_adaptar(clair, perfil="laptop")
        assert r_cl["rms_despues_db"] > r_cl["rms_antes_db"] + 5.0
        assert r_cl["pico_despues_db"] <= -0.7
        print(f"  OK Clair de lune (laptop): RMS {r_cl['rms_antes_db']:.2f} -> {r_cl['rms_despues_db']:.2f} dB, Pico={r_cl['pico_despues_db']:.2f} dBFS")

    print("[6/6] Resumen:")
    print("ALL PLAYER & UNIVERSAL ADAPTER TESTS PASSED.")


if __name__ == "__main__":
    main()
