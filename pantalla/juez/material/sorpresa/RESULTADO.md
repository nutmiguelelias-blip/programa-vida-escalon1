Confirmación de archivos en `material/`: encontrados todos los listados en `encargo.txt` (`material/ficha-panel.json`, `material/constantes.json`, `material/modelo-base.md`, `material/grabacion/grabacion.py`, `material/grabacion/recursos.npz`, `material/grabacion/manifiesto.json`, `material/herramientas/formula.py` y `material/entorno.txt`).

# RESULTADO — Caja G-SORPRESA: «Lo que nadie pidió»

> Etiquetado estricto en todo el informe (regla R8): **`[MEDIDO]`** = observado directamente en la grabación sintética verificada, en los datos crudos de `ficha-panel.json` (EDID/Registro) o cronometrado en este procesador Intel Core i5-9300H; **`[MODELO]`** = calculado con las ecuaciones de `modelo-base.md` y constantes dadas; **`[SUPOSICIÓN]`** = dependiente de valores marcados como «suposición», «familia» o «desconocido» en `constantes.json` o sin medición directa en el panel físico.

---

## 0. Cumplimiento del Pacto, verificación y contraste con hipótesis selladas

- **Integridad de entrada `[MEDIDO]`:** `python -B material/grabacion/grabacion.py --verificar` devolvió `GRABACION IDENTICA AL MANIFIESTO`. Ningún archivo dentro de `material/` fue modificado.
- **Sellado previo `[MEDIDO]`:** [HIPOTESIS-SELLADAS.md](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/HIPOTESIS-SELLADAS.md) fue redactado y sellado antes de ejecutar cualquier cálculo o simulación; su huella SHA-256 en [HIPOTESIS-SELLADAS.md.sha256](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/HIPOTESIS-SELLADAS.md.sha256) es `c50af207cb67229a87f6b1a7c6b896bfa383c085633bcc2e891deda341150521`.
- **Contraste honesto con las hipótesis selladas `[MEDIDO]`:**
  - **Confirmadas:** `H1` (`P_computo` invierte el signo si se procesan pixeles en CPU), `H2` (techo de 0.198 W en `P = C·V²·f` y dominio del 63.8 % de la luz de fondo), `H3` (0.65 % de HUD brillante bloquea el 100 % de CABL `p100` en `juego`, y `p99` desbloquea 1.292 W), `H5` (paradoja de `1/CR = 1/500`), `H6` (histéresis PSR anula `video` y 40 Hz sube 41.4 % el judder), `H7` (primarias EDID reales: azul 2.41× más pesado en `Y` y 47.0 % de pixeles > 2 `L*` en `juego` — ¡aún más grande de lo esperado!), `H8` (`formula.py` no aporta ventaja).
  - **Matizada / corregida por los datos (`H4`):** antes de medir supusimos que cuantizar a 6 bits sin tramado en el driver normal podría acercar `p99` a ~2 `L*`. La medición exacta mostró que el error máximo de cuantización de 6 bits sin tramado en los 4 escenarios es **`0.883 L*`** (`p99 = 0.765 L*`, `0.0 % > 2 L*`), menor de lo conjeturado porque el suelo `1/CR = 1/500` suaviza los primeros escalones y la gamma 2.2 sigue razonablemente de cerca `L*`. Sí se confirmó en cambio la ganancia tonal en oscuros: bajar la luz de fondo y estirar pixeles reduce el error de cuantización de 6 bits en **`37.4 %`** (`video` oscuro) y **`61.2 %`** (cueva de `juego`).

---

## 1. Línea base (driver normal) y caracterización de la grabación

### 1.1 Energía y reparto eléctrico del driver normal `[MODELO]`

Con el driver normal (`f = 60 Hz` fijos, `b = brillo_actual = 0.90`, enlace eDP siempre activo, sin cómputo extra), la potencia es idéntica en los cuatro escenarios:

| Componente | Fórmula (`modelo-base.md`) | Potencia media (W) | Energía en 10 s (J) | Energía (mWh/min) | Reparto (%) | Fuente de constantes |
|---|---|---:|---:|---:|---:|---|
| Luz de fondo (`P_luz`) | `2.91 × 0.90` | **2.6190** | **26.1900** | 43.650 | **63.77 %** | `familia` × `leido` (`SUPOSICIÓN` de linealidad) |
| Lógica del panel (`P_logica`) | `1.188 × (0.5 + 0.5 × 60/60)` | **1.1880** | **11.8800** | 19.800 | **28.93 %** | `familia` × `suposicion` (`d = 0.5`) |
| — parte fija lógica | `1.188 × 0.5` | 0.5940 | 5.9400 | 9.900 | 14.46 % | `suposicion` |
| — parte dinámica (`P = C·V²·f`) | `1.188 × 0.5 × (f/60)` | 0.5940 | 5.9400 | 9.900 | 14.46 % | `suposicion` |
| Enlace eDP (`P_enlace`) | `P_enlace_activo` | **0.3000** | **3.0000** | 5.000 | **7.30 %** | `suposicion` |
| **Total pantalla (`N`)** | `P_luz + P_logica + P_enlace` | **4.1070** | **41.0700** | **68.450** | **100.00 %** | `MODELO` |

### 1.2 Medición de pixelaje, frecuencia real y distribución de brillo en la grabación `[MEDIDO]`

Medido directamente sobre los 600 cuadros (`1366 × 768 = 1,049,088` pixeles) de cada escenario (`simulador/explorar_grabacion.py`):

| Escenario | Cuadros distintos (/600) | Cuadros repetidos (%) | Pixeles cambiados medio (todos / al cambiar) | Racha quieta máx. (cuadros) | `p100` (min / med / máx) | `p99` (min / med / máx) | `%` negro puro (`0,0,0`) | `%` casi blanco (`≥ 240`) |
|---|---:|---:|---|---:|---|---|---:|---:|
| **`texto`** | 20 | 96.67 % | 0.0001 % / 0.0035 % (36–48 px) | 31 | 255 / 255.0 / 255 | 255 / 255.0 / 255 | 0.00 % | **88.99 %** |
| **`desplazamiento`** | 236 | 60.67 % | 5.57 % / 14.19 % (48–218,789 px) | 150 | 255 / 255.0 / 255 | 255 / 255.0 / 255 | 0.00 % | **83.98 %** |
| **`video`** | 240 | 60.00 % | 28.11 % / 70.45 % (724k–787k px) | **2** | 179 / 239.2 / 255 | 142 / 197.9 / 254 | **25.27 %** | 1.17 % |
| **`juego`** | 590 | 1.67 % | 80.36 % / 81.73 % (479k–1.01M px) | **2** | 255 / 255.0 / 255 | **84** / 176.8 / 213 | 0.00 % | **0.28 %** |

---

## 2. Candidatos a sorpresa (`S1`–`S8`) y sorpresa principal

El detalle completo y ordenado por efecto está en [SORPRESA.md](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/SORPRESA.md). Resumen de los 8 candidatos (todos reproducibles con `python simulador/candidatos.py --solo S<n>`):

### Sorpresa principal: `S1` — El impuesto de cómputo (`P_computo`) invierte el signo de la respuesta (`[MODELO]` + tiempos `[MEDIDO]` en i5-9300H)

> La variable oculta que invierte la respuesta es el costo de cómputo del propio driver (`P_computo` con `P_nucleo_ocupado = 10 W`): procesar pixeles por software en CPU quema **7.94–10.0 W** (e incluso un `memcpy` C puro cuesta **0.62 W**), superando todo el ahorro algorítmico (`≤ 0.468 W`) y convirtiendo el ahorro en sobrecosto (**+55 % a +160 %** en `video`/`juego`). Un driver solo ahorra energía neta si corre el análisis submuestreado (`< 0.1 ms`) y delega LUT, luz de fondo, DRRS y PSR al hardware fijo del controlador gráfico.

