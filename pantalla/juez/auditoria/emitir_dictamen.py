"""Emite el fallo antes de construir la herramienta final."""
from pathlib import Path
import json, math
A=Path(__file__).resolve().parent
R=A.parent
m=json.loads((A/"calculo_independiente.json").read_text(encoding="utf-8"))
p=json.loads((R/"material/positiva/resultado.json").read_text(encoding="utf-8"))
s=json.loads((R/"material/sorpresa/resultado.json").read_text(encoding="utf-8"))
k={c["nombre"]:c["valor"] for c in json.loads((R/"material/constantes.json").read_text())["constantes"]}
esc=list(m["escenarios"])
H={e:m["escenarios"][e]["variantes"]["con_psr"] for e in esc}
HS={e:m["escenarios"][e]["variantes"]["sin_psr"] for e in esc}
avg=sum(v["ahorro_W"] for v in H.values())/4
avgpct=sum(v["ahorro_pct"] for v in H.values())/4
bas=H["texto"]["normal_J"]/10
calidad=all(m["escenarios"][e]["calidad_completa"]["peor_cuadro_pct_mayor_2"]<=1 for e in esc)
rangos=[(4,12),(2,9),(12,35),(5,22)]
fuera=[e for e,(a,b) in zip(esc,rangos) if not a<=H[e]["ahorro_pct"]<=b]
fuera_s=[e for e,(a,b) in zip(esc,rangos) if not a<=HS[e]["ahorro_pct"]<=b]
ratios=[x["errores_RMS"]["bayer_fijo"]/x["errores_RMS"]["cortar"] for x in m["tramado"]["casos"]]
victorias=sum(x["errores_RMS"][met+"_"+modo]<x["errores_RMS"]["bayer_"+modo]
  for x in m["tramado"]["casos"] for met in ("F","C4") for modo in ("fijo","temporal"))
drrs=k["P_logica_max"]*k["fraccion_dinamica_logica"]*(1-40/60)
psr=k["P_enlace_activo"]-k["P_enlace_reposo"]
luz=k["P_luz_max"]*k["brillo_actual"]
autonomia=60*k["bateria_carga_completa"]*(1/(15-avg)-1/15)
datos=[
(dict(promedio_pct=avgpct,calidad_completa_cumple=calidad),int(7<=avgpct<=20 and calidad),
 "MODELO con PSR y control sin costo para juzgar exactamente la pantalla definida por la positiva. Calidad MEDIDA sobre grabación con ecuaciones del MODELO."),
(dict(por_escenario_pct={e:H[e]["ahorro_pct"] for e in esc},fuera_con_PSR=fuera,fuera_sin_PSR=fuera_s),
 int(len(fuera)<2 and calidad),"MODELO. Se juzga la postura que supone PSR: solo juego queda fuera. Sin PSR, también texto queda fuera y P2 pasa a 0; no hay afirmación incondicional sobre el panel."),
(dict(por_escenario_W={e:H[e]["ahorro_W"] for e in esc},promedio_W=avg),
 int(max(v["ahorro_W"] for v in H.values())<1 and .3<=avg<=.8),"MODELO: juego supera 1 W."),
(dict(luz_pct=100*luz/bas),int(luz/bas>=.6),"MODELO dependiente de potencias de familia y brillo lineal."),
(dict(luz_pct_del_ahorro={e:100*(luz-H[e]["luz_W"])/H[e]["ahorro_W"] for e in esc}),
 1,"MODELO: luz 0 % en texto/desplazamiento y 100 % en video/juego; luz ahorrada 0 W en los dos primeros."),
(dict(solo_40_W=drrs,solo_40_pct=100*drrs/bas),int(drrs/bas<=.06),"MODELO: no implica poder usar 40 Hz en todos los contenidos."),
(dict(ahorro_laptop_pct=100*avg/15,minutos_extra=autonomia,ahorro_juego_pct_laptop=100*H["juego"]["ahorro_W"]/15),
 int(avg/15<=.05),"SUPOSICIÓN: lectura como promedio de los cuatro usos y laptop de 15 W. No vale por escenario: juego supera 5 %."),
({e:{a:m["escenarios"][e][a] for a in ("cambios","cuadros_incluido_primero","pct_cambios_599","pct_cambios_600","pct_pixeles_cambiados")} for e in esc},
 0,"MEDIDO: video sí da 240/600 = 40 % al contar el primero; juego solo 590/600 = 98,333 %. Hay 18 parpadeos del cursor y un cambio de reloj en texto."),
(dict(razon_bayer_cortar=ratios,costo_energetico_del_tramado="no identificado"),
 0,"MEDIDO en cinco cuadros con promedio espacial 4x4 y temporal de cuatro muestras: el error baja a menos de la mitad. No se puede confirmar la afirmación completa: el costo <=2 % carece de modelo o medición. 0 significa no sostenida completa, no prueba de que sea imposible."),
(dict(victorias_F_o_C4=victorias,comparaciones=20,ahorro_directo_formula_W=0),
 int(victorias==0),"MEDIDO para estos patrones y cinco cuadros, MODELO para 0 W directo. No prueba una inferioridad universal de toda aplicación posible de F."),
(m["costos"],int(m["costos"]["histograma_completo"]["W_a_60"]>.3 and m["costos"]["histograma_1_de_16"]["W_a_60"]<.05),
 "Tiempo MEDIDO del entorno de ejecución multiplicado por SUPOSICIÓN de 10 W/núcleo. El submuestreo NumPy excede 0,05 W. El C original no se ejecutó; su propio archivo declara 0,12094 ms = 0,072564 W, también superior a 0,05 W.")
]
P=[dict(id=f"P{i+1}",predicho=p["afirmaciones"][i]["predicho"],medido_por_juez=json.dumps(v,ensure_ascii=False),valor=ok,nota=nota) for i,(v,ok,nota) in enumerate(datos)]
efectos=[m["costos"]["LUT_numpy"]["W_a_60"],
 m["escenarios"]["juego"]["ahorro_p99_W"]-m["escenarios"]["juego"]["ahorro_p100_W"],
 k["P_luz_max"]*(.9-.5),.2*k["P_logica_max"]+.15*k["P_luz_max"]*.9,
 drrs+psr,psr*(m["escenarios"]["video"]["duplicados"]-m["escenarios"]["video"]["psr4_ticks"])/600,0,0]
