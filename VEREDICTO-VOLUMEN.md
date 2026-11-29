# Veredicto — ¿FLOW también sirve para subir el volumen de forma limpia?

**Fecha de cierre:** 2026-11-28
**Orquestador y auditor:** Claude (Anthropic, sesión de Claude Code) · **Solicitante:** Miguel Elías Flores (Instituto ODM)
**Juez y constructor:** Gemini 4 Neon XHigh (Antigravity) · **Verificador formal:** Lean 4.36.0, sin Mathlib
**Marco científico:** Programa **V.I.D.A. — Escalón 1** (postura sellada con SHA-256, juez que sella sus hipótesis antes de medir, auditoría que recalcula todo).
**Regla de honestidad:** nada se maquilla, y cada cifra dice de dónde sale: `EXACTO` (la auditoría la rehízo y dio lo mismo), `DEMOSTRADO` (teorema de Lean recompilado), `MEDIDO` (medida con ffmpeg por el juez y otra vez por la auditoría) o `DEL JUEZ` (la midió el juez y la auditoría no la repitió).

---

## 1. El resultado en tres líneas

- **Subir el volumen se puede deshacer número por número; bajarlo, no.** Multiplicar cada muestra por un número mayor o igual que 1 y redondear nunca junta dos muestras distintas. Con un número menor que 1, siempre junta algunas. `DEMOSTRADO` + `EXACTO`
- **El límite es el espacio libre que deja la canción.** El tramo de prueba ya llega casi al tope: solo caben **+0,74 dB** antes de saturar. Para subir más hay que aplastar los picos, y eso ya no se deshace a menos que se guarde el original. `EXACTO`
- **El FLOW de antes no subía el volumen. El que se armó ese día sí, de tres formas limpias.** La más barata cuesta **24 bytes**: una receta pegada al archivo, con el audio intacto adentro. `EXACTO`

El juez falló **«depende»** y la auditoría lo sostiene. La frase es falsa para FLOW tal como estaba, porque no tenía ningún control de volumen. Es verdadera para FLOW con la extensión que el propio juez construyó: [`volumen/codec_nuevo/`](volumen/codec_nuevo/LEEME-VOLUMEN.md). Dicho en corto: **la idea era construible, se construyó y funciona**, dentro de límites que ahora están medidos y demostrados.

---

## 2. La apuesta y el protocolo

| Quién | Papel |
| :--- | :--- |
| **Miguel Elías Flores** | Hipótesis a favor: «El códec FLOW también funciona para subir el volumen de forma limpia». |
| **Claude** | Postura «sorpresa», escrita y sellada con SHA-256 antes de lanzar al juez. Nadie la vio hasta el final. |
| **Gemini 4 Neon XHigh** | Juez y constructor: decide en unos y ceros y rehace el códec con lo que aprendió. |
| **Lean 4.36.0** | Revisa cada demostración. No acepta atajos. |

```mermaid
flowchart LR
    A["Hipótesis del solicitante:<br/>«FLOW también sube el volumen limpio»"] --> J["Juez y constructor<br/>sella sus hipótesis antes de medir"]
    P["Postura sorpresa de Claude<br/>sellada con SHA-256"] -.-> V
    J --> T["14 teoremas en Lean"]
    J --> M["Mediciones sobre<br/>15 segundos de música"]
    T --> D["Dictamen en unos y ceros"]
    M --> D
    D --> C["Códec nuevo<br/>con control de volumen"]
    D --> V["Auditoría:<br/>se recalcula todo"]
    C --> V
    V --> F["Veredicto y sobre .zip"]
```

El juez recibió la frase a juzgar, el tramo de audio, el códec y la fórmula. No recibió la postura de Claude.

---

## 3. Cadena de custodia

