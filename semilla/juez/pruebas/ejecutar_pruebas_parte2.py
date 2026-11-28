"""Ejecuta las pruebas automáticas de reconstructor/ y codec_nuevo/, guarda su salida
textual íntegra y genera pruebas/informe_parte2.json con todos los casos verificados.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
import subprocess
import sys
from time import perf_counter

sys.dont_write_bytecode = True

RAIZ = Path(__file__).resolve().parent.parent
PRUEBAS = RAIZ / "pruebas"
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=RAIZ,
        capture_output=True,
        text=True,
        creationflags=_NO_WINDOW,
    )


def main() -> int:
    t0 = perf_counter()

    # 1. Ejecutar pruebas unitarias de reconstructor/
    r1 = run_cmd([sys.executable, "-B", "-m", "unittest", "reconstructor/test_reconstructor.py", "-v"])
    (PRUEBAS / "salida_pruebas_reconstructor.txt").write_text(r1.stdout + r1.stderr, encoding="utf-8")
    print("=== test_reconstructor.py (rc=", r1.returncode, ") ===", flush=True)
    print(r1.stderr, flush=True)

    # 2. Ejecutar pruebas unitarias de codec_nuevo/
    r2 = run_cmd([sys.executable, "-B", "-m", "unittest", "codec_nuevo/test_codec_nuevo.py", "-v"])
    (PRUEBAS / "salida_pruebas_codec_nuevo.txt").write_text(r2.stdout + r2.stderr, encoding="utf-8")
    print("=== test_codec_nuevo.py (rc=", r2.returncode, ") ===", flush=True)
    print(r2.stderr, flush=True)

    # 3. Medir y verificar todos los casos estructurados de entrega
    import importlib.util
    _sp = importlib.util.spec_from_file_location("sem1_reconstructor", RAIZ / "reconstructor" / "reconstructor.py")
    assert _sp is not None and _sp.loader is not None
    rec = importlib.util.module_from_spec(_sp)
    _sp.loader.exec_module(rec)

    casos_dir = PRUEBAS / "reconstructor_casos"
    orig_pcm = (RAIZ / "material/audio/original.pcm").read_bytes()
    orig_sha = hashlib.sha256(orig_pcm).hexdigest()

    casos_resumen = []

    def registrar_sem(nombre: str, pcm_bytes: bytes, *, mode: str, embed_sha256: bool = False,
                      flac_scope: str = "full") -> dict:
        sem_bytes, info = rec.codificar(
            pcm_bytes, mode=mode, embed_sha256=embed_sha256, flac_scope=flac_scope
        )
        sem_path = casos_dir / f"entrega_{nombre}.sem"
        sha_path = casos_dir / f"entrega_{nombre}.pcm.sha256"
        sem_path.write_bytes(sem_bytes)
        sha_path.write_text(f"{info['pcm_sha256']}  {nombre}.pcm\n", encoding="utf-8")
        # Verificación aislada en subproceso (con material/audio/ bloqueado)
        rv = run_cmd([
            sys.executable, "-B", "reconstructor/reconstructor.py", "verify",
            str(sem_path), "--sha256-file", str(sha_path),
        ])
        assert rv.returncode == 0, rv.stderr
        vinfo = json.loads(rv.stdout)
        assert vinfo["acceso_material_audio_bloqueado"] is True
        assert vinfo["sha256_externo_verificado"] is True
        assert vinfo["pcm_sha256"] == info["pcm_sha256"]
        entrada = {
            "nombre": nombre,
            "formato": "SEM1",
            "archivo": sem_path.relative_to(RAIZ).as_posix(),
            "modo": info["modo"],
            "semilla_bytes": info["semilla_bytes"],
            "cabecera_bytes": info["cabecera_bytes"],
            "parametros_modelo_bytes": info["parametros_modelo_bytes"],
            "residuos_o_carga_bytes": info["residuos_o_carga_bytes"],
            "sha256_embebido_bytes": info["sha256_embebido_bytes"],
            "salida_bytes": info["salida_bytes"],
            "pcm_sha256": info["pcm_sha256"],
            "semilla_sha256": info["semilla_sha256"],
            "exacto": True,
            "verificacion_aislada_ok": True,
            "declarado_aparte": info["declarado_aparte"],
        }
        casos_resumen.append(entrada)
        return entrada

    # Casos de semilla diminuta
    pcm_c4, _ = rec.generar_control("C4_2880k", 720000)
    registrar_sem("sintetico_C4_2880k", pcm_c4, mode="auto")

    pcm_f16_2880, _ = rec.generar_control("F16_2880k", 720000)
    registrar_sem("sintetico_F16_2880k", pcm_f16_2880, mode="auto")
    registrar_sem("sintetico_F16_2880k_con_sha256", pcm_f16_2880, mode="auto", embed_sha256=True)

    pcm_f16_8k, _ = rec.generar_control("F16_8k", 2048)
    registrar_sem("sintetico_F16_8k", pcm_f16_8k, mode="auto")

    pcm_lcg, _ = rec.generar_control("LCG16", 16384)
    registrar_sem("sintetico_LCG16_64k", pcm_lcg, mode="auto")

    pcm_f16_st, _ = rec.generar_control("F16_estereo", 16384)
    registrar_sem("sintetico_F16_estereo_64k", pcm_f16_st, mode="auto")

    # Casos de audio/original.pcm
    registrar_sem("original_pcm_flac_full", orig_pcm, mode="flac", flac_scope="full")
    registrar_sem("original_pcm_flac_subset", orig_pcm, mode="flac", flac_scope="subset")
    registrar_sem("original_pcm_nativo_lpc", orig_pcm, mode="nativo")

    # Caso de control incompresible (confirma respaldo identidad)
    pcm_inc, _ = rec.generar_control("incompresible_sha256", 16384)
    registrar_sem("control_incompresible_64k", pcm_inc, mode="auto")

    # Casos en codec_nuevo/flow.py (--mode semilla y --mode semilla-nativa)
    flow_dir = PRUEBAS / "codec_nuevo_casos"
    flow_cases = [
        ("flow_semilla_sintetico_F16_2880k", flow_dir / "sint_F16_2880k.flow", pcm_f16_2880),
        ("flow_semilla_original_pcm", flow_dir / "original-semilla.flow", orig_pcm),
        ("flow_semilla_nativa_original_pcm", flow_dir / "original-semilla-nativa.flow", orig_pcm),
    ]
    for nombre, flw_path, expected_pcm in flow_cases:
        rf = run_cmd([sys.executable, "-B", "codec_nuevo/flow.py", "inspect", str(flw_path)])
        assert rf.returncode == 0, rf.stderr
        ins = json.loads(rf.stdout)
        dec_tmp = flow_dir / f"verif_{nombre}.pcm"
        rd = run_cmd([sys.executable, "-B", "codec_nuevo/flow.py", "decode-pcm", str(flw_path), str(dec_tmp)])
        assert rd.returncode == 0, rd.stderr
        dinfo = json.loads(rd.stdout)
        assert dec_tmp.read_bytes() == expected_pcm
        flw_bytes = flw_path.read_bytes()
        casos_resumen.append({
            "nombre": nombre,
            "formato": "FLOWWAV1",
            "archivo": flw_path.relative_to(RAIZ).as_posix(),
            "modo": ins["storage"],
            "semilla_bytes": len(flw_bytes),
            "salida_bytes": len(expected_pcm),
            "pcm_sha256": dinfo["pcm_sha256"],
            "semilla_sha256": hashlib.sha256(flw_bytes).hexdigest(),
            "exacto": True,
            "verificacion_aislada_ok": True,
        })

    pruebas_pasan = (r1.returncode == 0) and (r2.returncode == 0)
    informe = {
        "segundos": round(perf_counter() - t0, 3),
        "pruebas_pasan": pruebas_pasan,
        "test_reconstructor_rc": r1.returncode,
        "test_codec_nuevo_rc": r2.returncode,
        "pcm_original_bytes": len(orig_pcm),
        "pcm_original_sha256": orig_sha,
        "casos": casos_resumen,
    }
    (PRUEBAS / "informe_parte2.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("\n=== RESUMEN PARTE 2 ===")
    for c in casos_resumen:
        print(f"  {c['nombre']:36s} | {c['formato']:8s} | {c['modo']:20s} | sem={c['semilla_bytes']:9d} B -> out={c['salida_bytes']:9d} B | exact={c['exacto']}")
    print(f"PRUEBAS_PASAN={pruebas_pasan} ({informe['segundos']}s)")
    return 0 if pruebas_pasan else 1


if __name__ == "__main__":
    sys.exit(main())