notas=[
 "MODELO confirmado para la LUT NumPy probada: no para todo software C. El cronómetro de las cajas mide tiempo transcurrido, no energía; el juez usa tiempo de proceso. La etiqueta 'C puro/cota inferior' no está justificada.",
 "MODELO: confirma el salto p100 a p99. Video aumenta %.9f W. Los percentiles se midieron en todos los cuadros; los watts requieren P_luz_max y brillo lineal."%(m["escenarios"]["video"]["ahorro_p99_W"]-m["escenarios"]["video"]["ahorro_p100_W"]),
 "SUPOSICIÓN lineal: 1,164 W al pasar 0,9 a 0,5. Cambia la apariencia: no compite bajo la misma calidad. La adaptación del ojo no se midió.",
 "MODELO + SUPOSICIÓN: No confirmado como efecto real: 0,63045 W sale de inventar reducciones de 20 % en lógica y 15 % en luz, no de valores típicos documentados. La discrepancia colorimétrica sí se recalcula; EDID no es una calibración y área de triángulos no es cobertura de gamut.",
 "MODELO: techo ideal de 0,198 + 0,270 W. PSR desconocido; no se identifica un estado real del driver por los valores crudos del Registro.",
 "MODELO condicionado a k=4; este retardo no fue medido en el panel. MEDIDO: video tiene 360 duplicados pero ninguna racha de cuatro. Dispersión ideal de duración 8,333333 frente a 11,785113 ms, aumento 41,421356 %; no es medición de parpadeo real.",
 "MEDIDO sintético + MODELO: Confirmación parcial: la reducción calculada es "+json.dumps(m["oscuros"],ensure_ascii=False)+". No se confirma el enunciado completo: FRC de cuatro fases y su visibilidad no están comprobados; el cálculo excluye blancos recortados y negros.",
 "MODELO: Refutado como contraste simultáneo: (b*s)/(b*s/CR)=CR=500, no CR/s. Los 1724 y 4167 comparan estados distintos. Sí baja el negro y la métrica lo cuenta como error: 1,282686 y 1,589808 L*. Efecto eléctrico directo adicional: 0 W."
]
valores=[int(efectos[0]>max(v["ahorro_W"] for v in H.values())),1,1,0,1,1,0,0]
S=[dict(id=c["id"],enunciado=c["enunciado"],efecto_declarado_W=c["efecto_W"],
  efecto_juez_W=efectos[i],valor=valores[i],nota=notas[i]) for i,c in enumerate(s["candidatos"])]
