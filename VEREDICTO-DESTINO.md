# Veredicto Final — Experimento Destino y Oráculo del Techo

**Fecha de cierre:** 2026-11-25  
**Encuadre científico:** Programa **V.I.D.A.** — **Escalón 1** (*«aprender a confiar en que una simulación dice la verdad»*).  
**Regla de honestidad:** lo medido se reporta con exactitud; las cláusulas predictivas que fallaron frente a controles duros se declaran `FALLA` sin suavizarlas; las especulaciones fuera de protocolo se marcan explícitamente.

---

## 1. Cadena de custodia del Pacto de la Caja Sellada

Todas las cajas concluyeron con código de salida `0` (`AVALANCHA_COMPLETA todas_terminaron=true` en `D:\antigravity-trabajo\destino\manifiesto.json`) y sus huellas de entrada (`SELLO-entrada.sha256`), hipótesis (`HIPOTESIS-SELLADAS.md.sha256`) y sobres `.zip` empaquetados por `sellar_sobre.py` permanecen íntegras:

| Caja / Pieza | Predicción / Entrada (SHA-256) | Hipótesis selladas (SHA-256) | Sobre `.zip` sellado y SHA-256 | Estado Pacto |
| :--- | :--- | :--- | :--- | :--- |
| **Predicción externa Destino** ([PREDICCION-SELLADA-destino.md](file:///D:/antigravity-trabajo/cajas/lado-orquestador/destino/PREDICCION-SELLADA-destino.md)) | `3e2a47a088849edfd874778922312a7046ace8e806383ab18cff0ee7356df2ef` | — | — | Sellada antes del cierre |
| **Predicción Oráculo** ([PREDICCION-SELLADA-oraculo.md](file:///D:/antigravity-trabajo/cajas/lado-claude/ciclo/PREDICCION-SELLADA-oraculo.md)) | Sellada en `lado-claude/ciclo/` | — | — | Sellada antes del cierre |
| **D1-lean** ([RESULTADO.md](file:///D:/antigravity-trabajo/destino/D1-lean/RESULTADO.md)) | Entrada `eb9f965a...` (OK) | `b675dfb386bb0d798c8aefa1e82292b1c22ff7035bf9e451fa1bf96ba7e0ea08` | `sobre-D1-lean-20261125-2250.zip` (11 arch.) — `124ca45e9e5b9b434017e7064666d588563a391a51468e819d3fa0b8f83241b0` | Auditado en limpio (`--causa c`, Lean 4 OK) |
| **D2-rtl** ([RESULTADO.md](file:///D:/antigravity-trabajo/destino/D2-rtl/RESULTADO.md)) | Entrada `eb9f965a...` (OK) | `5711b98a10b23ac1e5cdcacf4a9b19ab1e69797db341ef1cb585c7538877c184` | `sobre-D2-rtl-20261125-2315.zip` (127 arch.) — `4c4d75db908bd703996bf6745e8161fb1633f8edee9bf2d6d953733db3e30dd4` | Cerrada y sellada sin abrir internos |
| **D3-cuantico** ([RESULTADO.md](file:///D:/antigravity-trabajo/destino/D3-cuantico/RESULTADO.md)) | Entrada `eb9f965a...` (OK) | `1cb6fce3ee260166a9fc42df66a75a95b738209a9bdd1fade3082c904bce39f9` | `sobre-D3-cuantico-20261125-2317.zip` (17 arch.) — `004de5b233f649f2acb134e152b7e5b5075771aa4a7700e6b782aef5a0d8a022` | Cerrada y sellada sin abrir internos |
| **D4-fisica** ([RESULTADO.md](file:///D:/antigravity-trabajo/destino/D4-fisica/RESULTADO.md)) | Entrada (2 archivos, OK) | `0366c6e2b83795e4fde03abc0ff41df9ce301fe9d9e2b63099bca71555f35e4e` | `sobre-D4-fisica-20261125-2315.zip` (12 arch.) — `03ac8aaee51f6fa6fbcadbe678a0b65ba5f91c1ba96218525aa36ab4b04fd6bf` | Cerrada y sellada sin abrir internos |
| **caja-negra-oraculo** ([RESULTADO.md](file:///D:/antigravity-trabajo/caja-negra-oraculo/RESULTADO.md)) | — | `3005d2e64f249b08047ceebc2f7d17f220adf5c69d4062ee559cae88fc651990` | `sobre-caja-negra-oraculo-20261125-2315.zip` (55 arch.) — `e51667e235420e31c7e52590f8204e299ace4f33f696430c592acf7987c11ef0` | Cerrada y sellada sin abrir internos |
| **caja-negra-red-3** ([RESULTADO.md](file:///D:/antigravity-trabajo/caja-negra-red-3/RESULTADO.md)) | — | `2e9d959db82c762f498c55d7ed86ebf154aa0e3a6dc41eb6f0fe01a6c26798` | `sobre-caja-negra-red-3-20261125-2250.zip` (18 arch.) — `c53f97be18fd2f7999d99f1d94d9755501739bc6e399a428ed67537163d2049e` | Cerrada y sellada sin abrir internos |

---

## 2. Evaluación frente a las predicciones selladas (`CUMPLE` vs `FALLA`)

### 2.1 Capas de Experimento Destino (`D1`–`D4`)

| Capa | Predicción sellada | Resultado observado y veredicto | Etiqueta epistémica |
| :--- | :--- | :--- | :--- |
| **D1-lean** | Prueba constructiva de biyección en Lean 4 para $\Phi_{a,c}$ ($k+1$ bits) y para $F_{3,1}$ ($k$ bits), más contraejemplo de colisión sin `sorry`/axiomas extra. | **`CUMPLE` (y supera el alcance esperado).** 35 teoremas compilados en Lean 4.36.0 (`7.23 s`, `EXIT_CODE=0`, 0 palabras prohibidas, axiomas únicamente dentro de `['Classical.choice', 'Quot.sound', 'propext']`; específicamente `[propext, Quot.sound]`/`[propext]`). Demuestra `deshacerPhi_Phi`, `Phi_deshacerPhi` y `PhiInt_biyectiva` en `Fin (2^k) × Fin 2` para **todo** entero $a, c$ y todo $k \ge 1$. Además generaliza a **toda la familia infinita $F_{2c+1, c}$** ($a = 2c+1$, incluyendo $F_{3,1}$ y $F_{73,36}$) sin bit auxiliar vía $F(\bar{h}) = F(h) \oplus 2^{k-1}$, con contraejemplo explícito $F_{5,0}$ en $k=3$. | `DEMOSTRADO` |
| **D2-rtl** | En iCE40-HX8K (`yosys` + `nextpnr-ice40` + `iverilog/vvp`), el regreso reversible detecta el 100 % de errores inducidos en `y`; además V5 ahorraría área frente al regreso completo $g$ y $F_{3,1}$ ahorraría más. | **`CUMPLE PARCIAL` (`CUMPLE` detección + `F_{3,1}`, `FALLA` ventaja de área de V5 sobre $g$).** <br>• **Exhaustivo:** 0 errores y 0 falsas alarmas (`k=8`: 256 y 65 536 casos `(h,c)`; `k=16`: 65 536 casos). <br>• **Inyección de fallos ($k=8$, todas las redes post-síntesis):** **100.00 %** de `y` erróneos detectados (0 escapes silenciosos en A, B, C, D; 100 % fuera de `u_cmp`; detección global SA0/SA1 con ≥1 entrada: A 95.76 % [113/118], B 93.29 % [153/164], C 93.24 % [69/74], D 92.95 % [145/156]). <br>• **Área y Fmax ($k=8$ / $k=16$):** <br>&nbsp;&nbsp;- **(A) DMR:** `49 LUT4 / 67 LCs / 170.27 MHz` ($k=8$) y `119 LUT4 / 153 LCs / 115.21 MHz` ($k=16$). <br>&nbsp;&nbsp;- **(B) V5 + refwd completo (`F(h_hat)==y`):** `72 LUT4 / 90 LCs / 80.44 MHz` ($k=8$) y `198 LUT4 / 232 LCs / 41.52 MHz` ($k=16$) — **más área que D ($g$)** (`72 > 63`, `198 > 152`) → **la cláusula de menor área de V5 frente a $g$ `FALLA`**. <br>&nbsp;&nbsp;- **(C) $F_{3,1}$ (0 bits):** **`31 LUT4 / 51 LCs / 112.57 MHz`** ($k=8$, **−36.7 % LUT4** vs DMR) y **`71 LUT4 / 107 LCs / 62.08 MHz`** ($k=16$, **−40.3 % LUT4** vs DMR). <br>&nbsp;&nbsp;- **(D) $g$ ($k$ bits):** `63 LUT4 / 82 LCs / 109.47 MHz` ($k=8$) y `152 LUT4 / 187 LCs / 75.39 MHz` ($k=16$). <br>• DMR sigue siendo el más rápido en frecuencia máxima (`170.27` / `115.21 MHz`). | `MEDIDO` |
| **D3-cuantico** | Simulador de vector de estado exacto (`complex128`) sobre puerta reversible `X/CNOT/Toffoli`: 0 errores, unitariedad $\|U^\dagger U - I\|_\infty = 0$, pureza tras descomputación y ventaja de ancillas de salida / compuertas de V5 ($\Phi_{73,c}$) frente a Bennett+Cuccaro ($g_{73,c}$). | **`CUMPLE` (con empate exacto en pico de qubits para $T=1$ y sorpresa favorable en CNOTs).** Peak RSS `292.2 MB`, `18.24 s` para $k \in \{4,6,8\}$ comparando (1) $g_{2,c}$, (2) $F_{3,1}$, (3) V5 ($\Phi_{73,c}$), (4) $g_{73,c}$: <br>• **Exactitud y pureza (12 casos):** `0/2^k` errores (`0/2^{k+1}` en $\Phi$), $\|U^\dagger U - I\|_\infty = 0.0$, infidelidad $1 - F \le 1.33\times 10^{-15}$, entropía residual $S(\rho_{\text{work}}) \le 1.28\times 10^{-15}$ bits y $S(\rho_{\text{anc final}}) \le 1.60\times 10^{-15}$ bits; multirronda ($k=4, T=3$) con *phase kickback* y error $3.3\times 10^{-16}$. <br>• **Recursos en $k=8, T=1$:** <br>&nbsp;&nbsp;- $g_{2,151}$: **12** qubits pico (0 salida, 4 trabajo), **9** Toffoli / 63 T, 20 CNOT, profundidad 28. <br>&nbsp;&nbsp;- $F_{3,1}$: **12** qubits pico (**0 salida**, 4 trabajo; **constante en $T$ rondas**), 16 Toffoli / 112 T, 134 CNOT, profundidad 141. <br>&nbsp;&nbsp;- V5 ($\Phi_{73,151}$): **17** qubits pico en $T=1$ (**1 salida**, 8 trabajo; escala $16+T \to 24$ en $T=8$), 19 Toffoli / 133 T (**−17.4 %** vs $g_{73}$; −50 % en $k=4$, −28.6 % en $k=6$), 105 CNOT, profundidad 107 (profundidad Toffoli 12 vs 23). <br>&nbsp;&nbsp;- $g_{73,151}$: **17** qubits pico en $T=1$ (8 salida, 1 trabajo; escala $9+8T \to 73$ en $T=8$), 23 Toffoli / 161 T, 82 CNOT, profundidad 64. <br>• 7/8 hipótesis internas de la caja `CUMPLE` (H7 `FALLA` a favor: V5 usó menos CNOTs de los predichos por el agente). El control simple $g_{2,c}$ ($a$ par) sigue ganando en costo puro de compuertas y profundidad para un solo paso. | `EXACTO` + `MEDIDO` |
| **D4-fisica** | Contabilidad física honesta (SI exacto) mostrando dónde Landauer da ventaja teórica y dónde CMOS/FPGA actuales gastan más energía por guardar y descomputar `ficha`. | **`CUMPLE` (4/4 hipótesis de la caja).** <br>• **Landauer SI:** $E_1(300\text{ K}) = 2.870979\times 10^{-21}\text{ J/bit}$; $E_1(15\text{ mK}) = 1.435489\times 10^{-25}\text{ J/bit}$ (factor Carnot $20\,000\times$ anula la ganancia criogénica al traer el calor a 300 K). <br>• **Hardware real actual:** CPU i5 real gasta de $3.20\times 10^{13}\times$ a $5.07\times 10^{18}\times$ sobre Landauer. En FPGA iCE40 ($k=16$), la autovigilancia con ficha+regreso añade **$+62.7\,\%$ a $+138.9\,\%$** de celdas activas ($\sim 10^9\times$ más energía capacitiva que Landauer). <br>• **Umbral físico exacto:** el ahorro neto solo aparece cuando la disipación por celda cae por debajo de $\alpha_{\text{cruce}} = \Delta H / \Delta G = 0.02217\, k_B T \ln 2 = 0.01537\, k_B T$/celda ($6.37\times 10^{-23}\text{ J}$ a 300 K). <br>• **Excepción sin ficha:** $F_{3,1}$ de un paso alcanza $H = 0$ con $\Delta G = 0$ (sin guardar ni devolver bit auxiliar). | `EXACTO` + `MEDIDO` + `CONOCIDO` |

### 2.2 Oráculo del Techo (`caja-negra-oraculo`)

- Evaluó **2 851 115 908** programas distintos.
- **`O1` `FALLA`:** se predijo techo real $Q < 0.98$, pero el techo exacto resultó **`Q = 1.0000000000`** ($H=0, A=1$), alcanzado ya desde longitud **$L=4$** (dos programas $\mathbb{F}_2$-afines: `[G(504,504), XSR(7), XSL(6), XSR(4)]` y `[XSR(4), F(2,0), G(32,256), F(4,256)]`) y también en $L=5, 6$ (incluidos programas estrictamente no lineales).
- **`O2` `CUMPLE`:** todo programa biyectivo alcanza entropía de colisión exactamente $H=0$.
- **`O3` `CUMPLE`:** Régimen B (`0.9812`–`0.9818`) quedó dentro de `0.019` del techo real exacto (`1.0000`), mejor que el margen predicho de `0.05`.

---

## 3. Hallazgo integrador: convergencia ciega de 5 cajas sobre la familia infinita $a = 2c + 1$

Sin que ninguna caja conociera los resultados de las demás, cinco cajas independientes convergieron exactamente sobre la misma estructura matemática y operativa:

1. **`caja-negra-pi`:** observó empíricamente que $F_{3,1}(h) = ((3h+1)\bmod 2^k) \oplus (h \gg 1)$ es biyección exacta sin bits auxiliares para $k = 1\dots 16$.
2. **`D1-lean`:** demostró en Lean 4 que eso no es una casualidad de $a=3, c=1$, sino una propiedad estructural de **toda la familia infinita $a = 2c + 1$** ($F_{2c+1, c}$, por simetría $F(\bar{h}) = F(h) \oplus 2^{k-1}$) para **todo $k \ge 1$**.
3. **Cierre directo de la nota abierta de `D3-cuantico`:** el agente de `D3-cuantico` señaló en su `RESULTADO.md` la duda abierta de si el parámetro estrella del proyecto ($a = 73$) podría hacerse reversible sin bit auxiliar (`0` ancillas). **`D1-lean` respondió la pregunta desde otra caja sellada:** para $a = 73$, basta $c = (73 - 1)/2 = 36$, es decir, **$F_{73, 36}$ es biyección exacta de 0 ancillas para todo $k \ge 1$**.
4. **`caja-negra-oraculo`:** al barrer el espacio completo de programas cortos, tanto el óptimo global exacto en $L=1$ (`F(501, 250)`, $Q = 0.80328125$, donde $501 = 2\cdot 250 + 1$) como el óptimo global exacto en $L=2$ sobre $4.41\times 10^{12}$ pares (`[F(443, 221), XSR(3)]`, $Q = 0.9515625$, donde $443 = 2\cdot 221 + 1$) pertenecen exactamente a esa familia $a = 2c + 1$.
5. **`D2-rtl` y `D3-cuantico`:** muestran el efecto físico de eliminar la ficha en esa familia: en silicio clásico iCE40, $F_{3,1}$ recorta **−36.7 %** ($k=8$) y **−40.3 %** ($k=16$) de LUT4 frente a duplicar módulos (DMR) con 100 % de cobertura de error; y en simulación cuántica reversible mantiene **12 qubits pico constantes** para cualquier número de rondas $T$ con pureza numérica total.

---

## 4. Qué gana realmente y dónde siguen ganando los controles duros

| Pregunta | Lo que sí funciona (`DEMOSTRADO` / `EXACTO` / `MEDIDO`) | Dónde gana el control duro |
| :--- | :--- | :--- |
| **¿Se puede comprobar o revertir con exactitud sin basura residual?** | Sí: $\Phi_{a,c}$ ($k+1$ bits) y $F_{2c+1,c}$ ($k$ bits) están demostrados en Lean 4; $k=8,16$ en RTL y $k=4,6,8$ en simulación cuántica tienen `0` errores y pureza $< 1.6\times 10^{-15}$ bits. | Para computación unidireccional sin requerir reversibilidad matemática, los esquemas clásicos no reversibles no pagan el costo del camino inverso. |
| **¿Ahorra silicio en FPGA?** | **Solo con familia 0-ancilla ($F_{3,1}$):** 31 vs 49 LUT4 ($k=8$) y 71 vs 119 LUT4 ($k=16$) frente a DMR, con 100 % de detección de fallos en `y`. | **V5 + refwd completo perdió en LUT4 frente a $g$ y DMR**, y **DMR gana en Fmax** (`170.27 MHz` y `115.21 MHz`). |
| **¿Ahorra qubits y compuertas cuánticas?** | V5 reduce Toffoli/T frente a $g_{73,c}$ (−17.4 % en $k=8$ hasta −50 % en $k=4$) y crece en multirronda como $16+T$ frente a $9+8T$; $F_{3,1}$ se mantiene constante en 12 qubits. | En $k=8, T=1$, V5 empata en pico de qubits (17) con $g_{73,151}$; y para $a$ par ($g_{2,151}$), el diseño simple de $a=2$ gana en Toffoli (9), CNOT (20) y profundidad (28). |
| **¿Ahorra energía en CMOS/FPGA actual?** | **No.** Permite diseñar arquitecturas listas para regímenes casi adiabáticos cuando el costo por celda sea $< 0.01537\, k_B T$. | Hoy en FPGA añade **+62.7 % a +138.9 %** de celdas activas y en CPU i5 la escala real supera en $10^{13}\times$–$10^{18}\times$ al límite de Landauer. |

---

## 5. Estado del programa V.I.D.A. tras el cierre de Destino

- **Escalón 1 (*confianza verificada de extremo a extremo en simulación, lógica y prueba formal*):** **COMPLETO Y CERRADO** bajo Pacto de la Caja Sellada.
- **Siguientes pasos pendientes de autorización explícita de Miguel (`sí`):**
  1. Relanzar `paper-corrector` (`D:\antigravity-trabajo\paper-corrector\`) con Gemini para corregir las 37 alertas numéricas, integrar `D1`–`D4`, `oraculo`, `red-3`, el hallazgo de $F_{2c+1,c}$, `PREVIOS.md` y la condición de gobernanza/regalías/licencias/autores previos.
  2. Preparar el envío formal a Anthropic Research con toda la cadena de sobres sellados.
