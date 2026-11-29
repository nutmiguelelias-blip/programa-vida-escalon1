# Hipótesis selladas — Caja G-SORPRESA

Selladas **antes** de ejecutar cualquier script, cálculo numérico o medición sobre la grabación, en cumplimiento estricto de `PACTO.md` y la regla R7 de `encargo.txt`. No se modificarán después de sellar su huella SHA-256.

---

## Hipótesis previas sobre la línea base y la estructura del problema

1. **H-BASE (Orden de magnitud y reparto de potencia del driver normal):**
   A partir de `constantes.json` y `modelo-base.md`, la potencia total del panel en el driver normal (60 Hz, brillo 0.90, enlace activo) será del orden de ~4.1 W (~41 J en 10 s), dominada en casi dos tercios (~64 %) por la luz de fondo (`P_luz`), seguida de la lógica (~29 %, `P_logica`) y el enlace eDP (~7 %, `P_enlace`).

---

## Hipótesis sobre los candidatos a «sorpresa» (lo que nadie pidió)

2. **H1 — El «impuesto de cómputo» (`P_computo`) de un driver por software puede superar todo lo que ahorra el panel:**
   - La pregunta asume implícitamente que mejorar el driver es energéticamente gratis, pero `constantes.json` fija `P_nucleo_ocupado = 10.0 W`.
   - Predicción falsable: el ahorro máximo puramente algorítmico (DRRS 60→40 Hz + PSR) será inferior a 0.50 W (~0.47 W). Por tanto, cualquier implementación en CPU que consuma más de ~5 % de un núcleo (o ~10–15 % incluso combinada con atenuación de luz de fondo) producirá un **aumento neto de consumo eléctrico** respecto al driver normal. Mediremos el tiempo real de CPU por cuadro en este i5-9300H (algoritmo por pixel completo frente a submuestreo + LUT/descarga a hardware) y calcularemos el umbral exacto de rentabilidad en ms/cuadro y % de núcleo.

3. **H2 — El techo minúsculo de `P = C·V²·f` en este panel real (CMN1541) y la dominancia absoluta de la luz de fondo (más hardware ya presente pero inactivo):**
   - El EDID real de `CMN1541` solo declara dos modos fijos: 60.003 Hz y 40.005 Hz (sin rango continuo ni VRR), y no confirma soporte PSR (`panel_admite_PSR = null`).
   - Predicción falsable: bajar de 60 a 40 Hz (`P = C·V²·f` con `d = 0.5`) ahorra como máximo ~0.20 W (< 5 % de la pantalla y ~1.3 % de la laptop de 15 W) en escenarios que toleren 40 Hz, y exactamente 0 W en `juego` (60 cuadros distintos por segundo). Sin PSR confirmado, «no redibujar lo que no cambió» ahorra 0 W en `P_enlace`; incluso suponiendo PSR, ahorra ≤ 0.27 W. En cambio, la luz de fondo representa ~64 % del consumo de la pantalla. Además, el Registro crudo de Intel (`PowerDpstAggressivenessLevel = 0`, `Psr2DrrsEnable = 1`) y el estado enchufado sugieren (como suposición a comprobar en el equipo real) que parte de la optimización de hardware ya existe en la GPU Intel UHD 630 pero podría estar desactivada.

4. **H3 — La trampa del pixel pico (HUD en la cueva de `juego`, destello en `video`) y el techo blanco en `texto`/`desplazamiento`:**
   - En `texto` y `desplazamiento` (páginas blancas cerca de 255), bajar la luz de fondo sin recortar pixeles es prácticamente imposible manteniendo el `L*` del driver normal.
   - En `video` (0–5 s oscuros) y `juego` (cueva en 4–7 s con factor de luz 102/256), la escena permitiría recortar fuertemente la luz de fondo, pero el código de `grabacion.py` superpone elementos brillantes minoritarios (`hud` fijo en `juego`, `destello` en `video`).
   - Predicción falsable: un algoritmo conservador basado en el máximo del cuadro (`p100`, cero recorte) perderá casi todo el ahorro de luz de fondo en la cueva de `juego` y una fracción sustancial en `video` oscuro; usar un percentil alto controlado (ej. p98–p99.5) desbloqueará ahorros importantes (esperamos > 0.5 W en ventanas oscuras) manteniendo < 2 % de pixeles con error > 2 L* o mostrando exactamente el compromiso entre watts ahorrados y pixeles recortados.

5. **H4 — Punto ciego de los 6 bits nativos del panel (`CMN1541`): error de cuantización omitido, conflicto FRC vs 40 Hz/PSR y ganancia paradójica de tonos al atenuar la luz de fondo:**
   - `ficha-panel.json` confirma 6 bits por color nativos (64 niveles), mientras `modelo-base.md` evalúa `L(v, b)` en 8 bits sin cuantización.
   - Predicción falsable: (a) cuantizar a 6 bits sin tramado introduce un error de L* medible en la propia línea base física; (b) en escenas oscuras (`video` oscuro, cueva de `juego`), atenuar la luz de fondo y expandir los pixeles hacia 0..255 utiliza más niveles nativos de los 6 bits y **reduce** el error de cuantización de 6 bits; (c) el tramado temporal (FRC) entra en tensión con bajar a 40 Hz (parpadeo a 10 Hz en ciclos de 4 cuadros) y con PSR (si el enlace duerme, la lógica interna del panel sigue requiriendo refresco/FRC).

