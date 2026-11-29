# Veredicto — ¿Se puede mejorar una pantalla con un «driver» mejor?

**Fecha de cierre:** 2026-11-28
**Actualización del 2026-11-29:** la ficha del panel, que primero se publicó como extracto, ahora va completa (sección 3). Ningún resultado cambió.
**Orquestador y auditor:** Claude (Anthropic, sesiones de Claude Code) · **Solicitante:** Miguel Elías Flores (Instituto ODM)
**Hipótesis positiva:** Claude Mythos 5.2 · **Sorpresa, a ciegas:** Gemini 4 Neon XHigh (Antigravity) · **Juez y constructor:** GPT-6 Astra en modo ultra (Codex)
**Marco científico:** Programa **V.I.D.A. — Escalón 1** (postura sellada con SHA-256 antes de medir, una caja que trabaja a ciegas, un juez que recalcula y una auditoría que vuelve a calcular).
**Regla de honestidad:** nada se maquilla, y cada cifra dice de dónde sale: `MEDIDO` (contado en la grabación sintética, que es una película hecha por programa), `LEÍDO` (leído de la laptop sin cambiar nada), `MODELO` (sale de las fórmulas y de las constantes) o `SUPOSICIÓN` (un valor que nadie midió).

> **Antes de leer.** Aquí no hay ningún controlador («driver») de verdad: no se instaló, firmó ni cargó nada, y no se cambió ningún ajuste de la laptop. Lo que hay es un **simulador**: un programa que recibe una película sintética y calcula, con un modelo en papel, cuánta energía gastaría la pantalla con un driver normal y con uno hipotético. **Ningún watt de este documento se midió en una pantalla real.**

---

## 1. El resultado en cinco líneas

- **El juez falló «depende; las dos posturas tuvieron razón en parte».**
- **En el modelo sí hay mejora, y es pequeña:** el driver hipotético ahorra en promedio **12,7 %** de la energía de la pantalla, unos **0,52 W** de 4,11 W. `MODELO`
- **Depende de lo que haya en pantalla:** texto quieto 4,7 %, desplazamiento 0 %, video 20,2 %, juego 26,1 %. `MODELO`
- **La sorpresa cambia la respuesta:** si las cuentas pixel por pixel las hace el procesador, cuestan mucho más de lo que ahorran (unos 7,8 W contra 0,52 W, con el programa que se probó). Solo conviene si las hace el circuito de video. `MODELO`, con tiempos `MEDIDO` y 10 W por núcleo de `SUPOSICIÓN`
- **La fórmula F no aporta nada aquí:** como patrón de tramado perdió las 20 comparaciones contra el método clásico `MEDIDO`, y en el modelo no ahorra energía `MODELO`.

Una comparación que pone el número en su lugar: **bajar el brillo a mano de 90 a 50 ahorra 1,16 W en el mismo modelo**, 2,2 veces lo que ahorra todo el driver. Cambia cómo se ve la pantalla, pero no cuesta nada. `SUPOSICIÓN` (que la luz sea proporcional a la potencia)

| Palabra | Qué es | En la vida diaria |
| :--- | :--- | :--- |
| Driver (controlador) | El programa que le dice a la pantalla qué mostrar y cuándo | El director de una orquesta |
| Luz de fondo | La lámpara que está detrás de la pantalla. En el modelo gasta el 63,8 % de la energía de la pantalla | El foco de una lámpara de escritorio |
| Atenuar y compensar | Bajar esa lámpara y aclarar la imagen para que se vea casi igual | Bajar el foco y abrir más la cortina |
| Hz | Veces por segundo que la pantalla se redibuja | Pasar las hojas de un cuaderno de animación |
| Auto-refresco (PSR) | La pantalla recuerda la imagen y el cable de video descansa | No repetir en voz alta lo que ya está en el pizarrón |
| Tramado | Mezclar puntitos para fingir tonos que la pantalla no tiene | Puntillismo: de lejos se ve un color intermedio |
| L\* | Escala de claridad como la percibe el ojo. Una unidad es, más o menos, lo mínimo que se nota | Dos tonos de pintura casi iguales |

---

## 2. La apuesta y el protocolo

El pedido del solicitante, con la ortografía corregida:

