"""Simulador del juez. Solo lee archivos sintéticos; nunca controla la pantalla."""
import os, sys
for nombre in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[nombre] = "1"
sys.dont_write_bytecode = True
from pathlib import Path
import argparse, json, math, time
import numpy as np
import grabacion_local as grabacion

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
PESOS = (.2126, .7152, .0722)

def cargar_constantes(archivo=None, brillo=None):
    datos=json.loads((RAIZ/"material/constantes.json").read_text(encoding="utf-8"))
    k={c["nombre"]:c["valor"] for c in datos["constantes"]}
    # Presupuesto explícito de CPU, distinto del costo de simular imágenes.
    k["control_ms_por_cuadro"]=.05
    if archivo:
        extra=json.loads(Path(archivo).read_text(encoding="utf-8"))
        cambios={c["nombre"]:c["valor"] for c in extra["constantes"]} if "constantes" in extra else extra
        desconocidas=set(cambios)-set(k)
        if desconocidas: raise ValueError("Constantes desconocidas: "+", ".join(sorted(desconocidas)))
        k.update(cambios)
    if brillo is not None: k["brillo_actual"]=brillo
    for nombre,valor in k.items():
        if isinstance(valor,(int,float)) and not isinstance(valor,bool):
            if not math.isfinite(valor) or valor<0: raise ValueError(nombre+" debe ser finita y no negativa")
    if not 0<=k["brillo_actual"]<=1: raise ValueError("El brillo del modelo debe estar entre 0 y 1")
    if not 0<=k["fraccion_dinamica_logica"]<=1: raise ValueError("fraccion_dinamica_logica debe estar entre 0 y 1")
    if k["gamma"]<=0: raise ValueError("gamma debe ser positiva")
    if k["contraste"]<=1: raise ValueError("contraste debe superar 1")
    if k["luz_lineal_con_potencia"] is not True:
        raise ValueError("Sin luz lineal hace falta proporcionar una curva física; false no especifica esa curva")
    if (k["ancho_px"],k["alto_px"],k["hz_normal"],k["hz_bajo"],k["bits_por_color_panel"])!=(1366,768,60,40,6):
        raise ValueError("Esta grabación y esta política requieren 1366x768, 60/40 Hz y 6 bits")
    ficha=json.loads((RAIZ/"material/ficha-panel.json").read_text(encoding="utf-8"))
    if ficha["resumen"]["bits_por_color_nativos"]!=6: raise ValueError("La ficha no coincide con el modelo de 6 bits")
    return k

def luminosidad(y):
    """L*: escala perceptual del modelo común."""
    return np.where(y>.008856,116*np.cbrt(y)-16,903.3*y)

def luminancia(img, tabla):
    return sum(PESOS[j]*tabla[img[:,:,j]] for j in range(3))

class Calidad:
    """Histograma: permite acotar el percentil sin guardar miles de millones de errores."""
    def __init__(self):
        self.hist=np.zeros(100002,dtype=np.int64)
        self.n=0; self.suma=0.; self.maximo=0.; self.mayor2=0
        self.peor=0.
    def medir(self,error):
        return (error.size,float(error.sum(dtype=np.float64)),float(error.max()),
                int(np.count_nonzero(error>2)),
                np.bincount(np.minimum((error.ravel()*1000).astype(np.int32),100001),minlength=100002))
    def agregar(self,estadistica,peso=1):
        n,s,m,n2,h=estadistica
        self.n+=n*peso; self.suma+=s*peso; self.maximo=max(m,self.maximo)
        self.mayor2+=n2*peso; self.hist+=h*peso; self.peor=max(self.peor,100*n2/n)
    def resumen(self):
        b=int(np.searchsorted(self.hist.cumsum(),math.ceil(.99*self.n)))
        intervalo=[b/1000,(b+1)/1000] if self.maximo else [0.,0.]
        return dict(error_L_medio=self.suma/self.n,error_L_p99=intervalo[0],
                    error_L_p99_intervalo=intervalo,error_L_max=self.maximo,
                    pct_pixeles_error_mayor_2=100*self.mayor2/self.n,
                    peor_instante_pct_mayor_2=self.peor,
                    referencia="N y H cuantizados a 6 bits por redondeo; mismo blanco de referencia; comparación temporal cada 1/120 s",
                    precision_p99_L=.001)

