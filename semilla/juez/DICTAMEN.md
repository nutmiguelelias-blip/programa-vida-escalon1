# DICTAMEN — Fallo del Juez en unos y ceros

**Caja:** `JUEZ-SEMILLA`  
**Pregunta juzgada (Postura A):** «Una semilla (seed) puede reconstruir todo.»  
**Fallo global sobre Postura A:** **`depende`** (contingente sin definiciones; verdadera en regímenes concretos/generativos/sin cota de longitud, falsa como promesa universal de compresión estricta, unicidad múltiple o cobertura de todas las secuencias infinitas, y abierta para la complejidad descriptiva mínima absoluta de un archivo concreto como `material/audio/original.pcm`).

---

## 1. Objeto del dictamen e imparcialidad

Se someten a juicio:
- **Postura A** (`material/postura_A.md`): «Una semilla (seed) puede reconstruir todo.»
- **Postura B** (`material/negativa/`): alegato matizado con 17 afirmaciones binarias (`B1`–`B11`, `A1`–`A6`), formalización en Lean 4 (`Negativa.lean`) y experimentos sobre `material/audio/original.pcm`.
- **Tercera postura sellada (no mostrada):** al desconocer su contenido exacto, este dictamen particiona sistemáticamente todo el espacio lógico de definiciones razonables de «semilla» y «todo» —incluyendo semillas sin cota, compresión universal, generadores paramétricos, semillas con ficha/residuo, enumeradores de cadenas finitas, contabilidad de decodificadores a medida, secuencias infinitas y complejidad de un objeto concreto— respaldando cada decisión con una afirmación binaria (`1` o `0`) probada en Lean 4 (`pruebas/Dictamen.lean`) o mediante cálculo exacto reproducible.

---

## 2. Auditoría independiente del alegato B

La auditoría se ejecutó en `pruebas/auditar_B.py` sin modificar ningún archivo de `material/` (comprobado contra los 186 registros de `SELLO-entrada.sha256`).

### 2.1. Auditoría formal en Lean 4 (`material/negativa/pruebas/Negativa.lean`)
- **Concatenación intacta:** `Negativa.lean` coincide exactamente con `material/herramientas/Teoremas.lean` seguido de `material/negativa/pruebas/Adicionales.lean`. Ninguna definición ni teorema base fue alterado.
- **Recompilación independiente** con `Lean 4.36.0` (`pruebas/auditoria_B/lean_negativa_recompilado.log`): código de salida `0`, `27` declaraciones auditadas, `0` palabras prohibidas (`sorry`, `admit`, `axiom`, `native_decide`), `0` apariciones de `sorryAx`.
- **Axiomas utilizados:** exclusivamente estándar (`Classical.choice`, `Quot.sound`, `propext`). Doce declaraciones dependen de cero axiomas.

### 2.2. Auditoría de las 17 afirmaciones declaradas por B