aud={}
for caja in ("positiva","sorpresa"):
 r=json.loads((A/(caja+"-resumen.json")).read_text())
 aud[caja]=dict(reproduce=False,diferencias=f"{r['numeros']-r['numeros_distintos']}/{r['numeros']} hojas numéricas idénticas; {r['numeros_distintos']} distintas por tiempos y derivados. No se reproduce todo exactamente. Véase auditoria/{caja}-comparacion.csv. "+("El costo C se leyó del archivo heredado, no se volvió a ejecutar." if caja=="positiva" else "También cambian cinco textos que incrustan tiempos o sus derivados."))
ver=dict(respuesta="depende",de_que_depende="Soporte real de PSR y cambios de modo, estadísticas y LUT en hardware con costo incremental bajo, contenido, curva brillo-potencia, potencias reales y tolerancia de calidad/latencia. Comparación contra N ficticio a 60 Hz, no contra el Intel instalado.",quien_tuvo_razon="ambas",
 resumen="La positiva acierta sobre ahorros condicionados del modelo y protagonismo de la luz; falla sus límites de juego y conteo, y no demuestra el costo del tramado. La sorpresa acierta sobre sobrecosto NumPy, picos y PSR, pero exagera la generalización a C, el contraste simultáneo y evidencia física.")
F=dict(aporta="no",numero=f"{victorias}/20 victorias de F/C4 sobre Bayer; F tiene {m['tramado']['salidas_distintas_F']} y C4 {m['tramado']['salidas_distintas_C4']} salidas distintas en 65536 entradas. Ahorro directo en este modelo: 0 W. No se adopta.")
out=dict(caja="JUEZ",modelo_que_juzga="modelo-base.md; auditoría H positiva estricta con/sin PSR, ecuaciones comunes, grabación sintética completa. Herramienta posterior corrige cuantización y cronología.",auditoria=aud,positiva=P,sorpresa=S,veredicto=ver,formula_F=F)
(A/"fallo.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
md="# Dictamen del juez\n\nFallo: **DEPENDE; ambas en parte**. Este fallo se emite antes de construir herramienta/.\n\n"
md+="1 significa sostenida bajo las condiciones indicadas; 0 significa refutada o no sostenida completa. En P9 y S7 faltan pruebas de parte del enunciado: no se inventa una refutación física.\n\n"
md+="## Positiva\n\n| ID | Predicción | Cálculo propio | 1/0 | Alcance |\n|---|---|---|---:|---|\n"
for x in P: md+="| "+" | ".join(str(x[k]).replace("|","/").replace("\n"," ") for k in ("id","predicho","medido_por_juez","valor","nota"))+" |\n"
md+="\n## Sorpresa\n\n| ID | Declarado W | Juez W | 1/0 | Alcance |\n|---|---:|---:|---:|---|\n"
for x in S: md+=f"| {x['id']} | {x['efecto_declarado_W']:.9f} | {x['efecto_juez_W']:.9f} | {x['valor']} | {x['nota']} |\n"
md+="\n## Veredicto\n\n"+ver["resumen"]+"\n\n"+ver["de_que_depende"]+"\n\n## Fórmula F\n\n"+F["numero"]+"\n"
md+="\n## Decisiones para la herramienta que se construirá\n\nUsar percentil 99 del histograma completo, inversión de luz con contraste y cuantización nativa de 6 bits en ambos drivers; no introducir FRC ni F. Conservar 60 Hz en movimiento; permitir 40 Hz solo en el perfil texto, comprobando cronología y retraso. PSR será opcional y apagado por defecto. El histograma y la LUT deberán proceder de hardware hipotético; reservar 0,05 ms por actualización de control y mostrar ese supuesto. No afirmar óptimo global.\n"
md+="\nLa sensibilidad y la ejecución de la herramienta se anexarán después de construirla.\n"
(R/"DICTAMEN.md").write_text(md,encoding="utf-8")
print("Fallo emitido:",ver["respuesta"],"P:",[x["valor"] for x in P],"S:",valores,flush=True)