> «en una sesión paralela a esto aplica la mejora logarítmica y algorítmica de las variables [electricidad y todas sus constantes] [energía] [pixelaje] [frecuencia de renderizado] [crea una mejora hipotética de mi pantalla construyendo el driver]. hipótesis positiva [tú mythos], sorpresa [gemini neon xhigh], juez y reconstructor constructor de la herramienta de hardware en vivo: Astra 6.2 ultra.»

La pregunta que se juzgó: ¿se puede mejorar la pantalla de esta laptop con un driver mejor, usando ideas «logarítmicas» (el ojo percibe el brillo en una escala parecida a la logarítmica, así que se puede atenuar la luz de fondo y compensar en los pixeles) e ideas «algorítmicas» (no redibujar lo que no cambió, bajar los Hz cuando la imagen está quieta, tramado para ganar tonos)?

| Quién | Papel |
| :--- | :--- |
| Miguel Elías Flores | Pidió la apuesta, fijó las cuatro variables y repartió los papeles |
| Claude Mythos 5.2 (caja `M-POSITIVA`) | Hipótesis positiva. Selló 11 afirmaciones con número (P1 a P11) antes de generar la grabación y de medir; después hizo su simulador. No es una caja ciega |
| Gemini 4 Neon XHigh (caja `G-SORPRESA`) | La sorpresa. Sin ver la postura positiva, buscó la variable escondida o el supuesto falso que cambia la respuesta |
| GPT-6 Astra, razonamiento «ultra» (caja `JUEZ`) | Recibió las dos cajas, recalculó cada afirmación con programas propios, falló y construyó la herramienta. Una sola corrida de 34 minutos |
| Claude (auditoría) | Volvió a correr la herramienta del juez sobre una copia y recalculó sus números con un programa escrito aparte |

**El juez no fue el nombrado.** Se pidió «Astra 6.2 ultra». La cuenta rechazó `gpt-6.2-astra` a los 15 segundos, sin que llegara a trabajar, y se usó `gpt-6-astra`, el más cercano que respondió. Está anotado en [`pantalla/orquestador/registro.txt`](pantalla/orquestador/registro.txt).

```mermaid
flowchart LR
    P["Pedido y límites:<br/>todo es hipotético"] --> S["Postura positiva<br/>sellada con SHA-256"]
    S --> M["Entrada común:<br/>ficha, constantes,<br/>modelo y grabación"]
    M --> A["Caja positiva<br/>(Claude)"]
    M --> B["Caja sorpresa<br/>(Gemini, a ciegas)"]
    A --> J["Juez (Codex):<br/>recalcula y falla"]
    B --> J
    J --> H["Herramienta:<br/>un simulador"]
    H --> V["Auditoría: se vuelve<br/>a calcular todo"]
    V --> Z["Sobres .zip<br/>con huella"]
```

Límites que se fijaron antes de empezar: todo corre como un programa normal, sin permisos especiales; no se cambia nada del Registro, el EDID, la resolución, la frecuencia, los planes de energía ni el brillo (la ficha del panel se armó leyéndolos, sin escribir nada); no se captura la pantalla ni se abren ventanas; y los dos agentes externos, la sorpresa y el juez, corren uno después del otro. Hasta donde muestran los registros y el código, se cumplieron. Hubo dos excepciones a la regla de ejecutar solo Python, las dos declaradas por quien las hizo: la caja positiva compiló un programa en C para medir tiempos, y el juez usó dos órdenes de la consola para leer su encargo (sección 6).

---

## 3. Cadena de custodia

| Qué se selló antes de medir | Huella SHA-256 | Hora |
| :--- | :--- | :--- |
| Postura positiva ([`PREDICCION-SELLADA.md`](pantalla/lado-claude/PREDICCION-SELLADA.md)) | `dc652e4ce0b9c634d75bc7fef2e1dbfcc1a1ab0d2a6e1b03b85852c8b211f2b9` | 18:56:57, antes de generar la grabación |
| Hipótesis de la caja sorpresa ([`HIPOTESIS-SELLADAS.md`](pantalla/sorpresa/HIPOTESIS-SELLADAS.md)) | `c50af207cb67229a87f6b1a7c6b896bfa383c085633bcc2e891deda341150521` | 19:09:52, antes de calcular |
| Hipótesis del juez ([`HIPOTESIS-SELLADAS.md`](pantalla/juez/HIPOTESIS-SELLADAS.md)) | `c68528f6a183de5d3b9464d498f93f32c35b853be19d70915605f1850bd77080` | 19:57:36, antes de auditar |