| ID | Tipo | Declarado | Reproducido | Coincide | Evidencia reproducida por el Juez |
|---|---|---:|---:|---|---|
| `B1` | lean | `1` | `1` | Sí | Recompilado: `Negativa.cuenta_exacta`, `Negativa.no_cobertura_corta` (extendido por el Juez a decodificadores parciales `Option`). |
| `B2` | lean | `0` | `0` | Sí | Recompilado: `Negativa.semilla_fija_unica` (cero axiomas). |
| `B3` | lean | `1` | `1` | Sí | Recompilado: `Negativa.colisiones_irrecuperables` (cero axiomas). |
| `B4` | lean | `0` | `0` | Sí | Recompilado: `Negativa.transformar_no_separa` (cero axiomas). |
| `B5` | lean | `1` | `1` | Sí | Recompilado: `Negativa.bits_laterales_necesarios`. |
| `B6` | calculo | `1` | `1` | Sí | Comprobación exhaustiva sobre las 65 536 palabras de 16 bits para `F_1, F_36, F_221, F_250` y `Toroide C-4`: 65 536 distintas y 0 errores en ambos sentidos. |
| `B7` | calculo | `0` | `0` | Sí | Verificados los 3 certificados exactos en `original.pcm`: intercalada (`i=8090, j=22880`, estado `0 -> 3436/6651`), izquierda (`4045/11440`, `0 -> 373/516`), derecha (`32488/69250`, `0 -> 65520/65166`). |
| `B8` | calculo | `1` | `1` | Sí | Re-ejecutadas las 330 pruebas sobre 3 secuencias × 11 observaciones biyectivas: `0` éxitos exactos. |
| `B9` | calculo | `1` | `1` | Sí | Regeneradas y verificadas las 4 semillas BGS1 de 19 bytes (`modos 0..3`): todas fallan con el recuento exacto de diferencias (`1 439 976`, `1 439 981`, `1 439 975`, `1 439 975`) y el mismo SHA-256 de salida. |
| `B10` | medicion | `1` | `1` | Sí | Decodificadas y comparadas byte a byte las 67 representaciones de B (`4` FLOW, `6` FLAC, `57` BSE1): 67/67 idénticas a `original.pcm`; mínimo de B = `1 325 629` B. Re-codificación independiente desde cero reprodujo bit a bit `1 325 629` B (FLAC), `1 656 582` / `1 624 921` / `1 325 760` B (FLOW) y `1 658 191` B (BSE1). |
| `B11` | lean | `0` | `0` | Sí | Recompilado: `Negativa.diagonal_infinita`. |
| `A1` | lean | `1` | `1` | Sí | Recompilado: `Negativa.cada_objeto_tiene_semilla`, `Negativa.identidad_reconstruye`. |
| `A2` | calculo | `1` | `1` | Sí | Regenerados y verificados los 6 controles sintéticos BGS1 (`c ∈ {0, 1, 36, 221, 250, 65535}`): 19 B → 8 192 B exactos. |
| `A3` | lean | `1` | `1` | Sí | Recompilado: `Negativa.inyectiva_tiene_inversa`. |
| `A4` | lean | `1` | `1` | Sí | Recompilado: `Negativa.ceros_infinitos`. |
| `A5` | lean | `1` | `1` | Sí | Recompilado: `Negativa.generado_reconstruible`. |
| `A6` | lean | `1` | `1` | Sí | Recompilado: `Negativa.catalogo_finito`. |

**Conclusión de la auditoría:** **17/17 afirmaciones reproducidas con coincidencia exacta.** El alegato B es formal y empíricamente íntegro, no oculta fallos y declara sus límites honestamente.

### 2.3. Refinamientos y cierres formales aportados por el Juez
Aunque B no comete errores de falsedad, la auditoría detectó cinco puntos donde el dictamen del Juez refuerza o completa lo demostrado por B:
1. **B7 con observación biyectiva compuesta:** `Negativa.lean` probó `no_recurrencia_un_estado` (observación directa) y `reversible_es_inyectiva` por separado. En `pruebas/Dictamen.lean` se prueba directamente la composición `Dictamen.no_recurrencia_un_estado_con_biyeccion` (0 axiomas).
2. **Decodificadores parciales (`Option`):** `Dictamen.capacidad_parcial`, `Dictamen.imposible_acortar_todos_bytes_parcial` y `Dictamen.imposible_acortar_todos_bits_parcial` cierran la objeción de que un decodificador pueda rechazar semillas o no terminar en algunas entradas.
3. **Enumerador computable y cota de índices:** frente a `Negativa.catalogo_finito` (que usa `Classical.choose` para definir el decodificador), `Dictamen.enumConstructivo` es un enumerador **computable** y se prueba además `Dictamen.indice_catalogo_no_acorta_bytes`: seleccionar un archivo arbitrario del catálogo cuesta al menos `n` bytes en el índice.
4. **Equivalencia (`↔`) en ficha auxiliar y contabilidad del decodificador:** `Dictamen.reconstruccion_con_ficha_sii` prueba tanto necesidad como suficiencia constructiva de `a ≤ f + b`; `Dictamen.contar_decodificador_y_semilla_bits` prueba `a ≤ b_dec + b_sem` contra el truco de esconder datos en un decodificador a medida.
5. **Confirmación empírica de que `1 325 629` B no era un mínimo absoluto:** en la Parte 2, el Juez obtiene **`1 300 313` B** en FLAC estándar completo (`-25 316` B respecto a B), **`1 320 561` B** en FLAC Subset (`-5 068` B) y **`1 357 449` B** en puro Python/NumPy (`-300 742` B respecto a BSE1 de B y `-267 472` B respecto a FLOW `enigma-native`).

