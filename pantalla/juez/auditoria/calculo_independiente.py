"""Cálculos del juez escritos sin llamar a los simuladores de las cajas."""
import os, sys
for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[k] = "1"
sys.dont_write_bytecode = True
from pathlib import Path
import json, time, math
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "positiva/material/grabacion"))
import grabacion
K = {r["nombre"]: r["valor"] for r in json.loads((AQUI.parent / "material/constantes.json").read_text())["constantes"]}
G, CR = K["gamma"], K["contraste"]
W = np.array([.2126, .7152, .0722])
LIN = 1/CR + (1-1/CR)*(np.arange(256)/255)**G

def L(y):
    return np.where(y > .008856, 116*np.cbrt(y)-16, 903.3*y)

def Y(c, tabla=LIN, pesos=W):
    return sum(pesos[j]*tabla[c[:,:,j]] for j in range(3))

class Error:
    def __init__(self):
        self.n=0; self.s=0.; self.mx=0.; self.m2=0; self.peor=0.
        self.hist=np.zeros(100002,dtype=np.int64)
    def add(self, err, peso=1):
        self.n += err.size*peso
        self.s += float(err.sum(dtype=np.float64))*peso
        self.mx=max(self.mx,float(err.max()))
        m=int(np.count_nonzero(err>2))
        self.m2+=m*peso
        self.peor=max(self.peor,100*m/err.size)
        self.hist += np.bincount(np.minimum((err.ravel()*1000).astype(np.int32),100001),minlength=100002)*peso
    def summary(self):
        b=int(np.searchsorted(self.hist.cumsum(),math.ceil(.99*self.n)))
        # El histograma acota el percentil; no se presenta como exacto.
        return dict(error_L_medio=self.s/self.n,error_L_p99=b/1000,
                    p99_intervalo=[b/1000,(b+1)/1000],error_L_max=self.mx,
                    pct_pixeles_error_mayor_2=100*self.m2/self.n,
                    peor_cuadro_pct_mayor_2=self.peor,n_pixeles=self.n)

