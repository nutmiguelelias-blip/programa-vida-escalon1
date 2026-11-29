from pathlib import Path
import csv,json,re
A=Path(__file__).resolve().parent
for caja in ("positiva","sorpresa"):
    filas=json.loads((A/(caja+"-comparacion.json")).read_text(encoding="utf-8"))
    tokens=[]
    for f in filas:
        if not isinstance(f["declarado"],str): continue
        aa=re.findall(r"[-+]?\d+(?:[.,]\d+)?",f["declarado"])
        bb=re.findall(r"[-+]?\d+(?:[.,]\d+)?",str(f["recalculado"]))
        for i in range(max(len(aa),len(bb))):
            a=aa[i] if i<len(aa) else None
            b=bb[i] if i<len(bb) else None
            tokens.append(dict(ruta=f["ruta"],numero_en_texto=i+1,declarado=a,recalculado=b,coincide=a==b))
    with (A/(caja+"-numeros-en-texto.csv")).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=["ruta","numero_en_texto","declarado","recalculado","coincide"])
        w.writeheader(); w.writerows(tokens)
    print(caja,len(tokens),"números dentro de textos")
