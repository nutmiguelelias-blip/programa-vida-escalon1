# RESULTADO — JUEZ-SEMILLA

**Fallo sobre Postura A («Una semilla puede reconstruir todo»):** **`depende`**.  
La proposición sin definiciones es lógicamente contingente. Bajo definiciones precisas de «semilla» y «todo», el juicio en unos y ceros se particiona de forma exacta en cuatro regiones (`A`, `B`, `ambas`, `ninguna`), respaldadas por demostraciones formales en Lean 4 (`pruebas/Dictamen.lean`, `31` declaraciones, `0` `sorry`, axiomas estándar) y por cálculos exactos y reconstrucciones verificadas por SHA-256 (`reconstructor/` y `codec_nuevo/`).

**Verificación del alegato B (`material/negativa/`):** **17/17 afirmaciones reproducidas** (`B1`–`B11` y `A1`–`A6`) con coincidencia exacta en valores binarios, compilación en Lean 4, certificados de estado, pruebas paramétricas y decodificación byte a byte de las 67 semillas completas.

---

## 1. DEMOSTRADO — Auditoría de Lean 4 y teoremas del Dictamen

- **Auditoría formal de B (`material/negativa/pruebas/Negativa.lean`):**
  - Concatena intacta la copia literal de `material/herramientas/Teoremas.lean` con `material/negativa/pruebas/Adicionales.lean`.
  - Recompilado independientemente con `Lean 4.36.0` (`pruebas/auditoria_B/lean_negativa_recompilado.log`): código de salida `0`, **`27` declaraciones auditadas**, `0` usos de `sorry`, `admit`, `axiom`, `native_decide` ni `sorryAx`, unión de axiomas estrictamente estándar (`Classical.choice`, `Quot.sound`, `propext`).
- **Formalización propia del Juez (`pruebas/Dictamen.lean`, verificado en `pruebas/dictamen_lean_verificacion.json`):**
  - Concatena intacto `material/herramientas/Teoremas.lean` con `pruebas/Dictamen_Adicionales.lean`.
  - Compila con `Lean 4.36.0` con código de salida `0`, `0` advertencias, **`31` declaraciones auditadas** (`7` de `Teoremas.lean` + `24` en `namespace Dictamen`), `0` `sorry`/`sorryAx`, unión de axiomas estrictamente estándar (`Classical.choice`, `Quot.sound`, `propext`), con `9` teoremas totalmente libres de axiomas.