def escenas():
    salida={}
    for esc in grabacion.ESCENARIOS:
        antes=None; flags=[]; pix=[]; filas=[]; quiet=[]; racha=0; s=1.; ss=[]
        error=Error(); s2={100:[],99:[]}; color=Error()
        ficha=json.loads((AQUI.parent/"material/ficha-panel.json").read_text())
        xy=ficha["edid_decodificado"]["cromaticidad_xy"]
        columnas=[np.array([xy[t][0],xy[t][1],1-sum(xy[t])])/xy[t][1] for t in ("rojo","verde","azul")]
        blanco=np.array([xy["blanco"][0],xy["blanco"][1],1-sum(xy["blanco"])])/xy["blanco"][1]
        w_edid=np.linalg.solve(np.array(columnas).T,blanco)
        for i,c in grabacion.cuadros(esc):
            if antes is None:
                flags.append(True); pix.append(c.shape[0]*c.shape[1]); filas.append(c.shape[0])
            else:
                d=np.any(c!=antes,axis=2)
                flags.append(bool(d.any())); pix.append(int(d.sum())); filas.append(int(d.any(axis=1).sum()))
            antes=c
            racha=0 if flags[-1] else racha+1
            quiet.append(racha>=6)
            sub=c[2::4,2::4]
            m=np.maximum(np.maximum(sub[:,:,0],sub[:,:,1]),sub[:,:,2])
            counts=np.bincount(m.ravel(),minlength=256)
            tope=int(np.searchsorted(counts.cumsum(), math.ceil(.99*m.size)))
            objetivo=max(.25,(max(1,tope)/255)**G)
            s=max(objetivo,s-.01) if objetivo<s else objetivo
            ss.append(s)
            if s==1:
                error.add(np.zeros((1,)),peso=c.shape[0]*c.shape[1])
            else:
                lut=np.minimum(255,np.rint(np.arange(256)*s**(-1/G))).astype(np.uint8)
                error.add(np.abs(L(Y(c))-L(s*Y(c,LIN[lut]))))
            mx=np.maximum(np.maximum(c[:,:,0],c[:,:,1]),c[:,:,2])
            hist=np.bincount(mx.ravel(),minlength=256)
            for p in s2:
                q=int(np.searchsorted(hist.cumsum(),math.ceil(p/100*mx.size)))
                s2[p].append(max(.05,(max(q,1)/255)**G))
            if i%20==0:
                color.add(np.abs(L(Y(c))-L(Y(c,pesos=w_edid))))
        q=np.array(quiet)
        base=K["P_luz_max"]*K["brillo_actual"]+K["P_logica_max"]+K["P_enlace_activo"]
        hz=np.where(q,40.,60.)
        luz=K["P_luz_max"]*K["brillo_actual"]*np.mean(ss)
        log=K["P_logica_max"]*((1-K["fraccion_dinamica_logica"])+K["fraccion_dinamica_logica"]*hz.mean()/60)
        enlace=np.where(q,K["P_enlace_reposo"],K["P_enlace_activo"]).mean()
        variantes={}
        for psr,p_enl in [(True,enlace),(False,K["P_enlace_activo"])]:
            h=luz+log+p_enl
            variantes["con_psr" if psr else "sin_psr"]=dict(normal_J=base*10,hipotetico_J=h*10,
                 ahorro_W=base-h,ahorro_pct=100*(base-h)/base,luz_W=luz,logica_W=log,enlace_W=p_enl)
        flags=np.array(flags)
        r=0; psr4=0
        for cambia in flags:
            r=0 if cambia else r+1
            psr4+=int(r>=4)
        salida[esc]=dict(variantes=variantes,calidad_completa=error.summary(),
           cambios=int(flags[1:].sum()),cuadros_incluido_primero=int(flags.sum()),
           pct_cambios_599=100*flags[1:].mean(),pct_cambios_600=100*flags.mean(),
           pct_pixeles_cambiados=100*np.mean(pix[1:])/(768*1366),
           pct_filas_cambiadas=100*np.mean(filas[1:])/768,
           hz_medio=float(hz.mean()),quietos=int(q.sum()),envios_psr=int((~q).sum()),
           ahorro_p100_W=K["P_luz_max"]*K["brillo_actual"]*(1-np.mean(s2[100])),
           ahorro_p99_W=K["P_luz_max"]*K["brillo_actual"]*(1-np.mean(s2[99])),
           psr4_ticks=psr4,duplicados=int((~flags).sum()),color_edid=color.summary(),pesos_edid=w_edid.tolist())
        np.savez(AQUI/(esc+"-rasgos.npz"),cambios=flags,luz_positiva=np.array(ss),quieto=q)
        print(esc,json.dumps(salida[esc],ensure_ascii=False),flush=True)
    return salida