| Pieza | Modelo | Sellos (SHA-256) | Sobre `.zip` y SHA-256 | Estado |
| :--- | :--- | :--- | :--- | :--- |
| **Postura sorpresa** (`volumen/lado-claude/POSTURA-SORPRESA-SELLADA.md`) | Claude Mythos 5.2 | `67618baff0eb91ff47e85bba507cf8bc58391e064fc3a6175ce50f851ffd074f` | — | Sellada a las 11:07:17; el juez arrancó a las 11:55:04 |
| **`G-JUEZ`** | Gemini 4 Neon XHigh | Entrada 20 de 20 OK · `HIPOTESIS`: `71a2aa129e9556f19ba3bebf37e6b97ae6af5292e3b12c12c7713155386afa5b` | `sobre-volumen-G-JUEZ-20261128-1237.zip` (56 arch.) — `64f548b21e9c6c5a67f44c61c307c27aa3b7d63825c79cd7c53c7c881ceb4105` | Auditada (causa c) |

El juez selló sus hipótesis a las 11:57:47 y su primer archivo de pruebas es de las 11:58:58. La caja se abrió por la causa (c), auditoría formal, con [`volumen/lado-claude/auditar_volumen.py`](volumen/lado-claude/auditar_volumen.py), que trabaja sobre una copia; después se selló completa.

---

## 4. ¿Qué quiere decir «limpio»?

La frase mezcla cosas distintas. El juez las separó en cinco y decidió cada una por su cuenta:

| Si «subir limpio» quiere decir… | ¿Se puede? | Respaldo |
| :--- | :--- | :--- |
| Multiplicar las muestras y poder regresar al original exacto, sin saturar | **Sí**, mientras la subida quepa en el margen libre | `DEMOSTRADO` + `EXACTO` |
| Anotar la ganancia en el archivo sin tocar el audio | **Sí**, con 24 bytes | `DEMOSTRADO` + `EXACTO` |
| Subir más allá del margen en 16 bits, sin perder nada y sin guardar nada extra | **No** | `DEMOSTRADO` + `EXACTO` |
| Que se perciba más fuerte sin pasar de −1 dBFS y sin recorte plano | **Sí**: +2,3 LU. Ese audio, por sí solo, ya no regresa al original | `MEDIDO` |
| Hacerlo con el FLOW de antes, o con la fórmula | **No**. El códec no traía esa función, y la fórmula revuelve los números: no los sube | `DEL JUEZ` |

---

## 5. Las cuentas, rehechas

### Subir contra bajar

Se probó con los 65 536 valores posibles de una muestra de 16 bits y con las 1 440 000 muestras del tramo.

| Ganancia | Salidas distintas | Valores que chocan | Muestras del tramo que no regresan |
| :--- | ---: | ---: | ---: |
| ×32767 / 30081 | 65 536 de 65 536 | 0 | 0 |
| ×1000 / 999 | 65 536 de 65 536 | 0 | 0 |
| ×3 / 2 | 65 536 de 65 536 | 0 | 0 |
| ×2 / 1 | 65 536 de 65 536 | 0 | 0 |
| ×7 / 3 | 65 536 de 65 536 | 0 | 0 |
| ×999 / 1000 | 65 470 de 65 536 | 66 | 1 424 |
| ×29204 / 30081 | 63 626 de 65 536 | 1 910 | 41 901 |
| ×1 / 2 | 32 769 de 65 536 | 32 767 | 719 155 |

Las cinco primeras filas suben el volumen (sin tope de 16 bits): cero choques. Las tres últimas lo bajan: siempre hay choques, hasta con una bajada de 0,009 dB. Esa asimetría es un teorema, no una casualidad de este audio: `sin_gemelos_g_ge_1` y `gemelos_g_lt_1` en [`volumen/juez/pruebas/TeoremasVolumen.lean`](volumen/juez/pruebas/TeoremasVolumen.lean). `DEMOSTRADO` + `EXACTO`

### Cuánto cabe