- **Leyes formales demostradas en el veredicto (`D1`–`D14` en `DICTAMEN.md` y `resultado.json`):**
  - **Gana A (`valor = 1`):**
    - `D1` (`Dictamen.semilla_sin_cota_cubre_todo`, 0 axiomas): sin cota de longitud, toda cadena finita de bytes tiene semilla bajo el decodificador identidad.
    - `D4a` (`Dictamen.enumerador_constructivo_sobreyectivo`, `Dictamen.enumListaBytes_sobreyectiva`): existe un enumerador **computable** fijo (`enumConstructivo`) que alcanza toda cadena finita de bytes en algún paso finito `k`.
    - `D5` (`Dictamen.familia_generadora_si_reconstruye`, 0 axiomas): para todo generador determinista fijo, semillas de tamaño constante reconstruyen trayectorias de longitud arbitraria en su imagen `Im(G)`.
    - `D11` (`Dictamen.semilla_finita_define_secuencia_concreta`, 0 axiomas): una semilla finita determina exactamente cada posición `k : Nat` y cada prefijo finito de una secuencia infinita computable concreta.
  - **Gana B (`valor = 0` o cota `valor = 1`):**
    - `D2` (`Dictamen.cuenta_exacta_bytes`, `Dictamen.imposible_acortar_todos_bytes_parcial`, `Dictamen.imposible_acortar_todos_bits_parcial`): `255 * semillasCortas n + 1 = 256 ^ n` y ningún decodificador determinista fijo —**incluso parcial (`Option`)**— cubre todos los archivos de `n` bytes con semillas de menos de `n` bytes (`valor = 0`).
    - `D3` (`Dictamen.una_semilla_no_reconstruye_dos_distintos`, 0 axiomas): una única semilla fija sin entrada adicional no puede producir dos archivos distintos bajo el mismo decodificador determinista (`valor = 0`).
    - `D7` (`pasos_reversibles_no_quitan_gemelos`, `Dictamen.biyeccion_no_crea_semillas`): rodear un embudo con biyecciones reversibles (`F_{2c+1,c}`, `Toroide C-4`) no separa colisiones ni permite acortar universalmente (`valor = 0`).
    - `D9` (`Dictamen.no_recurrencia_un_estado_con_biyeccion`, 0 axiomas): cierra explícitamente que si dos posiciones de una señal comparten estado pero tienen sucesores distintos, ninguna recurrencia autónoma de un estado observada mediante cualquier biyección fija puede generarla (`valor = 0` sobre `original.pcm`).
    - `D10` (`Dictamen.diagonal_infinita_bytes`): ningún decodificador `List UInt8 → (Nat → Bool)` cubre todas las secuencias booleanas infinitas (`valor = 0`).
    - `D13` (`Dictamen.contar_decodificador_y_semilla_bits`): esconder datos en decodificadores o tablas a medida sigue sujeto a `a ≤ b_dec + b_sem` (`valor = 1`).
  - **Ganan ambas (`valor = 1`):**
    - `D4b` (`Dictamen.enumerador_constructivo_sobreyectivo` + `Dictamen.indice_catalogo_no_acorta_bytes`): el catálogo universal existe, pero seleccionar cualquier archivo de `n` bytes traslada el coste completo de `n` bytes al índice `k`.
    - `D6` (`Dictamen.reconstruccion_con_ficha_sii`): equivalencia exacta (`↔`): reconstruir todos los archivos de `a` bits con salida de `b` bits y ficha/residuo de `f` bits es posible **si y solo si** `a ≤ f + b`.
  - **No gana ninguna (`valor = 1`):**
    - `D12` (`Dictamen.conteo_no_refuta_objeto_concreto`, 0 axiomas): el conteo universal no refuta la existencia de una semilla corta para un archivo concreto fijo `x₀`, pero tampoco existe semilla diminuta hallada para `original.pcm`.
    - `D14` (`Dictamen.contingencia_sin_definiciones`): sin fijar definiciones de «semilla» y «todo», el enunciado admite modelos verdaderos y falsos.

---

## 2. EXACTO — Auditoría computacional de B y verificación de semillas diminutas

- **Identidad de `material/audio/original.pcm`:** `2 880 000` bytes (`720 000` tramas estéreo PCM16 a `48 000` Hz), SHA-256 `d7bba9bb4850d67eb7f2af62b5db31ba7e3c130e850c54727e02b0d286428f05`.
- **Reproducción de B (`pruebas/auditoria_B/informe_auditoria_B.json`):**
  - `B6`: las 5 transformaciones (`F_1, F_36, F_221, F_250` y `Toroide C-4`) son permutaciones exactas de las `65 536` palabras de 16 bits (`0` errores en ambas composiciones).
  - `B7`: verificados los 3 certificados de sucesores distintos en `original.pcm`: intercalada (`i=8090, j=22880`, `0 → 3436 / 6651`), izquierda (`4045, 11440`, `0 → 373 / 516`) y derecha (`32488, 69250`, `0 → 65520 / 65166`).
  - `B8`: re-ejecutadas las `330` pruebas declaradas (`0` éxitos exactos).
  - `B9` y `A2`: regenerados y verificados los `4` fallos BGS1 de `19` B sobre `original.pcm` (exactamente `1 439 976`, `1 439 981`, `1 439 975` y `1 439 975` muestras distintas) y los `6` controles positivos sintéticos de `19` B → `8 192` B exactos.
  - `B10`: decodificadas y comparadas byte a byte las `67` semillas completas de B (`67/67` idénticas a `original.pcm`; mínimo de B = `1 325 629` B, SHA-256 `bbc9faed8afc269cea6305e6d53715788e4b2514dac1ecbb29c06b8f882277ef`). Re-codificación independiente desde cero reprodujo al byte `1 325 629` B (FLAC), `1 656 582` / `1 624 921` / `1 325 760` B (FLOW) y `1 658 191` B (BSE1).
