#!/usr/bin/env bash
# sellar-sobre.sh — guarda la carpeta de una caja en un .zip, anota su huella SHA-256 y no toca la caja.
# Uso: ./sellar-sobre.sh M-POSITIVA "nota sobre lo que se leyó antes de sellar"
CAJA="$1"; NOTA="${2:-ninguna}"
ORIGEN="D:\\antigravity-trabajo\\apuesta-pantalla\\$CAJA"
DESTINO="/c/Users/usuario/Nutmiguel/apuesta-pantalla/sobres"; mkdir -p "$DESTINO"
NOMBRE="sobre-$CAJA-$(date +%Y%m%d-%H%M).zip"
powershell -NoProfile -Command "Compress-Archive -Path '$ORIGEN\\*' -DestinationPath 'C:\\Users\\usuario\\Nutmiguel\\apuesta-pantalla\\sobres\\$NOMBRE' -Force" || exit 1
( cd "$DESTINO" && sha256sum "$NOMBRE" | sed 's/ \*/  /' | tee -a HUELLAS-sobres.txt
  echo "    sellado $(date '+%Y-%m-%d %H:%M:%S'); leido antes de sellar: $NOTA" >> HUELLAS-sobres.txt )