---

## 3. Veredicto en unos y ceros por definición de «semilla» y «todo»

Todas las pruebas formales residen en `pruebas/Dictamen.lean` (compilado con Lean 4.36.0, código de salida `0`, `31` declaraciones auditadas —`7` intactas de `Teoremas.lean` y `24` teoremas nuevos en `Dictamen`—, `0` `sorry`, únicamente axiomas estándar `propext`, `Classical.choice`, `Quot.sound`).

| # | Definición de «semilla» y «todo» | Gana | Afirmación binaria | Valor | Prueba respaldada |
|---|---|---|---|---:|---|
| **D1** | Semilla = cadena finita sin cota de longitud (decodificador identidad); Todo = cualquier cadena finita de bytes. | **A** | Existe un decodificador fijo (`id`) tal que toda cadena finita `x : List UInt8` posee una semilla `s` con `D(s) = x`. | `1` | Lean 4: `Dictamen.semilla_sin_cota_cubre_todo` (0 axiomas). |
| **D2** | Semilla = cadena estrictamente más corta (`|s| < n` bytes) bajo decodificador determinista fijo (incluso parcial); Todo = todos los archivos de `n` bytes (`256^n`). | **B** | Existe un decodificador determinista fijo (total o parcial) tal que todo archivo de `n` bytes tiene una semilla de estrictamente menos de `n` bytes. | `0` | Lean 4: `Dictamen.cuenta_exacta_bytes`, `Dictamen.imposible_acortar_todos_bytes_parcial` y `Dictamen.imposible_acortar_todos_bits_parcial`. |
| **D3** | Semilla = una única semilla fija sin entrada adicional bajo decodificador determinista; Todo = al menos dos archivos distintos (`x ≠ y`). | **B** | Una misma semilla fija `s`, sin entrada adicional, puede reconstruir dos objetos distintos `x ≠ y` bajo un decodificador determinista `D`. | `0` | Lean 4: `Dictamen.una_semilla_no_reconstruye_dos_distintos` (0 axiomas). |
| **D4a** | Semilla = estado inicial `0` de un enumerador computable fijo; Todo = listar/enumerar el conjunto de todas las cadenas finitas de bytes (sin selección de un elemento concreto). | **A** | Existe un enumerador computable fijo `enumConstructivo : Nat → CadenaFinita` que alcanza toda cadena finita de bytes en un paso finito `k`. | `1` | Lean 4: `Dictamen.enumerador_constructivo_sobreyectivo` y `Dictamen.enumListaBytes_sobreyectiva`. |
| **D4b** | Semilla = enumerador fijo + índice de selección `k`; Todo = cualquier archivo de `n` bytes seleccionado del catálogo. | **ambas** | Todo archivo aparece en el catálogo universal, pero seleccionar cualquier archivo de `n` bytes exige índices de hasta al menos `256^n - 1` (imposible acortar universalmente a `< n` bytes). | `1` | Lean 4: `Dictamen.enumerador_constructivo_sobreyectivo` + `Dictamen.indice_catalogo_no_acorta_bytes`. |
| **D5** | Semilla = parámetros diminutos de tamaño constante (`18–24` B); Todo = señales de longitud arbitraria (hasta `2 880 000` B) pertenecientes a la imagen `Im(G)` de un generador determinista fijo (`F_{2c+1,c}`, `Toroide C-4`, `LCG16`). | **A** | Existe un generador determinista fijo cuyas semillas de tamaño constante reconstruyen exactamente señales arbitrariamente largas dentro de `Im(G)` (demostrado formalmente y verificado en 18–24 B → hasta 2 880 000 B exactos). | `1` | Lean 4: `Dictamen.familia_generadora_si_reconstruye` (0 axiomas) + cálculo exacto en `reconstructor/` (`C4_2880k`, `F16_2880k`, `F16_8k`, `LCG16`, `F16_estereo`). |
| **D6** | Semilla = pareja `(salida b bits, ficha/residuo f bits)` declarada por separado; Todo = todos los objetos de `a` bits. | **ambas** | Existe reconstrucción exacta universal de todos los objetos de `a` bits con salida de `b` bits y ficha de `f` bits si y solo si `a ≤ f + b`. | `1` | Lean 4: `Dictamen.reconstruccion_con_ficha_sii` (equivalencia `↔`, necesidad por `ficha_minima_en_bits` y suficiencia constructiva). |
| **D7** | Semilla = salida de un embudo o código corto precedido/seguido por una biyección reversible (`F_{2c+1,c}`, `Toroide C-4`); Todo = todos los archivos del dominio. | **B** | Aplicar biyecciones reversibles externas permite invertir colisiones o cubrir todos los archivos de `n` bytes con semillas de menos de `n` bytes. | `0` | Lean 4: `pasos_reversibles_no_quitan_gemelos`, `Dictamen.biyeccion_no_crea_semillas` + comprobación exhaustiva B6 en 16 bits. |
| **D8** | Semilla = archivo autocontenido estrictamente más corto que `2 880 000` B con decodificador genérico que no consulta el original; Todo = todo el audio concreto `material/audio/original.pcm`. | **A** | Existe una semilla autocontenida estrictamente menor que `2 880 000` B que reconstruye byte a byte y con SHA-256 exacto todo `material/audio/original.pcm` (`1 300 329` B en `SEM1`/FLAC, `1 357 465` B en `SEM1`/LPC nativo puro Python+NumPy). | `1` | Cálculo exacto y decodificación aislada (con `material/audio/` bloqueado) en `reconstructor/` y `codec_nuevo/` (`pruebas/informe_parte2.json`). |
| **D9** | Semilla = estado inicial de 16 bits + transición fija + observación biyectiva fija (sin reloj ni memoria extra); Todo = `material/audio/original.pcm` (intercalado o cualquier canal). | **B** | `original.pcm` (intercalado, canal izquierdo o canal derecho) puede generarse como trayectoria de un único estado de 16 bits observado mediante una biyección fija. | `0` | Lean 4: `Dictamen.no_recurrencia_un_estado_con_biyeccion` (0 axiomas) + 3 certificados exactos verificados en `original.pcm`. |
| **D10** | Semilla = cualquier cadena finita de bytes (`List UInt8`); Todo = todas las secuencias booleanas infinitas (`Nat → Bool`). | **B** | Existe un decodificador `D : List UInt8 → (Nat → Bool)` que reconstruye todas las secuencias booleanas infinitas. | `0` | Lean 4: `Dictamen.diagonal_infinita_bytes` (y `Negativa.diagonal_infinita`). |
| **D11** | Semilla = regla finita `(x0, step)`; Todo = cualquier posición `k` o prefijo finito de una secuencia infinita computable concreta. | **A** | Una semilla finita determina exactamente toda posición `k : Nat` y todo prefijo finito de una secuencia infinita computable concreta (sin pretender terminar de emitir infinitos bits). | `1` | Lean 4: `Dictamen.semilla_finita_define_secuencia_concreta` (0 axiomas). |
| **D12** | Semilla = programa/semilla diminuta arbitraria (con estado/reloj libre en un lenguaje general); Todo = el archivo concreto `material/audio/original.pcm` (complejidad mínima absoluta / Kolmogorov). | **ninguna** | El conteo universal no refuta la existencia de una semilla corta para un archivo concreto aislado `x₀`, pero tampoco se dispone de ninguna semilla diminuta para `original.pcm` (0 éxitos en las familias ensayadas). | `1` | Lean 4: `Dictamen.conteo_no_refuta_objeto_concreto` (0 axiomas) + auditoría B8/B9 (0 recetas exactas). |
| **D13** | Semilla = pocos bits + decodificador o tabla elegidos a medida por archivo, bajo contabilidad honesta conjunta `(decodificador, semilla)`; Todo = todos los archivos de `a` bits. | **B** | Elegir entre `2^b_dec` decodificadores y `2^b_sem` semillas para cubrir todos los archivos de `a` bits sigue obligando a `a ≤ b_dec + b_sem` (trasladar información al decodificador no reduce el coste total). | `1` | Lean 4: `Dictamen.contar_decodificador_y_semilla` y `Dictamen.contar_decodificador_y_semilla_bits`. |
| **D14** | Enunciado literal de Postura A sin fijar definiciones de «semilla» ni de «todo». | **ninguna** | Sin fijar el dominio ni el espacio de semillas, la proposición es lógicamente contingente: admite modelos donde se cumple y modelos donde falla. | `1` | Lean 4: `Dictamen.contingencia_sin_definiciones`. |

