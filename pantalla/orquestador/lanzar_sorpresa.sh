#!/usr/bin/env bash
# lanzar_sorpresa.sh — apuesta de la pantalla: la caja ciega (Gemini Neon xhigh) busca lo que nadie pidió.
# Nadie mira su proceso. Escribe solo en su carpeta. La entrada estándar va cerrada (< /dev/null).
RAIZ="/d/antigravity-trabajo/apuesta-pantalla"
cd "$RAIZ" || exit 1
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
PEDIDO="Read encargo.txt in this folder and carry it out exactly. Work only inside this folder. Deliver RESULTADO.md and resultado.json."
ram_libre() { powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)" 2>/dev/null | tr -d '\r'; }
anota() { echo "$(date +%H:%M:%S) $*" >> "$RAIZ/registro.txt"; }

[ -f G-SORPRESA/RESULTADO.md ] && { anota "SORPRESA ya entrego; no se relanza"; exit 0; }
anota "INICIO caja=G-SORPRESA modelo=gemini-4-neon-xhigh memoria_libre=$(ram_libre)MB"
( cd G-SORPRESA && argon.cmd -a --mode full -m gemini-4-neon-xhigh -w "D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA" --timeout 3000 "$PEDIDO" < /dev/null > salida-agente.txt 2>&1 )
anota "FIN caja=G-SORPRESA codigo=$? resultado=$([ -f G-SORPRESA/RESULTADO.md ] && echo si || echo no) json=$([ -f G-SORPRESA/resultado.json ] && echo si || echo no)"
