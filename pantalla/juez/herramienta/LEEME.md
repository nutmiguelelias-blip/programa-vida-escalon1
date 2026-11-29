# Herramienta del juez

Es un simulador reproducible. El comando normal no observa la pantalla ni los sensores y no cambia ningún ajuste.

## Copiar y ejecutar

Conservar esta estructura (Python, NumPy y Pillow ya disponibles; no instalar nada):

```text
carpeta/
  herramienta/
    simular.py
    en_vivo.py
    grabacion_local.py
    LEEME.md
  material/
    constantes.json
    ficha-panel.json
    grabacion/
      grabacion.py
      recursos.npz
      manifiesto.json
```

El código ejecutado de la grabación es la copia `herramienta/grabacion_local.py`. Lee los recursos de `material/grabacion`; no ejecuta ni modifica los archivos originales. Se retiró de esa copia el bloque que podía escribir un manifiesto.

Desde `carpeta/`:

```powershell
python herramienta/simular.py
python herramienta/simular.py --escenario video
python herramienta/simular.py --brillo 0.5 --json salida.json
python herramienta/simular.py --con-psr --json con-psr.json
python herramienta/simular.py --sin-psr
python herramienta/simular.py --constantes cambios.json
```

Un archivo `cambios.json` puede contener `{"P_luz_max": 1.455}`. También se acepta el formato completo de `constantes.json`. Un nombre desconocido o un valor inválido produce un mensaje claro. Se rechaza escribir la salida dentro de material/. `--brillo` solo modifica el modelo. PSR está apagado por defecto porque la ficha no confirma soporte.

## Qué significa cada número

- **MEDIDO en la grabación:** cambios de píxeles, cuadros distintos consecutivos y comparación de imágenes sintéticas completas. No es una captura del equipo.
- **MODELO:** joules en diez segundos, watts medios y mWh por minuto; reparto de luz, lógica, enlace y cómputo. W = J/10 y mWh/min = W×1000/60. Los Hz y cuadros enviados son del controlador simulado.
- **MODELO aplicado a imágenes medidas:** error de luminosidad L*, donde 1 representa aproximadamente un cambio pequeño perceptible. Se informa media, percentil 99 global, máximo y porcentaje con error >2. El percentil se acota en intervalos de 0,001 L*: no se confunde con el promedio de percentiles.
- **SUPOSICIÓN:** potencias eléctricas de familia, brillo proporcional a luz y potencia, histograma completo y LUT en hardware sin incremento identificado fuera del modelo de lógica, costo de control CPU de 0,05 ms por actualización, PSR cuando se activa y cambio de modo ideal. Ese costo se puede variar con `control_ms_por_cuadro`.
- El tiempo real que tarda Python en verificar imágenes no es el consumo ni el tiempo del driver hipotético.
- Ambos drivers se cuantizan a 6 bits por redondeo. Es una comparación controlada; el FRC y la colorimetría física del panel siguen sin medir. No se agrega F ni tramado temporal.

El controlador atenúa usando el percentil 99 del canal más brillante, piso relativo 0,25 y bajada máxima de 0,01 por cuadro. Compensa con la inversión que incluye la fuga de negro. Una LUT es una tabla: para cada valor de entrada ya contiene su salida.

En el perfil texto se pasa de 60 a 40 Hz tras 0,2 s; en los otros tres perfiles se conservan 60 Hz. Se comprueban los instantes de presentación con pasos de 1/120 s. En texto puede retrasarse un cursor: ese error temporal también entra en la calidad, y el máximo puede ser grande aunque afecte a muy pocos píxeles. Esta es una política condicionada al perfil de lectura de la grabación, no un detector universal de inmovilidad. No se afirma que sea el óptimo absoluto.

PSR duerme el enlace después de cuatro barridos iguales; siguen activos los barridos internos del panel. No implica cero consumo ni está confirmado en este equipo. Los cambios de brillo compensado también cuentan como cambios de imagen y evitan dormir indebidamente el enlace.

El límite aceptado es <=1 % de píxeles con error >2 L* en cada instante, además de conservar todos los cuadros distintos. No significa imagen indistinguible: revisar también el máximo y el retraso. Todos los escenarios duran diez segundos y pesan igual en el promedio; no representan una jornada real.

## Observador en vivo: únicamente a mano por el dueño

No se ejecutó contra el equipo. Única prueba permitida, sin sensores ni capturas:

```powershell
python herramienta/en_vivo.py --simulado --segundos 3 --escenario video
```

El modo simulado avanza segundos virtuales sin esperar: usa cuadros sintéticos, brillo/Hz del modelo y batería no disponible.

Para que **el propietario** lo arranque manualmente:

```powershell
python herramienta/en_vivo.py --segundos 30
```

Termina con Ctrl+C o al agotarse el plazo. Consulta por CIM/WMI el brillo, frecuencia y descarga de batería mediante PowerShell oculto, sin abrir ventanas ni cambiar ajustes. Si el proveedor tarda, la consulta usa el tiempo restante como límite. Si hay varios dispositivos ambiguos o falta un proveedor, se informa dato no disponible. Estar conectado a corriente no se interpreta como que el equipo consuma cero watts.

Sin imagen, H se muestra como un **intervalo condicionado** al contenido inmóvil; no puede deducirse la atenuación sin ver el contenido. N usa los Hz leídos, que pueden diferir de los 60 Hz fijos del experimento. La batería mide el equipo completo, no la pantalla. Las estimaciones no están calibradas.

Solo si el propietario quiere permitir capturas explícitamente, puede añadir:

```powershell
python herramienta/en_vivo.py --segundos 30 --mirar-pantalla
```

Captura únicamente en memoria con Pillow, no guarda imágenes ni abre ventanas. Da una aproximación instantánea de H según la imagen, sin simular todo el suavizado. Dos imágenes iguales separadas un segundo no prueban inmovilidad entre ambas. El observador y la captura consumen CPU y no validan el consumo del driver. La captura principal puede no corresponder al panel cuya telemetría está disponible: verificarlo antes de interpretar resultados. La compatibilidad real de las consultas está pendiente; no se probó para respetar el encargo.

El percentil usa rango más cercano: posición ceil(0,99×N). Al brillo cero, ambas imágenes emiten cero luz en este modelo y el error se define como cero.