- **Semillas diminutas construidas en `reconstructor/` y `codec_nuevo/` (reconstrucción exacta + SHA-256 verificado con `material/audio/` bloqueado):**
  - `sintetico_C4_2880k`: **`18` B** (`16` B cabecera + `2` B estado inicial `x0=4242`) → **`2 880 000` B** exactos (`160 000×`), SHA-256 `b195d1ec73984d56f8665ec1db22c0bc02563cb3732b96326c2bf343081b034d`.
  - `sintetico_F16_2880k`: **`20` B** (`16` B cabecera + `4` B `x0=12345, c=36`) → **`2 880 000` B** exactos (`144 000×`), SHA-256 `d020ccfbe7c92997ef7463383cdee09f9e579f783f5a0f5105e3853867a3238c`.
  - `sintetico_F16_2880k_con_sha256`: **`52` B** (`20` B + `32` B SHA-256 embebido) → **`2 880 000` B** exactos.
  - `sintetico_F16_8k`: **`20` B** → **`8 192` B** exactos (mismo SHA-256 que `control-F-221` de B: `56a11a0df82f3ede54e142c01606385565c5d83715cc22fd9e63278e53fb3d8a`).
  - `sintetico_LCG16_64k`: **`22` B** → **`65 536` B** exactos; `sintetico_F16_estereo_64k`: **`24` B** → **`65 536` B** exactos.
  - `flow_semilla_sintetico_F16_2880k` (`codec_nuevo/flow.py --mode semilla`): **`136` B** (envoltura `FLOWWAV1` completa con SHA-256 y cabecera WAV) → **`2 880 000` B** exactos (`storage = seed_parametric`).

---

## 3. MEDIDO — Tamaños reales sobre `material/audio/original.pcm` y control incompresible

Todas las reconstrucciones siguientes se verificaron byte a byte y por SHA-256 con el acceso a `material/audio/` bloqueado por `sys.addaudithook`:

| Caso | Formato / Modo | Semilla (bytes) | Salida (bytes) | % del PCM | Desglose / Nota de contabilidad | Exacto |
|---|---|---:|---:|---:|---|---|
| `original_pcm_flac_full` | `SEM1` / `flac_compacto` (full, `cholesky`, `fs=36000`) | **1 300 329** | 2 880 000 | 45.1503 % | 16 B cabecera + 42 B STREAMINFO + 1 300 271 B tramas FLAC (`-25 300` B frente a B; requiere FFmpeg). | Sí |
| `flow_semilla_original_pcm` | `FLOWWAV1` / `--mode semilla` (`pcm_flac`) | **1 300 444** | 2 880 000 | 45.1543 % | Incluye cabecera `FLOWWAV1`, SHA-256 integrado y cabecera WAV (`-25 316` B vs FLOW `enigma` de B). | Sí |
| `original_pcm_flac_subset` | `SEM1` / `flac_compacto` (Subset, `cholesky`, `fs=4096`) | **1 320 577** | 2 880 000 | 45.8534 % | Perfil estrictamente Subset FLAC (`-5 052` B frente a B). | Sí |
| Referencia B (ganador de B) | FLAC compacto `nivel-12-exacto` | 1 325 629 | 2 880 000 | 46.0288 % | Reproducido bit a bit en `pruebas/auditoria_B/reproducido/`. | Sí |
| `original_pcm_nativo_lpc` | `SEM1` / `nativo_lpc_residuo` (**puro Python+NumPy**) | **1 357 465** | 2 880 000 | 47.1342 % | **Cero FFmpeg.** 16 B cabecera + **10 788 B modelo LPC** + **1 346 661 B residuos Rice exactos** (`-300 726` B vs BSE1 de B). | Sí |
| `flow_semilla_nativa_original_pcm` | `FLOWWAV1` / `--mode semilla-nativa` (`seed_lpc_native`) | **1 357 580** | 2 880 000 | 47.1382 % | **Cero FFmpeg**, SHA-256 y WAV incluidos (`-267 341` B vs FLOW `enigma-native` de B). | Sí |
| Referencia B (FLOW nativo) | `FLOWWAV1` / `enigma-native` | 1 624 921 | 2 880 000 | 56.4209 % | Reproducido bit a bit. | Sí |
| Referencia B (BSE1 propio) | `BSE1` / `bse-0-1-3-1-2.bse` | 1 658 191 | 2 880 000 | 57.5761 % | Reproducido bit a bit. | Sí |
| `control_incompresible_64k` | `SEM1` / `identidad` (señal SHA-256-CTR no registrada) | **65 552** | 65 536 | 100.0244 % | 16 B cabecera + 65 536 B verbatim: ilustra empíricamente el límite de B. | Sí |