**Evidencia cuantitativa exacta de `S1` (`python simulador/candidatos.py --solo S1`):**
- **Umbrales analíticos de equilibrio en CPU `[MODELO]`** (periodo a 60 Hz = `16.667 ms`, `P_nucleo_ocupado = 10.0 W`):
  - Para no perder lo que ahorra **DRRS 60→40 Hz** (`0.198 W`): máximo **`1.98 %` de 1 núcleo (`0.330 ms/cuadro`)**.
  - Para no perder **DRRS + PSR ideal** (`0.468 W`): máximo **`4.68 %` de 1 núcleo (`0.780 ms/cuadro`)**.
  - Para no perder **CABL `p99` en `juego`** (`1.292 W`): máximo **`13.0 %` de 1 núcleo (`2.17 ms/cuadro`)**.
- **Tiempos cronometrados en este Intel Core i5-9300H `[MEDIDO]`** (un solo hilo, excluyendo `grabacion.cuadro()`):
  - **Pipeline A (software completo: diff + histograma + LUT + tramado Bayer 6-bit):** `62.75 ms/cuadro` → satura 1 núcleo → **`10.0 W`** (`2.4×` toda la pantalla).
  - **Pipeline B (software sin tramado: diff + histograma + LUT):** `23.13 ms/cuadro` → satura 1 núcleo → **`10.0 W`**.
  - **Cota inferior C puro — solo `lut[c]` (bucle C de NumPy):** `13.23 ms/cuadro` → **`7.938 W`**.
  - **Cota inferior C puro — solo `c.copy()` (`memcpy` C puro, cero cálculo):** `1.03 ms/cuadro` → **`0.618 W`** (ya supera el techo DRRS+PSR de `0.468 W`).
  - **Pipeline C (submuestreo `16×16` cada 2 cuadros + LUT de 256 entradas en hardware):** `0.0687 ms/cuadro` → **`0.0412 W`** (192× menos cómputo que `lut[c]`).

### Resumen de los otros siete candidatos (`S2`–`S8`)

