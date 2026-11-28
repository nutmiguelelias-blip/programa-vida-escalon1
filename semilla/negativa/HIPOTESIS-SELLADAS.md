# Hipótesis previas — caja NEGATIVA

Este documento se fija después de leer el encargo, el pacto, la postura A, la geometría declarada y el código de las herramientas; antes de ejecutar pruebas, inspeccionar las muestras del audio, verificar sellos o medir resultados. Su SHA-256 se calcula únicamente para cerrar este compromiso y el documento y la huella no se editarán después.

## Definiciones que se usarán

Una semilla es una cadena finita de bytes que, entregada a un decodificador determinista declarado, contiene toda la información particular necesaria para obtener el objeto. Se cuentan cabeceras, parámetros, longitud, elecciones de método, diccionarios particulares y residuos. El decodificador y las convenciones generales pueden compartirse, pero no pueden esconder el audio concreto ni leerlo como ayuda. Se distinguirá el tamaño del archivo del tamaño del código compartido. No se interpretará una ruta, una huella o una consulta a un archivo externo como reconstrucción autónoma.

Reconstruir significa producir exactamente todos los bytes del PCM original, en orden, con ambos canales; no basta parecerse al oído. Se comprobará igualdad directa de bytes, además de huellas. La geometría declarada es PCM s16le, 48 000 Hz, dos canales y 720 000 tramas. Los formatos que no la incluyen usarán una convención general explícita; los formatos propios incluirán longitud y geometría.

Todo puede significar: (a) todos los bytes de un objeto concreto; (b) cada cadena de longitud fija n, permitiendo una semilla diferente por objeto; (c) todas las cadenas finitas; (d) un objeto que pertenece a la imagen de un generador; (e) un conjunto o una secuencia enumerados, que no equivale a seleccionar cualquiera de sus miembros. La negación se ajustará a cada cuantificador.

## Afirmaciones previstas y predicciones

H1. A es verdadera si no exige brevedad: un decodificador identidad reconstruye cualquier cadena usando la propia cadena como semilla.

H2. Para un decodificador fijo, no es posible reconstruir cada cadena de n bytes usando únicamente semillas de menos de n bytes, para n positivo. La cuenta incluirá todas las longitudes, incluida cero. Una sola semilla fija y un decodificador determinista tampoco seleccionan dos resultados distintos.

H3. Si una reducción tiene colisiones, no existe inversa exacta universal; anteponer una biyección o posprocesar la salida no repara esa pérdida. Si se proporciona información auxiliar suficiente sí es posible reconstruir: esa información debe contarse.

H4. Las transformaciones F y Toroide suministradas podrían ser reversibles sobre palabras de 16 bits; se verificará exhaustivamente antes de afirmarlo. Ser reversibles, si se confirma, no implica una reducción del número de estados ni compresión universal.

H5. No se conoce todavía si el audio admite un generador con una semilla pequeña. Se intentará reconstrucción exacta mediante estados recurrentes de F, su inversa y Toroide, contadores o progresiones y transformaciones reversibles. Se probarán secuencias intercaladas y canales separados, y se conservarán los candidatos, los límites de búsqueda y los fallos. Cuando sea posible se resolverán parámetros a partir de un prefijo y se validará todo el resto. Se podrán ampliar búsquedas, identificándolas como exploratorias.

H6. Si un generador no basta, se probarán semillas con residuos exactos y compresión general disponible en Python (zlib, bz2, lzma), incluyendo representaciones del PCM, canales y diferencias. Se contarán íntegramente los archivos. No se afirmará que el mejor resultado encontrado sea el mínimo absoluto ni que fallar una familia descarte otras.

H7. Se medirá FLOW con el códec entregado y FLAC con ffmpeg, en sus modalidades indicadas en la evidencia, y se decodificará cada candidato viable para comprobar igualdad exacta. La semilla más corta encontrada podrá ser un archivo comprimido convencional. Se mostrarán por separado la mejor semilla propia, FLOW y FLAC, las cabeceras y las dependencias compartidas. No se anticipa cuál ganará ni se anticipan cifras.

H8. A gana para objetos generados por una receta conocida y sus parámetros, cuando la semilla puede ser tan larga como el objeto, con información lateral suficiente debidamente contabilizada o cuando se pide enumerar una colección en vez de seleccionar un elemento arbitrario. No se deducirá una semilla corta para este audio solo de esas posibilidades.

## Método y restricciones

Las afirmaciones formales tendrán pruebas Lean 4 sin sorry ni nuevos axiomas, con auditoría de dependencias limitada a propext, Classical.choice y Quot.sound. Las cuentas finitas usarán enteros y scripts reproducibles. Las mediciones se distinguirán de los teoremas y las conjeturas. Las órdenes se ejecutarán desde esta carpeta.

No se usará internet, no se leerán archivos ajenos a la carpeta salvo las dependencias de ejecución de los programas permitidos, no se instalará software y no se delegará a servicios externos. No se modificará material/ ni ningún archivo del sello de entrada, ni se borrará evidencia de trabajo. Los imports de Python se ejecutarán sin generar cachés dentro de material/. Se trabajará en segundo plano sin activar ventanas.

La entrega no demostrará una afirmación sobre todo el universo físico ni la inexistencia de cualquier programa corto para el audio. Los alcances no demostrados se marcarán expresamente.
