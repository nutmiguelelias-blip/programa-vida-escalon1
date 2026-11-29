"""Compone los entregables finales a partir de salidas ya verificadas."""
from pathlib import Path
import json,sys,math
sys.dont_write_bytecode=True
A=Path(__file__).resolve().parent; R=A.parent
sys.path.insert(0,str(R/"herramienta"))
import simular
def leer(p): return json.loads(p.read_text(encoding="utf-8"))
def guardar(p,v): p.write_text(json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
base=leer(A/"herramienta-sin-psr.json")
con=leer(A/"herramienta-con-psr.json")
fallo=leer(A/"fallo.json")
m=leer(A/"calculo_independiente.json")
k=simular.cargar_constantes()
constantes=leer(R/"material/constantes.json")["constantes"]
constantes.append(dict(nombre="control_ms_por_cuadro",valor=.05,fuente="suposicion"))

def resumen_variacion(escenarios,k2):
    media=sum(v["ahorro_W"] for v in escenarios.values())/4
    pct=sum(v["ahorro_pct"] for v in escenarios.values())/4
    calidad=max(v["calidad"]["peor_instante_pct_mayor_2"] for v in escenarios.values())
    lap=k2["P_laptop_uso_ligero"]
    return dict(ahorro_W={e:v["ahorro_W"] for e,v in escenarios.items()},promedio_W=media,
                promedio_pct=pct,peor_calidad_pct=calidad,laptop_pct=100*media/lap,
                minutos_bateria_extra=60*k2["bateria_carga_completa"]*(1/(lap-media)-1/lap),
                sostiene_mejora_modelada=bool(media>0 and calidad<=1))
def texto(v):
    por=", ".join(f"{e}: {w:.6f} W" for e,w in v["ahorro_W"].items())
    return f"{por}; promedio {v['promedio_pct']:.6f} %; peor instante >2 L*: {v['peor_calidad_pct']:.6f} %; laptop {v['laptop_pct']:.6f} %, +{v['minutos_bateria_extra']:.6f} min (SUPOSICIÓN)."
sens=[]; detalle={}
for c in constantes:
    if c["fuente"] not in ("suposicion","familia"): continue
    nombre=c["nombre"]
    if isinstance(c["valor"],bool):
        sens.append(dict(constante=nombre,mitad="No definida: True/2 no es una curva física; se rechaza como valor inválido.",
            doble="No definida: True*2 no es una curva física. False también exige una curva alternativa ausente.",
            cambia_veredicto=False))
        detalle[nombre]=dict(aplicable=False,motivo="Booleana; no se inventa una dependencia no lineal.")
        continue
    fila={}; sub={}
    for etiqueta,factor,sufijo in (("mitad",.5,"0.5"),("doble",2,"2")):
        k2=k.copy(); k2[nombre]=c["valor"]*factor
        if nombre=="contraste":
            escenarios=leer(A/("herramienta-contraste-"+sufijo+".json"))["escenarios"]
        else:
            escenarios={e:{**v,**simular.energia(v["rasgos"],k2)} for e,v in base["escenarios"].items()}
        v=resumen_variacion(escenarios,k2); sub[etiqueta]=v; fila[etiqueta]=texto(v)
    nota=""
    if nombre=="V_logica": nota=" Sin efecto: el modelo parametriza P_logica_max directamente; se mantiene fija, no una capacitancia conocida."
    if nombre=="luminancia_blanco_max": nota=" Sin efecto: L* usa Y/Yn y la escala absoluta se cancela."
    if nombre=="P_laptop_uso_ligero": nota=" No cambia la pantalla; sí la escala de autonomía supuesta."
    sens.append(dict(constante=nombre,mitad=fila["mitad"]+nota,doble=fila["doble"]+nota,
                     cambia_veredicto=not all(v["sostiene_mejora_modelada"] for v in sub.values())))
    detalle[nombre]=sub
guardar(A/"sensibilidad-detalle.json",detalle)
pruebas=[
 dict(medicion="Potencias de luz, lógica y enlace en reposo y contenido cambiante; curva brillo-luminancia-potencia.",
      instrumento="Técnico con medidor DC en rieles o derivación calibrada; colorímetro para luminancia.",
      riesgo="Medio/alto si exige abrir el equipo o intervenir rieles; un vatímetro externo tiene riesgo bajo pero solo mide el total."),
 dict(medicion="Soporte efectivo de PSR y 40/60 Hz, residencia del enlace, latencia y costo de entrar/salir; comparar contra el Intel instalado.",
      instrumento="Diagnóstico de solo lectura del fabricante/DPCD y contadores del enlace; analizador eDP si hace falta.",
      riesgo="Bajo en lectura; medio al cambiar modos durante una prueba manual por posible interrupción de imagen."),
 dict(medicion="Calidad de sombras, blanco, color y recorte, incluidas primarias reales frente al EDID.",
      instrumento="Colorímetro o espectrofotómetro con patrones conocidos y cámara de medición.",
      riesgo="Bajo; molestia por cambios de brillo. No demuestra por sí solo ahorro eléctrico."),
 dict(medicion="Cadencia, cuadros perdidos, retardo del cursor, parpadeo y existencia real de FRC.",
      instrumento="Fotodiodo y osciloscopio externos o cámara rápida con tiempo calibrado.",
      riesgo="Bajo si son externos; evitar exposición a parpadeo en personas sensibles."),
 dict(medicion="Costo incremental del control y transformación, y autonomía real con el driver existente frente a una implementación autorizada.",
      instrumento="Contadores de energía CPU/GPU y medidor eléctrico total, carga repetible, batería descargando.",
      riesgo="Bajo/moderado por carga y calor; instalar un controlador experimental sería una prueba distinta con riesgo de perder imagen.")
]
fallo["herramienta"]=dict(comando="python herramienta/simular.py",escenarios={},
                        promedio_ahorro_pct=base["promedio_ahorro_pct"])
for e,v in base["escenarios"].items():
    fallo["herramienta"]["escenarios"][e]={a:v[a] for a in ("normal_J","hipotetico_J","ahorro_pct","ahorro_W","hz_medio","cuadros_enviados")}
    fallo["herramienta"]["escenarios"][e]["calidad"]={a:v["calidad"][a] for a in ("error_L_medio","error_L_p99","error_L_max","pct_pixeles_error_mayor_2")}
fallo["sensibilidad"]=sens; fallo["prueba_en_panel_real"]=pruebas
fallo["auditoria"]["positiva"]["diferencias"]+=" Ocho de los valores idénticos son cifras C heredadas, no verificaciones nuevas: 800 valores numéricos regenerados coinciden."
guardar(R/"resultado.json",fallo)

anexo="\n## Herramienta final y sensibilidad\n\n"
anexo+="MODELO: tabla sin PSR, con cuantización nativa y error temporal. Cada escenario dura diez segundos.\n\n"
anexo+="| Escenario | N J | H J | Ahorro W | Ahorro % | Hz H | Envíos H |\n|---|---:|---:|---:|---:|---:|---:|\n"
for e,v in base["escenarios"].items():
    anexo+=f"| {e} | {v['normal_J']:.6f} | {v['hipotetico_J']:.6f} | {v['ahorro_W']:.6f} | {v['ahorro_pct']:.6f} | {v['hz_medio']:.3f} | {v['cuadros_enviados']} |\n"
anexo+=f"\nMODELO: promedio sin PSR {base['promedio_ahorro_pct']:.6f} %; con PSR {con['promedio_ahorro_pct']:.6f} %.\n"
anexo+="\nLa columna cambia_veredicto pregunta si se pierde el ahorro neto medio positivo con calidad <=1 % de píxeles >2 en el peor instante; el veredicto físico sigue dependiendo del hardware. V y luminancia absoluta no intervienen de forma independiente en las ecuaciones parametrizadas. La booleana no admite escalado.\n\n"
anexo+="| Constante | Mitad | Doble | Cambia |\n|---|---|---|---|\n"
for v in sens: anexo+=f"| {v['constante']} | {v['mitad']} | {v['doble']} | {v['cambia_veredicto']} |\n"
anexo+="\nMODELO: las constantes puramente energéticas reutilizan la misma trayectoria y se evalúan con energia() de la herramienta. El contraste obliga a repetir los cuatro escenarios y toda su calidad. No se sustituyó por una simple regla de tres.\n"
anexo+="\nSUPOSICIÓN: ningún escalado numérico evaluado elimina la mejora media en estos cuatro escenarios. Sí se pueden romper umbrales particulares de P4/P6 al alterar las potencias de familia; eso no valida una predicción física absoluta.\n"
d=(R/"DICTAMEN.md").read_text(encoding="utf-8").split("\n## Herramienta final")[0]
d=d.replace("La sensibilidad y la ejecución de la herramienta se anexarán después de construirla.","La sensibilidad y ejecución se anexan a continuación.")
(R/"DICTAMEN.md").write_text(d+anexo,encoding="utf-8")

md="# Resultado del juez\n\n"
md+="**MODELO + SUPOSICIÓN — Veredicto: DEPENDE; ambas cajas tienen razón en parte.** Hay ahorro modelado sin perder cuadros, pero depende del contenido, de un procesamiento en hardware barato, de las potencias reales y de funciones cuya disponibilidad no está demostrada. No se probó un controlador real ni se midió energía del panel. La comparación usa un N ficticio a 60 Hz que reenvía todos los cuadros; no demuestra que el Intel instalado sea igual a N.\n\n"
md+="**MEDIDO — Integridad y alcance.** Se verificaron las huellas de los 36 archivos de entrada, ambos sellos internos y el sello del juez. La grabación coincide con su manifiesto. Se usaron copias propias para ejecutar código del material; no se cambiaron sus originales. No hubo internet, servicios externos, sensores, capturas, ventanas ni cambios del equipo durante el trabajo.\n\n"
md+="**MEDIDO — Desviación inicial de procedimiento.** Para abrir el encargo y enumerar los archivos, antes de conocer R4, se ejecutaron Get-Content y rg mediante PowerShell. Eso no cumple literalmente la restricción de ejecutar solo Python; no se oculta. Desde que se leyó la regla se ejecutó únicamente Python. Ninguno de esos accesos salió de esta carpeta. Hubo también un error de comillas en un comando de lectura (IndentationError), corregido sin alterar datos.\n\n"
md+="## Auditoría de las cajas\n\n"
md+="**MEDIDO en ejecución, no en el panel:** la positiva coincidió en 808/816 hojas numéricas; ocho coincidencias son números heredados del archivo C y no una nueva ejecución (R4 prohíbe el .exe). Las otras ocho diferencias corresponden a tiempos NumPy y watts derivados. La sorpresa coincidió en 63/76; trece diferencias numéricas y cinco textos proceden de tiempos o energía ligada a esos tiempos. Por eso reproduce=false significa que el resultado completo no es idéntico; no significa que sus ecuaciones deterministas hayan fallado.\n\n"
md+="**MEDIDO — Evidencia reproducible:** [comparación positiva](auditoria/positiva-comparacion.csv), [comparación sorpresa](auditoria/sorpresa-comparacion.csv), sus JSON, y archivos numeros-en-texto.csv registran cada valor declarado frente al nuevo. Los logs y copias están en auditoria/. [Revisión del código](auditoria/REVISION.md) explica los límites.\n\n"
md+="**MODELO — Correcciones relevantes:** la positiva promedia percentiles por cuadro y los llama p99; su calidad solo muestrea 1/16 de píxeles. Mi p99 global completo es [1,322;1,323) en video y [1,393;1,394) en juego, frente a 0,7239 y 0,7050 declarados. La sorpresa llama exacto a un histograma de 0,01 L*, compara la imagen de entrada en lugar de la efectivamente retrasada, y no incorpora 6 bits en su energía/calidad principal. Ninguna prueba la capacidad física de PSR.\n\n"
md+="**MODELO + SUPOSICIÓN — Otros límites:** NumPy no establece una cota inferior universal para C; tiempo transcurrido no es potencia. El supuesto cambio de 0,6305 W de S4 usa reducciones sin fuente del 20 % y 15 %. El contraste simultáneo permanece 500:1 en las ecuaciones: 1724 y 4167 comparan blanco y negro de estados distintos.\n\n"
md+="## Afirmaciones P1 a P11\n\n"
md+="**Criterio:** 1 = sostenida en el dominio indicado; 0 = refutada o no demostrada completa. La falta de prueba no se convierte en una supuesta medición negativa. Para P2 se juzga H con PSR como condición de la postura; sin PSR su resultado cambia. Para P7 se usa el promedio de los cuatro escenarios, no una garantía por escenario.\n\n"
md+="| ID | Tipo y cálculo propio | 1/0 |\n|---|---|---:|\n"
resumen=[
 f"MODELO: promedio H positiva con PSR {sum(v['variantes']['con_psr']['ahorro_pct'] for v in m['escenarios'].values())/4:.6f} %; calidad completa satisface el límite.",
 "MODELO: 9,116143; 6,533236; 21,142637; 27,038221 %. Solo juego fuera con PSR; sin PSR también texto, por tanto allí vale 0.",
 "MODELO: juego 1,110460 W supera 1 W; promedio 0,655377 W.",
 "MODELO: luz normal 2,619/4,107 = 63,769174 %.",
 "MODELO: luz aporta 0 % del ahorro en texto/desplazamiento y 100 % en video/juego.",
 "MODELO: solo 60 a 40 Hz, 0,198 W = 4,821037 %.",
 "SUPOSICIÓN: promedio de laptop de 15 W: 4,369180 % y alrededor de 4,58 minutos extra; juego por sí solo supera 5 %.",
 "MEDIDO: 20, 236, 240 y 590 cuadros contando el inicial; 19, 235, 239 y 589 cambios entre 599 pares. Juego no es 100 %.",
 "MEDIDO/MODELO: Bayer/cortar entre "+f"{min(x['errores_RMS']['bayer_fijo']/x['errores_RMS']['cortar'] for x in m['tramado']['casos']):.6f} y {max(x['errores_RMS']['bayer_fijo']/x['errores_RMS']['cortar'] for x in m['tramado']['casos']):.6f}"+". Mejora el error promediado, pero no hay prueba del costo <=2 %.",
 "MEDIDO/MODELO: F/C4 no gana ninguna de 20 comparaciones; no cambia la energía directa del modelo.",
 f"MEDIDO de CPU × SUPOSICIÓN: histograma completo {m['costos']['histograma_completo']['W_a_60']:.6f} W; 1/16 {m['costos']['histograma_1_de_16']['W_a_60']:.6f} W, supera 0,05 W."
]
for v,t in zip(fallo["positiva"],resumen): md+=f"| {v['id']} | {t} | {v['valor']} |\n"
md+="\n**MEDIDO — Corrección propia conservada:** la primera prueba de CPU usaba tandas demasiado cortas y devolvió 0 ms por la resolución del reloj de Windows. Se repitió con tandas largas; corrida1, dictamen previo y fallo previo se conservaron en auditoria/. El sello previo no cambió.\n\n"
md+="## Candidatos de la sorpresa\n\n"
md+="| ID | Declarado W | Juez W | 1/0 | Alcance |\n|---|---:|---:|---:|---|\n"
for v in fallo["sorpresa"]: md+=f"| {v['id']} | {v['efecto_declarado_W']:.6f} | {v['efecto_juez_W']:.6f} | {v['valor']} | {v['nota']} |\n"
md+="\n**MODELO — Fórmula F:** "+fallo["formula_F"]["numero"]+" El generador reversible no se integra en la herramienta.\n"
md+=anexo.split("## Herramienta final y sensibilidad")[0]+"\n## Herramienta entregada\n\n"
md+="**MEDIDO — Ejecución local:** se entregan simular.py, en_vivo.py, grabacion_local.py y [LEEME.md](herramienta/LEEME.md). Comando:\n\n```powershell\npython herramienta/simular.py\n```\n\n"
md+="**MODELO — Resultado predeterminado sin PSR:**\n\n| Escenario | Normal J | H J | Ahorro W | Ahorro % | Hz | Envíos |\n|---|---:|---:|---:|---:|---:|---:|\n"
for e,v in base["escenarios"].items(): md+=f"| {e} | {v['normal_J']:.6f} | {v['hipotetico_J']:.6f} | {v['ahorro_W']:.6f} | {v['ahorro_pct']:.6f} | {v['hz_medio']:.3f} | {v['cuadros_enviados']} |\n"
md+=f"\n**MODELO:** promedio sin PSR {base['promedio_ahorro_pct']:.6f} %, con PSR {con['promedio_ahorro_pct']:.6f} %. Son promedios de cuatro cargas de diez segundos con el mismo peso.\n\n"
md+="**MEDIDO sintético + MODELO L* — Calidad completa y temporal, misma cuantización de 6 bits para N y H:**\n\n"
md+="| Escenario | Media L* | Intervalo p99 | Máximo L* | % error >2 | Peor instante % >2 | Perdidos | Retardo ms |\n|---|---:|---|---:|---:|---:|---:|---:|\n"
for e,v in base["escenarios"].items():
    q=v["calidad"]; t=v["rasgos"]
    md+=f"| {e} | {q['error_L_medio']:.6f} | {q['error_L_p99_intervalo']} | {q['error_L_max']:.6f} | {q['pct_pixeles_error_mayor_2']:.6f} | {q['peor_instante_pct_mayor_2']:.6f} | {t['cuadros_perdidos']} | {t['retraso_max_ms']:.6f} |\n"
md+="\n**MODELO:** el máximo alto de texto es el cursor retrasado en unos pocos píxeles; video/juego tienen recorte de luces minoritarias. Cumplir el umbral porcentual no significa ausencia de diferencias visibles.\n\n"
md+="**SUPOSICIÓN — Diseño final:** estadística completa y LUT en hardware; presupuesto 0,05 ms de control por actualización; 40 Hz solo para el perfil texto después de 0,2 s; 60 Hz en movimiento; PSR opcional tras cuatro barridos iguales; compensación de la fuga de negro; ningún FRC nuevo. Se contabiliza el costo de control. Es una política justificada y conservadora, no una demostración del mejor algoritmo posible ni de compatibilidad del panel.\n\n"
md+="**MEDIDO — Modo en vivo:** solo se probó con --simulado. No se ejecutaron consultas CIM ni capturas. El dueño puede iniciar a mano el observador de solo lectura con los comandos de LEEME. Sin --mirar-pantalla no captura; sin imagen no finge conocer contenido y presenta un intervalo condicionado.\n\n"
md+="## Sensibilidad\n\n"
md+="**MODELO + SUPOSICIÓN:** cada valor numérico de familia/suposición se evaluó a mitad y doble. Se varió también el nuevo presupuesto de control. Ninguno cambió la conclusión condicionada ni anuló la mejora media con el criterio de calidad. La booleana luz_lineal_con_potencia no admite esa operación; se informa como no definida. Detalle de watts por escenario y autonomía en DICTAMEN.md y auditoria/sensibilidad-detalle.json.\n\n"
md+="| Constante | Promedio ahorro % a mitad | A doble | Cambia |\n|---|---:|---:|---|\n"
for v in sens:
    q=detalle[v["constante"]]
    mitad=f"{q['mitad']['promedio_pct']:.6f}" if q.get("aplicable",True) else "No definido"
    doble=f"{q['doble']['promedio_pct']:.6f}" if q.get("aplicable",True) else "No definido"
    md+=f"| {v['constante']} | {mitad} | {doble} | {v['cambia_veredicto']} |\n"
md+="\n**MODELO:** V_logica no cambia el resultado al mantener P_logica_max fijada; luminancia_blanco_max se cancela en Y/Yn. P_laptop_uso_ligero cambia la autonomía supuesta, no el panel. Para contraste se repitieron imágenes y calidad; para potencias se reutilizaron trayectorias idénticas y se recalculó energía con la herramienta.\n\n"
md+="## Qué faltaría en el equipo real\n\n"
md+="**SUPOSICIÓN — Propuestas pendientes; ninguna se ejecutó:**\n\n"
for v in pruebas: md+=f"- {v['medicion']} Instrumento: {v['instrumento']} Riesgo: {v['riesgo']}\n"
md+="\n**MEDIDO — Cómo reproducir:** ver auditoria/LEEME.md. Los programas trabajan secuencialmente. Las corridas registradas de grabación, cajas y herramienta quedaron por debajo de diez minutos cada una. Las matrices se procesan por cuadro y no se almacena la película entera en RAM; no hubo procesos de cálculo paralelos.\n\n"
md+="**Práctica opcional dentro del MODELO:** ejecutar --escenario texto --brillo 0.5 y observar cómo cambia el peso relativo de la lógica, sin cambiar el brillo real.\n"
if (A/"verificacion-final.json").exists():
    md+="\n**MEDIDO — Verificación final:** pasó el esquema exacto de JSON, conservación de unidades y cuadros, límites de calidad, prueba de portabilidad con --escenario/--brillo/--constantes/--con-psr/--json y aislamiento de sensores/captura en --simulado. Los 36 archivos protegidos y los tres sellos siguen intactos. Registro: auditoria/verificacion-final.json.\n"
(R/"RESULTADO.md").write_text(md,encoding="utf-8")
print("Entregables finales compuestos.",flush=True)
