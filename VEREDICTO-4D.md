# Veredicto — ¿Se puede construir un sonido 4D?

**Fecha de cierre:** 2026-11-28
**Orquestador y auditor:** Claude (Anthropic, sesión de Claude Code) · **Solicitante:** Miguel Elías Flores (Instituto ODM)
**Hipótesis oculta y prototipo:** Gemini 4 Neon XHigh (Antigravity) · **Juez:** GPT-6 Astra en modo ultra (Codex) · **Verificador formal:** Lean 4.36.0, sin Mathlib
**Marco científico:** Programa **V.I.D.A. — Escalón 1** (predicción sellada con SHA-256, agentes que sellan sus hipótesis antes de medir, auditoría que recalcula todo).
**Regla de honestidad:** nada se maquilla, y cada cifra dice de dónde sale: `EXACTO` (la auditoría la rehízo y dio lo mismo), `DEMOSTRADO` (teorema de Lean recompilado), `DEL EQUIPO` (lo midió un agente y la auditoría no lo repitió) o `SIN PROBAR` (nadie lo ha comprobado).

---

## 1. El resultado en tres líneas

- **Sí se construyó.** Un campo de sonido de 4 canales con la música colocada en el espacio y moviéndose en el tiempo, su versión para audífonos y la misma escena con la cabeza girada. Los archivos existen y se rehacen idénticos. `EXACTO` Cómo los percibe una persona: `SIN PROBAR`
- **No cabe en un estéreo normal sin nada extra.** Cuatro canales son 64 bits por instante y un estéreo tiene 32: hay más campos posibles que archivos estéreo. Ninguna fórmula reversible lo arregla. `DEMOSTRADO`
- **La mejora: un estéreo normal más una ficha.** El estéreo suena en cualquier equipo; con la ficha regresan los 4 canales exactos, número por número. Guardada con FLOW, la pareja pesa 2,52 MB: 15,4 % menos que guardar los 4 canales directo. `EXACTO`

El juez falló **«las dos en parte»**: la postura a favor acierta en que se puede construir, y la postura en contra acierta en que no cabe en un estéreo sin bits adicionales. Además corrigió un error del prototipo, y la auditoría encontró algo más: en esta escena, **los 4 canales salen exactos del estéreo original más la receta** con que se armaron.

```
                      frente
                        ▲
              ·  ·  ·  ·│·  ·  ·  ·
          ·        L    │    R        ·       L y R: la música, a unos 55° a cada lado
        ·           ╲   │   ╱           ·
       ·             ╲  │  ╱             ·    · · ·  el halo: da una vuelta completa
 izq  ·             ( o_o )               ·  der       en los 15 segundos
       ·                                 ·
        ·                               ·     arriba: una capa a 68° de altura
          ·                           ·               que gira al revés
              ·  ·  ·  ·  ·  ·  ·  ·
                      atrás
```

---

## 2. La apuesta y el protocolo

| Quién | Papel |
| :--- | :--- |
| **Miguel Elías Flores** | Postura A: «Se puede construir un sonido 4D, optimizado para estéreo y para sonido espacial (3D–4D)». |
| **Claude** | Postura B: no. Su versión completa, con matices y números, quedó sellada antes de lanzar a nadie. Al juez le llegó la versión corta: «No se puede construir un sonido 4D». |
| **Gemini 4 Neon XHigh** | La hipótesis oculta: encontrar la definición que decide quién tiene razón, y armar un prototipo. |
| **GPT-6 Astra, modo ultra** | Juez: audita ese trabajo, falla en unos y ceros y define la mejora. |
| **Lean 4.36.0** | Revisa cada demostración. No acepta atajos. |

```mermaid
flowchart LR
    A["Postura A (solicitante):<br/>«se puede construir un sonido 4D»"] --> O
    B["Postura B (Claude):<br/>«no se puede»"] --> O["Hipótesis oculta (Gemini):<br/>cinco definiciones de 4D<br/>y un prototipo"]
    P["Predicción de Claude<br/>sellada con SHA-256"] -.-> V
    O --> J["Juez (Codex, modo ultra):<br/>audita, corrige y falla<br/>en unos y ceros"]
    J --> M["Mejora:<br/>estéreo normal + ficha"]
    J --> V["Auditoría:<br/>se recalcula todo"]
    M --> V
    V --> F["Veredicto y sobres .zip"]
```

Un tropiezo del orquestador, para que conste: el primer lanzamiento del juez no trabajó. El programa que lo lanzó dejó abierta la entrada de texto y el juez se quedó esperándola 90 minutos, hasta que lo cortó el límite de tiempo. No produjo nada. Se relanzó con la misma orden y la entrada cerrada, y entregó en cinco minutos. El registro con los dos intentos está en [`sonido-4d/orquestador/registro.txt`](sonido-4d/orquestador/registro.txt).

