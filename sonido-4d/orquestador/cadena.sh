#!/usr/bin/env bash
# cadena.sh — apuesta 4D: primero Gemini busca la hipótesis oculta; después el juez (Codex, modo ultra) falla.
# Nadie mira el proceso. Cada agente escribe solo en su carpeta.
RAIZ="/d/antigravity-trabajo/apuesta-4d"
cd "$RAIZ" || exit 1
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
RAM_MIN=3500
PEDIDO="Read encargo.txt in this folder and carry it out exactly. Work only inside this folder. Deliver RESULTADO.md and resultado.json."

ram_libre() { powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)" 2>/dev/null | tr -d '\r'; }
anota() { echo "$(date +%H:%M:%S) $*" >> "$RAIZ/registro.txt"; }
# Espera a que haya memoria. Si pasan 15 minutos, sigue con al menos 2 GB libres.
esperar_memoria() {
  local espera=0 libre
  while :; do
    libre=$(ram_libre); libre=${libre:-0}
    [ "$libre" -ge "$RAM_MIN" ] && break
    [ "$espera" -ge 900 ] && [ "$libre" -ge 2000 ] && break
    sleep 20; espera=$((espera + 20))
    [ $((espera % 300)) -eq 0 ] && anota "ESPERA memoria libre=${libre}MB"
  done
}

anota "CADENA_INICIO"

# 1) Gemini busca la hipótesis oculta.
if [ ! -f G-OCULTA/RESULTADO.md ]; then
  esperar_memoria
  anota "INICIO caja=G-OCULTA modelo=gemini-4-neon-xhigh"
  ( cd G-OCULTA && argon.cmd -a --mode full -m gemini-4-neon-xhigh -w "D:/antigravity-trabajo/apuesta-4d/G-OCULTA" --timeout 3000 "$PEDIDO" > salida-agente.txt 2>&1 )
  anota "FIN caja=G-OCULTA codigo=$? resultado=$([ -f G-OCULTA/RESULTADO.md ] && echo si || echo no) json=$([ -f G-OCULTA/resultado.json ] && echo si || echo no)"
fi

# 2) El juez recibe lo que entregó Gemini, sin su bitácora ni sus hipótesis selladas.
if [ -f G-OCULTA/RESULTADO.md ] && [ ! -d JUEZ/material/oculta ]; then
  mkdir -p JUEZ/material/oculta
  ( cd G-OCULTA && for f in *; do
      case "$f" in
        material|salida-agente.txt|PACTO.md|encargo.txt|SELLO-entrada.sha256|HIPOTESIS-SELLADAS.md|HIPOTESIS-SELLADAS.md.sha256|NVIDIA) ;;
        *) cp -r "$f" ../JUEZ/material/oculta/ ;;
      esac
    done )
  ( cd JUEZ && { sha256sum encargo.txt PACTO.md; find material -type f | sort | while read -r f; do sha256sum "$f"; done; } | sed 's/ \*/  /' > SELLO-entrada.sha256 )
  anota "JUEZ recibe el trabajo de Gemini: $(find JUEZ/material/oculta -type f | wc -l) archivos"
fi

# 3) El juez decide, en modo ultra.
if [ -d JUEZ/material/oculta ] && [ ! -f JUEZ/RESULTADO.md ]; then
  esperar_memoria
  anota "INICIO caja=JUEZ modelo=gpt-6-astra razonamiento=ultra"
  ( cd JUEZ && timeout 5400 codex exec -m gpt-6-astra -c 'model_reasoning_effort="ultra"' -s workspace-write --skip-git-repo-check \
      -C "D:/antigravity-trabajo/apuesta-4d/JUEZ" "$PEDIDO" > salida-agente.txt 2>&1 )
  anota "FIN caja=JUEZ codigo=$? resultado=$([ -f JUEZ/RESULTADO.md ] && echo si || echo no) json=$([ -f JUEZ/resultado.json ] && echo si || echo no)"
fi
anota "CADENA_COMPLETA"
