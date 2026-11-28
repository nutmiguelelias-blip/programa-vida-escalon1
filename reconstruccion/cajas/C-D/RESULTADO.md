# Resultado de la caja D

[MEDIDO] **LOGRADO.** La SHA-256 de `reconstruccion.pcm` coincide exactamente con `sha256_pcm` de `material/objetivo.json`:

```text
8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1
```

[EXACTO] La igualdad de esa huella es el criterio de aceptación del encargo. Este informe se creó inicialmente como borrador antes de las pruebas y se completó después. Las hipótesis y su sello se escribieron antes de la inspección del MP3 y de las conversiones.

[MEDIDO] El archivo entregado tiene **30.725.016 bytes y 7.681.254 tramas**, coincidentes con la geometría objetivo. La salida se produjo como PCM de enteros con signo de 16 bits, little-endian, dos canales intercalados y 48.000 Hz. Cada trama contiene una muestra de cada canal y ocupa cuatro bytes; no se agregó una cabecera WAV.

[MEDIDO] La inspección con ffprobe identificó la fuente como MP3 estéreo de 44.100 Hz. La conversión utilizó el decodificador predeterminado `mp3float` y el remuestreo predeterminado de ffmpeg. Remuestrear consiste en expresar el audio con otra cantidad de muestras por segundo.

[MEDIDO] Se ejecutó **una receta dos veces**, ambas con éxito. `intentos: 2` cuenta la primera conversión y la repetición para verificar la reproducción. Las alternativas previstas en `probar.py` no llegaron a ejecutarse porque el primer candidato ya coincidió.

| Ejecución | Receta ejecutada | SHA-256 obtenida | ¿Coincide? |
|---|---|---|---|
| [MEDIDO] 1 | ffmpeg predeterminado → 48.000 Hz, estéreo, pcm_s16le; salida `intentos/01.pcm` | `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` | Sí |
| [MEDIDO] 2 | Misma conversión, ejecutando la orden de entrega directamente sobre `reconstruccion.pcm` | `8448882648c115424679d0023814588812d4caab9084657f25bab6ef002399a1` | Sí |

[EXACTO] La orden completa para producir `reconstruccion.pcm`, ejecutada desde esta carpeta en PowerShell, es la siguiente. `-y` permite reemplazar la salida existente al reproducirla.

```powershell
ffmpeg -nostdin -hide_banner -y -i material/fuente.mp3 -map '0:a:0' -vn -ar 48000 -ac 2 '-c:a' pcm_s16le -f s16le reconstruccion.pcm
```

[MEDIDO] Ambas conversiones finalizaron con código de salida 0. Se utilizó `ffmpeg version 9.0.2-full_build-www.gyan.dev`. ffmpeg avisó que estimaba la duración de entrada a partir de la tasa de bits; ese aviso no fue un error. El tamaño y las tramas aquí informados se calcularon sobre los bytes reales de la salida, no sobre aquella estimación.

[MEDIDO] La verificación final confirmó que los cinco archivos enumerados en `SELLO-entrada.sha256` conservan sus huellas y que `HIPOTESIS-SELLADAS.md` conserva la huella sellada `cf6a082ba2ddbb3ce38f26d0d273f9581d6eb2a8ef5f4bef56cb1d7b95e37705`.

[EXACTO] No se usó internet, ningún servicio externo ni delegación. No se leyó ningún archivo fuera de esta carpeta ni se modificó `material/`. Solo se ejecutaron herramientas locales autorizadas y se crearon archivos de trabajo dentro de la carpeta; se conservaron los candidatos y registros.

[MEDIDO] La evidencia local está en `inspeccion.json`, `version-ffmpeg.txt`, `decodificadores.txt`, `pruebas.json`, `intentos/01.log`, `intentos/01.pcm` y `verificacion.json`. `pruebas.json` registra la búsqueda inicial de una receta; `verificacion.json` registra la comprobación posterior de la salida reproducida. `resultado.json` contiene únicamente las siete claves solicitadas.

[ESPECULATIVO] La hipótesis previa asignaba un 1 % subjetivo al éxito; el resultado observado fue favorable. La coincidencia es compatible con que X se haya producido mediante esta misma decodificación y conversión, pero no demuestra cómo se creó X.

[EXACTO] Este resultado satisface el criterio de esta caja; no establece que todo MP3 permita recuperar un PCM previo a la compresión. Aquí no hace falta estimar proximidad porque las huellas coinciden. Si no hubieran coincidido, la huella por sí sola no habría permitido medir error muestra a muestra ni similitud perceptiva sin disponer de X.
