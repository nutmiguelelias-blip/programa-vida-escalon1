@echo off
setlocal
reg delete "HKCU\Software\Classes\.flow" /f >nul 2>nul
reg delete "HKCU\Software\Classes\FLOWVidaAudio" /f >nul 2>nul
echo [FLOW] Asociacion .flow eliminada de HKCU\Software\Classes.
exit /b 0