6. **H5 — Sangrado de negro (`1/CR` con `CR = 500:1`) y la paradoja de la métrica de `modelo-base.md`:**
   - Con `CR = 500`, el negro del driver normal tiene `L* ≈ 1.81` y en `video` el 25 % de la pantalla son franjas negras (`0,0,0`).
   - Predicción falsable: atenuar la luz de fondo en escenas oscuras reduce el sangrado de negro y **mejora el contraste real** (contraste dinámico > 1000:1), pero `modelo-base.md` penaliza ese negro más profundo como error de L* (hasta ~1.3–1.8 L* frente a la referencia lavada). Asimismo, compensar pixeles con la inversión exacta que incluye `1/CR` diferirá de la compensación gamma ingenua `v·(b/b')^(1/gamma)` en las sombras.

7. **H6 — Realidad del pixelaje, histéresis de PSR y cadencia 24→40 Hz en la grabación:**
   - En `texto`, el cursor de 36 pixeles (0.0034 % de la pantalla) parpadea cada 32 cuadros (~19 veces en 10 s); en `video` (24 fps), aunque el 60 % de los cuadros a 60 Hz son duplicados, el grano de película altera casi toda el área activa en cada cuadro nuevo (cada 41.7 ms), lo que impide entrar en PSR continuo si la histéresis de entrada es ≥ 3–4 cuadros quietos; además, pasar `video` de 60 Hz a 40 Hz mantiene todos los cuadros pero empeora la regularidad temporal (cadencia 2:2:1 frente a 3:2) y el EDID cambia reloj de pixel (76.42→50.95 MHz) con igual `h_total`/`v_total`, sin declarar VRR ni cambio sin parpadeo.
   - Predicción falsable: al incorporar histéresis realista de PSR (y la posibilidad de ausencia de PSR), el ahorro en `P_enlace` cae a ~0 W en `video` y se reduce en `texto`/`desplazamiento`.

8. **H7 — Cromaticidad real del EDID frente a sRGB, supuestos de brillo/hoja de familia y escala de la laptop completa:**
   - Las primarias del EDID del CMN1541 (`R=[0.5693, 0.3320]`, `G=[0.3281, 0.5811]`, `B=[0.1631, 0.1328]`) cubren un gamut mucho menor que sRGB y alteran los pesos reales de luminancia `(Y_R, Y_G, Y_B)` frente a `(0.2126, 0.7152, 0.0722)`.
   - Además, `P_luz_max` y `P_logica_max` son valores *máximos* de una hoja de un panel hermano (`N156BGE-L41`), la relación entre el 90 % de Windows y la potencia LED es una suposición no lineal en muchos equipos, y en la laptop completa (`15 W` en uso ligero, más GPU dedicada GTX 1650 en `juego`, con batería degradada de `25.076 Wh`), los ahorros algorítmicos puros cambian la autonomía en menos de ~4 % (~3–4 min), mientras que bajar el brillo de Windows o aprovechar la adaptación perceptual pesa mucho más.

---

## Hipótesis sobre `herramientas/formula.py` (`F_{2c+1,c}` y Toroide C-4)

9. **H8 — Utilidad de `formula.py` en este problema:**
   - Predicción falsable: `F_{2c+1,c}` y el Toroide C-4 son permutaciones biyectivas de mezcla de bits; **no aportarán ahorro energético ni ventaja de calidad/velocidad** en este driver de pantalla frente a una matriz ordenada de Bayer (para tramado de 6 bits) ni frente a comparación directa/submuestreo (para detección de cuadros iguales). Esperamos medir un costo de CPU claramente mayor (empeorando `P_computo`) sin mejora en error de `L*` ni en energía. Si los datos muestran alguna ventaja inesperada, se reportará honestamente.

---

## Hipótesis sobre el diseño del driver hipotético

10. **H9 — Arquitectura del mejor driver hipotético a la luz de la sorpresa:**
    - Para no destruir el ahorro con `P_computo`, el driver debe hacer el análisis de cuadro de forma ultraligera (submuestreo espacial para estadísticas de luminancia y detección rápida de cambios) y delegar la transformación de pixeles a una tabla LUT de 256 entradas (en hardware de salida del controlador Intel UHD 630, reportando también cuánto costaría si se ejecutara por software en CPU).
    - Combinará: (1) atenuación adaptativa de luz de fondo con percentil alto y suavizado temporal + compensación de curva gamma en LUT (respetando calidad `L*`); (2) cambio de frecuencia 60→40 Hz solo cuando no se pierdan cuadros distintos ni se degrade la cadencia inaceptablemente (evaluando explícitamente el efecto en cada escenario); (3) PSR condicional (reportando tanto el escenario con PSR si el panel lo admitiera como el caso sin PSR); y (4) análisis explícito del tramado de 6 bits.