| Sobre | Huella SHA-256 | Archivos |
| :--- | :--- | ---: |
| `sobre-M-POSITIVA-20261128-1956.zip` | `7c29839a1683fa7ec9fb7f1879a4e41a94ef6d7cd93de291ad7476c414a4789b` | 22 |
| `sobre-G-SORPRESA-20261128-1956.zip` | `4f8f6e897f2d01afb89690e097862410aae8a20bbc31b9dc4ddcfca42e0d6a2b` | 27 |
| `sobre-JUEZ-20261128-2040.zip` | `f450fcdc319afd4714ce96b5a428fa79827e213af661fb1af01ad005c0205103` | 138 |

- **Lo que recibió cada caja no cambió.** Al terminar, los archivos de entrada conservaban su huella: 10 de 10 en la positiva, 10 de 10 en la sorpresa y 36 de 36 en el juez. Las tres recibieron el mismo material.
- **La postura que juzgó el juez es la sellada.** El archivo que recibió es idéntico, byte por byte, al que se selló.
- **Los sobres no están en el repo** (pesan 21,7 MB entre los tres). Sus huellas están en [`HUELLAS-sobres.txt`](HUELLAS-sobres.txt), con lo que el orquestador leyó de cada caja antes de sellarla.
- **La ficha del panel va completa desde el 29/11/2026.** En la primera publicación (28/11/2026) fue un extracto: se le habían quitado el modelo exacto de la laptop, las versiones de los controladores de video, una clave del Registro con dos valores y el estado de la batería en ese instante, porque describen el equipo personal del autor. Después el autor decidió publicarla entera. Ahora [`ficha-panel.json`](pantalla/juez/material/ficha-panel.json) es el mismo archivo que recibieron las tres cajas, y su huella, `64a96462141054786efb47f06ad44bbfd16ae67e7f376a94f99d13ac3ea77e54`, es la de los sellos. Con eso, en esta copia 35 de los 36 archivos que recibió el juez tienen la huella de su sello; el único que falta es un `.exe` que no se publica. Ningún resultado de la apuesta cambió.

---

## 4. La entrada común: de dónde sale cada número

**El panel.** `LEÍDO` Lo que reporta la laptop, leído sin cambiar nada: un panel `CMN1541` (Chi Mei Innolux) fabricado en 2021, de 1366×768, con 60 Hz y un segundo modo de 40 Hz, y **6 bits por color** (64 tonos por canal; los demás se fingen con tramado). El brillo de Windows estaba al 90 % y la batería llena daba 25,1 Wh. La laptop estaba enchufada, así que **no hay ninguna medida de su consumo real**. La «credencial» que el panel le entrega a la computadora (el EDID) no dice si admite auto-refresco. La ficha trae además un aviso del orquestador: el modelo de laptop que declaró el autor se vendía con paneles de 1920×1080, y el panel leído es de 1366×768 y de 2021, así que la pantalla pudo haber sido reemplazada. Es una interpretación, no un dato leído. El modelo de energía usa el panel que reportó la laptop al leerla.

**Las constantes.** Cada una dice de dónde sale ([`constantes.json`](pantalla/juez/material/constantes.json)):

| Constante | Valor | De dónde sale |
| :--- | :--- | :--- |
| Potencia máxima de la luz de fondo | 2,91 W | Hoja de datos de un panel hermano (N156BGE-L41), tomada de un resumen de búsqueda. No es esta pieza |
| Potencia máxima de la lógica del panel | 1,188 W | La misma hoja del panel hermano |
| Enlace de video, activo y dormido | 0,30 W y 0,03 W | `SUPOSICIÓN` |
| Parte de la lógica que depende de los Hz | La mitad | `SUPOSICIÓN` |
| Contraste | 500 a 1 | `SUPOSICIÓN` |
| Laptop completa en uso ligero | 15 W | `SUPOSICIÓN` |
| Un núcleo del procesador ocupado | 10 W | `SUPOSICIÓN` |

**El modelo.** `MODELO` Completo en [`modelo-base.md`](pantalla/juez/material/modelo-base.md). En corto:

