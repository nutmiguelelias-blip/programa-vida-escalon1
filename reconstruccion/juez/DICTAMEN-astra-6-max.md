# Dictamen del juez suplente

Modelo: GPT-6 Astra por Codex, razonamiento máximo. Juez suplente: el nombrado en la apuesta es Astra 6.2 Max, que no está disponible en el Codex de esta laptop.
Fecha: 28/11/2026, de 10:36:36 a 10:38:19. Recibió solo `PREGUNTA-PARA-EL-JUEZ.md`, desde una carpeta vacía y en modo de solo lectura.
El texto que sigue es su respuesta, sin tocar.

---

| Afirmación | Dictamen |
|---|---|
| **A1** | **FALSA.** Si dos originales distintos producen el mismo archivo, ningún algoritmo que reciba solo ese archivo puede recuperar siempre el original. |
| **A2** | **DEPENDE.** Hay que definir la clase \(S\) de «música real». Es necesario que \(L\) sea inyectiva en \(S\), es decir, que no confunda dos elementos de \(S\), y que su inversa sea calculable. |
| **A3** | **VERDADERA.** Basta ejecutar exactamente el decodificador especificado: \(R(m)=D(m)=x\). Esto no recupera necesariamente el original anterior a la creación de \(m\). |
| **A4** | **VERDADERA respecto a la existencia.** Por ejemplo, la ficha puede contener el propio \(x\). Su tamaño mínimo depende de los candidatos compatibles, del formato y, para el promedio, de una distribución de probabilidades. |
| **A5** | **FALSA en el dominio completo.** Las biyecciones conservan los tamaños de los grupos de originales confundidos. Una biyección **previa** sí puede favorecer una clase restringida, reasignando qué señales pertenecen a cada grupo. |
| **A6** | **DEPENDE.** Puede mejorarse el error esperado si se dispone de un modelo estadístico y \(D\) no es ya óptimo. No existe una garantía general de mejora estricta para cada original. |

Fijemos señales de \(n\) muestras y llamemos \(C_y=\{x:L(x)=y\}\): el conjunto de originales compatibles con el archivo \(y\).

1. **Colisiones y recuperación exacta.** Si \(a\ne b\) pero \(L(a)=L(b)=y\), exigir \(R(y)=a\) y \(R(y)=b\) es contradictorio. Además, existen \(2^N\) cadenas de \(N\) bits y solo \(2^N-1\) cadenas más cortas: acortar todas obliga a confundir algunas. La versión más fuerte válida es: **se puede reconstruir exactamente cuando la información disponible identifica un único candidato y permite calcularlo**. Una clase conocida y enumerable donde \(L\) sea inyectiva permite hacerlo buscando ese candidato. Que \(x=D(m)\) garantiza recuperarlo desde **ese \(m\)**, pero no desde una nueva compresión \(L(x)\).

2. **Biyecciones.** Sean \(P\) y \(Q\) biyecciones antes y después del códec. Entonces
   \[
   \{u:Q(L(P(u)))=y\}=P^{-1}(C_{Q^{-1}(y)}).
   \]
   Ambos conjuntos tienen igual cardinalidad. La fórmula y el Toroide pueden reorganizar los candidatos, pero no eliminar la ambigüedad global.

3. **Tamaño de la ficha.** Puede guardarse el índice de \(x\) dentro de \(C_y\). Con longitud fija conocida por \(y\), necesita como mínimo \(\lceil\log_2|C_y|\rceil\) bits; el mínimo peor caso es \(\lceil\log_2 M\rceil\), donde \(M=\max_y|C_y|\). Para códigos prefijo —fichas cuyo final se reconoce sin información externa— y una distribución sobre los originales posibles, el mínimo medio satisface
   \[
   H(X\mid Y)\le \bar b_{\min}<H(X\mid Y)+1.
   \]
   \(H(X\mid Y)\) mide la incertidumbre restante; por bloques independientes se aproxima ese límite por señal. [Teorema de codificación](https://www-ee.stanford.edu/~gray/fundcom.pdf). **La convención de longitud importa:** si se entrega gratis la longitud individual, el mínimo peor caso es \(\lfloor\log_2 M\rfloor\), y el promedio mínimo es \(\mathbb E[\lfloor\log_2 r_Y(X)\rfloor]\), ordenando los candidatos por probabilidad decreciente desde rango 1. Sin distribución no hay promedio definido. El par \((L(x),t(x))\) ya constituye una compresión sin pérdida: no puede superar al óptimo bajo las mismas reglas y costes, aunque sí a un compresor concreto.

4. **Límite del error.** Con una distribución conocida, sea \(\mu(Y)=\mathbb E[X\mid Y]\). Para cualquier reconstrucción \(g\),
   \[
   \operatorname{MSE}(g)=
   \frac{\mathbb E\|X-\mu(Y)\|^2+\mathbb E\|g(Y)-\mu(Y)\|^2}{n}.
   \]
   Por tanto, el óptimo es la media condicional; si se exige PCM entero, se redondea cada componente al entero más cercano. La mejora máxima es \(\operatorname{MSE}(D)-\operatorname{MSE}(g_{\mathrm{óptimo}})\); el error restante lo determina la fórmula. No hay porcentaje universal. [Demostración de la optimalidad](https://websites.umich.edu/~yuekai/stats413/posts/conditional-expectation.html). Si \(D(y)\in C_y\), ese posible original ya tiene error cero: mejorarlo estrictamente es imposible.

5. **Cuenta nominal de un segundo.** PCM: \(48\,000\times2\times16=\mathbf{1\,536\,000}\) bits, o 192 000 bytes. MP3 a 64 kbps: **64 000 bits**, u 8 000 bytes. Relación: **24:1**; diferencia: **1 472 000 bits**. Se excluyen cabeceras y ajustes por tramas. En el modelo de salidas de exactamente 64 000 bits, alguna ficha requiere al menos esa diferencia en el peor caso; también en promedio para originales uniformes, usando códigos prefijo.

6. **Experimento concluyente.** Buscar dos PCM \(a,b\) con **SHA-256 distintos**, codificarlos con el mismo \(L\) y comprobar **byte a byte** que \(L(a)=L(b)\). Ese par refuta A1 definitivamente. Huellas iguales no prueban igualdad matemática; un fallo de un reconstructor solo refuta ese reconstructor. Ningún muestreo finito demuestra A1 para todas las señales de longitud arbitraria: se necesita una demostración, no una colección de aciertos.

*Práctica opcional: repetir la cuenta del punto 5 para audio mono.*