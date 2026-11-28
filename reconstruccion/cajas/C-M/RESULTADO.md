# Resultado de la caja M

**Resultado: los cinco teoremas y los dos controles están DEMOSTRADOS.**
`Demostracion.lean` compila con el compilador indicado y código de salida **0**.
No hay teoremas pendientes ni fue necesario presentar contraejemplos.

## Estado de cada enunciado

| Identificador | Enunciado | Estado | Axiomas que informa Lean |
| --- | --- | --- | --- |
| T1 | `gemelos_impiden_deshacer` | DEMOSTRADO | Ninguno |
| T2 | `pasos_reversibles_no_quitan_gemelos` | DEMOSTRADO | Ninguno |
| T3 | `mas_entradas_que_salidas` | DEMOSTRADO | `propext`, `Classical.choice`, `Quot.sound` |
| T4 | `ficha_minima` | DEMOSTRADO | `propext`, `Quot.sound` |
| T5 | `ficha_minima_en_bits` | DEMOSTRADO | `propext`, `Classical.choice`, `Quot.sound` |
| Control 1 | `control_reversible` | DEMOSTRADO | Ninguno |
| Control 2 | `control_ficha` | DEMOSTRADO | `propext`, `Quot.sound` |

## Qué dicen juntos los cinco teoremas — siete líneas

Si dos entradas distintas producen la misma salida, esa salida sola no permite recuperar siempre la entrada exacta.  
Esas entradas son los «gemelos»: el resultado ya no permite distinguir una de otra.  
Añadir un paso reversible antes y cualquier transformación después conserva un par de entradas que se confunden.  
Cuando hay más entradas posibles que salidas posibles, necesariamente aparece al menos uno de esos pares.  
Una ficha adicional puede guardar la información necesaria para distinguir las entradas.  
Para recuperar siempre la entrada, el número de salidas multiplicado por el número de fichas debe alcanzar el número de entradas.  
Expresado en bits, los bits de la ficha más los de la salida deben sumar al menos los bits de la entrada.

## Comprobación reproducible

Orden ejecutada desde esta carpeta:

```powershell
D:/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean.exe Demostracion.lean
```

La salida íntegra y el código de salida están en `compilacion.txt`.
El archivo final tiene **158 líneas**, no importa bibliotecas y no contiene huecos de demostración ni construcciones prohibidas.
Solo utiliza los axiomas estándar autorizados que se enumeran en la tabla.
Se conservaron los siete controles `#print axioms`.

Se compararon literalmente las dos definiciones y los siete enunciados con `material/Enunciado.lean`: son idénticos.
Se añadió únicamente un teorema auxiliar de conteo, `cota_inyectiva`, además de completar las demostraciones y ajustar el comentario inicial.
El auxiliar demuestra que una función que distingue todas sus entradas necesita suficientes salidas; se utiliza para T3 y T4.
T5 aplica T4 a cantidades que son potencias de dos.

Las huellas de todos los archivos protegidos por `SELLO-entrada.sha256` coinciden con las originales.
Las hipótesis se escribieron y sellaron antes de la primera prueba o compilación; su huella sigue coincidiendo.
Las comprobaciones están registradas en `verificacion.txt`.
Se trabajó únicamente dentro de esta carpeta, salvo la ejecución autorizada del compilador, sin internet, servicios externos ni instalaciones.

## Archivos entregados y evidencia

- `HIPOTESIS-SELLADAS.md` y `HIPOTESIS-SELLADAS.md.sha256`: previsiones iniciales y su sello.
- `Demostracion.lean`: demostraciones completas.
- `compilacion.txt`: orden, salida del compilador y código de salida finales.
- `resultado.json`: resultado estructurado con el esquema solicitado.
- `RESULTADO.md`: este informe.
- `verificacion.txt`: comprobaciones de integridad y conservación de enunciados.
- `Consulta.lean`, `ConsultaAritmetica.lean`, `PruebaConteo.lean` y `compilacion-intento-1.txt`: archivos de trabajo conservados como evidencia.

La consulta inicial tuvo errores por una marca de codificación UTF-8 y nombres de teoremas no disponibles.
La primera prueba del auxiliar también rechazó la palabra `lemma`; se corrigió usando `theorem`.
Estos errores de preparación quedaron resueltos antes de la compilación final de la entrega.