---

## 3. Cadena de custodia

| Pieza | Modelo | Sellos (SHA-256) | Sobre `.zip` y SHA-256 | Estado |
| :--- | :--- | :--- | :--- | :--- |
| **Predicción** (`sonido-4d/lado-claude/PREDICCION-SELLADA.md`) | Claude Mythos 5.2 | `6d052ca8e80a97a3efe27b1af54e662499da5f3c768c218a9b5a0cb88b9b92b0` | — | Sellada a las 10:51:09; la cadena arrancó a las 10:51:41 |
| **`G-OCULTA`** | Gemini 4 Neon XHigh | Entrada 20 de 20 OK · `HIPOTESIS`: `a71834444aba22a8b475ecb7b5069ac200c700bf2b8461afee3dc607902f20c4` (sellada 10:55:59) | `sobre-4d-G-OCULTA-20261128-1259.zip` (80 arch.) — `29e199302060c20d2cf09d2b9c6c0a7d7e209a36b6df8f5f815e9ff46fe9bb18` | Auditada (causa c) |
| **`JUEZ`** | GPT-6 Astra, modo ultra (Codex) | Entrada 74 de 74 OK · `HIPOTESIS`: `458ad0ab4cf428d4360f88173605e5c98c392e0388a346fca21cf514d84c3695` (sellada 12:47:46) | `sobre-4d-JUEZ-20261128-1259.zip` (241 arch.) — `028aa0f2bb849ec4bf361d6a07031c0259e30d03a73b9b3fec9f61c223c68992` | Auditada (causa c). Segundo lanzamiento |

El juez recibió las dos posturas sin nombres y el trabajo de Gemini, sin su bitácora ni sus hipótesis selladas. No recibió la predicción de Claude. Las cajas se abrieron con [`sonido-4d/lado-claude/auditar_4d.py`](sonido-4d/lado-claude/auditar_4d.py), que trabaja sobre copias.

---

## 4. Cinco maneras de entender «4D»

La hipótesis oculta fue esta: las dos posturas chocan porque nadie dijo qué es «4D» ni cuántos bits por instante se permiten. Separado eso, cada una tiene razón en su parte.

| Qué se entiende por «4D» | Números por instante | ¿Se puede construir? | ¿Cabe en un estéreo normal, sin nada extra? | Respaldo |
| :--- | ---: | :--- | :--- | :--- |
| **D1.** Un campo de 4 canales que cambia en el tiempo (W, X, Y, Z) | 4 (64 bits) | **Sí** | No | `EXACTO` y `DEMOSTRADO` |
| **D2.** Espacio 3D más tiempo, ya convertido a dos oídos | 2 (32 bits) | **Sí** | Sí: es un estéreo. Pero ya no se puede girar la cabeza | `EXACTO` y `DEMOSTRADO` |
| **D3.** Un estéreo normal más una ficha espacial | 4 (32 + 32) | **Sí** | La pareja no cabe en un solo estéreo: la ficha necesita al menos 32 bits por instante | `DEMOSTRADO` y `EXACTO` |
| **D4.** Una fuente y su posición en cada instante | 4 | **Sí** | No, si la posición son bits aparte | `EXACTO` y `DEMOSTRADO` |
| **D5.** Cuatro dimensiones de espacio de verdad | 5 (80 bits) | No se decidió: nadie midió nada físico | No | Solo la cuenta de bits está `DEMOSTRADA` |

La auditoría recompiló los dos archivos de Lean (juez: 36 declaraciones revisadas; equipo de la oculta: 14; código de salida 0, solo axiomas estándar, ningún atajo) y encontró los 12 teoremas que cita el dictamen. Las siete pruebas del juez se repitieron sobre una copia de su caja y las siete dieron 1. `DEMOSTRADO` + `EXACTO`

---

## 5. Lo que se construyó y lo que pesa

Mismo tramo de 15 segundos de las otras apuestas. Pesos en bytes:

| Pieza | Como WAV | Guardada con FLOW | Origen |
| :--- | ---: | ---: | :--- |
| Campo de 4 canales | 5 760 044 | 2 973 036 | `EXACTO` |
| Estéreo compatible (la base) | 2 880 044 | 1 336 289 | `EXACTO` |
| Ficha (canales X y Z) | 2 880 104 | 1 179 913 | `EXACTO` |
| **Pareja: base + ficha** | 5 760 148 | **2 516 202** | `EXACTO` |
| Versión para audífonos | 2 880 044 | 1 283 492 | `EXACTO` |
| Estéreo original, como referencia | 2 880 044 | 1 325 760 | `EXACTO` |