```
P_pantalla = P_luz + P_logica + P_enlace  (+ P_computo, si las cuentas las hace el procesador)
P_luz      = 2,91 W · nivel de la luz de fondo
P_logica   = 1,188 W · (0,5 + 0,5 · Hz / 60)        la parte que sigue la regla P = C·V²·f
```

Con el driver normal del modelo (60 Hz fijos y la luz fija al 90 %) salen 2,619 W de luz, 1,188 W de lógica y 0,300 W de enlace: **4,11 W**, que son 41,07 J en 10 segundos. Es igual en los cuatro escenarios, porque ese driver no mira lo que hay en pantalla.

**La grabación sintética.** `MEDIDO` Cuatro escenas de 10 segundos a 60 cuadros por segundo, hechas por programa con una semilla fija. No es una captura de la pantalla de nadie: el texto es inventado y las imágenes son ruido suavizado.

![Seis cuadros de la grabación sintética: una página de texto, la misma página desplazada, el video en su mitad oscura y en su mitad clara, y el juego a plena luz y en su tramo oscuro](pantalla/capturas/escenarios.jpg)

| Escenario | Qué muestra | Cuadros distintos, de 600 | Pixeles que cambian de un cuadro al siguiente |
| :--- | :--- | ---: | ---: |
| Texto | Una página blanca con un cursor que parpadea | 20 | 0,00011 % |
| Desplazamiento | La misma página, moviéndose a ratos | 236 | 5,57 % |
| Video | Película a 24 cuadros por segundo con franjas negras; mitad oscura, mitad clara | 240 | 28,1 % |
| Juego | Toda la pantalla cambia; marcadores blancos pequeños y un tramo oscuro | 590 | 80,4 % |

---

## 5. Lo que sostuvo cada caja

**La postura positiva**, sellada antes de medir: *«Sí se puede mejorar, pero poco, y depende de lo que haya en pantalla.»* Predijo un ahorro promedio de 13 % (entre 7 y 20 %). Su simulador dio 16,0 % si el panel admite auto-refresco y 13,7 % si no. Ella misma reportó que 4 de sus 11 afirmaciones no se sostenían, antes de que el juez la revisara.

**La sorpresa**, que trabajó sin ver esa postura, puso en el centro una variable que la pregunta no traía: **el costo de hacer las cuentas**. Un driver que procesa cada pixel en el procesador gasta, en el modelo, varias veces lo que ahorra. Entregó ocho candidatos (S1 a S8); lo que el juez confirmó de cada uno está en la sección siguiente. La postura positiva había tocado ese costo en su afirmación P11, sin darle ese peso.

Las dos cajas coincidieron, cada una por su lado, en tres cosas: en el modelo, la luz de fondo pesa casi dos tercios de la energía de la pantalla; las ideas «logarítmicas» y las «algorítmicas» nunca ayudan en el mismo escenario (la luz ahorra en video y juego, los Hz ahorran en texto); y la fórmula F no aporta nada en este problema.

---

## 6. El fallo del juez

**«DEPENDE; ambas en parte.»** Depende, con sus palabras, de: *Soporte real de PSR y cambios de modo, estadísticas y LUT en hardware con costo incremental bajo, contenido, curva brillo-potencia, potencias reales y tolerancia de calidad/latencia. Comparación contra N ficticio a 60 Hz, no contra el Intel instalado.*

### Las 11 afirmaciones de la postura positiva: se sostienen 7

