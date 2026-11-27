@echo off
setlocal
set "PYTHONDONTWRITEBYTECODE=1"
set "HERE=%~dp0"
for %%P in (pythonw.exe python.exe) do (
  where %%P >nul 2>nul
  if not errorlevel 1 (
    start "" %%P -B "%HERE%reproductor_flow.py" %*
    exit /b 0
  )
)
echo [FLOW] No se encontro Python 3 en el PATH.
pause
exit /b 1
