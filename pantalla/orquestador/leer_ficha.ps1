# leer_ficha.ps1 — vuelve a leer la ficha de la pantalla. SOLO LEE: no cambia brillo, resolucion, Hz ni Registro.
# Uso:  powershell -NoProfile -File leer_ficha.ps1
$ErrorActionPreference = 'SilentlyContinue'
"=== Grafica";  Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,DriverDate,CurrentHorizontalResolution,CurrentVerticalResolution,CurrentRefreshRate,MaxRefreshRate,MinRefreshRate | Format-List
"=== Monitor";  Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorID | ForEach-Object { "{0} semana {1} anio {2}" -f $_.InstanceName, $_.WeekOfManufacture, $_.YearOfManufacture }
"=== Tamano";   Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorBasicDisplayParams | Select-Object MaxHorizontalImageSize,MaxVerticalImageSize | Format-List
"=== Brillo (lectura)"; Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorBrightness | Select-Object CurrentBrightness | Format-List
"=== Modos";    Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorListedSupportedSourceModes | ForEach-Object { $_.MonitorSourceModes | ForEach-Object { "{0}x{1} reloj={2}" -f $_.HorizontalActivePixels,$_.VerticalActivePixels,$_.PixelClockRate } }
"=== EDID";     Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorDescriptorMethods | ForEach-Object { $r = Invoke-CimMethod -InputObject $_ -MethodName WmiGetMonitorRawEEdidV1Block -Arguments @{BlockId=[byte]0}; ($r.BlockContent | ForEach-Object { '{0:x2}' -f $_ }) -join '' }
"=== Bateria";  Get-CimInstance -Namespace root\wmi -ClassName BatteryStatus | Select-Object PowerOnline,Discharging,DischargeRate,ChargeRate,Voltage,RemainingCapacity | Format-List
Get-CimInstance -Namespace root\wmi -ClassName BatteryFullChargedCapacity | Select-Object FullChargedCapacity | Format-List