```
 32 767 ─┬────────────────────────────────────────────  tope de 16 bits (0 dBFS)
         │     aquí arriba caben solo +0,74 dB
 30 081 ─┼──────────█─────────────────────────────────  pico de este tramo (−0,74 dBFS)
 29 204 ─┼─ ─ ─ ─ ─ █ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─  techo «seguro» (−1 dBFS): 8 muestras ya lo pasan
         │        ▂▆█▆▂           ▂▄▂
         │    ▂▄▆███████▆▄▂    ▂▄█████▄▂         la música
      0 ─┴────────────────────────────────────────────
```

El tramo va de −28 249 a 30 081. Subir exactamente +0,7429 dB (multiplicar por 32767 / 30081) lleva el pico justo al tope sin saturar ninguna muestra, y regresa al original sin un solo error. `DEMOSTRADO` (`original_cabe_en_0_dbfs`) + `EXACTO`

### Qué pasa si se sube más y se deja saturar

| Subida | Muestras que saturan | Muestras que ya no regresan | Mayor error al regresar | ¿Igual que el juez? |
| ---: | ---: | ---: | ---: | :--- |
| +0,74 dB | 0 | 0 | 0 | sí |
| +0,75 dB | 1 | 1 | 25 | sí |
| +1,00 dB | 8 | 8 | 877 | sí |
| +2,00 dB | 424 | 424 | 4 053 | sí |
| +3,00 dB | 1 528 | 1 528 | 6 883 | sí |
| +6,02 dB | 22 257 | 22 248 | 13 697 | sí |
| +12,04 dB | 305 005 | 304 974 | 21 889 | sí |

Las siete filas salieron idénticas a las del juez, número por número. Basta pasarse siete milésimas de dB para perder una muestra. `EXACTO`

---

## 6. Tres formas limpias, y lo que cuesta cada una

```mermaid
flowchart TD
    Q["Quiero que suene más fuerte"] --> A{"¿Hace falta cambiar<br/>los números del audio?"}
    A -- "No, basta con anotarlo" --> R["Receta FLOWVOL1<br/>24 bytes, audio intacto"]
    A -- "Sí" --> B{"¿La subida cabe<br/>en el margen libre?"}
    B -- "Sí" --> L["Subida exacta<br/>regresa número por número"]
    B -- "No" --> C{"¿Se guarda el original<br/>dentro del archivo?"}
    C -- "Sí" --> K["Limitador + original guardado<br/>24 bytes de más, regresa exacto"]
    C -- "No" --> X["El códec se niega,<br/>salvo permiso explícito"]
```

Peso del tramo de 15 segundos guardado en FLOW (modo `enigma`):

| Forma | Pesa | De más | ¿Regresa al original? | Origen |
| :--- | ---: | ---: | :--- | :--- |
| Sin tocar el volumen | 1 325 760 B | — | — | `EXACTO` |
| **Receta `FLOWVOL1`** (ganancia o limitador, con el original adentro) | **1 325 784 B** | **+24 B** | Sí, exacto | `EXACTO` |
| **Subida exacta** hasta el tope (+0,74 dB), cambiando los números | 1 363 911 B | +38 151 B | Sí, exacto | `EXACTO` |
| La misma subida guardada en 24 bits | 2 778 190 B | +1 452 430 B | Sí | `DEL JUEZ` |
| Recorte duro de +3 dB, más una ficha para regresar | 1 449 265 B | +123 505 B | Solo con la ficha | `DEL JUEZ` |
| Audio ya limitado, más una ficha aparte para regresar | 5 084 516 B | +3 758 756 B | Solo con la ficha | `DEL JUEZ` |
| Audio normalizado con `loudnorm`, más una ficha aparte | 3 896 674 B | +2 570 914 B | Solo con la ficha | `DEL JUEZ` |

La lección práctica: si se quiere poder regresar, **guardar el original más la receta sale 3,8 veces más barato** que guardar el audio ya limitado más una ficha de corrección.

---

## 7. Los audios