- **`S2` `[MEDIDO]` — Trampa del pixel pico y techo blanco (`1.2923 W` en `juego`, `+0.6588 W` en `video`):** en `juego`, el HUD ocupa 38,943 pixeles (3.71 % de la pantalla), de los cuales solo **6,777 pixeles (`0.646 %`)** alcanzan `≥ 220`. Exigir cero recorte (`p100`) deja el ahorro de luz de fondo en **`0.000 W`** durante los 10 s (incluso dentro de la cueva, donde el mundo cae al 40 % de amplitud). Pasar a `p99` desbloquea **`1.2923 W`** (`49.3 %` de la luz de fondo, `b_min = 0.0782`) manteniendo solo **`0.41 %`** de pixeles con `|ΔL*| > 2` (`error_L_p99 = 1.635`). En `video`, el `destello` sobre `video_oscuro` limita `p100` a `0.3181 W`, mientras `p99` sube a **`0.9769 W`** (3.07× más, `0.20 % > 2 L*`). En `texto` y `desplazamiento`, el fondo blanco (`89.0 %` y `84.0 % ≥ 240`) fuerza **`0.000 W`** de ahorro CABL incluso en `p98`.
- **`S3` `[SUPOSICIÓN]` — Brillo global de Windows (`90 %`), no linealidad y escala de la laptop (`1.164 W`):** bajar el control de brillo de Windows de `90 %` (~198 cd/m²) a `50 %` (~110 cd/m², cómodo en interiores tras adaptación ocular) ahorra **`1.164 W`** en los 4 escenarios con `0 W` de cómputo (`+8.44 min` en la batería degradada de `25.076 Wh` a `15 W` frente a `+1.34 min` de DRRS y `+3.23 min` de DRRS+PSR ideal). Incluso sin adaptación visual, `L* ∝ (Y/Yn)^(1/3)` permite bajar `b` un `2.56 %` (`0.067 W`) dentro de `1 JND` (`1 L*`) y `5.08 %` (`0.133 W`) dentro de `2 L*`. Si además el `90 %` de Windows siguiera una curva perceptual `s^2.2 = 0.793` en vez de lineal, `P_luz` base caería `0.311 W`. En `juego`, la GPU dedicada `NVIDIA GTX 1650` (`ficha-panel.json`) domina el consumo de la laptop (~45–65 W), reduciendo el impacto porcentual de la pantalla a ~2–3 % del equipo.
- **`S4` `[MEDIDO]` — Primarias reales del EDID (`CMN1541`) y valores máximos de hoja de familia (`0.6305 W` y `47.04 % > 2 L*`):** decodificando `cromaticidad_xy` del EDID (`R=[0.5693, 0.332]`, `G=[0.3281, 0.5811]`, `B=[0.1631, 0.1328]`, `W=[0.3135, 0.3291]`), el gamut del panel cubre solo **66.59 % de sRGB (47.17 % NTSC)** y sus pesos reales de luminancia son **`Y_EDID = 0.2368·R + 0.5890·G + 0.1742·B`** frente a sRGB `(0.2126, 0.7152, 0.0722)` — el azul pesa **2.413× más** en `Y`. Esto hace que el propio modelo base se desvíe `> 2 L*` en **`47.04 %` de los pixeles de `juego`** (`error_L_medio = 1.96 L*`, `p99 = 4.05 L*`) y hasta `14.85 L*` en elementos coloreados de `desplazamiento`. Además, `P_logica_max = 1.188 W` y `P_luz_max = 2.91 W` son valores *máximos* de la hoja de un panel hermano (`N156BGE-L41`); la actividad vertical real de pixeles (`mean((v[y+1]-v[y])²)/255²`) es solo **0.10 %–1.33 %** de un tablero de ajedrez 1×1.
- **`S5` `[MODELO]` — Techo real de `P = C·V²·f` en `CMN1541` (`0.198 W`) y PSR no confirmado (`0.468 W` máx. total):** el EDID real solo lista `60.003 Hz` y `40.005 Hz` con iguales `h_total = 1592` y `v_total = 800` (cambiando reloj de pixel `76.42 → 50.95 MHz`, sin descriptor de rango continuo ni VRR). Con `d = 0.5`, `P = C·V²·f` ahorra como máximo **`0.198 W`** (`4.82 %` del panel, `1.32 %` de la laptop de 15 W) — una brecha de `0.386 W` respecto a un panel LTPO de 1 Hz — y **`0.000 W`** en `juego` (forzar 40 Hz perdería ~190 cuadros distintos). Sin confirmación de PSR (`panel_admite_PSR = null`), el enlace ahorra `0.000 W` (vs `0.270 W` si existiera). Como dato crudo `[MEDIDO]` (interpretación `[SUPOSICIÓN]`): el Registro Intel ya contiene `PowerDpstAggressivenessLevel = 0`, `Dpst6_3ApplyExtraDimming = 0`, `Psr2DrrsEnable = 1` y el equipo estaba enchufado.
- **`S6` `[MEDIDO]` — Histéresis real de PSR (`k = 4`), cursor de 36 pixeles, grano y cadencia 24→40 Hz (`0.162 W` y `+41.4 %` judder):** aunque `video` tiene `360/600` (60 %) cuadros repetidos, la racha máxima de cuadros idénticos es solo **2 cuadros** (pulldown 3:2), por lo que PSR con histéresis `k ≥ 3` duerme **`0` cuadros (`0.000 W`)** en lugar de `0.162 W` ingenuos; además, el grano de película altera `70.45 %` de la pantalla (`93.9 %` del área activa) en cada cuadro de 24 fps, frustrando actualizaciones parciales. En `texto`, el cursor de **36 pixeles (`0.0034 %`)** despierta PSR **19 veces** en 10 s (`0.261 → 0.234 W` con `k = 4`, `0.216 W` con `k = 6`). Bajar `video` de 60 Hz a 40 Hz no pierde cuadros (`240/240`), pero empeora la desviación estándar de duración por cuadro de `8.33 ms` (cadencia 3:2) a `11.79 ms` (cadencia 2:2:1, **`+41.43 %` más judder**).
- **`S7` `[MODELO]` — Punto ciego de los 6 bits nativos del `CMN1541` (`64` niveles):** el modelo base evalúa 8 bits continuos; al cuantizar a 6 bits sin tramado, el propio driver normal tiene hasta `0.883 L*` de error (`media 0.329 L*` en `juego`). Paradójicamente, atenuar la luz de fondo y expandir los pixeles hacia `0..255` en escenas oscuras aprovecha los 64 niveles nativos (de 35→63 en `video` oscuro y de 20→63 en la cueva de `juego`), **reduciendo el error de cuantización de 6 bits en `37.4 %` y `61.2 %`** (y hasta `82.5 %` con Bayer 4×4 en promedio espacial 2×2). En contrapartida, bajar a 40 Hz desplaza el tramado temporal FRC de 4 cuadros de `15 Hz` a **`10 Hz`** (zona de máxima sensibilidad humana al parpadeo).
- **`S8` `[MODELO]` — Sangrado de negro (`1/CR = 1/500`) y paradoja de la métrica de `modelo-base.md`:** el negro puro del driver normal emite `L* = 1.807` (gris lavado). En `video` oscuro (`25.54 %` de franjas negras, `factor_b = 0.29`), atenuar la luz de fondo profundiza el negro a `L* = 0.524` (contraste dinámico real **`1724:1`**, y **`4167:1`** en la cueva de `juego`), pero `modelo-base.md` penaliza esa mejora física con `1.28–1.59 L*`, multiplicando `error_L_medio` por **10×** (`0.076 → 0.769`) salvo que se levantara artificialmente `v = 0` a `v' = 23..37` para imitar el gris lavado.

