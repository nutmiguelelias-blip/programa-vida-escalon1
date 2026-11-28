#!/usr/bin/env bash
# lanzar.sh — avalancha de cajas ciegas, de dos en dos y con freno de memoria.
# Nadie mira el proceso: cada agente escribe solo en su carpeta. Al final se leen RESULTADO.md y resultado.json.
# Uso:  bash lanzar.sh            (todas las cajas de la primera ola)
#       bash lanzar.sh G-D C-D    (solo esas)
RAIZ="/d/antigravity-trabajo/apuesta-reconstruccion"
cd "$RAIZ" || exit 1
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1

MAX=2            # cajas a la vez (tope de esta laptop)
RAM_MIN=3500     # MB libres que se exigen para arrancar otra caja
PEDIDO="Read encargo.txt in this folder and carry it out exactly. Work only inside this folder. Deliver RESULTADO.md and resultado.json."

cola=("$@")
[ ${#cola[@]} -eq 0 ] && cola=(G-D C-D G-M C-M G-S C-S G-R C-R)

ram_libre() { powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)" 2>/dev/null | tr -d '\r'; }
anota() { echo "$(date +%H:%M:%S) $*" >> "$RAIZ/registro.txt"; }

# Equipo G = Gemini (Antigravity). Equipo C = Codex.
modelo_de() {
  case "$1" in
    G-D) echo gemini-4-argon-high ;;
    G-*) echo gemini-4-neon-xhigh ;;
    *)   echo gpt-6-astra ;;
  esac
}

corre() {
  local caja="$1" modelo codigo
  modelo=$(modelo_de "$caja")
  anota "INICIO caja=$caja modelo=$modelo"
  (
    cd "$RAIZ/$caja" || exit 9
    if [[ "$caja" == G-* ]]; then
      argon.cmd -a --mode full -m "$modelo" -w "D:/antigravity-trabajo/apuesta-reconstruccion/$caja" --timeout 3000 "$PEDIDO" > salida-agente.txt 2>&1
    else
      timeout 3300 codex exec -m "$modelo" -c 'model_reasoning_effort="high"' -s workspace-write --skip-git-repo-check \
        -C "D:/antigravity-trabajo/apuesta-reconstruccion/$caja" "$PEDIDO" > salida-agente.txt 2>&1
    fi
    codigo=$?
    anota "FIN caja=$caja codigo=$codigo resultado=$([ -f RESULTADO.md ] && echo si || echo no) json=$([ -f resultado.json ] && echo si || echo no)"
  )
}

anota "AVALANCHA_INICIO cajas=${cola[*]} max=$MAX ram_min=${RAM_MIN}MB"
for caja in "${cola[@]}"; do
  if [ -f "$caja/RESULTADO.md" ]; then anota "SALTA caja=$caja (ya tiene RESULTADO.md)"; continue; fi
  espera=0
  while :; do
    activos=$(jobs -rp | wc -l)
    libre=$(ram_libre); libre=${libre:-0}
    # Arranca si hay lugar y memoria. Si no corre nada y lleva 10 minutos esperando, arranca con al menos 2 GB.
    if [ "$activos" -lt "$MAX" ]; then
      if [ "$libre" -ge "$RAM_MIN" ]; then break; fi
      if [ "$activos" -eq 0 ] && [ "$espera" -ge 600 ] && [ "$libre" -ge 2000 ]; then break; fi
    fi
    sleep 20
    espera=$((espera + 20))
    if [ $((espera % 300)) -eq 0 ]; then anota "ESPERA caja=$caja activos=$activos ram_libre=${libre}MB"; fi
  done
  corre "$caja" &
  sleep 30
done
wait
anota "AVALANCHA_COMPLETA"
