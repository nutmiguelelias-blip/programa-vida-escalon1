# Resultado — Caja M

## Estado de los teoremas

- T1 — `gemelos_impiden_deshacer`: **DEMOSTRADO** (sin axiomas)
- T2 — `pasos_reversibles_no_quitan_gemelos`: **DEMOSTRADO** (sin axiomas)
- T3 — `mas_entradas_que_salidas`: **DEMOSTRADO** (axiomas: `propext`)
- T4 — `ficha_minima`: **DEMOSTRADO** (axiomas: `propext`)
- T5 — `ficha_minima_en_bits`: **DEMOSTRADO** (axiomas: `propext`)
- Control 1 — `control_reversible`: **DEMOSTRADO** (sin axiomas)
- Control 2 — `control_ficha`: **DEMOSTRADO** (axiomas: `propext`, `Classical.choice`, `Quot.sound`)

## Qué dicen los cinco teoremas juntos (palabras llanas)

Si un proceso produce la misma salida para dos entradas distintas, ninguna función podrá deshacerlo y recuperar siempre la entrada exacta (T1).
Añadir pasos reversibles antes de ese cuello de botella o cualquier transformación después no elimina esa confusión: las entradas chocan igual (T2).
Y cuando hay más entradas posibles que salidas posibles, esos choques aparecen por fuerza, sin importar lo ingenioso que sea el proceso (T3).
Por eso, para recuperar la entrada exacta hace falta guardar aparte una ficha auxiliar con suficientes valores posibles: el total de entradas no puede superar las salidas multiplicadas por las fichas (T4).
Si medimos todo en bits, la regla se simplifica a una cuenta directa: los bits de entrada no pueden superar los bits de salida más los bits de la ficha (T5).
En conjunto, prueban que un embudo destruye información de forma irrecuperable solo con la salida y fija exactamente cuánta información extra hace falta guardar para poder dar marcha atrás.

## Verificación de compilación y entregables

- Compilador: `D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe Demostracion.lean`
- Código de salida: `0` (registro completo en `compilacion.txt`).
- Líneas de `Demostracion.lean`: `264`.
- Axiomas usados en el archivo: solo estándar permitidos (`propext`, `Classical.choice`, `Quot.sound`), sin `sorry`, `admit`, `axiom`, `native_decide`, `bv_decide` ni `Lean.ofReduceBool`, y sin importaciones.
- Definiciones, enunciados y `#print axioms` preservados idénticos bloque a bloque respecto a `material/Enunciado.lean`.
- Hipótesis selladas: se cumplieron todas las predicciones de `HIPOTESIS-SELLADAS.md` (los siete enunciados eran verdaderos y T3 fue el que requirió más trabajo formal al construir el principio del palomar sin Mathlib).