| Audio | Sonoridad | Pico de muestra | Pico entre muestras | Muestras sobre −1 dBFS | Racha más larga pegada al pico |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Original | −11,4 LUFS | 30 081 | −0,74 dBFS | 8 | 1 |
| Subida exacta (×32767 / 30081) | −10,7 LUFS | 32 767 | −0,00 dBFS | 245 | 1 |
| Limitador del FLOW nuevo (+3 dB, techo −1 dBFS) | −9,1 LUFS | 28 937 | −1,04 dBFS | 0 | 1 |
| Normalizador `loudnorm` de ffmpeg | −9,5 LUFS | 29 045 | −1,04 dBFS | 0 | 1 |

- La subida exacta se percibe +0,74 LU más fuerte; el limitador del FLOW nuevo, +2,3 LU; `loudnorm`, +1,9 LU. `MEDIDO`
- Ninguno de los dos limitadores deja muestras por encima de −1 dBFS ni mesetas en el pico. Un recorte duro de +3 dB deja 1 528 muestras en el tope y mesetas de hasta 29 muestras seguidas. `EXACTO`
- «Pico entre muestras» es una estimación de la auditoría: la onda reconstruida 8 veces más fina.

Los cuatro audios están en la sala de escucha ([`escucha/sala-de-escucha/`](escucha/sala-de-escucha/LEEME.md)), en el grupo «Subir el volumen». Cada limitador lleva además una copia bajada hasta sonar igual de fuerte que el original, porque lo más fuerte casi siempre parece mejor y eso engaña al oído.

---

## 8. El códec nuevo

[`volumen/codec_nuevo/`](volumen/codec_nuevo/LEEME-VOLUMEN.md) es FLOW más un archivo nuevo (`volume.py`) y cambios en `flow.py`. Lo que la auditoría comprobó usándolo desde la línea de comandos, como lo usaría cualquiera:

| Comprobación | Resultado |
| :--- | :--- |
| Sin opciones de volumen escribe lo mismo que el FLOW de antes | Idéntico byte a byte (1 325 760 B) |
| Limitador con el original guardado | 1 325 784 B: exactamente 24 bytes de más. Al deshacer devuelve el original; al aplicar devuelve el mismo audio que entregó el juez |
| Subida exacta hasta el tope | 1 363 911 B, y al deshacer devuelve el original |
| Pruebas automáticas del juez | 7 de 7 pasan, 0 fallos |

Y lo que el códec **se niega** a hacer, porque no podría deshacerlo:

| Petición | ¿Se negó? |
| :--- | :--- |
| Bajar el volumen en modo exacto (crea choques) | Sí |
| Subir 3 dB en modo exacto (satura 1 528 muestras) | Sí |
| Subir exacto pasando de −1 dBFS sin pedir permiso | Sí |
| Limitar sin guardar el original y sin permiso explícito | Sí |

---

## 9. La postura sellada de Claude contra el resultado

| # | Lo que se selló antes | Lo que salió | ¿Acertó? |
| :--- | :--- | :--- | :--- |
| 1 | Subir (ganancia de 1 o más, sin saturar) no junta muestras: es reversible | Teorema y 0 choques en 65 536 valores | Sí |
| 2 | Bajar el volumen sí junta muestras | Teorema; 66 choques con solo ×999 / 1000 | Sí |
| 3 | En este tramo solo caben unos 0,7 dB | +0,7429 dB | Sí |
| 4 | La forma más limpia es guardar la ganancia como un número, en menos de 16 bytes; el juez la elegirá | El juez la eligió como la mejor. La receta pesa 24 bytes, no menos de 16 | La idea sí; el tamaño no |
| 5 | Limitar o comprimir es con pérdida | El audio limitado no regresa sin el original o sin una ficha de megas | Sí |
| 6 | Guardar en 24 bits pesa más que 16 bits más el número | 2 778 190 B contra 1 325 784 B | Sí |

La postura decía que perdía si se demostraba que subir sin saturar junta muestras, o que se puede subir más allá del margen sin ficha. No pasó ninguna de las dos.

---

## 10. Límites y lo que falta