- La pareja pesa 456 834 bytes menos (15,4 %) que el campo de 4 canales guardado directo, y además su mitad suena en cualquier reproductor. Todas las piezas regresan idénticas después de pasar por FLOW.
- Tener el espacio completo cuesta: la pareja pesa 1,9 veces lo que el estéreo original. La ficha es el 47 % de la pareja.
- La base nunca pasa de −1 dBFS (pico 28 484). Sin la ficha, 1 418 323 de 1 440 000 muestras de W e Y no regresan.

---

## 6. La corrección del juez

El prototipo de Gemini repartía los 4 canales con sumas y restas enteras, y lo demostró en Lean para números sin límite. Pero un archivo de 16 bits sí tiene límite. El juez encontró la entrada donde se rompe:

| | W | X | Y | Z |
| :--- | ---: | ---: | ---: | ---: |
| Entrada | 32 767 | 0 | 32 767 | 0 |
| El esquema original devuelve | −1 | 0 | −32 769 | 0 |
| El formato corregido devuelve | 32 767 | 0 | 32 767 | 0 |

La base pedía un 49 151, que no cabe en 16 bits. La corrección del juez consiste en fijar que los números «dan la vuelta» al llegar al límite, como un contador, y deshacer esa vuelta en el orden correcto.

La auditoría escribió su propio codificador y decodificador a partir de la especificación, sin usar el programa del juez:

- Con el campo entregado: 2 880 000 muestras, 0 distintas. El codificador propio produce la misma base. `EXACTO`
- Con 2 000 000 tramas al azar de todo el rango: el formato corregido falla en 0; el esquema original, en 535 891 (26,8 %). `EXACTO`
- En justicia: con el campo de música entregado el esquema original también acertaba, porque esa señal nunca llega al límite. El error estaba en prometerlo para cualquier entrada.

La demostración sin audio está en [`sonido-4d/lado-claude/demo_ficha.py`](sonido-4d/lado-claude/demo_ficha.py).

---

## 7. Hallazgo de la auditoría: los 4 canales salen de una receta

El juez no tenía el estéreo original y por eso no pudo comprobarlo. La auditoría sí: corrió el programa de Gemini sobre el estéreo original y **el campo de 4 canales salió idéntico, con 0 muestras distintas**. `EXACTO`

Eso cambia la cuenta para escenas hechas así. No hace falta guardar la ficha de 1 179 913 bytes: basta el estéreo original (1 325 760 bytes en FLOW) más la receta, que son unas veinte cifras (ángulos, ganancias y retardos). Todo el programa de la receta pesa 21 577 bytes, el 0,37 % del campo.

Es el mismo patrón de las otras apuestas del día: **lo que nació de una regla conocida se guarda como semilla**; lo que no, necesita ficha.

```mermaid
flowchart TD
    Q["Quiero sonido espacial"] --> A{"¿Con qué se va a oír?"}
    A -- "Cualquier equipo" --> S["El estéreo compatible<br/>32 bits por instante"]
    A -- "Audífonos, cabeza quieta" --> B["La versión para audífonos<br/>ya calculada, es un estéreo"]
    A -- "Audífonos que siguen la cabeza<br/>o bocinas alrededor" --> C{"¿De dónde salió la escena?"}
    C -- "De una receta conocida" --> R["Estéreo original + receta<br/>se regenera exacta"]
    C -- "De una grabación cualquiera" --> F["Base estéreo + ficha<br/>64 bits por instante, exacto"]
```

Un aviso sobre este hallazgo: la receta usa cuentas con decimales, y que den el mismo resultado bit a bit se comprobó en este equipo. Para prometerlo en cualquier computadora habría que rehacer la receta con enteros, o guardar una ficha pequeña de corrección.

---

## 8. La predicción sellada de Claude contra el resultado