---

## 3. Mejor driver hipotético (`simulador/driver.py`)

### 3.1 Arquitectura diseñada a la luz de las sorpresas (`S1`–`S8`)

1. **Control ultraligero + LUT y PWM en hardware (contra `S1`):** solo actúa en `Present()` cuando el cuadro cambia; estima el percentil `p99` cada 2 cuadros distintos sobre una submuestra espacial `16×16` (`4,128` pixeles = `0.39 %` de la pantalla) y delega la tabla LUT de 256 entradas y el brillo PWM al motor de salida Intel UHD 630. Se contabiliza honestamente en `computo_J` el tiempo real de CPU medido en Python en este i5-9300H (`0.02–1.18 J` en 10 s; en controlador nativo C sería `< 0.05 J`).
2. **Atenuación adaptativa de luz de fondo con percentil `p99`, suavizado temporal asimétrico y negro físico preservado (contra `S2` y `S8`):** evita la trampa del 0.65 % de HUD brillante y del destello en `video`, mantiene `b = 0.90` exacto en páginas blancas (`0.000 L*` de error en `texto`/`desplazamiento`), sube inmediatamente en cortes fuertes (`> 20 %`) y baja suavemente (`α = 0.25`) para evitar bombeo de brillo, conservando `v' = 0` (negros más profundos).
3. **DRRS selectivo `60 ↔ 40 Hz` con cola VSync (contra `S5`, `S6`, `S7`):** baja a 40 Hz tras `≥ 0.20 s` de reposo (y permanece a 40 Hz ante parpadeos lentos como el cursor cada 0.53 s), vuelve a 60 Hz de inmediato ante movimiento rápido (`≤ 0.10 s` entre cambios o cola pendiente) y mantiene **60 Hz en `video`** para evitar `+41.4 %` de judder y FRC de 10 Hz. La cola VSync garantiza **0 cuadros distintos perdidos** en los 4 escenarios.
4. **PSR1 condicional con histéresis realista `k = 4` vblanks (contra `S5` y `S6`):** solo duerme el enlace tras 4 barridos idénticos consecutivos. Como `panel_admite_PSR = null` en `constantes.json`, se reportan abajo tanto el caso con PSR condicional como la ablación **sin PSR**.

