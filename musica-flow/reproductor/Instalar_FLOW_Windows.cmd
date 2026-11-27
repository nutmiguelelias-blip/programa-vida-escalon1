@echo off
setlocal
set "PYTHONDONTWRITEBYTECODE=1"
set "HERE=%~dp0"
set "PYEXE="
for /f "delims=" %%I in ('python -c "import sys; from pathlib import Path; w=Path(sys.executable).with_name('pythonw.exe'); print(w if w.is_file() else sys.executable)" 2^>nul') do set "PYEXE=%%I"
if "%PYEXE%"=="" (
  echo [FLOW] No se encontro Python 3 instalado. Instala Python 3.10+ y vuelve a intentar.
  exit /b 1
)

reg add "HKCU\Software\Classes\.flow" /ve /d "FLOWVidaAudio" /f >nul
if errorlevel 1 exit /b 1
reg add "HKCU\Software\Classes\FLOWVidaAudio" /ve /d "Audio Sin Perdida FLOW V.I.D.A." /f >nul
reg add "HKCU\Software\Classes\FLOWVidaAudio\DefaultIcon" /ve /d "%%SystemRoot%%\System32\imageres.dll,-103" /f >nul
reg add "HKCU\Software\Classes\FLOWVidaAudio\shell\open\command" /ve /d "\"%PYEXE%\" -B \"%HERE%reproductor_flow.py\" \"%%1\"" /f >nul
if errorlevel 1 exit /b 1

"%PYEXE%" -B -c "import ctypes; ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)" 2>nul
echo [FLOW] Asociacion .flow instalada en Windows (usuario actual, sin requerir administrador).
echo [FLOW] Comando registrado:
reg query "HKCU\Software\Classes\FLOWVidaAudio\shell\open\command" /ve
exit /b 0
