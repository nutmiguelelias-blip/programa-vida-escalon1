# HIPOTESIS-SELLADAS — Caja JUEZ-SEMILLA

Fecha de sellado previo a todo cálculo, compilación o medición: 2026-11-28.
Regla R5 y PACTO.md: este documento se escribe y se sella con SHA-256 ANTES de ejecutar cualquier comprobación, compilación en Lean, lectura de muestras PCM, medición de códecs o prueba experimental, y no se modificará después.

## Alcance previo leído (solo lectura de planteamiento)
Se han leído únicamente las instrucciones (`encargo.txt`, `PACTO.md`, `SELLO-entrada.sha256` cabecera) y los documentos de texto del expediente (`material/postura_A.md`, `material/entorno.txt`, `material/audio/geometria.json`, `material/herramientas/Teoremas.lean`, `material/herramientas/formula.py`, `material/herramientas/flow/README.md`, `flow.py`, `verbatim_flac.py` y los textos/scripts de `material/negativa/`). No se ha ejecutado todavía ningún cálculo, hash de verificación, compilación Lean ni lectura de `material/audio/original.pcm`.

## Hipótesis falsables antes de calcular

### H1 — Auditoría formal del Lean de la postura B
1. `material/negativa/pruebas/Negativa.lean` es la concatenación intacta de `material/herramientas/Teoremas.lean` y `material/negativa/pruebas/Adicionales.lean` (sin alterar definiciones ni enunciados base).
2. Al recompilarlo con el compilador de `material/entorno.txt` (`Lean 4.36.0`), compilará con código de salida `0`, `0` usos de `sorry`, `admit`, `axiom` o `native_decide`, `27` declaraciones auditadas y únicamente axiomas estándar (`propext`, `Classical.choice`, `Quot.sound`).
3. Matiz estructural esperado: en `Negativa.lean`, `no_recurrencia_un_estado` cubre la observación directa y `reversible_es_inyectiva` se prueba aparte; aunque la conclusión de B7 con observación biyectiva es matemáticamente correcta, conviene cerrar explícitamente su composición en nuestro propio archivo Lean de dictamen. Asimismo, `catalogo_finito` usa `Classical.choice`, pero admite una prueba totalmente constructiva.

### H2 — Auditoría empírica y computacional del alegato B
1. Todas las 17 afirmaciones declaradas en `material/negativa/resultado.json` (`B1`–`B11` y `A1`–`A6`) serán reproducibles con el mismo valor binario (`0` o `1`) al re-ejecutarlas de forma independiente en nuestra carpeta de trabajo, sin escribir nada dentro de `material/`.
2. En particular, se espera reproducir:
   - B6: las 5 transformaciones (`F` para `c ∈ {1, 36, 221, 250}` y `Toroide C-4`) son biyecciones exactas sobre las `65 536` palabras de 16 bits con `0` errores en ambos sentidos.
   - B7 y B8: existen certificados exactos de sucesores incompatibles en `original.pcm` (intercalado, izquierdo y derecho) y `0` recetas exactas en las `330` comprobaciones declaradas.
   - B9 y A2: los `4` archivos BGS1 de `19` bytes fallan sobre `original.pcm` con exactamente las diferencias registradas, mientras que los `6` controles sintéticos de `8 192` bytes reconstruyen exactamente.
   - B10: las `67` representaciones completas en `material/negativa/pruebas/` decodifican todas exactamente a los `2 880 000` bytes de `original.pcm`, con mínimo de B en `1 325 629` bytes (FLAC compacto nivel 12 exacto).
3. Si alguna comprobación discrepa (en tamaño, hash, axiomas, conteo o alcance), se registrará tal cual con `reproducido ≠ declarado` y causa documentada.

