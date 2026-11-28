# Hipótesis selladas — Caja M

*Escrito antes de redactar demostraciones ni ejecutar el compilador de Lean 4.*

## Valoración de los enunciados

Creo que los siete enunciados de `material/Enunciado.lean` (los cinco teoremas T1–T5 y los dos controles) son **verdaderos** tal como están escritos, sin excepciones ni casos borde que los invaliden:

1. **T1 (`gemelos_impiden_deshacer`)** — **Verdadero.** Si `x ≠ y` y `L x = L y`, cualquier `R` que cumpla `∀ z, R (L z) = z` produciría `x = R (L x) = R (L y) = y`, contradicción directa.
2. **T2 (`pasos_reversibles_no_quitan_gemelos`)** — **Verdadero.** Si `antes (antesInv a) = a` para todo `a`, entonces `antesInv` es inyectiva, luego `antesInv x ≠ antesInv y`; además `despues (L (antes (antesInv x))) = despues (L x) = despues (L y) = despues (L (antes (antesInv y)))`.
3. **T3 (`mas_entradas_que_salidas`)** — **Verdadero.** Principio del palomar finito para `Fin m → Fin n` con `n < m`. Incluso en el caso borde `n = 0`, `0 < m` provee un elemento en `Fin m` cuya imagen en `Fin 0` da contradicción. En el paso inductivo (`n + 1`), basta inspeccionar la imagen del último elemento de `Fin m`: si coincide con alguna entrada anterior ya hay gemelos; si no, se comprime `Fin (n + 1) \ {v}` en `Fin n` de forma inyectiva y se aplica la hipótesis inductiva.
4. **T4 (`ficha_minima`)** — **Verdadero.** Si fuera `t * n < m`, se puede empaquetar `(L x, ficha x)` en `Fin (t * n)` mediante `ficha x * n + L x`, aplicar T3 para obtener gemelos del mapa empaquetado, y recuperar igualdad de ambas componentes (o aplicar T1 con el decodificador por división y resto) para contradecir la recuperación exacta `R (L x) (ficha x) = x`. Los casos `m = 0`, `n = 0` y `t = 0` también se sostienen.
5. **T5 (`ficha_minima_en_bits`)** — **Verdadero.** Consecuencia directa de T4 aplicada a `m = 2^a`, `n = 2^b`, `t = 2^f`, junto con `2^f * 2^b = 2^(f + b)` y la monotonía estricta de `k ↦ 2^k` en `Nat`.
6. **Control 1 (`control_reversible`)** — **Verdadero.** Basta tomar `R = id`.
7. **Control 2 (`control_ficha`)** — **Verdadero.** Basta tomar `L x = x % 2`, `ficha x = x / 2` y `R l f = 2 * f + l` en `Fin 4` y `Fin 2`.

No espero necesitar ningún `Contraejemplo.lean`.

## Dificultad esperada (cuál costará más)

- **El que más costará:** **T3 (`mas_entradas_que_salidas`)**, porque el archivo es autónomo (sin Mathlib) y formalizar el principio del palomar en `Fin` desde cero exige cuidar la aritmética de cotas al extraer el último elemento, decidir si alguna entrada previa comparte su imagen y demostrar la inyectividad del encogimiento de codominio `Fin (n + 1) \ {v} → Fin n`.
- **Segundo en dificultad:** **T4 (`ficha_minima`)**, por la aritmética de cotas y unicidad de la representación `q * n + r < t * n` con `r < n` y `q < t` en Lean 4 base, aunque es directa una vez probado T3.
- **Tercero:** **T5 (`ficha_minima_en_bits`)**, que solo requiere propiedades elementales de potencias de 2 sobre `Nat` y llamar a T4.
- **Los más sencillos:** **T1**, **T2**, **Control 1** y **Control 2**, todos directos en pocas líneas.

## Expectativa sobre axiomas

Espero demostrar los siete enunciados de forma completamente constructiva (sin necesidad de axiomas, o a lo sumo usando únicamente axiomas estándar permitidos como `propext`, `Classical.choice` o `Quot.sound` si alguna táctica interna los invoca).