def energia(rasgos,k):
    """Convierte la actividad de la grabación en energía mediante las constantes."""
    b=k["brillo_actual"]; d=k["fraccion_dinamica_logica"]
    normal={"luz":k["P_luz_max"]*b,"logica":k["P_logica_max"],"enlace":k["P_enlace_activo"],"computo":0.}
    hip={"luz":normal["luz"]*rasgos["luz_relativa_media"],
         "logica":k["P_logica_max"]*((1-d)+d*rasgos["hz_medio"]/60),
         "enlace":k["P_enlace_activo"]*(1-rasgos["fraccion_reposo"])+k["P_enlace_reposo"]*rasgos["fraccion_reposo"],
         "computo":k["P_nucleo_ocupado"]*min(1.,rasgos["actualizaciones_control"]*k["control_ms_por_cuadro"]/1000/10)}
    pn=sum(normal.values()); ph=sum(hip.values())
    if pn<=0: raise ValueError("La potencia normal debe ser positiva para calcular porcentajes")
    return dict(normal_J=10*pn,hipotetico_J=10*ph,normal_W=pn,hipotetico_W=ph,
                ahorro_W=pn-ph,ahorro_pct=100*(pn-ph)/pn if pn else 0.,
                normal_mWh_por_minuto=pn*1000/60,hipotetico_mWh_por_minuto=ph*1000/60,
                componentes_W={"normal":normal,"hipotetico":hip},
                componentes_J={"normal":{n:10*v for n,v in normal.items()},"hipotetico":{n:10*v for n,v in hip.items()}})