### H3 — Fallo del Juez sobre la postura A («Una semilla puede reconstruir todo»)
1. El fallo global sobre `postura_A` será `"depende"`: la frase literal sin fijar definiciones de «semilla» y «todo» es contingente (verdadera bajo unas definiciones razonables, falsa bajo otras).
2. Clasificación esperada por definición:
   - **Gana A**: (i) semilla sin restricción de brevedad para todo objeto finito (decodificador identidad); (ii) familia generadora / imagen de un generador determinista fijo (semillas diminutas de tamaño constante que reconstruyen salidas arbitrariamente grandes); (iii) objeto concreto comprimible (`original.pcm`) con semilla estrictamente menor que `2 880 000` bytes; (iv) secuencia infinita computable concreta evaluada posición a posición o por prefijos finitos; (v) enumeración secuencial del conjunto de todas las cadenas finitas sin selección.
   - **Gana B**: (i) compresión universal estricta `< n` bytes para todos los archivos de `n` bytes con decodificador determinista fijo (incluso parcial `Option` y con tiempo arbitrario); (ii) una única semilla fija produciendo ≥ 2 archivos distintos sin entrada adicional; (iii) inversión de colisiones o eliminación de la cota universal mediante transformaciones reversibles externas (`F`, `C-4`); (iv) contabilidad honesta si se intenta ocultar el coste en un decodificador o tabla a medida; (v) generación de `original.pcm` mediante recurrencia autónoma de un solo estado de 16 bits bajo cualquier observación biyectiva; (vi) cobertura de todas las secuencias booleanas infinitas mediante semillas finitas.
   - **Ganan ambas**: (i) semilla + ficha/residuo sobre todo el espacio de `a` bits (reconstrucción exacta universal posible si y solo si `a ≤ b + f`: A logra reconstruir todo con ficha y B fija la cota exacta); (ii) catálogo universal de cadenas finitas con selección por índice (A logra enumerar todo en un único catálogo; B demuestra que el índice de selección hereda el coste completo de `n` bytes).
   - **No gana ninguna**: (i) el enunciado literal sin definiciones (contingencia demostrable); (ii) la existencia de una semilla diminuta general (programa corto con estado/reloj arbitrario) para `original.pcm`, porque el conteo universal no refuta un objeto concreto aislado (demostrable en Lean) pero tampoco se dispone de tal programa corto.

### H4 — Formalización propia del Dictamen en Lean 4
Podremos construir y compilar en `pruebas/Dictamen.lean` (sin `sorry`, `admit`, `axiom` ni `native_decide`, usando solo axiomas estándar) pruebas completas para cada afirmación matemática del veredicto, incorporando explícitamente:
- decodificador parcial (`Option`) para semillas cortas;
- composición de no-recurrencia de un estado con cualquier observación inyectiva/biyectiva;
- equivalencia (`↔`) de reconstrucción con ficha (`a ≤ b + f`, necesidad y suficiencia constructiva);
- enumerador constructivo de todas las cadenas finitas sin `Classical.choice` y cota inferior de índices;
- no-refutabilidad de un archivo concreto fijo por conteo y ley de contabilidad conjunta `(decodificador, semilla)`;
- diagonalización directa sobre `List UInt8 → (Nat → Bool)` y contingencia del enunciado sin definiciones.

### H5 — Parte 2: Reconstructor (`reconstructor/`) y modo nuevo de FLOW (`codec_nuevo/`)
1. **Semillas diminutas que sí funcionan**: podremos reconstruir exactamente (byte a byte y SHA-256 verificado, con decodificador aislado de `material/audio/`) señales sintéticas de `8 192` bytes y de `2 880 000` bytes (mismo tamaño que `original.pcm`) a partir de semillas de ≤ `25` bytes para familias `F_{2c+1,c}`, `Toroide C-4` y `LCG16`.
2. **Caso `material/audio/original.pcm`**: podremos reconstruir exactamente los `2 880 000` bytes con verificación SHA-256 tanto con decodificador nativo puro Python/NumPy (`modelo + residuos`) como con FLAC compacto vía FFmpeg, declarando con exactitud cada byte de semilla y de código genérico aparte.
3. **Exploración experimental abierta (resultado no prejuzgado)**: exploraremos perfiles FLAC estándar adicionales en FFmpeg (p. ej. búsqueda de orden LPC, `cholesky`, `lpc_passes`, tamaños de bloque y particiones Rice) y predictores nativos (LPC/FIR/decorrelación estéreo + residuos LZMA) sobre `original.pcm`. Hipótesis falsable: es plausible ganar algunos kilobytes frente a los `1 325 629` B en FLAC o frente a los `1 658 191` B en residuo nativo propio (y `1 624 921` B en FLOW nativo), pero el resultado podría ser igual o menor por muy poco, y se reportará exactamente lo medido.
4. **Control incompresible**: sobre una señal de alta entropía sin generador registrado en el códec, el reconstructor recurrirá al modo `identidad`, ocupando `salida_bytes + cabecera`, ilustrando en vivo el límite de B.
5. **Nuevo modo en copia de FLOW (`codec_nuevo/`)**: añadiremos `--mode semilla` (y soporte en `encode-pcm`) sobre una copia limpia de `material/herramientas/flow/` sin modificar `material/`, manteniendo compatibilidad con los modos existentes y añadiendo detección exacta de semillas paramétricas (`storage = seed_parametric`) más la ruta óptima verificada por SHA-256 para audio real.