### Resumen del fallo sobre Postura A
- **Fallo:** `depende`.
- **Condición exacta:**
  - **Verdadera (gana A)** cuando «todo» es un archivo finito concreto (con semilla suficiente, o incluso más corta si posee estructura explotable como `original.pcm`), la imagen de un generador determinista fijo (semillas diminutas de `18–24` B), el acceso por posición/prefijo a una secuencia computable concreta, o la enumeración del conjunto de cadenas finitas sin selección.
  - **Falsa (gana B)** cuando exige acortar universalmente todos los archivos de `n` bytes con decodificador fijo (total o parcial), obtener dos salidas distintas de una sola semilla fija, separar colisiones mediante biyecciones externas, evadir `a ≤ b_dec + b_sem` escondiendo tablas en el decodificador, cubrir todas las secuencias infinitas con semillas finitas, o generar `original.pcm` con un solo estado autónomo de 16 bits.
  - **Simultánea (ganan ambas)** en reconstrucción universal con semilla + ficha/residuo (`a ≤ f + b` necesaria y suficiente) y en selección por índice dentro del catálogo universal de cadenas finitas.
  - **Indeterminada / contingente (no gana ninguna)** en el enunciado sin definiciones y en la cuestión abierta de si existe un programa diminuto con estado arbitrario para el archivo concreto `original.pcm`.

