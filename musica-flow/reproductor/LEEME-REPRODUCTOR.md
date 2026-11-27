# FLOW V.I.D.A. — Reproductor Nativo Adaptativo (Windows + macOS) y Adaptador Universal de Códecs

Reproduce archivos **`.flow`** directamente con **doble clic** en **Windows** y **macOS**, detecta tu hardware de audio real (bocinas integradas, **FxSound / Dolby**, monitores HDMI, Bluetooth, DAC de estudio o audífonos) para optimizar el sonido al vuelo sin alterar jamás el máster original, e incluye un **Adaptador Universal** que convierte e intercambia audio entre `.flow` y cualquier otro códec mediante la fórmula reversible verificada en Lean 4.

---

## 1. Instalación rápida (1 clic)

Requisitos mínimos: **Python 3.10+** + **NumPy** (`pip install numpy`) y **FFmpeg** en el PATH (necesario para códecs externos y `.flow` en modo `pcm_flac`; Windows: `winget install Gyan.FFmpeg` | macOS: `brew install ffmpeg`).

### Windows
1. Haz doble clic en **`Instalar_FLOW_Windows.cmd`** (no requiere permisos de administrador; registra `.flow` solo en tu usuario `HKCU\Software\Classes`).
2. A partir de ese instante, haz **doble clic en cualquier archivo `.flow`** para abrirlo y reproducirlo al instante en **`FLOW Player`**.
3. También puedes arrastrar un `.flow` sobre **`Reproducir_FLOW_Windows.bat`**. Para desinstalar la asociación, ejecuta **`Desinstalar_FLOW_Windows.cmd`**.

### macOS
1. Si descargaste el `.zip` de Internet, da clic derecho -> **Abrir** sobre **`Instalar_FLOW_Mac.command`** (o ejecuta `chmod +x *.command && ./Instalar_FLOW_Mac.command` en Terminal).
2. El instalador construye la app nativa **`~/Applications/FLOW Player.app`** con `osacompile`, registra el tipo `org.vida.flow-audio` (`.flow`) en LaunchServices y reproduce con **`afplay` (CoreAudio nativo de macOS)**.
3. También puedes abrir o arrastrar archivos directamente a **`Abrir_FLOW_Mac.command`**.

### iOS / iPadOS (iPhone y iPad — Safari PWA sin pérdida)
1. Abre **`reproductor_ios_web.html`** directamente desde la app **Archivos** o **iCloud Drive** en tu iPhone/iPad (o desde Safari -> *Compartir* -> *Agregar a pantalla de inicio*).
2. Es un archivo HTML único y autónomo (con [`flow_decoder.js`](flow_decoder.js) integrado en JavaScript puro): decodifica `.flow` localmente en tu iPhone (`enigma_bands`, `block_rice`, `pcm_left_difference` y extracción nativa `fLaC` para `AudioContext.decodeAudioData`), verifica `SHA-256`, ofrece perfil adaptativo Web Audio para **iPhone/iPad**, **AirPods / AutoEq**, **Bluetooth**, **Mono** y **Estudio Bit-Exact**, y permite guardar el WAV/FLAC en **Archivos** o comprobar la fórmula universal en vivo.

---

## 2. Adaptación inteligente a todo tipo de bocina y hardware (`motor_adaptativo.py`)

Al abrir un `.flow` (o `.wav`, `.flac`, `.m4a`, `.mp3`, `.ogg`, `.opus`, `.aiff`), el motor inspecciona el endpoint de audio activo del sistema (`winmm` + `AudioEndpoint` en Windows; `system_profiler SPAudioDataType` en macOS) y aplica en memoria el perfil adecuado:

