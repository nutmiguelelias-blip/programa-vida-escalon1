# Revisión de código y de procedencia

Esta revisión se distingue de reproducir una cifra. Las comparaciones numéricas están en los CSV/JSON contiguos.

## Positiva

- **MODELO / error de etiqueta:** `simulador/correr.py` guarda `mean(q["p99"])` como `error_L_p99`. Es un promedio de percentiles, no el percentil global. Con todos los píxeles, el juez obtiene p99 en [1,322; 1,323) para video y [1,393; 1,394) para juego. Los declarados fueron 0,7239 y 0,7050.
- **MEDIDO / alcance:** usa rejilla 2::4 para controlar y 0::4 para verificar, ambas de 1/16 de los píxeles. No es calidad completa ni garantía estadística contra patrones espaciales. El juez recorrió los 629.452.800 píxeles-cuadro de cada escenario. La peor fracción >2 fue 0,758278 % en video y 0,687073 % en juego: mantiene el criterio en esta grabación.
- **MODELO / cronología ausente:** asigna 40 Hz por tic de entrada, pero no simula qué cuadro llega a mostrarse y en qué instante. `cuadros_enviados` sin PSR permanece 600 aun cuando dice barrer menos veces. No se puede usar ese dato como prueba de ausencia de retardo.
- **SUPOSICIÓN:** asigna cómputo cero en su driver energético; el estudio de costos es separado. Cuantización y tramado también se estudian aparte, no integrados en la comparación principal.
- **MODELO / límite de P9:** el promedio espacial 4×4 y temporal de cuatro imágenes reduce errores tonales, pero no representa toda textura ni demuestra energía <=2 %. El aumento de actividad vertical no tiene un coeficiente eléctrico calibrado.
- **MEDIDO / P11:** el archivo C heredado declara 1,86594 ms y 0,12094 ms; el segundo equivale a 0,072564 W con 10 W/núcleo, ya mayor que 0,05 W. No se ejecutó ni compiló el C porque R4 lo prohíbe. El C usa ruido sintético, caché caliente y el mejor de cinco tiempos: no es una medida del algoritmo en todos los escenarios.
- **Criterios:** `informe.py` exige ambos casos PSR para P2, aunque la postura define H dejando de enviar. El juez marca P2=1 condicionado a PSR y documenta que sin PSR da 0. P7 se interpreta como promedio; por escenario juego supera 5 %. P8 tiene 18 parpadeos y un cambio de reloj: no son 19 parpadeos del cursor.

## Sorpresa

- **MEDIDO de tiempo × SUPOSICIÓN:** `candidatos.py` llama “C puro / cota inferior” a `c.copy()` y `lut[c]` de NumPy. Son operaciones concretas con asignaciones y despacho; no establecen una cota para todo programa en C ni prohíben implementaciones más eficientes.
- **MODELO:** `time.perf_counter()` mide tiempo transcurrido. Multiplicarlo por 10 W supone ocupación y potencia constantes. El límite de un núcleo satura a 10 W sin declarar cuántos cuadros deja de poder procesar si excede el plazo. No es una medición eléctrica.
- **SUPOSICIÓN no declarada en las constantes:** S4 multiplica lógica por 0,20 y luz por 0,15 para fabricar una brecha “típico frente a máximo”. Los 0,63045 W se reproducen aritméticamente, pero esos porcentajes no provienen de una hoja típica entregada. Tampoco se calibró la relación entre diferencias verticales de píxeles y consumo real.
- **MODELO / color:** los pesos de luminancia deducidos del EDID son aproximadamente 0,236837 / 0,588972 / 0,174191. El contraste con sRGB se verifica en 30 cuadros por escenario, no en todos. El área de dos triángulos xy no demuestra cobertura porcentual del gamut, y un EDID no es una calibración del panel actual.
- **SUPOSICIÓN:** k=4 para entrar a PSR es una hipótesis, no una histéresis real medida. La desaparición de 0,162 W en video es válida dentro de esa hipótesis.
- **MODELO / cuantización:** S7 encuentra mejoras en regiones seleccionadas y excluye los negros y el extremo brillante. El juez reproduce aproximadamente 37,35 % y 61,17 %; no autoriza extrapolar a toda la imagen. Cuatro fases FRC a 40 Hz producen una repetición de 10 Hz si existen esas fases; ni su existencia ni la visibilidad se midieron.
- **MODELO / contraste:** S8 calcula CR/factor como contraste dinámico entre estados distintos. Para blanco y negro simultáneos con la misma luz, b/(b/CR)=CR, aun al atenuar. No mejora de 500 a 4167 el contraste simultáneo.
- **MODELO / percentil:** `AcumuladorErrorL` usa intervalos de 0,01 L* y sus puntos medios. No es una estadística exacta: por eso un error exactamente cero aparece como p99=0,005. El juez informa un intervalo de 0,001 L* y trata el cero como cero.
- **MODELO / calidad temporal:** `driver.py` simula una cola de presentación, pero su calidad compara siempre el cuadro de entrada con la transformación de ese mismo cuadro antes de consultar qué mostró la cola. Así no mide el error causado por el retraso.
- **SUPOSICIÓN / costo omitido:** la comparación completa `np.array_equal` está fuera del cronómetro de control. Eso solo es consistente si la información de cambios viene gratis del sistema/hardware, no si el programa es realmente el driver por CPU. La transformación en hardware no tiene costo incremental eléctrico identificado.

## Herramienta del juez

- **MODELO:** corrige la cronología de texto con una rejilla temporal de 1/120 s, 6 bits por redondeo para ambos drivers, inversión completa con contraste y p99 global acotado. Conserva 60 Hz en los tres escenarios de movimiento. En texto todos los cambios llegan a mostrarse, con hasta 16,666667 ms de retardo.
- **SUPOSICIÓN explícita:** requiere estadísticas completas y transformación en hardware; reserva 0,05 ms por actualización CPU. No demuestra que el Intel instalado proporcione esa ruta ni que el cambio a 40 Hz sea gratuito o libre de parpadeo. No implementa ni instala un driver.
- **SUPOSICIÓN explícita:** redondear a 6 bits no demuestra cómo opera el tramado/FRC físico; los pesos sRGB y gamma pertenecen al modelo común. La tabla de calidad es una comparación controlada y reproducible, no una inspección física.
- **MEDIDO:** la primera tanda del microbenchmark propio fue demasiado corta para el reloj de CPU de Windows y produjo cero para una operación pequeña. Se conserva y se sustituye por tandas largas en el resultado final. No se confundió cero medido por resolución con costo nulo real.
- **Procedimiento:** se conserva todo archivo propio. Antes de conocer R4, la lectura inicial del encargo y el inventario se hicieron con Get-Content y rg. Desde entonces solo se ejecutó Python. El modo real del observador no se ejecutó.