def patrones():
    bayer=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16
    rev=np.array([int(format(i,"016b")[::-1],2) for i in range(65536)],dtype=np.uint32)
    def F(v,c=1):
        return ((v*(2*c+1)+c)&65535)^(v>>1)
    def C4(v):
        for c in (1,36,221,250): v=rev[F(v,c)]
        return v
    def bloque(a):
        h,w=a.shape
        return a[:h//4*4,:w//4*4].reshape(h//4,4,w//4,4).mean(axis=(1,3))
    out=[]
    lin6=1/CR+(1-1/CR)*(np.arange(64)/63)**G
    for esc,i in [("texto",0),("video",60),("video",400),("juego",100),("juego",300)]:
        c=grabacion.cuadro(esc,i)
        y,x=np.indices(c.shape[:2])
        ideal=L(bloque(Y(c)))
        casos={}
        for metodo in ("cortar","bayer_fijo","bayer_temporal","F_fijo","F_temporal","C4_fijo","C4_temporal"):
            vista=np.zeros(ideal.shape)
            for t in range(4):
                if metodo=="cortar": q=c>>2
                else:
                    fase=t if "temporal" in metodo else 0
                    if metodo.startswith("bayer"): u=(bayer[y%4,x%4]+fase/4)%1
                    else:
                        indice=(y*1366+x+40503*fase)&65535
                        u=(C4(indice) if metodo.startswith("C4") else F(indice))/65536
                    q=np.minimum(63,np.floor(c.astype(float)*63/255+u[:,:,None])).astype(np.uint8)
                vista+=bloque(Y(q,lin6))/4
            casos[metodo]=float(np.sqrt(np.mean((L(vista)-ideal)**2)))
        out.append(dict(escenario=esc,cuadro=i,errores_RMS=casos))
    todas=np.arange(65536,dtype=np.uint32)
    return dict(casos=out,salidas_distintas_F=int(np.unique(F(todas)).size),
                salidas_distintas_C4=int(np.unique(C4(todas)).size))

def costos():
    c=grabacion.cuadro("juego",100)
    lut=np.minimum(np.arange(256)*1.4,255).astype(np.uint8)
    out={}
    for nombre,fn in [
       ("histograma_completo",lambda:np.bincount(np.maximum(np.maximum(c[:,:,0],c[:,:,1]),c[:,:,2]).ravel(),minlength=256)),
       ("histograma_1_de_16",lambda:np.bincount(np.maximum(np.maximum(c[2::4,2::4,0],c[2::4,2::4,1]),c[2::4,2::4,2]).ravel(),minlength=256)),
       ("LUT_numpy",lambda:lut[c]),
       ("copia_numpy",lambda:c.copy())]:
        fn()
        tiempos=[]
        repeticiones=5000 if nombre=="histograma_1_de_16" else (1000 if nombre=="copia_numpy" else 100)
        for bloque in range(5):
            t=time.process_time()
            for _ in range(repeticiones): fn()
            tiempos.append((time.process_time()-t)/repeticiones)
        seg=float(np.median(tiempos))
        out[nombre]=dict(ms=seg*1000,W_a_60=K["P_nucleo_ocupado"]*min(1,60*seg),repeticiones=5*repeticiones)
    hist=np.bincount(c[::16,::16].max(axis=2).ravel(),minlength=256)
    t=time.process_time()
    for _ in range(10000):
        q=np.searchsorted(hist.cumsum(),math.ceil(.995*hist.sum()))
        ratio=max(.25,1/CR+(1-1/CR)*(q/255)**G)
        tabla=np.rint(63*np.maximum(0,(LIN/ratio-1/CR)/(1-1/CR))**(1/G)).clip(0,63)
    out["control_histograma_ya_disponible_ms"]=(time.process_time()-t)/10
    return out

def oscuros():
    salida={}
    lin6=1/CR+(1-1/CR)*(np.rint(np.arange(256)*63/255)/63)**G
    for esc,idx,s in [("video",120,.30),("juego",330,.12)]:
        c=grabacion.cuadro(esc,idx)
        ideal=L(Y(c))
        norm=np.abs(ideal-L(Y(c,lin6)))
        val=((LIN/s-1/CR)/(1-1/CR)).clip(0,1)**(1/G)
        lut=np.rint(255*val).astype(np.uint8)
        hip=np.abs(ideal-L(s*Y(c,lin6[lut])))
        mx=c.max(axis=2)
        mascara=(mx>0)&(mx<=int(np.percentile(mx,98.5)))
        salida[esc]=dict(error_normal=float(norm[mascara].mean()),error_hip=float(hip[mascara].mean()),
            reduccion_pct=float(100*(1-hip[mascara].mean()/norm[mascara].mean())),
            pct_excluido=100*(1-float(mascara.mean())))
    return salida

def main():
    inicio=time.perf_counter()
    out={"escenarios":escenas(),"tramado":patrones(),"costos":costos(),"oscuros":oscuros()}
    out["segundos"]=time.perf_counter()-inicio
    (AQUI/"calculo_independiente.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
    print("Terminado",out["segundos"],flush=True)
    assert out["segundos"]<600

if __name__=="__main__": main()