| Perfil | Cuándo se elige / para qué sirve | Qué hace sobre el audio |
| :--- | :--- | :--- |
| **`estudio`** | Interfaces/DAC (`Focusrite`, `RME`, `FiiO`, `Topping`, `ASIO`) | **Bypass 100 % bit-exacto (`0` DSP):** entrega el WAV reconstruido intacto (`SHA-256` idéntico). |
| **`enhancer`** | Sistemas con **FxSound**, Dolby, Nahimic, Sonar o Boom activos | Respeta el ecualizador del sistema para **evitar doble ecualización**, con guardián de picos (`≤ -0.8 dBFS`). |
| **`laptop`** | Bocinas integradas de laptop (`Realtek`, `MacBook`, `Altavoces`) | Filtro pasa-altos suave bajo `95 Hz`, calidez psicoacústica `120–220 Hz`, claridad `3.2 kHz`, nivelación a `-14 dB` RMS y limitador `tanh` sin saturación. |
| **`audifonos`** | Audífonos y auriculares (más 8 curvas medidas **oratory1990 / AutoEq**) | Crossfeed binaural de Bauer (`0.28 ms`, `≤ 700 Hz`, `-11 dB`) + compensación opcional del modelo de audífono. |
| **`bluetooth`** | Bocinas Bluetooth portátiles (`JBL`, `SoundLink`, `Marshall`, `Anker`) | Control de sub-graves (`65 Hz`), cuerpo `105 Hz` y techo anti-clipping para evitar distorsión en SBC/AAC. |
| **`monitor`** | Pantallas y TVs por HDMI / DisplayPort (`NVIDIA`, `Intel Display`, `HP V194`) | Refuerzo de medios-graves (`180–260 Hz`) + claridad vocal (`3 kHz`) y nivelación a `-14 dB`. |
| **`mono`** | Salidas monoaurales | Suma `L+R` segura con detector de cancelación de fase + limitador suave. |

---

## 3. Fórmula universal y Adaptador de Códecs (`adaptador_universal.py`)

El núcleo algebraico probado en **Lean 4** ([`ReversibleAffineXor.lean`](../../ReversibleAffineXor.lean), sin `sorry` y con axiomas estándar únicamente):

$$F_{2c+1,c}(h) = \bigl(((2c+1)h + c) \bmod 2^k\bigr) \oplus (h \gg 1)$$

posee una **inversa constructiva exacta `deshacerFFamilia`** para **todo ancho de palabra** $k \in \{8, 16, 24, 32\}$ y **todo entero** $c \ge 0$, extendiéndose por composición con inversión de bits $R_k$ al mecanismo **Toroide `C-4`** ($c \in \{1, 36, 221, 250\}$) y su inversa exacta `deshacerC4`.

**Dos puentes universales incluidos:**
1. **Isomorfismo PCM Sin Pérdida (`convertir`):** Convierte bidireccionalmente entre `.flow`, `.wav`, `.flac`, `.m4a` (ALAC) y `.aiff`, verificando automáticamente tras cada conversión que el bloque PCM decodificado conserva **`0` errores (`PCM SHA-256`, huella $F_{3,1}$ y huella Toroide `C-4` idénticos)**.
   - *Rigor honesto:* También acepta/exporta códecs con pérdida (`.mp3`, `.opus`, `.ogg`, `.aac`, `.wma`), marcando explícitamente `fuente_con_perdida` / `destino_con_perdida` (ningún códec reversible puede regenerar frecuencias ya descartadas al comprimir un MP3).
2. **Contenedor Universal Byte-Exacto (`envolver` / `desenvolver`, $k=8$):** Empaqueta cualquier archivo original (incluso `.mp3`, `.opus`, `.ogg`, `.flac`) byte a byte dentro de `.flow` (`FLOWMUS1`), garantizando recuperación idéntica byte por byte (`0` errores, `SHA-256` + huella `C-4` con $k=8$).

---

## 4. Comandos CLI útiles

```bash
# Detectar bocinas / dispositivos del equipo
python -B reproductor_flow.py --detectar

# Abrir el reproductor gráfico (o reproducir un .flow directo desde consola)
python -B reproductor_flow.py ../02_Original_Toroide_VIDA.flow
python -B reproductor_flow.py ../02_Original_Toroide_VIDA.flow --cli --perfil laptop

# Probar exhaustivamente la fórmula universal F_{2c+1,c} + C-4 (k=8, 16, 24, 32)
python -B adaptador_universal.py verificar-formula

# Convertir entre .flow y cualquier códec verificando C-4
python -B adaptador_universal.py convertir pista.flow pista.flac
python -B adaptador_universal.py convertir pista.flac pista_reconvertida.flow

# Envolver / desenvolver un .mp3 byte a byte dentro de .flow
python -B adaptador_universal.py envolver cancion.mp3 cancion_mp3.flow
python -B adaptador_universal.py desenvolver cancion_mp3.flow cancion_recuperada.mp3
```
