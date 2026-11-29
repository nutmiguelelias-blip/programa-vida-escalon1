"""Observador opcional: el propietario lo arranca a mano. Nunca cambia el equipo."""
import os,sys
for nombre in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"): os.environ[nombre]="1"
sys.dont_write_bytecode=True
import argparse, json, math, subprocess, time
import numpy as np
import simular

def sensores(timeout=8):
    # Estas consultas solo leen. No se invocan en --simulado.
    consulta=r"""
$ErrorActionPreference = 'Stop'
$b = @(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness -ErrorAction SilentlyContinue | Where-Object Active)
$v = @(Get-CimInstance -ClassName Win32_VideoController -ErrorAction SilentlyContinue | Where-Object { $_.CurrentHorizontalResolution -gt 0 -and $_.CurrentRefreshRate -gt 1 })
$d = @(Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus -ErrorAction SilentlyContinue)
$br = $null
$hz = $null
$mw = $null
if ($b.Count -eq 1) { $br = [double]$b[0].CurrentBrightness / 100.0 }
$unicos = @($v | Select-Object -ExpandProperty CurrentRefreshRate -Unique)
if ($unicos.Count -eq 1) { $hz = [double]$unicos[0] }
if ($d.Count -eq 1 -and $d[0].Discharging -and $d[0].DischargeRate -gt 0 -and $d[0].DischargeRate -lt 4294967295) { $mw = [double]$d[0].DischargeRate }
@{brillo=$br; hz=$hz; descarga_mW=$mw} | ConvertTo-Json -Compress
"""
    resultado=subprocess.run(["powershell.exe","-NoLogo","-NoProfile","-NonInteractive","-Command",consulta],
        capture_output=True,text=True,timeout=timeout,
        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),check=True)
    return json.loads(resultado.stdout)

def foto():
    # Importación tardía: solo tras la opción explícita del propietario.
    from PIL import ImageGrab
    return np.asarray(ImageGrab.grab(all_screens=False).convert("RGB"))

def estimar(datos,k,img=None,previo=None,psr=False):
    brillo=datos.get("brillo"); hz=datos.get("hz")
    if brillo is None or hz is None:
        return None
    if not 0<=brillo<=1 or hz<=0: return None
    normal=k["P_luz_max"]*brillo+k["P_logica_max"]*((1-k["fraccion_dinamica_logica"])+k["fraccion_dinamica_logica"]*hz/60)+k["P_enlace_activo"]
    if img is None:
        # Sin contenido, no existe una estimación puntual defendible de atenuación.
        # Se muestra un intervalo de mejora algorítmica, condicionado a inmovilidad.
        techo_hz=k["P_logica_max"]*k["fraccion_dinamica_logica"]*max(0,hz-40)/60
        techo_psr=k["P_enlace_activo"]-k["P_enlace_reposo"] if psr else 0
        return normal,(max(0,normal-techo_hz-techo_psr),normal),"intervalo SUPOSICIÓN: contenido desconocido, sin atribuir ahorro por atenuación"
    mx=img.max(axis=2)
    counts=np.bincount(mx.ravel(),minlength=256)
    q=int(np.searchsorted(counts.cumsum(),math.ceil(.99*mx.size)))
    n6=round(q*63/255)/63
    ratio=max(.25,1/k["contraste"]+(1-1/k["contraste"])*n6**k["gamma"]) if brillo>0 else 1
    igual=previo is not None and np.array_equal(img,previo)
    # Una muestra por segundo NO prueba que no hubo cambios entre muestras.
    hipotetico=k["P_luz_max"]*brillo*ratio+k["P_logica_max"]*((1-k["fraccion_dinamica_logica"])+k["fraccion_dinamica_logica"]*(min(hz,40) if igual else hz)/60)
    hipotetico+=k["P_enlace_reposo"] if psr and igual else k["P_enlace_activo"]
    hipotetico+=k["P_nucleo_ocupado"]*k["control_ms_por_cuadro"]*60/1000 if ratio<1 else 0
    return normal,(hipotetico,hipotetico),"SUPOSICIÓN puntual según imagen actual; sin suavizado y con reposo solo inferido entre muestras"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--simulado",action="store_true")
    p.add_argument("--segundos",type=int,default=30)
    p.add_argument("--mirar-pantalla",action="store_true")
    p.add_argument("--escenario",choices=simular.grabacion.ESCENARIOS,default="texto")
    p.add_argument("--constantes")
    g=p.add_mutually_exclusive_group()
    g.add_argument("--con-psr",dest="psr",action="store_true")
    g.add_argument("--sin-psr",dest="psr",action="store_false")
    p.set_defaults(psr=False)
    args=p.parse_args()
    if args.segundos<=0: p.error("--segundos debe ser positivo")
    if args.simulado and args.mirar_pantalla: p.error("--simulado no admite captura de pantalla")
    k=simular.cargar_constantes(args.constantes)
    print("SOLO LECTURA. Ctrl+C detiene. No se cambia brillo, frecuencia ni configuración.")
    print("MODELO: W de pantalla, no W de batería. SUPOSICIÓN: brillo lineal y potencias de familia.")
    print("Sin --mirar-pantalla NO hay captura. Sin contenido se muestra un intervalo condicionado.")
    if args.simulado:
        print("SIMULADO: segundos virtuales sin espera; brillo/Hz de la ficha-modelo y grabación sintética; batería sin dato.")
    else:
        print("Lecturas CIM cada segundo. Una lectura no disponible se informa, nunca se convierte a cero.")
        if args.mirar_pantalla:
            print("Captura explícita en memoria, sin guardar imágenes ni abrir ventanas; cuesta CPU y no mide consumo del panel.")
    previo=None; comienzo=time.monotonic()
    try:
        for segundo in range(args.segundos):
            if args.simulado:
                datos=dict(brillo=k["brillo_actual"],hz=60.,descarga_mW=None)
                img=simular.grabacion.cuadro(args.escenario,(segundo*60)%600)
                origen="DATOS SINTÉTICOS"
            else:
                try:
                    restante=args.segundos-(time.monotonic()-comienzo)
                    if restante<=0: break
                    datos=sensores(timeout=min(8,restante))
                except (OSError,subprocess.SubprocessError,ValueError) as exc:
                    print(f"{segundo+1}: lectura CIM no disponible ({type(exc).__name__}); sin estimación.")
                    time.sleep(max(0,comienzo+segundo+1-time.monotonic()))
                    continue
                img=foto() if args.mirar_pantalla else None
                origen="LECTURA CIM"
            resultado=estimar(datos,k,img,previo,args.psr)
            descarga=datos.get("descarga_mW")
            bateria=f"{descarga/1000:.3f} W del equipo completo" if descarga is not None else "no disponible (no equivale a 0 W)"
            print(f"{segundo+1:3d} s | {origen}: brillo={datos.get('brillo')} Hz={datos.get('hz')} | descarga batería: {bateria}")
            if resultado is None:
                print("  Falta brillo o frecuencia inequívoca: no se calcula potencia.")
            else:
                normal,(inferior,superior),nota=resultado
                print(f"  MODELO N a Hz leídos={normal:.6f} W; H={inferior:.6f}..{superior:.6f} W. {nota}")
            previo=img
            if not args.simulado: time.sleep(max(0,comienzo+segundo+1-time.monotonic()))
    except KeyboardInterrupt:
        print("\nLectura detenida por el propietario.")
if __name__=="__main__":
    main()
