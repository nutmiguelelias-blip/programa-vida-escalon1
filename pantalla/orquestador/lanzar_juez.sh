#!/usr/bin/env bash
# lanzar_juez.sh — apuesta de la pantalla: el juez recibe las dos cajas y dicta. UNA sola corrida.
# Uso: ./lanzar_juez.sh [modelo]      (por defecto gpt-6.2-astra, razonamiento «ultra»)
RAIZ="/d/antigravity-trabajo/apuesta-pantalla"
cd "$RAIZ" || exit 1
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
MODELO="${1:-gpt-6.2-astra}"
PEDIDO="Read encargo.txt in this folder and carry it out exactly. Work only inside this folder. Deliver RESULTADO.md and resultado.json."
ram_libre() { powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)" 2>/dev/null | tr -d '\r'; }
anota() { echo "$(date +%H:%M:%S) $*" >> "$RAIZ/registro.txt"; }

[ -f M-POSITIVA/RESULTADO.md ] && [ -f G-SORPRESA/RESULTADO.md ] || { anota "JUEZ no se lanza: falta la entrega de alguna caja"; exit 1; }
[ -f JUEZ/RESULTADO.md ] && { anota "JUEZ ya entrego; no se relanza"; exit 0; }

# 1) El juez recibe lo que entregó cada caja. No recibe su material repetido, su bitácora de agente ni su sello de entrada.
copiar_caja() {   # $1 = carpeta de origen, $2 = nombre dentro de JUEZ/material
  [ -d "JUEZ/material/$2" ] && return 0
  mkdir -p "JUEZ/material/$2"
  ( cd "$1" && for f in *; do
      case "$f" in
        material|salida-agente.txt|PACTO.md|encargo.txt|SELLO-entrada.sha256|__pycache__) ;;
        *) cp -r "$f" "../JUEZ/material/$2/" ;;
      esac
    done )
  find "JUEZ/material/$2" -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null
}
copiar_caja M-POSITIVA positiva
copiar_caja G-SORPRESA sorpresa
( cd JUEZ && { sha256sum encargo.txt PACTO.md; find material -type f | sort | while read -r f; do sha256sum "$f"; done; } | sed 's/ \*/  /' > SELLO-entrada.sha256 )
anota "JUEZ recibe: positiva=$(find JUEZ/material/positiva -type f | wc -l) archivos, sorpresa=$(find JUEZ/material/sorpresa -type f | wc -l) archivos"

# 2) El juez decide. Entrada estándar CERRADA: sin eso se queda esperando para siempre (pasó el 28/11 con la apuesta 4D).
anota "INICIO caja=JUEZ modelo=$MODELO razonamiento=ultra memoria_libre=$(ram_libre)MB"
( cd JUEZ && timeout 5400 codex exec -m "$MODELO" -c 'model_reasoning_effort="ultra"' -s workspace-write --skip-git-repo-check \
    -C "D:/antigravity-trabajo/apuesta-pantalla/JUEZ" "$PEDIDO" < /dev/null > salida-agente.txt 2>&1 )
anota "FIN caja=JUEZ modelo=$MODELO codigo=$? resultado=$([ -f JUEZ/RESULTADO.md ] && echo si || echo no) json=$([ -f JUEZ/resultado.json ] && echo si || echo no)"