**Declarado aparte (contabilidad honesta):** los tamaños anteriores cuentan únicamente el archivo de semilla (cabeceras, parámetros de modelo, residuos exactos y, cuando aplica, SHA-256 embebido). El código genérico compartido —independiente del audio y sin muestras ni tablas del original— ocupa `33 704` B (`reconstructor/{reconstructor,formula,semilla_param}.py`), `48 744` B al sumar `semilla_lpc.py` (modo nativo) y `40 122` B + FFmpeg en modo `flac_compacto`, sobre el entorno compartido de `material/entorno.txt` (`Python 3.11.9`, `NumPy 2.4.6`, `FFmpeg 9.0.2`).

**Pruebas automáticas:** `12/12` pruebas unitarias aprobadas (`8/8` en `reconstructor/test_reconstructor.py`, `4/4` en `codec_nuevo/test_codec_nuevo.py`; registros completos en `pruebas/salida_pruebas_reconstructor.txt` y `pruebas/salida_pruebas_codec_nuevo.txt`), incluyendo compatibilidad hacia atrás con todos los `.flow` de B, verificación de fallo cerrado por corrupción o SHA-256 incorrecto, y prueba real en subproceso de que el `audit hook` lanza `PermissionError` al intentar leer `material/audio/original.pcm`.

---

## 4. ESPECULATIVO / NO DETERMINADO

- **Mínimo absoluto de `material/audio/original.pcm`:** los **`1 300 329` B** obtenidos en `SEM1`/FLAC (y `1 300 313` B de flujo FLAC puro) mejoran en `25 316` B al ganador de B, pero **no son un mínimo absoluto demostrado**. La complejidad descriptiva mínima (Kolmogorov) de un archivo concreto no es computable y las pruebas realizadas no determinan si `original.pcm` proviene de una grabación real o de algún sintetizador determinista con estado mayor de 16 bits.
- **Tercera postura sellada:** no ha sido vista; cualquier coincidencia o discrepancia con ella dependerá de cuál de las definiciones `D1`–`D14` adopte.
- **Universo físico:** no se modela ni se afirma nada sobre la reconstrucción de sistemas físicos reales.

---

## 5. Reproducción e integridad

Desde esta carpeta (`D:\antigravity-trabajo\apuesta-semilla\G-JUEZ`), todas las verificaciones se reproducen sin conexión a internet y sin modificar `material/`:

```powershell
# 1. Recompilar y auditar pruebas formales del Dictamen en Lean 4
python -B pruebas/compilar_dictamen_lean.py

# 2. Re-ejecutar la auditoría independiente completa del alegato B
python -B pruebas/auditar_B.py

# 3. Ejecutar todas las pruebas automáticas de reconstructor/ y codec_nuevo/
python -B pruebas/ejecutar_pruebas_parte2.py

# 4. Verificar sellos (SELLO-entrada.sha256, HIPOTESIS-SELLADAS.md.sha256), Lean y esquema de resultado.json
python -B pruebas/verificar_todo.py
```

**Integridad de cierre:** `HIPOTESIS-SELLADAS.md` (`53713d41be4db651087ab241c6135a98d0f79f2224551450426323bf55e004ff`) y sus sellos `.sha256` fueron creados antes de cualquier cálculo y permanecen intactos; `SELLO-entrada.sha256` (`186` archivos) y `material/` permanecen sin ninguna modificación ni archivo añadido.
