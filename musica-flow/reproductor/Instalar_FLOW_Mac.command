#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HOME/Applications/FLOW Player.app"
mkdir -p "$HOME/Applications"
rm -rf "$APP"

PY=$(command -v python3 || command -v /opt/homebrew/bin/python3 || command -v /usr/local/bin/python3 || true)
if [ -z "$PY" ]; then
  echo "[FLOW] Instala python3 primero (brew install python3)."
  exit 1
fi

TMP_SCPT="$(mktemp /tmp/flow_app.XXXXXX.applescript)"
cat > "$TMP_SCPT" <<EOF
on run
  do shell script "PYTHONDONTWRITEBYTECODE=1 " & quoted form of "$PY" & " -B " & quoted form of "$HERE/reproductor_flow.py" & " >/dev/null 2>&1 &"
end run

on open droppedFiles
  repeat with aFile in droppedFiles
    set p to POSIX path of aFile
    do shell script "PYTHONDONTWRITEBYTECODE=1 " & quoted form of "$PY" & " -B " & quoted form of "$HERE/reproductor_flow.py" & " " & quoted form of p & " >/dev/null 2>&1 &"
  end repeat
end open
EOF

osacompile -o "$APP" "$TMP_SCPT"
rm -f "$TMP_SCPT"

PLIST="$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :CFBundleIdentifier string org.vida.flowplayer" "$PLIST" 2>/dev/null ||   /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier org.vida.flowplayer" "$PLIST"

/usr/libexec/PlistBuddy -c "Delete :CFBundleDocumentTypes" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0 dict" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeName string FLOW Lossless Audio" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeRole string Viewer" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:LSHandlerRank string Owner" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes:0 string org.vida.flow-audio" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeExtensions array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :CFBundleDocumentTypes:0:CFBundleTypeExtensions:0 string flow" "$PLIST"

/usr/libexec/PlistBuddy -c "Delete :UTExportedTypeDeclarations" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0 dict" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0:UTTypeIdentifier string org.vida.flow-audio" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0:UTTypeDescription string FLOW V.I.D.A. Lossless Audio" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0:UTTypeConformsTo array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0:UTTypeConformsTo:0 string public.audio" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0:UTTypeTagSpecification dict" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0:UTTypeTagSpecification:public.filename-extension array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UTExportedTypeDeclarations:0:UTTypeTagSpecification:public.filename-extension:0 string flow" "$PLIST"

LSREG="/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"
if [ -x "$LSREG" ]; then
  "$LSREG" -f "$APP"
fi

echo "[FLOW] Instalado en: $APP"
echo "[FLOW] Ya puedes abrir archivos .flow con doble clic en Finder."
