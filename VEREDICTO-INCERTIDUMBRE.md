# Veredicto — Caja Negra: Máxima Incertidumbre y Universos Biyectivos $F_{a,c}$

**Fecha de cierre:** 2026-11-27  
**Caja aislada:** `D:\antigravity-trabajo\caja-negra-incertidumbre`  
**Sobre sellado (`.zip`):** `D:\antigravity-trabajo\sobres\sobre-caja-negra-incertidumbre-20261127-0950.zip` (`60` archivos)  
**Huellas SHA-256 verificadas bajo Pacto:**
- `PREDICCION-SELLADA-incertidumbre.md`: `699246f7abc47084f0ebcebf5a1d21cb6ba0555c315fdcfaa9775463b7ea03a7` (`OK`)
- `SELLO-entrada.sha256` (`material/`): `10/10` archivos intactos (`OK`, `0 __pycache__`)
- `HIPOTESIS-SELLADAS.md`: `e1f9fcd5ba4c63a4835979b3fafd96d2fd2dfe44f9d5b76503ec774a9222623a` (`OK`)
- `sobre-caja-negra-incertidumbre-20261127-0950.zip`: `b6c196d16452237517c65f80c6099fcd521661ace96141285c922de9c51bebc4` (`OK`)

---

## 1. Tabla de veredicto frente a la predicción sellada (`P1`–`P4`)

| # | Predicción sellada (orquestador) | Resultado ciego medido / demostrado | Veredicto |
|---|---|---|---|
| **P1** | Existen pares biyectivos $(a,c)$ fuera de $a \equiv 2c+1 \pmod{2^k}$, con densidad total $< 10\%$ en $k=8$ (`< 6,554 / 65,536`). | **EXACTO:** De `65,536` pares en $k=8$, **`1,584` (`2.417 %`)** son biyectivos (`256` en $a \equiv 2c+1$ y **`1,328` fuera**). Sorpresa estructural: **`0`** pares impares fuera de $2c+1$; el **`100 %`** de los pares extra tienen **$a$ par** ($a = 2^{k-1}$ o $a \equiv \pm 2^v \pmod{2^{k-1}}$ con bloques congruentes de $c$). | **CUMPLE** |
| **P2** | En ruido criptográfico `U5` (`CSPRNG`, `1,920,000 B` PCM, $H > 7.99$), ningún códec sin pérdida comprime debajo del PCM; `FLOW` conserva `0` errores con sobrecarga $\le 256$ B sobre WAV. | **MEDIDO:** $H_{\text{raw}} = 7.999915\text{ bits/byte}$. `WAV = 1,920,044 B`, **`FLOW = 1,920,093 B` (`+49 B` sobre WAV, `0` errores)**, `zlib -9 = 1,920,596 B`, `ALAC = 1,921,698 B`, `FLAC = 1,936,757 B`. Ninguno comprime debajo del PCM. | **CUMPLE** |
| **P3** | `30/30` conversiones (`{U0..U5} × {WAV, FLOW, FLAC, ALAC, AIFF}`) mediante `adaptador_universal.py` mantienen idénticos `PCM SHA-256`, `Huella F_{3,1}` y `Huella C-4` (`0` errores). | **MEDIDO:** **`30/30`** pares régimen × códec verificados con `0` discrepancias en las 3 huellas. En `U3` (órbita $F_{3,1}$, $H = 7.998596\text{ bits/byte}$), `FLAC` y `ALAC` expanden la señal mientras `FLOW` la comprime `24.98×` (`76,872 B`, `0` errores). | **CUMPLE** |
| **P4** | Sobre la rampa `0..65535` ($k=16$), $T_{C4}$ produce entropía por byte $\ge 7.95$ bits/byte y `deshacer_toroide_C4` reconstruye `65,536/65,536` con `0` errores. | **EXACTO:** Tanto la rampa ordenada como la salida de $T_{C4}$ alcanzan `8.00000000` bits/byte (`T_C4(0) = 42803`) y `deshacer_toroide_C4` recupera `65,536 / 65,536` palabras con `0` errores. | **CUMPLE** |

---

## 2. Descubrimientos clave del agente ciego (incluida refutación honesta de `H1.3`)

1. **Clasificación aritmética completa en $k \in \{2,\dots,8\}$ (`EXACTO` / `DEMOSTRADO`):**
   - El agente ciego predijo en su hipótesis sellada **`H1.3`** que la paridad impar de $a$ sería necesaria o mayoritaria y que la densidad sería una constante asintótica. **Esa hipótesis propia (`H1.3`) resultó `REFUTADA` con total transparencia:**
   - **Ningún** entero impar fuera de $a \equiv 2c + 1 \pmod{2^k}$ produce una biyección ($0$ casos en $k=2..8$).
   - **Todos** los pares biyectivos fuera de $a \equiv 2c + 1 \pmod{2^k}$ (`4, 16, 48, 112, 272, 560, 1,328` para $k=2..8$) tienen **$a$ par**, porque para $a = 2d$ el mapa $F_{2d,c}(2m+b) = ((2am + ab + c) \bmod 2^k) \oplus m$ forma una *T-function* cuya proyección de $k-1$ bits bajos es **siempre biyectiva** para todo $c$, y la biyectividad global depende únicamente de que el bit más significativo ($k-1$) separe las ramas $b=0$ y $b=1$.
   - Esto revela **dos familias disjuntas de «universos» biyectivos**:
     - La **familia afín impar** $a \equiv 2c + 1 \pmod{2^k}$ (`2^k` pares, utilizada en `FLOW` / `F_{3,1}` / `F_{73,36}` / `C-4`), y
     - La **familia *T-function* par** ($a = 2^{k-1}$ para todo $c$, o $a \equiv \pm 2^v \pmod{2^{k-1}}$ con $c$ en bloques congruentes módulo $2^m$).
2. **Límite físico-informacional bajo máxima incertidumbre (`U5` CSPRNG, `MEDIDO`):**
   - Ningún algoritmo reversible puede violar el teorema de compresión de Shannon ($H = 7.999915\text{ bits/byte}$ en `U5`); `FLOW` lo detecta, cambia a almacenamiento `literal` exacto (`+49 B` sobre WAV, `0` errores) y supera en menor sobrecarga a `zlib -9`, `ALAC` y `FLAC`.
   - Por contraste, cuando la señal aparenta máxima entropía marginal ($H = 7.998596$) pero posee estructura determinística oculta (`U3`, órbita $F_{3,1}$ con periodo `30,736`), `FLOW` descubre el periodo exacto y reduce el archivo `24.98×` (`76,872 B` frente a `1,947,209 B` en FLAC) con `0` errores.

---

## 3. Límites explícitos

- La clasificación de todos los pares biyectivos fuera de $a \equiv 2c+1 \pmod{2^k}$ es **`EXACTO`** para $k \in \{2,\dots,8\}$ (y comprobada hasta $k=9$ por el agente ciego) y **`DEMOSTRADO`** en la reducción de dos ramas para todo $k \ge 2$; la fórmula cerrada de bloques congruentes de $c$ para todo $k \ge 10$ queda como pregunta abierta (`ESPECULATIVO` más allá de $k=9$) lista para prueba formal en Lean 4.
- Todos los resultados aplican a aritmética modular finita $\operatorname{Fin}(2^k)$ y codificación de señales discreta; no implican hipótesis físicas sobre multiversos ni superación de cotas entrópicas de Shannon.