---

## 4. Puente hacia la Parte 2 (lo que SÍ se puede armar)

El dictamen dicta exactamente qué es construible con rigor verificable:
1. **`reconstructor/` (formato `SEM1`):**
   - **Semillas diminutas que reconstruyen millones de bytes:** `18` B (`Toroide C-4`) y `20` B (`F_{2c+1,c}`) reconstruyendo `2 880 000` B exactos (mismo tamaño que `original.pcm`, expansión `160 000×` y `144 000×`), `52` B con SHA-256 embebido, más `20` B → `8 192` B, `22` B (`LCG16`) → `65 536` B y `24` B (`F16` estéreo) → `65 536` B.
   - **Caso real `material/audio/original.pcm` con contabilidad honesta:**
     - Modo nativo puro Python/NumPy (`nativo_lpc_residuo`, cero FFmpeg): separa `10 788` B de modelo LPC entero adaptativo + `1 346 661` B de residuos Golomb-Rice exactos + `16` B de cabecera = **`1 357 465` B** (`47.1342 %` del PCM).
     - Modo FLAC compacto Subset (`flac_compacto` subset): **`1 320 577` B** (`45.8534 %` del PCM).
     - Modo FLAC compacto completo (`flac_compacto` full): **`1 300 329` B** (`45.1503 %` del PCM; `1 300 313` B de flujo FLAC puro + `16` B de cabecera `SEM1`).
   - **Control incompresible (`incompresible_sha256`, `65 536` B):** cae automáticamente al respaldo `identidad` (**`65 552` B** = `65 536 + 16` B), exhibiendo empíricamente el muro de conteo de B.
   - Toda decodificación corre con `material/audio/` bloqueado por `sys.addaudithook` y comprobación SHA-256 obligatoria.
2. **`codec_nuevo/` (copia de FLOW con `--mode semilla` y `--mode semilla-nativa`):**
   - Conserva 100 % de compatibilidad hacia atrás con los `.flow` de FLOW original.
   - Comprime la señal `F_{2c+1,c}` de `2 880 000` B en **`136` B** (`.flow` completo con cabecera WAV y SHA-256 integrado, `storage = seed_parametric`).
   - Comprime `original.pcm` en **`1 357 580` B** en `--mode semilla-nativa` (puro Python+NumPy, `-267 341` B frente a FLOW `enigma-native`) y **`1 300 444` B** en `--mode semilla` (`-25 316` B frente a FLOW `enigma`).