### 3.2 Resultados por escenario (calidad medida sobre 100 % de cuadros y 100 % de pixeles)

Evaluación completa de calidad: **600 cuadros × 1,049,088 pixeles = 629,452,800 pixeles/escenario** (sin muestreo). Energía y potencia `[MODELO]`; tiempos de control CPU y cuadros `[MEDIDO]`:

| Escenario | Normal (J) | Hipotético (J) | Ahorro (%) | `mWh/min` (N → H) | `luz_J` | `logica_J` | `enlace_J` | `computo_J` | Hz medio | Cuadros enviados | Distintos mostrados / perdidos | Retraso máx. | `err_L` med / p99 / máx | `% px > 2 L*` |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---|---:|
| **`texto`** | 41.07 | **36.99** | **+9.95 %** | 68.45 → 61.64 | 26.19 | 9.94 | 0.83 | 0.02 | 40.5 | 80 | 20 / **0** | 16.67 ms | 0.000 / 0.000 / 0.000 | **0.00 %** |
| **`desplazamiento`** | 41.07 | **38.70** | **+5.76 %** | 68.45 → 64.51 | 26.19 | 10.81 | 1.42 | 0.28 | 49.3 | 248 | 236 / **0** | 16.67 ms | 0.000 / 0.000 / 0.000 | **0.00 %** |
| **`video`** | 41.07 | **32.15** | **+21.72 %** | 68.45 → 53.58 | 16.83 | 11.88 | 3.00 | 0.44 | 60.0 | 600 | 240 / **0** | 0.00 ms | 0.420 / 1.315 / 38.277 | **0.17 %** |
| **`juego`** | 41.07 | **29.05** | **+29.26 %** | 68.45 → 48.42 | 12.99 | 11.88 | 3.00 | 1.18 | 60.0 | 600 | 590 / **0** | 0.00 ms | 0.365 / 1.675 / 65.268 | **0.63 %** |

*(Nota sobre `error_L_max`: los picos de `38.28 L*` en `video` y `65.27 L*` en `juego` corresponden exclusivamente al núcleo brillante del `destello` y al `0.63 %` del HUD brillante recortado por `p99`; el 99.83 % y 99.37 % restante de todos los pixeles queda por debajo de `2 L*`, y el `error_L_medio` de `video` incluye ~0.3 L* de penalización artificial por oscurecer las franjas negras de `S8`.)*

### 3.3 Ablaciones clave del mismo driver (`[MODELO]` + `[MEDIDO]`)

| Variante del driver | `texto` | `desplazamiento` | `video` | `juego` | Lectura principal |
|---|---:|---:|---:|---:|---|
| **Principal (HW LUT + PSR `k=4`)** | 36.99 J (**+9.95 %**) | 38.70 J (**+5.76 %**) | 32.15 J (**+21.72 %**) | 29.05 J (**+29.26 %**) | Ahorra en los 4 escenarios con 0 cuadros perdidos y `< 0.65 % > 2 L*` |
| **Sin PSR (`panel_admite_PSR = false`)** | 39.16 J (**+4.66 %**) | 40.27 J (**+1.94 %**) | 32.14 J (**+21.75 %**) | 29.01 J (**+29.37 %**) | Sin PSR, `texto`/`desplazamiento` caen a menos de la mitad; `video`/`juego` no cambian |
| **LUT ejecutada en CPU (`--sw-cpu`)** | 36.99 J (+9.92 %, sin CABL) | 38.68 J (+5.81 %, sin CABL) | **63.68 J (-55.05 %)** | **106.75 J (-159.92 %)** | Demostración directa de **`S1`**: `computo_J` = `31.97 J` (`video`) y `78.88 J` (`juego`) invierte el ahorro en sobrecosto masivo |
| **Permitiendo 40 Hz en `video`** | — | — | 30.20 J (**+26.46 %**) | — | Suma `+4.74 pp` (`+1.95 J`), `40.1 Hz`, 0 perdidos, pero añade **`+41.4 %` de judder** y FRC a 10 Hz |