def simular(esc,k,psr=False,evaluar=True):
    inicio=time.perf_counter()
    gamma=k["gamma"]; cr=k["contraste"]; b=k["brillo_actual"]
    # Igual cuantización nativa para la referencia N y la imagen H.
    niveles=63
    q8=np.rint(np.arange(256)*niveles/255).astype(np.uint8)
    luz6=1/cr+(1-1/cr)*(np.arange(64)/63)**gamma
    tabla_n=luz6[q8]
    previo=None; entrada_id=-1; cambio_tick=0; mostrados=set()
    pantalla=None; pantalla_id=-1; pantalla_ratio=1.
    ratio=1.; objetivo=1.; siguiente_barrido=0; anterior_salida=None
    racha=0; reposo=False; frecuencia=60.
    envios=0; barridos=0; controles=0; retraso_max=0.
    luz_acum=0.; hz_acum=0.; reposo_acum=0
    cambios_pix=0; cambios_pares=0
    calidad=Calidad(); ultima_clave=None; ultima_estadistica=None
    hist_cero=np.zeros(100002,dtype=np.int64); hist_cero[0]=1366*768
    cero=(1366*768,0.,0.,0,hist_cero)
    # Cada tic equivale a 1/120 s: 60 Hz ocupa dos tics; 40 Hz ocupa tres.
    for i,img in grabacion.cuadros(esc):
        if previo is None:
            cambia=True
        else:
            dif=np.any(img!=previo,axis=2)
            cambia=bool(dif.any())
            cambios_pix+=int(dif.sum()); cambios_pares+=int(cambia)
        if cambia:
            entrada_id+=1; cambio_tick=2*i
            # En el dispositivo hipotético esta estadística la da el hardware.
            # El tiempo de NumPy para simularla NO se atribuye al driver.
            mx=np.maximum(np.maximum(img[:,:,0],img[:,:,1]),img[:,:,2])
            hist=np.bincount(mx.ravel(),minlength=256)
            tope=int(np.searchsorted(hist.cumsum(),math.ceil(.99*mx.size)))
            objetivo=max(.25,float(tabla_n[tope])) if b>0 else 1.
        previo=img
        ratio_previo=ratio
        ratio=objetivo if objetivo>=ratio else max(objetivo,ratio-.01)
        actividad_control=(ratio!=1 or ratio_previo!=1 or (cambia and (esc=="texto" or psr)))
        controles+=int(actividad_control)
        for sub in (0,1):
            tic=2*i+sub
            if tic==siguiente_barrido:
                barridos+=1
                nueva=(entrada_id,ratio)
                if nueva!=anterior_salida:
                    racha=0
                else:
                    racha+=1
                anterior_salida=nueva
                reposo=bool(psr and racha>=4)
                envios+=int(not reposo)
                pantalla=img; pantalla_id=entrada_id; pantalla_ratio=ratio
                if entrada_id not in mostrados:
                    retraso_max=max(retraso_max,(tic-cambio_tick)*1000/120)
                mostrados.add(entrada_id)
                # Perfil de lectura: 0,2 s iniciales a 60 Hz; después, 40 Hz.
                # No se fuerza ese perfil sobre desplazamiento, video o juego.
                frecuencia=40. if esc=="texto" and tic>=24 else 60.
                siguiente_barrido=tic+(3 if frecuencia==40 else 2)
            luz_acum+=pantalla_ratio
            hz_acum+=frecuencia
            reposo_acum+=int(reposo)
            if evaluar:
                clave=(entrada_id,pantalla_id,pantalla_ratio)
                if clave!=ultima_clave:
                    if b==0 or (entrada_id==pantalla_id and pantalla_ratio==1):
                        ultima_estadistica=cero
                    else:
                        # Invertir la ecuación completa compensa también la fuga de negro.
                        destino=((tabla_n/pantalla_ratio-1/cr)/(1-1/cr)).clip(0,1)**(1/gamma)
                        q_h=np.rint(destino*63).clip(0,63).astype(np.uint8)
                        tabla_h=pantalla_ratio*luz6[q_h]
                        err=np.abs(luminosidad(luminancia(img,tabla_n))-luminosidad(luminancia(pantalla,tabla_h)))
                        ultima_estadistica=calidad.medir(err)
                    ultima_clave=clave
                calidad.agregar(ultima_estadistica)
        if time.perf_counter()-inicio>570:
            raise RuntimeError("Se detuvo antes de 10 minutos; no se entrega una corrida incompleta")
    rasgos=dict(luz_relativa_media=luz_acum/1200,hz_medio=hz_acum/1200,
                fraccion_reposo=reposo_acum/1200,actualizaciones_control=controles,
                barridos=barridos,cuadros_enviados=envios,cuadros_distintos_entrada=entrada_id+1,
                cuadros_distintos_mostrados=len(mostrados),cuadros_perdidos=entrada_id+1-len(mostrados),
                retraso_max_ms=retraso_max,cambios_entre_pares=cambios_pares,
                pct_pixeles_cambiados=100*cambios_pix/(599*1366*768))
    return dict(**energia(rasgos,k),hz_medio=rasgos["hz_medio"],cuadros_enviados=envios,
                calidad=calidad.resumen() if evaluar else None,rasgos=rasgos,
                segundos_de_calculo=time.perf_counter()-inicio)