- **Nadie lo ha escuchado.** Que un limitador no pase de −1 dBFS y no deje mesetas no prueba que suene limpio. Eso lo decide el oído, y la sala de escucha ya está lista para eso.
- **Un solo tramo de 15 segundos** de una sola pieza. El margen de +0,74 dB es de este tramo; otra música tendrá otro.
- **El juez y el constructor son el mismo sistema de IA**, y la auditoría la hizo otro sistema de IA. Falta revisión humana.
- Las filas marcadas `DEL JUEZ` no se repitieron en la auditoría.
- La extensión de volumen de esta apuesta vive en su propia copia, que se conserva como evidencia. Después se unió con las otras dos mejoras en [`flow-unido/`](flow-unido/LEEME.md). El códec publicado en `musica-flow/` sigue siendo el original.
- Guardar la ganancia como dato aparte no es una idea nueva: es lo que hacen ReplayGain y las etiquetas de sonoridad R128. Lo propio de este trabajo es demostrarlo en Lean, medir lo que cuesta cada alternativa y hacer que el códec se niegue a lo que no puede deshacer.

### Tres defectos del códec nuevo

Al abrir la solicitud de cambios en GitHub, la revisión automática de Codex señaló tres defectos en `volumen/codec_nuevo/`. La auditoría los reprodujo con [`volumen/lado-claude/reproducir_revision.py`](volumen/lado-claude/reproducir_revision.py), y los tres son ciertos. `EXACTO`

| Defecto | Qué pasa | Qué tan grave es |
| :--- | :--- | :--- |
| El techo del limitador solo mira las muestras | Con un tono muy agudo (12 kHz), el pico de muestra queda en −1,29 dBFS, pero la onda que pasa entre las muestras llega a +1,72 dBFS. El códec promete no pasar de −1 dBFS y no lo garantiza | En el tramo de música no pasó: ahí el pico entre muestras fue de −1,04 dBFS. Con sonidos muy agudos o sintéticos sí puede pasar |
| Una receta que baja el volumen no se puede aplicar | Se guarda y se deshace bien, pero al aplicarla el códec se niega, y su propio mensaje recomienda usar una receta | Es un error de programa: la receta conserva el original, así que no había razón para negarse |
| Las ganancias por debajo de −80 dB se convierten en −80 dB | Pedir −120 dB da −80 dB, sin aviso | Caso extremo: afecta a quien quiera dejar el audio casi en silencio |

El códec se publica tal como lo entregó el juez, sin corregir, porque es la evidencia de la apuesta. Ninguno de los tres defectos cambia lo medido en este veredicto. Los tres están corregidos en el códec unido, [`flow-unido/`](flow-unido/LEEME.md), que explica cómo y qué límite queda.

---

## 11. Cómo repetirlo

```bash
lean volumen/juez/pruebas/TeoremasVolumen.lean        # los 14 teoremas (Lean 4.36.0, sin Mathlib): código de salida 0
python -m unittest discover -s volumen/codec_nuevo/tests -v
python volumen/lado-claude/reproducir_revision.py     # los tres defectos conocidos, sin audio
```

Con el repo solo corren 5 de las 7 pruebas. Las otras dos comparan contra el FLOW original y usan el tramo de audio, que no está en el repo: son los segundos 101 a 116 de la pista 4 (con el WAV original, `ffmpeg -ss 101 -t 15 -i pista4.wav -f s16le -c:a pcm_s16le original.pcm` da la huella `d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05`). La guía de la carpeta dice dónde ponerlos: [`volumen/LEEME.md`](volumen/LEEME.md).

---

## 12. Trabajo previo y créditos

La sonoridad se midió con la norma ITU-R BS.1770 / EBU R128 tal como la implementa ffmpeg. La ganancia guardada como dato aparte viene de ReplayGain (2001) y de las etiquetas R128. Los limitadores con anticipación son técnica común de masterización. Los créditos generales, los autores previos y la condición de gobernanza del autor están en el [`README.md`](README.md). No se atribuye validación a ninguna persona: la revisión humana de este veredicto está pendiente.