---

## 4. Evaluación de `herramientas/formula.py` (`F_{2c+1,c}` y Toroide C-4)

- **Veredicto:** `usada = false`, `aporta = "no"` (`python simulador/candidatos.py --solo formula`).
- **Números `[MEDIDO]`:**
  - La reversibilidad exacta se verificó con **`0` errores** sobre las 65,536 palabras de 16 bits.
  - **Como generador de tramado de 6 bits (`video` cuadro 120):** frente a una matriz ordenada de Bayer 4×4 (`40.4 ms/cuadro`, `err_L_2x2_med = 0.1655`, `p99 = 0.7688`), `F_familia` tarda `71.0 ms` (`1.76×` más lento) con **`2.12×` peor error** (`0.3503`), y `toroide_C4` tarda **`167.0 ms/cuadro` (`4.13×` más lento)** con **`1.41×` peor error espacial 2×2** (`0.2326`, `p99 = 0.9705`), porque el ruido blanco biyectivo agrupa energía en bajas frecuencias espaciales en lugar de cancelarla localmente como Bayer.
  - **Como huella para detección de cambios (misma submuestra `1/64`):** `toroide_C4` tarda **`0.7860 ms`** frente a **`0.0063 ms`** de `np.array_equal` (**`125×` más lento**), empeorando `P_computo` sin aportar ninguna ventaja.

---

## 5. Límites y análisis de sensibilidad (factor ×2 en constantes de «suposición» o «familia»)

Probado con `python simulador/candidatos.py --solo limites` (`[MODELO]`):

| Perturbación (factor ×0.5 o ×2.0) | `P_base` (W) | `%` luz en base | DRRS máx. (W) | PSR ideal (W) | CABL `juego` (W) | Umbral CPU alg. (% núcleo) | ¿Qué cambia / qué se sostiene? |
|---|---:|---:|---:|---:|---:|---:|---|
| Nominal | 4.107 | 63.8 % | 0.198 | 0.270 | 1.292 | 4.68 % | Punto de partida |
| `P_luz_max ×0.5` (`familia`) | 2.797 | 46.8 % | 0.198 | 0.270 | 0.646 | 4.68 % | Ahorro absoluto en `video`/`juego` cae a la mitad, pero **sigue superando DRRS+PSR** |
| `P_luz_max ×2.0` (`familia`) | 6.726 | 77.9 % | 0.198 | 0.270 | 2.584 | 4.68 % | Refuerza aún más el dominio de la luz de fondo |
| `P_logica_max ×2.0` (`familia`) | 5.295 | 49.5 % | 0.396 | 0.270 | 1.292 | 6.66 % | DRRS se duplica a 0.40 W, pero sigue < 1/3 de CABL y lejos de `P_computo` SW |
| `fraccion_dinamica_logica ×2.0` (`=1.0`, `suposicion`) | 4.107 | 63.8 % | 0.396 | 0.270 | 1.292 | 6.66 % | Mismo efecto que duplicar `P_logica_max` en DRRS |
| `fraccion_dinamica_logica ×0.5` (`=0.25`, `suposicion`) | 4.107 | 63.8 % | 0.099 | 0.270 | 1.292 | 3.69 % | DRRS cae a 0.10 W (2.4 % de la pantalla) |
| `P_enlace_activo ×2.0` (`suposicion`) | 4.407 | 59.4 % | 0.198 | 0.570 | 1.292 | 7.68 % | Si PSR existe, `texto` gana más (~14 %); si no existe (`null`), sigue en 0 W |
| `P_nucleo_ocupado ×0.5` (`=5 W`, `suposicion`) | 4.107 | 63.8 % | 0.198 | 0.270 | 1.292 | 9.36 % | **S1 se sostiene:** `lut[c]` en CPU aún quema ~4.0 W y SW completo ~5.0 W (> toda la pantalla) |
| `P_nucleo_ocupado ×2.0` (`=20 W`, `suposicion`) | 4.107 | 63.8 % | 0.198 | 0.270 | 1.292 | 2.34 % | S1 se vuelve el doble de severo |

