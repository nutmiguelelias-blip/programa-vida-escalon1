# Resultado — caja R

**MEDIDO — No se recuperó X.** La huella de `reconstruccion.pcm` no coincide
con la solicitada. Se entregan el mejor intento, los 100 volteos y dos PCM
distintos que producen exactamente el mismo MP3.

## Intento de reconstrucción

- EXACTO — Formato solicitado: PCM s16le, 48 000 Hz, dos canales intercalados,
  720 000 tramas, 1 440 000 muestras de 16 bits y 2 880 000 bytes (15 segundos).
- MEDIDO — `reconstruccion.pcm` es una copia byte a byte de `material/decodificada.pcm`
  y tiene el tamaño requerido. La decodificación independiente de `pista.mp3`
  mediante la receta coincide byte a byte con ese archivo: True.
- EXACTO — SHA-256 objetivo, según `objetivo.json`:
  `05d553ed469e646df58fa52a9ca6a258f285895fa13b9198fff7a3f08c425773`.
- MEDIDO — SHA-256 del intento:
  `bf83e7fbe3116d86c34c6a5576c044d97cc07e42cbb1f211c37aa8094e332201`.
- MEDIDO — `huella_acertada`: `false`.
- ESPECULATIVO — La salida del decodificador es mi mejor estimación disponible
  sin conocer cómo se generó X. No afirmo que minimice el error muestra por muestra
  frente al original, que no está disponible, ni que otras estimaciones no puedan mejorarla.

## Hipótesis y protocolo

EXACTO — Se crearon el borrador de este informe, las hipótesis y su sello antes
de ejecutar las mediciones. El valor esperado sellado de `volteos_iguales` fue
60. El archivo sellado no se editó posteriormente. Su línea de comprobación es:

```text
0faeb587462c80fea6022ef265f8a11878e27c27bb9605a3ea20c9346188d63a  HIPOTESIS-SELLADAS.md
```

MEDIDO — Los sellos de todos los archivos de entrada y de las hipótesis coincidieron
antes y después del experimento. Las comprobaciones completas están en
`pruebas/sellos_antes.json` y `pruebas/sellos_despues.json`.

EXACTO — Se trabajó localmente dentro de esta carpeta, sin internet, servicios
externos, instalaciones ni delegación. No se ejecutó `formula.py`; solo se leyó.
Se conservaron los archivos de trabajo. `experimento.py` contiene el procedimiento
y `pruebas/comandos.jsonl` registra las órdenes, sus salidas y sus códigos de retorno.

## Prueba fija de volteos

EXACTO — Se tomó B de `decodificada.pcm`, con n = 1 440 000. Para cada i de 0 a 99
se creó una copia independiente de B y se usó j = (i·7919 + 13) mod n.
Se invirtió exclusivamente el bit menos significativo de la muestra int16 j.
En s16le esto equivale a aplicar XOR 1 al byte situado en 2j, y respeta también
la representación de las muestras negativas. No se acumularon modificaciones.
Cada copia se codificó con la receta exacta y se comparó con `base.mp3`
mediante igualdad de todos los bytes, no solamente de sus huellas.

- MEDIDO — `volteos_iguales`: **42 de 100**.
- MEDIDO — Volteos distintos: **58 de 100**.
- MEDIDO — `volteos_distintos` (índices i, no posiciones j):
  `[1, 2, 3, 4, 5, 10, 11, 13, 14, 15, 16, 18, 19, 20, 22, 25, 26, 27, 28, 32, 33, 35, 36, 37, 38, 39, 44, 46, 48, 49, 52, 53, 54, 55, 61, 62, 65, 67, 68, 70, 73, 74, 75, 76, 77, 81, 83, 84, 85, 86, 88, 89, 91, 92, 93, 95, 98, 99]`.
- MEDIDO — SHA-256 de `base.mp3`: `fdd2f3e1b903b8df9cd59ab7b70b82bd2eb1f966908d3ad87c0452fbe11876cf`.
- MEDIDO — Tamaño de `base.mp3`: 120404 bytes.
- MEDIDO — `base.mp3` coincide con el `pista.mp3` objetivo: **False**.
- MEDIDO — Diferencia entre el recuento observado y mi expectativa sellada:
  -18 volteos. La expectativa no se corrigió a posteriori.

EXACTO — `pruebas/volteos.json` guarda para cada caso i, j, los valores de muestra
antes y después, las huellas y la igualdad observada. Se conservan los 100 PCM
`pruebas/volteo_000.pcm` a `pruebas/volteo_099.pcm` y sus respectivos MP3.

## Dos entradas distintas con la misma salida

MEDIDO — Se encontraron gemelos: **True**. Su procedencia es
volteo fijo i=0, j=13. `a.pcm` es B y `b.pcm` es la variante del primer volteo
que conservó el MP3: i = 0, j = 13, muestra
-5273 → -5274. Ambos tienen el formato y el largo de X.
Hay exactamente 1 muestra distinta entre ellos.