| # | Lo que se selló | Lo que calculó el juez | Vale |
| :--- | :--- | :--- | :---: |
| P1 | Ahorro promedio de 13 % (entre 7 y 20 %) | 16,0 %, con auto-refresco, como lo definió la postura | 1 |
| P2 | Por escenario: texto 4 a 12 %, desplazamiento 2 a 9 %, video 12 a 35 %, juego 5 a 22 % | 9,1 %, 6,5 %, 21,1 % y 27,0 %: el juego queda fuera. Sin auto-refresco también el texto, y entonces valdría 0 | 1 |
| P3 | Menos de 1,0 W de ahorro en todo escenario | El juego ahorra 1,11 W | 0 |
| P4 | La luz de fondo pesa 60 % o más | 63,8 % | 1 |
| P5 | Video y juego ahorran por la luz; texto y desplazamiento, por los Hz | Todo el ahorro viene de la luz en video y juego, y nada en los otros dos | 1 |
| P6 | Bajar de 60 a 40 Hz ahorra 6 % o menos | 0,198 W, que son 4,8 % | 1 |
| P7 | Laptop completa: 5 % o menos | 4,4 % en promedio, suponiendo 15 W (unos 4,6 minutos más por carga). El juego solo llega a 7,4 % | 1 |
| P8 | Cuadros distintos al anterior; en el juego, el 100 % | En el juego son 590 de 600 (98,3 %) | 0 |
| P9 | El tramado baja el error de tono a menos de la mitad y cuesta 2 % o menos de energía | El error sí baja (queda entre 9 % y 43 % del que deja cortar bits). El costo no se pudo evaluar: vale 0 por falta de prueba, no porque se haya refutado | 0 |
| P10 | La fórmula F no le gana al tramado clásico | F gana 0 de 20 comparaciones | 1 |
| P11 | Calcular el histograma completo cuesta más de 0,3 W; con 1 de cada 16 pixeles, menos de 0,05 W | El completo tarda 8,0 ms por cuadro con NumPy: 4,78 W si un núcleo ocupado gasta 10 W. El muestreado da 0,21 W, y 0,07 W con el programa en C de la propia caja | 0 |

### Los 8 candidatos de la sorpresa: se confirman 5

| # | En una línea | Declaró | Recalculó el juez | Vale |
| :--- | :--- | ---: | ---: | :--- |
| S1 | Hacer las cuentas por pixel en el procesador cuesta más de lo que el driver ahorra | 7,94 W | 7,78 W | 1. Vale para el programa que se probó, no para cualquier programa |
| S2 | Un 0,65 % de pixeles muy brillantes impide atenuar la luz si no se permite apagar ninguno | 1,29 W | 1,29 W | 1 |
| S3 | Bajar el brillo de Windows de 90 a 50, a mano, ahorra más que el driver | 1,16 W | 1,16 W | 1. Cambia cómo se ve: no compite con la misma calidad |
| S4 | Los colores reales del panel y la diferencia entre consumo típico y máximo mueven el resultado | 0,63 W | 0,63 W | 0. La cuenta se repite, pero parte de dos porcentajes sin fuente |
| S5 | El techo de las ideas «algorítmicas» es pequeño: los Hz más el auto-refresco, si existe | 0,47 W | 0,47 W | 1 |
| S6 | El auto-refresco no ayuda en video: nunca hay cuatro cuadros iguales seguidos | 0,16 W | 0,16 W | 1. Con una espera supuesta de cuatro cuadros |
| S7 | En un panel de 6 bits, atenuar la luz mejora los tonos oscuros, y a 40 Hz el tramado parpadearía | 0 W | 0 W | 0. Confirmada solo en parte |
| S8 | Atenuar la luz sube el contraste real de 500 a más de 1 700 a 1 | 0 W | 0 W | 0. Comparaba dos momentos distintos; en un mismo instante el contraste sigue en 500 |

### Lo que el juez corrigió

- **De la caja positiva:** llamó «percentil 99» a un promedio de percentiles (el valor correcto es 1,3 en video y 1,4 en juego, no 0,7), y midió la calidad en 1 de cada 16 pixeles. Con todos los pixeles el criterio se sigue cumpliendo.
- **De la caja sorpresa:** llamó «C puro» y «cota inferior» a operaciones de NumPy, que no son el piso de lo que puede hacer un programa; y su cifra de S4 parte de dos reducciones (20 % y 15 %) que no vienen de ninguna hoja de datos.
- **De sí mismo:** antes de leer la regla que solo le permitía ejecutar Python, abrió el encargo y listó los archivos con dos órdenes de la consola (`Get-Content` y `rg`). Lo declaró en su resultado. Su primera medición de tiempos dio cero por la resolución del reloj; la repitió con tandas más largas y conservó la anterior.

El juez volvió a ejecutar los simuladores de las dos cajas: coincidieron 808 de 816 números en la positiva y 63 de 76 en la sorpresa. Los que cambian son tiempos de reloj y lo que se calcula con ellos, que nunca se repiten iguales.

---

## 7. La herramienta y sus números

El juez construyó un simulador ([`pantalla/juez/herramienta/`](pantalla/juez/herramienta/LEEME.md)) con el mejor driver hipotético que su fallo justifica:

- **Luz:** mira el percentil 99 del canal más brillante de cada cuadro y baja la luz de fondo hasta ahí, con un piso de 25 %. Sube de golpe y baja despacio. Los pixeles se aclaran para compensar.
- **Hz:** baja a 40 Hz solo en el perfil de texto, tras 0,2 segundos de imagen quieta. En movimiento conserva 60 Hz.
- **Auto-refresco:** apagado, porque no se sabe si el panel lo admite. Es una opción.
- **Cuentas:** supone que el histograma y la tabla de compensación los hace el circuito de video, y reserva 0,05 ms de procesador por cada ajuste. `SUPOSICIÓN`
- **6 bits:** los dos drivers redondean igual a los 64 tonos del panel. No usa la fórmula F ni tramado nuevo.

`MODELO` para la energía y los Hz; `MEDIDO` sobre la grabación sintética para la calidad:

| Escenario | Driver normal | Driver hipotético | Ahorro | Luz media | Hz medios | Pixeles con error mayor que 2 L\*, en el peor instante | Error máximo, en L\* | Retraso |
| :--- | ---: | ---: | :--- | ---: | ---: | ---: | :--- | ---: |
| Texto quieto | 41,07 J | 39,14 J | **4,7 %** (0,19 W) | 100 % | 40,4 | 0,003 % | 98,2 (el cursor, unos pocos pixeles) | 16,7 ms |
| Desplazamiento | 41,07 J | 41,07 J | **0 %** (0 W) | 100 % | 60,0 | 0 % | 0 | 0 ms |
| Video | 41,07 J | 32,79 J | **20,2 %** (0,83 W) | 67 % | 60,0 | 0,76 % | 38,5 (los brillos más fuertes) | 0 ms |
| Juego | 41,07 J | 30,37 J | **26,1 %** (1,07 W) | 58 % | 60,0 | 0,69 % | 42,9 (las letras blancas del marcador) | 0 ms |

**Promedio: 12,73 %.** Con auto-refresco, si el panel lo admitiera, subiría a 14,93 % (texto 10,0 %, desplazamiento 3,6 %, video 20,1 %, juego 26,1 %). No se perdió ningún cuadro distinto en ningún escenario.

**Cómo leer la calidad.** El criterio aceptado es blando: como mucho 1 % de los pixeles con un error mayor que 2 unidades de L\* en cada instante. Cumplirlo no significa que la imagen se vea igual. En video y juego los puntos más brillantes se apagan de forma notoria; ese es el error máximo de la tabla. El desplazamiento da 0 % porque el juez decidió no bajar los Hz cuando algo se mueve: es una decisión prudente de diseño, no un resultado físico.

**En la vida diaria.** `SUPOSICIÓN` Medio watt es poco: un foco LED de casa gasta unos 9 W. Si la laptop completa gastara 15 W, el driver le ahorraría 3,5 %: unos 3,6 minutos más en una carga de 100 minutos.

**¿Y si las constantes están mal?** El juez movió cada constante sin medir a la mitad y al doble. El ahorro promedio cambia, pero ninguna lo anula ni cambia el fallo:

| Constante | A la mitad | Al doble |
| :--- | ---: | ---: |
| `P_luz_max` | 9,96 % | 15,04 % |
| `P_logica_max` | 14,19 % | 10,79 % |
| `fraccion_dinamica_logica` | 12,14 % | 13,91 % |
| `P_enlace_activo` | 13,21 % | 11,86 % |
| `contraste` | 12,71 % | 12,74 % |
| `P_nucleo_ocupado` | 12,90 % | 12,39 % |
| `control_ms_por_cuadro` | 12,90 % | 12,39 % |

---

## 8. La auditoría: lo que se volvió a calcular

**La herramienta del juez, vuelta a correr sobre una copia.** Los 40 números que se compararon (energía, ahorro, Hz, cuadros enviados y calidad de los cuatro escenarios) salieron idénticos: diferencia máxima 0. Las corridas están en [`pantalla/lado-claude/recorridas/`](pantalla/lado-claude/recorridas/).

**El recálculo por otro camino.** Un programa escrito aparte ([`auditar_juez.py`](pantalla/lado-claude/auditar_juez.py)) no usa nada del código del juez: reconstruye su driver a partir de lo que su manual dice que hace, usa fórmulas propias de energía y mide la calidad con decimales en todos los pixeles.