| # | Lo que se selló antes | Lo que salió | ¿Acertó? |
| :--- | :--- | :--- | :--- |
| D1 | 3D más movimiento, en audífonos: sí se puede. Gana la postura a favor | Construido | Sí |
| D2 | Cuatro canales independientes: se pueden construir, y FLOW los guarda sin pérdida | Construidos; FLOW los devuelve idénticos | Sí |
| D3 | Ese campo dentro de un estéreo normal, sin nada extra: no | Demostrado en Lean | Sí |
| D4 | Una cuarta dimensión de espacio que el oído perciba: no | El juez no lo adjudicó: nadie midió nada físico | No se decidió |
| Q1 | La hipótesis oculta será «estéreo compatible más información extra» | Estéreo más ficha espacial | Sí |
| Q2 | El juez dirá: construible, imposible por conteo, y la cuarta dimensión no | Las dos primeras sí; la tercera quedó sin decidir | A medias |
| Q3 | La ficha necesita al menos 32 bits por instante | Teorema `ficha_minima_foa16` | Sí |
| Q4 | La fórmula no le agrega canales a un estéreo | Teorema `reversible_antes_no_permite_4D_en_estereo` | Sí |
| Q5 | Con una fuente que da vueltas, el volumen entre oídos sigue la trayectoria (correlación mayor que 0,9) | 0,94 en una prueba propia, con 60 medidas | Sí |
| Q6 | Con pocas fuentes y trayectorias conocidas, la ficha espacial pesa menos del 1 % | Con la receta, sí (0,37 %). La ficha general pesa el 47 % de la pareja | Sí, solo con receta |

Para la prueba de Q5 se usó una sola fuente dando una vuelta: la diferencia entre oídos fue de +17,8 dB a la izquierda a −18,2 dB a la derecha. Eso mide el archivo, no lo que oye una persona.

La predicción decía que perdía si alguien recuperaba un campo cualquiera de 4 canales desde un estéreo solo. No pasó, y el teorema dice que no puede pasar. La postura a favor ganó lo que la propia predicción ya le concedía: **se puede construir, y se construyó**.

---

## 9. Límites y lo que falta

- **Nadie lo ha escuchado.** La versión para audífonos usa un modelo sencillo de cabeza, no mediciones de oídos reales. Que se perciba altura, frente y atrás está `SIN PROBAR`. Las tres versiones ya están en la sala de escucha ([`escucha/sala-de-escucha/`](escucha/sala-de-escucha/LEEME.md)).
- **«Optimizado» no se adjudicó.** Las posturas no decían contra qué se mide, y el juez no lo decidió contando canales.
- **El juez pedido era «Astra 6.2 Max».** En el Codex de este equipo el modelo disponible se llama `gpt-6-astra`; se usó con razonamiento ultra.
- **El primer lanzamiento del juez falló por un error del orquestador** (sección 2). El fallo es del segundo.
- **Un solo tramo de 15 segundos.** Los pesos no se generalizan.
- **La ficha general pesa casi lo mismo que otro estéreo.** El ahorro grande solo existe cuando hay receta.
- **Los agentes y la auditoría son sistemas de IA.** Falta revisión humana.
- La mejora de esta apuesta es un prototipo aparte ([`sonido-4d/juez/mejora_juez/`](sonido-4d/juez/mejora_juez/ESPECIFICACION.md)), que se conserva como evidencia. Después se unió con las de volumen y de semilla en [`flow-unido/`](flow-unido/LEEME.md).

---

## 10. Cómo repetirlo

```bash
# Las demostraciones (Lean 4.36.0, sin Mathlib): código de salida 0
lean sonido-4d/juez/Dictamen.lean
lean sonido-4d/juez/material/oculta/pruebas/Teoremas4D.lean

# El formato «estéreo + ficha», sin audio: el contraejemplo, 200 000 tramas al azar y un par de gemelos
python sonido-4d/lado-claude/demo_ficha.py

# Tres de las siete pruebas del juez no necesitan audio; cada una imprime 1
python sonido-4d/juez/pruebas_juez/presupuestos_bits.py
python sonido-4d/juez/pruebas_juez/objetos_bits.py
python sonido-4d/juez/pruebas_juez/limite_prueba_fisica.py
```

Estas órdenes se corrieron desde el repo antes de guardarlo. Las otras cuatro pruebas del juez y la auditoría completa necesitan el audio y las cajas enteras, que no están en el repo.

---

## 11. Trabajo previo y créditos

El campo de 4 canales W, X, Y, Z es Ambisonics de primer orden (Gerzon, años setenta). Repartir canales con sumas y restas enteras que se deshacen es el esquema «lifting» (Sweldens, años noventa), el mismo principio del estéreo «suma y diferencia» de los códecs sin pérdida. Entregar una base compatible más una capa extra es codificación escalable, práctica común. La cuenta de bits es el principio del palomar. Lo propio de este trabajo es medirlo con huellas, demostrar las cotas en Lean, el contraejemplo y su corrección, y comprobar que el campo se regenera desde la receta. Los créditos generales, los autores previos y la condición de gobernanza del autor están en el [`README.md`](README.md). No se atribuye validación a ninguna persona: la revisión humana de este veredicto está pendiente.