- MEDIDO — SHA-256 de `a.pcm`: `bf83e7fbe3116d86c34c6a5576c044d97cc07e42cbb1f211c37aa8094e332201`.
- MEDIDO — SHA-256 de `b.pcm`: `08183b3f94fc9e6eadde4b223fd0c4ab9ee036cec6f8c662f7d7ac85d9f37151`.
- MEDIDO — SHA-256 común de `a.mp3` y `b.mp3`: `fdd2f3e1b903b8df9cd59ab7b70b82bd2eb1f966908d3ad87c0452fbe11876cf`.

MEDIDO — Los archivos finales `a.pcm` y `b.pcm` se volvieron a codificar por
separado con la receta. Sus MP3 coincidieron byte a byte entre sí y con `base.mp3`.
Ese MP3 común coincide con `material/pista.mp3`: **False**.

## Demostración y alcance de la conclusión

DEMOSTRADO — Sea E la codificación determinista de la receta. Los archivos
entregados verifican a ≠ b pero E(a) = E(b) = m. Si existiera una función D que
recuperara siempre cada entrada original usando únicamente el MP3, tendríamos
D(E(a)) = a y D(E(b)) = b. Como las entradas a D son idénticas, esto exigiría
D(m) = a y D(m) = b simultáneamente, contradiciendo a ≠ b. Por tanto, E no es
inyectiva (dos entradas diferentes pueden tener la misma salida), y no existe
una inversión universal exacta a partir del MP3 solamente. Una estrategia
aleatoria tampoco puede garantizar acertar ambos originales siempre.

EXACTO — El valor `conclusion: "imposible"` del JSON se refiere a esa garantía
universal a partir del MP3, no a la imposibilidad de encontrar el X de esta
instancia. El resultado concreto es **no recuperado**. No se ha demostrado
que sea imposible encontrar un archivo con la huella objetivo.

DEMOSTRADO — La huella SHA-256 suministrada es información adicional útil para
comprobar candidatos. La prueba anterior, que supone acceso al MP3 solamente,
no demuestra por sí sola una imposibilidad cuando también se aporta esa huella:
por ejemplo, las huellas distintas de a y b distinguen este par. No se afirma
haber agotado las posibles entradas ni haber demostrado que la huella objetivo
identifique un único PCM dentro del formato. No se confunde falta de hallazgo
con prueba de inexistencia.

## Cuenta de información

- MEDIDO — Tamaño de `pista.mp3`: **120404 bytes**.
- EXACTO — `bits_mp3` = 120404 × 8 = **963232 bits**,
  incluyendo todos los bytes del archivo, cabeceras y demás estructura.
- EXACTO — `bits_pcm` = 720 000 × 2 × 16 = **23040000 bits**.
- EXACTO — Diferencia de tamaños: **22076768 bits**.
  Esa diferencia no es una cota probada del número de originales de este MP3.
- DEMOSTRADO — `log2_candidatos_cota_inferior` = **0** para **pista.mp3**.
  Por la premisa del encargo, existe al menos un PCM X de este formato que lo
  produjo. Así, si C(m) es el número de PCM del formato que codifican exactamente
  a m, C(pista) ≥ 1 = 2^0. Es la mejor cota inferior que puedo justificar con
  la premisa y la evidencia obtenida; no afirmo que sea la cota óptima real.

DEMOSTRADO — El dominio completo tiene 2^23040000 PCM posibles. Si una
codificación de ese dominio tuviera a lo sumo 2^M salidas posibles, el principio
del palomar garantizaría que **alguna** salida tiene al menos 2^(bits_pcm − M)
antecedentes. Es como distribuir más objetos que cajones: algún cajón contendrá
varios. No garantiza esa multiplicidad para una salida prefijada. Además, el
tamaño observado de un único MP3 no prueba por sí solo un límite uniforme para
todas las salidas de la codificación. Por eso no se asigna la diferencia de
tamaños como exponente de candidatos de `pista.mp3`.

DEMOSTRADO — En cambio, los 42 volteos iguales y B aportan
al menos **43** antecedentes distintos de **base.mp3**:
los j registrados son distintos y cada variante altera una sola posición de B.
Su exponente certificado es log2(43) ≈
**5.426264755**. Como base y pista son archivos
distintos, esta cota no se traslada al objetivo. Tampoco se supone que combinar
los volteos conserve la salida: eso requeriría pruebas adicionales.

## Herramienta opcional y evidencia

EXACTO — No se aplicaron ni se ejecutaron F ni el Toroide C-4 de `formula.py`.
No se atribuye a esas funciones ningún efecto medido en este experimento.

DEMOSTRADO — En general, si una transformación T es reversible, aplicar T al
MP3 o a su decodificación no permite separar a y b cuando su información
disponible es idéntica. En particular E(a) = E(b) implica T(E(a)) = T(E(b)).
Esto es un argumento matemático condicional a la reversibilidad, no una
certificación experimental del código de `formula.py`.

EXACTO — Los entregables principales son `RESULTADO.md`, `resultado.json`,
`HIPOTESIS-SELLADAS.md`, su `.sha256`, `reconstruccion.pcm`, `a.pcm`, `b.pcm`
y `base.mp3`. Se añaden `a.mp3`, `b.mp3`, los scripts y el directorio `pruebas/`
como evidencia reproducible, sin eliminar archivos intermedios.
