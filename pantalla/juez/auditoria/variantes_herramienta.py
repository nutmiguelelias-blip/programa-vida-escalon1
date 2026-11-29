"""Variantes y sensibilidad: un proceso por corrida, sin procesos hijos."""
from pathlib import Path
import json,sys,time
sys.dont_write_bytecode=True
A=Path(__file__).resolve().parent
sys.path.insert(0,str(A.parent/"herramienta"))
import simular

def main():
    modo=sys.argv[1]
    base=json.loads((A/"herramienta-sin-psr.json").read_text(encoding="utf-8"))
    k=simular.cargar_constantes()
    inicio=time.perf_counter()
    if modo=="psr":
        res={}
        for esc in simular.grabacion.ESCENARIOS:
            r=simular.simular(esc,k,True,evaluar=False)
            # PSR solo altera enlace y control. Misma imagen y mismos instantes de barrido.
            assert r["hz_medio"]==base["escenarios"][esc]["hz_medio"]
            assert r["rasgos"]["retraso_max_ms"]==base["escenarios"][esc]["rasgos"]["retraso_max_ms"]
            r["calidad"]=base["escenarios"][esc]["calidad"]
            res[esc]=r
            simular.imprimir(esc,r)
        out=dict(escenarios=res,psr=True,calidad_reutilizada="Misma cronología y píxeles que sin PSR: solo cambia el enlace y el control",
                 promedio_ahorro_pct=sum(r["ahorro_pct"] for r in res.values())/4)
        archivo="herramienta-con-psr.json"
    else:
        factor=float(modo)
        ruta=A/("constantes-contraste-"+modo+".json")
        ruta.write_text(json.dumps({"contraste":500*factor}))
        k=simular.cargar_constantes(ruta)
        out=simular.ejecutar(k,simular.grabacion.ESCENARIOS,False)
        archivo="herramienta-contraste-"+modo+".json"
    out["segundos_de_calculo"]=time.perf_counter()-inicio
    assert out["segundos_de_calculo"]<600
    (A/archivo).write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
    print("Guardado",archivo,"en",out["segundos_de_calculo"],"s",flush=True)
if __name__=="__main__": main()