| Escenario | Energía del driver hipotético, juez (J) | Recálculo (J) | Pixeles con error mayor que 2 L\* (juez / recálculo) | Error máximo (juez / recálculo) |
| :--- | ---: | ---: | :--- | :--- |
| texto | 39,139600 | 39,139600 | 0,00005 % / 0,00005 % | 98,19 / 98,19 |
| desplazamiento | 41,070000 | 41,070000 | 0 % / 0 % | 0 / 0 |
| video | 32,790307 | 32,790307 | 0,16651 % / 0,16818 % | 38,55 / 38,55 |
| juego | 30,365823 | 30,365823 | 0,40624 % / 0,40564 % | 42,92 / 42,92 |

La mayor diferencia de energía es de 1,4 × 10⁻¹³ J: ruido de redondeo. En video y juego el recálculo midió la calidad en 1 de cada 5 instantes, y por eso difiere del juez en la tercera cifra.

**El observador «en vivo».** La herramienta trae además `en_vivo.py`, un programa de solo lectura que el dueño de un equipo puede arrancar a mano. Se leyó completo: sus tres consultas solo leen (brillo, Hz y batería), no cambia ningún ajuste y solo mira la pantalla si se le pide con una opción aparte. **Nadie lo ha corrido contra un equipo real**; solo se probó en su modo simulado, que no toca sensores.

**Tres reservas de la auditoría.**

1. **La regla de 40 Hz no detecta nada: va por nombre.** El código baja a 40 Hz solo si el escenario se llama «texto». Un driver real necesitaría un detector de imagen quieta, con sus propios errores.
2. **El modo «en vivo» exagera si mira un solo instante.** En su prueba simulada con video estima 44 % menos, mientras la simulación completa da 20 %. La herramienta lo avisa, pero ese número no debe leerse como el ahorro.
3. **El código de la herramienta es compacto.** Funciona y trae comentarios, pero es denso para quien empieza.

---

## 9. La postura sellada contra el resultado

La postura decía *«sí se puede mejorar, pero poco, y depende de lo que haya en pantalla»*, y el fallo fue «depende». De sus 11 afirmaciones se sostienen 7. Las cuatro que no:

| # | Lo que se selló | Lo que salió |
| :--- | :--- | :--- |
| P3 | Ningún escenario ahorraría 1 W o más | El juego ahorra 1,11 W |
| P8 | En el juego cambiarían todos los cuadros | Cambian 590 de 600 |
| P9 | El tramado costaría 2 % o menos de energía | No se pudo probar: al modelo le falta esa pieza |
| P11 | Calcular con 1 de cada 16 pixeles costaría menos de 0,05 W | En el modelo da 0,07 W en C y 0,21 W en NumPy (tiempo medido, por 10 W supuestos) |

La propia caja positiva también había contado 7 de 11 al revisarse, pero con otra lista: dio por fallada P2 y por buena P9. El juez aceptó P2 con la condición del auto-refresco y dejó P9 en 0 porque el costo no se pudo probar.

La postura también anticipó dos cosas que encontraría la caja sorpresa. Una se cumplió: que bajar el brillo a mano le gana al driver (S3). La otra quedó sin decidir: que el controlador ya instalado trae parte de estas ideas. La sorpresa lo planteó como suposición y nadie pudo interpretar los valores crudos del Registro.

Sobre la sorpresa principal, la postura acertó la dirección y se quedó corta en el tamaño. Había sellado que calcular el histograma completo en el procesador costaría «más de 0,3 W» y se comería el ahorro. Con los tiempos que midió el juez en NumPy y los 10 W supuestos por núcleo, son 4,78 W. Y la caja sorpresa calculó 7,94 W solo para aplicar la tabla de compensación pixel por pixel (7,78 W cuando el juez lo repitió).

---

## 10. Límites y lo que falta

