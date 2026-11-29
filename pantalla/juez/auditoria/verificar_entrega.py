"""Verificación de entrega, sin procesos hijos ni sensores."""
import os,sys
for n in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"): os.environ[n]="1"
sys.dont_write_bytecode=True
from pathlib import Path
import ast,contextlib,hashlib,io,json,math,runpy,shutil,time
from unittest.mock import patch
R=Path(__file__).resolve().parent.parent
A=R/"auditoria"
sys.path.insert(0,str(R/"herramienta"))
import simular,en_vivo

def cerca(a,b): assert math.isclose(a,b,abs_tol=1e-9,rel_tol=1e-10),(a,b)
def main():
    inicio=time.perf_counter()
    resultado=json.loads((R/"resultado.json").read_text(encoding="utf-8"))
    assert set(resultado)=={"caja","modelo_que_juzga","auditoria","positiva","sorpresa","veredicto","formula_F","herramienta","sensibilidad","prueba_en_panel_real"}
    assert [v["id"] for v in resultado["positiva"]]==[f"P{i}" for i in range(1,12)]
    assert [v["id"] for v in resultado["sorpresa"]]==[f"S{i}" for i in range(1,9)]
    for v in resultado["positiva"]: assert set(v)=={"id","predicho","medido_por_juez","valor","nota"} and v["valor"] in (0,1)
    for v in resultado["sorpresa"]: assert set(v)=={"id","enunciado","efecto_declarado_W","efecto_juez_W","valor","nota"} and v["valor"] in (0,1)
    assert resultado["veredicto"]["respuesta"] in ("si","no","depende")
    assert set(resultado["herramienta"])=={"comando","escenarios","promedio_ahorro_pct"}
    for v in resultado["herramienta"]["escenarios"].values():
        assert set(v)=={"normal_J","hipotetico_J","ahorro_pct","ahorro_W","hz_medio","cuadros_enviados","calidad"}
        assert set(v["calidad"])=={"error_L_medio","error_L_p99","error_L_max","pct_pixeles_error_mayor_2"}
    for p in (R/"herramienta").glob("*.py"): ast.parse(p.read_text(encoding="utf-8"))
    informes=[]
    for nombre in ("herramienta-sin-psr.json","herramienta-con-psr.json","herramienta-contraste-0.5.json","herramienta-contraste-2.json"):
        datos=json.loads((A/nombre).read_text(encoding="utf-8"))
        for e,r in datos["escenarios"].items():
            cerca(r["normal_J"]/10,r["normal_W"])
            cerca(r["hipotetico_J"]/10,r["hipotetico_W"])
            cerca(sum(r["componentes_W"]["hipotetico"].values()),r["hipotetico_W"])
            cerca(r["ahorro_W"],r["normal_W"]-r["hipotetico_W"])
            cerca(r["hipotetico_mWh_por_minuto"],r["hipotetico_W"]*1000/60)
            assert r["rasgos"]["cuadros_perdidos"]==0
            assert r["rasgos"]["cuadros_distintos_mostrados"]==dict(texto=20,desplazamiento=236,video=240,juego=590)[e]
            assert r["calidad"]["peor_instante_pct_mayor_2"]<=1
            assert r["cuadros_enviados"]<=600
        informes.append(nombre)
    k=simular.cargar_constantes()
    for x in (-.1,1.1,float("nan")):
        try: simular.cargar_constantes(brillo=x)
        except ValueError: pass
        else: raise AssertionError("Brillo inválido aceptado")
    assert en_vivo.estimar({"brillo":None,"hz":60},k) is None
    assert en_vivo.estimar({"brillo":.9,"hz":None},k) is None
    args_original=sys.argv[:]
    # Si el modo simulado intenta mirar el equipo, esta prueba falla.
    captura=io.StringIO()
    with patch.object(en_vivo,"sensores",side_effect=AssertionError("Consulta real prohibida")),patch.object(en_vivo,"foto",side_effect=AssertionError("Captura prohibida")):
        sys.argv=["en_vivo.py","--simulado","--segundos","3","--escenario","juego"]
        with contextlib.redirect_stdout(captura): en_vivo.main()
    (A/"en-vivo-simulado-salida.txt").write_text(captura.getvalue(),encoding="utf-8")
    sys.argv=args_original
    # Portabilidad real: solo copiar la carpeta herramienta y los datos exigidos.
    destino=A/"prueba_portable"
    shutil.copytree(R/"herramienta",destino/"herramienta",dirs_exist_ok=True)
    shutil.copytree(R/"material/grabacion",destino/"material/grabacion",dirs_exist_ok=True)
    for nombre in ("constantes.json","ficha-panel.json"):
        shutil.copy2(R/"material"/nombre,destino/"material"/nombre)
    (destino/"cambio.json").write_text('{"P_luz_max":1.455}')
    for nombre in ("simular","grabacion_local"): sys.modules.pop(nombre,None)
    sys.path.insert(0,str(destino/"herramienta"))
    sys.argv=["simular.py","--escenario","texto","--brillo","0","--con-psr","--constantes",str(destino/"cambio.json"),"--json",str(destino/"salida.json")]
    salida=io.StringIO()
    with contextlib.redirect_stdout(salida): runpy.run_path(str(destino/"herramienta/simular.py"),run_name="__main__")
    sys.argv=args_original
    (A/"portabilidad-salida.txt").write_text(salida.getvalue(),encoding="utf-8")
    prueba=json.loads((destino/"salida.json").read_text(encoding="utf-8"))
    assert prueba["constantes"]["brillo_actual"]==0
    assert prueba["constantes"]["P_luz_max"]==1.455
    assert prueba["psr"] is True
    assert prueba["escenarios"]["texto"]["calidad"]["error_L_max"]==0
    cerca(prueba["escenarios"]["texto"]["componentes_W"]["normal"]["luz"],0)
    # Verificar cada byte protegido y los tres pares de sellos.
    n_archivos=0
    for linea in (R/"SELLO-entrada.sha256").read_text().splitlines():
        if not linea.strip(): continue
        h,nombre=linea.split(maxsplit=1)
        assert hashlib.sha256((R/nombre).read_bytes()).hexdigest()==h,nombre
        n_archivos+=1
    for carpeta in (R,R/"material/positiva",R/"material/sorpresa"):
        h=(carpeta/"HIPOTESIS-SELLADAS.md.sha256").read_text().split()[0]
        assert hashlib.sha256((carpeta/"HIPOTESIS-SELLADAS.md").read_bytes()).hexdigest()==h
    dur=time.perf_counter()-inicio
    assert dur<600
    comprobacion=dict(esquema_exacto=True,informes_energia_calidad_verificados=informes,
       ningun_cuadro_perdido=True,calidad_limite_cumplido=True,modo_simulado_sin_sensores=True,
       portabilidad_y_opciones=True,archivos_protegidos_intactos=n_archivos,tres_sellos_intactos=True,segundos=dur)
    (A/"verificacion-final.json").write_text(json.dumps(comprobacion,indent=2),encoding="utf-8")
    print(json.dumps(comprobacion,indent=2))
if __name__=="__main__": main()