def imprimir(esc,r):
    print("\nESCENARIO:",esc)
    print("MODELO                         Normal          Hipotético")
    print(f"Energía en 10 s (J)          {r['normal_J']:12.6f} {r['hipotetico_J']:14.6f}")
    print(f"Potencia media (W)           {r['normal_W']:12.6f} {r['hipotetico_W']:14.6f}")
    print(f"mWh por minuto              {r['normal_mWh_por_minuto']:12.6f} {r['hipotetico_mWh_por_minuto']:14.6f}")
    for componente in ("luz","logica","enlace","computo"):
        a=r["componentes_W"]["normal"][componente]; b=r["componentes_W"]["hipotetico"][componente]
        print(f"  {componente:12s} (W)       {a:12.6f} {b:14.6f}")
    print(f"Hz medios                   {60:12.3f} {r['hz_medio']:14.3f}")
    print(f"Cuadros enviados            {600:12d} {r['cuadros_enviados']:14d}")
    print(f"MODELO: ahorro {r['ahorro_W']:.6f} W ({r['ahorro_pct']:.3f} %).")
    q=r["calidad"]; t=r["rasgos"]
    if q:
        print("MEDIDO sobre imágenes sintéticas, convertido por MODELO L*: "
              f"error medio {q['error_L_medio']:.6f}; p99 en {q['error_L_p99_intervalo']}; "
              f"máximo {q['error_L_max']:.6f}; píxeles con error >2: {q['pct_pixeles_error_mayor_2']:.6f} %.")
        print(f"Peor instante: {q['peor_instante_pct_mayor_2']:.6f} % de píxeles >2.")
    print(f"MEDIDO en entrada: {t['cuadros_distintos_entrada']} cuadros distintos consecutivos, "
          f"{t['pct_pixeles_cambiados']:.6f} % de píxeles cambian por par.")
    print(f"MODELO temporal: {t['cuadros_distintos_mostrados']} mostrados, {t['cuadros_perdidos']} perdidos; "
          f"retraso adicional máximo {t['retraso_max_ms']:.6f} ms.")

def ejecutar(k,escenarios,psr=False,mostrar=True):
    inicio=time.perf_counter()
    resultados={}
    for e in escenarios:
        resultados[e]=simular(e,k,psr)
        if mostrar: imprimir(e,resultados[e])
        if time.perf_counter()-inicio>570: raise RuntimeError("Límite de tiempo de la corrida")
    return dict(escenarios=resultados,psr=psr,constantes=k,
                promedio_ahorro_pct=sum(r["ahorro_pct"] for r in resultados.values())/len(resultados),
                procedencia={"medido":"Grabación sintética: cambios de píxeles y errores calculados sobre todas las imágenes.",
                 "modelo":"J, W, mWh/min, actividad del enlace, Hz y presentación simulada. No son medidas eléctricas.",
                 "suposicion":"PSR si se activa; histograma completo y LUT en hardware con costo incremental incluido en lógica; control CPU 0,05 ms por actualización por defecto; sin costo ni parpadeo por cambio de modo; cuantización 6-bit por redondeo, sin FRC; brillo lineal. Potencias de familia."},
                segundos_de_calculo=time.perf_counter()-inicio)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--escenario",choices=grabacion.ESCENARIOS)
    p.add_argument("--brillo",type=float,help="Nivel 0..1 solo en el modelo")
    p.add_argument("--constantes",help="JSON de cambios o constantes.json completo")
    g=p.add_mutually_exclusive_group()
    g.add_argument("--sin-psr",dest="psr",action="store_false")
    g.add_argument("--con-psr",dest="psr",action="store_true")
    p.set_defaults(psr=False)
    p.add_argument("--json",dest="salida")
    args=p.parse_args()
    try:
        k=cargar_constantes(args.constantes,args.brillo)
        print("SIMULACIÓN: no se lee ni se modifica el equipo.")
        print("MEDIDO = grabación sintética. MODELO = energía, calidad L* y cronología calculadas.")
        print("SUPOSICIÓN = potencias de familia, brillo lineal, hardware de histograma/LUT, "
              f"{k['control_ms_por_cuadro']} ms de CPU por actualización y cambio de modo ideal.")
        print("SUPOSICIÓN PSR:",args.psr,"(soporte del panel desconocido; apagado por defecto).")
        print("La calidad usa redondeo nativo de 6 bits en N y H; no demuestra el FRC ni color real del panel.")
        r=ejecutar(k,[args.escenario] if args.escenario else grabacion.ESCENARIOS,args.psr)
        print(f"MODELO: promedio de escenarios con igual duración = {r['promedio_ahorro_pct']:.3f} %.")
        if args.salida:
            destino=Path(args.salida).resolve()
            if (RAIZ/"material").resolve() in destino.parents: raise ValueError("No se escribe en material/")
            destino.write_text(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    except (ValueError,OSError,RuntimeError) as exc:
        p.error(str(exc))
if __name__=="__main__":
    main()