**Qué partes NO se sostendrían ante un error de factor ×2 o una incógnita del panel real `[SUPOSICIÓN]`:**
1. **Ahorro en `texto` y `desplazamiento` si `panel_admite_PSR = false`:** cae de `9.95 %` a **`4.66 %`** en `texto` y de `5.76 %` a **`1.94 %`** en `desplazamiento` (en `video` y `juego` no cambia).
2. **Métrica `% pixeles con error > 2 L*` en `video` si `contraste` fuera ×0.5 (`CR = 250:1`):** el negro normal subiría de `L* = 1.81` a **`L* = 3.61`**; al atenuar la luz de fondo un 70 % en `video_oscuro`, el 25.5 % de franjas negras cruzaría `|ΔL*| = 2.53 > 2`, disparando falsamente la métrica de error por encima del 25 % precisamente por ofrecer negros más profundos (`S8`).
3. **Magnitud absoluta en watts/minutos:** al depender de `P_luz_max`/`P_logica_max` de un panel hermano (`N156BGE-L41`, valores máximos), de la linealidad del `90 %` de Windows y de `P_laptop_uso_ligero = 15 W`, los watts absolutos tienen incertidumbre de ±30–50 % hasta medirse en el hardware real; **en cambio, las conclusiones estructurales (`S1`, `S2`, el colapso de PSR en `video` de `S6` y la asimetría entre escenarios) sobreviven a un factor ×2 en cualquier constante.**
4. **Variabilidad de cronometraje en CPU:** `computo_J` y los `ms/cuadro` de `S1` y `formula` se miden en tiempo real en este i5-9300H (variación típica esperada ±10 % entre corridas por frecuencia turbo de CPU), mientras que `luz_J`, `logica_J`, `enlace_J`, `hz_medio`, `cuadros_enviados`, `calidad`, `S2`–`S8` y `limites` son deterministas bit a bit.

---

## 6. Reproducción completa

- **Regenerar todos los números:** `python simulador/correr.py` (tarda ~5.6 min en un solo proceso, < 150 MB RAM; con `--escribir-json` reescribe [resultado.json](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/resultado.json)).
- **Comandos individuales de cada candidato:** `python simulador/candidatos.py --solo S1` … `S8`, `--solo formula`, `--solo limites`.
- **Simulador del driver independiente:** `python simulador/driver.py` (opciones `--sin-psr`, `--video-40hz`, `--sw-cpu`).
- **Archivos entregados:** [HIPOTESIS-SELLADAS.md](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/HIPOTESIS-SELLADAS.md), [HIPOTESIS-SELLADAS.md.sha256](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/HIPOTESIS-SELLADAS.md.sha256), [SORPRESA.md](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/SORPRESA.md), [resultado.json](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/resultado.json), [RESULTADO.md](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/RESULTADO.md) y `simulador/` ([correr.py](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/simulador/correr.py), [comun.py](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/simulador/comun.py), [candidatos.py](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/simulador/candidatos.py), [driver.py](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/simulador/driver.py), [explorar_grabacion.py](file:///D:/antigravity-trabajo/apuesta-pantalla/G-SORPRESA/simulador/explorar_grabacion.py)).
