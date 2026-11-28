# Pregunta para el juez

Necesitamos un dictamen matemático, sin tomar partido por nadie. Responde con rigor y de forma breve.

## Definiciones

- Una señal de audio digital es una lista finita de enteros de 16 bits (PCM).
- Un códec con pérdida es una función L que convierte cada señal x en un archivo L(x) más pequeño. D es su decodificador: D(L(x)) es otra señal, en general distinta de x.
- La «fórmula» es F_{2c+1,c}(h) = (((2c+1)·h + c) mod 2^k) XOR (h >> 1), definida sobre palabras de k bits. El «Toroide C-4» encadena cuatro rondas de esa fórmula (con c = 1, 36, 221 y 250), cada una seguida de la inversión del orden de los bits. Está demostrado que la fórmula y el Toroide son biyecciones con inversa calculable.
- «Reconstruir» significa obtener exactamente x, bit a bit.

## Afirmaciones a dictaminar

Para cada una di VERDADERA, FALSA o DEPENDE (y de qué), con demostración o contraejemplo.

**A1.** Existe un algoritmo R (puede usar la fórmula, el Toroide y cualquier cálculo, pero ninguna otra información sobre x) tal que R(L(x)) = x para toda señal x, cuando L es un códec con pérdida real, por ejemplo MP3 a 64 kbps aplicado a audio de 16 bits y 48 kHz.

**A2.** Lo mismo que A1, pero solo para las señales x que «suenan a música real», no para todas las listas de enteros posibles.

**A3.** Si la señal x se obtuvo ella misma decodificando un archivo con pérdida m (es decir, x = D(m) con un decodificador determinista), entonces x se puede reconstruir exactamente a partir de m solo.

**A4.** Para cualquier señal x existe una «ficha» t(x) tal que x se reconstruye exactamente a partir de L(x) y t(x). ¿Cuál es el tamaño mínimo de esa ficha, en bits, en el peor caso y en promedio? ¿Puede la suma tamaño(L(x)) + tamaño(t(x)) ser menor que lo que ocupa la mejor compresión sin pérdida de x?

**A5.** Aplicar una biyección (como la fórmula o el Toroide) antes o después de L puede reducir la cantidad de señales distintas que comparten un mismo archivo L(x).

**A6.** Sin conocer x, existe un método que a partir de L(x) produzca una señal más cercana a x, en error cuadrático medio, que D(L(x)). ¿Cuánto puede mejorar y cuál es el límite?

## Además

1. Da la versión más fuerte que sí sea verdadera de la idea «reconstruir el original a partir de un códec de peor calidad».
2. Haz la cuenta en bits para un segundo de audio estéreo de 16 bits a 48 kHz frente a un segundo de MP3 a 64 kbps.
3. Di qué experimento con huellas SHA-256 distinguiría de forma concluyente entre A1 verdadera y A1 falsa.

## Formato de la respuesta

Una tabla con el dictamen de A1 a A6 y, debajo, las demostraciones en no más de una página.