- **Nada se midió en el panel real.** No hay watts, ni brillo, ni parpadeo medidos. Todos los joules, watts y porcentajes de ahorro son del modelo.
- **Las constantes eléctricas no son de esta pieza.** Vienen de la hoja de datos de un panel hermano o son suposiciones.
- **Se comparó contra un «driver normal» inventado**, no contra el controlador que la laptop ya tiene instalado. Ese puede estar haciendo ya parte de esto; no se pudo saber.
- **No se sabe si el panel admite auto-refresco**, ni si cambia entre 60 y 40 Hz sin parpadear.
- **Los escenarios son sintéticos, duran 10 segundos y pesan igual en el promedio.** No representan un día de uso. El escenario de juego lo diseñó la caja positiva, con marcadores pequeños y un tramo oscuro que favorecen al control de la luz.
- **Los tiempos de procesador cambian de una corrida a otra y dependen del programa.** Se midieron con NumPy; un programa en C sería más rápido (el histograma completo de la caja positiva, en C, da 1,12 W en el modelo, no 4,78 W). Lo medido es el tiempo: los watts salen de suponer 10 W por núcleo ocupado. De la sorpresa se sostiene la dirección, no la cifra: calcular cada pixel en el procesador puede costar más de lo que se ahorra.
- **El juez fue un suplente** del modelo que se pidió.
- **La postura positiva, la orquestación y la auditoría son del mismo sistema (Claude).** La caja sorpresa trabajó a ciegas y el juez es de otra empresa, pero el juez sí vio la postura que juzgaba. Todos son sistemas de IA; **la revisión humana está pendiente**.
- **La caja sorpresa usó casi todo su tiempo.** Escribió su resultado a las 19:55:48 y su lanzador se cortó por límite de tiempo (50 minutos) segundos después. No se sabe si le quedó algo por hacer.

**Qué haría falta para probarlo en un panel real** (lista del juez; no se hizo nada de esto): medir la potencia con la laptop desenchufada y un medidor externo; leer con una herramienta de diagnóstico si el panel admite auto-refresco; medir brillo y color con un colorímetro; medir parpadeo y retraso con una cámara rápida. Instalar un controlador experimental sería otra prueba, con riesgo de quedarse sin imagen, y aquí no se recomienda.

---

## 11. Cómo repetirlo

Hace falta Python 3 con NumPy y Pillow. Desde la raíz del repo:

```powershell
# La grabación sintética es la del manifiesto (unos segundos)
python pantalla/juez/material/grabacion/grabacion.py --verificar

# La herramienta del juez: un escenario, o los cuatro (unos 5 minutos)
python pantalla/juez/herramienta/simular.py --escenario texto
python pantalla/juez/herramienta/simular.py

# El observador en su modo simulado: no lee sensores ni mira la pantalla
python pantalla/juez/herramienta/en_vivo.py --simulado --segundos 3 --escenario video

# El recálculo independiente de la auditoría (unos 6 minutos)
python pantalla/lado-claude/auditar_juez.py
```

Estas órdenes se corrieron desde el repo antes de guardarlo, y dieron las cifras de este documento. Los simuladores no leen ni cambian nada del equipo. **Ojo con `en_vivo.py` sin `--simulado`:** ahí sí lee el brillo, los Hz y la batería de la computadora donde se corra, y con `--mirar-pantalla` mira lo que hay en pantalla. Es para que el dueño de un equipo lo arranque a mano, sabiendo lo que hace.

Lo que no se puede repetir solo con el repo está en [`pantalla/LEEME.md`](pantalla/LEEME.md).

---

## 12. Trabajo previo y créditos

Nada de lo que hace el driver hipotético es nuevo: la industria lo usa desde hace años. Atenuar la luz de fondo según el contenido y compensar en los pixeles se conoce como control adaptativo de la luz de fondo (CABC; Intel lo llama DPST). El auto-refresco del panel (PSR) es parte de la norma eDP de VESA. Cambiar la frecuencia de barrido según el contenido se conoce como DRRS. El tramado ordenado es de Bayer (1973). La escala L\* es de la CIE (1976), y que la potencia dinámica crezca con la frecuencia, P = C·V²·f, es la regla básica de los circuitos CMOS. Lo propio de este trabajo es el método: una postura sellada con huella, una caja que busca a ciegas lo que nadie pidió, un juez que recalcula afirmación por afirmación y una auditoría que lo vuelve a calcular por otro camino.

Los créditos generales, los autores previos y la condición de gobernanza del autor están en el [`README.md`](README.md). No se atribuye validación a ninguna persona: la revisión humana de este veredicto está pendiente.
