#!/usr/bin/env bash
# relanzar_juez.sh — apuesta 4D, segundo intento del juez.
# El primer intento no trabajó: Codex se quedó 90 minutos esperando texto por la entrada estándar
# (la cadena corría en segundo plano con esa entrada abierta) y lo cortó el límite de tiempo.
# Aquí se lanza la misma orden, con la entrada cerrada (< /dev/null). El encargo y el material no cambian.
RAIZ="/d/antigravity-trabajo/apuesta-4d"
cd "$RAIZ" || exit 1
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
PEDIDO="Read encargo.txt in this folder and carry it out exactly. Work only inside this folder. Deliver RESULTADO.md and resultado.json."
anota() { echo "$(date +%H:%M:%S) $*" >> "$RAIZ/registro.txt"; }

# Lo poco que dejó el primer intento se guarda fuera de la caja, para que conste.
cp JUEZ/salida-agente.txt salida-agente-JUEZ-intento1.txt
anota "RELANZO caja=JUEZ: el intento 1 no trabajo (espero la entrada estandar hasta el limite de 90 min; su salida de 39 bytes queda en salida-agente-JUEZ-intento1.txt)"
anota "INICIO caja=JUEZ modelo=gpt-6-astra razonamiento=ultra intento=2"
( cd JUEZ && timeout 5400 codex exec -m gpt-6-astra -c 'model_reasoning_effort="ultra"' -s workspace-write --skip-git-repo-check \
    -C "D:/antigravity-trabajo/apuesta-4d/JUEZ" "$PEDIDO" < /dev/null > salida-agente.txt 2>&1 )
anota "FIN caja=JUEZ codigo=$? resultado=$([ -f JUEZ/RESULTADO.md ] && echo si || echo no) json=$([ -f JUEZ/resultado.json ] && echo si || echo no) intento=2"
