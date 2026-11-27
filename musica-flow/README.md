# FLOW V.I.D.A. — Colección Musical Reproducible (Edición Regalo para la Humanidad)

**Fecha:** 2026-11-27  
**Programa V.I.D.A. — Escalón 1:** Reconstrucción exacta bit a bit de audio estéreo (`48 kHz`, `16 bits`) con el códec reversible `FLOW VIDA · Milenario` y verificación criptográfica con huella Toroide `C-4`.

---

## Escuchar y descargar (GitHub Release [`v1.1-musica-flow`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/tag/v1.1-musica-flow))

Todos los archivos de audio reproducibles (`.mp3`, `.m4a` ALAC, `.flac`), los archivos originales bit-exactos `.flow` y el paquete **`FLOW_Player_Windows_Mac_iOS.zip`** están alojados en el Release oficial **`v1.1-musica-flow`**.

### Reproductor Nativo Adaptativo (Windows + macOS + iOS) y Adaptador Universal (`reproductor/`)
- Carpeta en el repo: [`reproductor/`](reproductor/LEEME-REPRODUCTOR.md) | Paquete todo-en-uno: [`FLOW_Player_Windows_Mac_iOS.zip`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/FLOW_Player_Windows_Mac_iOS.zip)
- **Windows:** ejecuta [`Instalar_FLOW_Windows.cmd`](reproductor/Instalar_FLOW_Windows.cmd) (sin admin) y haz doble clic en cualquier `.flow`. Detecta hardware real (`FxSound`, `Realtek`, `HDMI`, audífonos, DAC) con [`motor_adaptativo.py`](reproductor/motor_adaptativo.py).
- **macOS:** ejecuta [`Instalar_FLOW_Mac.command`](reproductor/Instalar_FLOW_Mac.command) para crear `FLOW Player.app` (CoreAudio `afplay` + LaunchServices `.flow`).
- **iOS / iPadOS / Web:** abre [`reproductor_ios_web.html`](reproductor/reproductor_ios_web.html) desde *Archivos / Safari* ([`flow_decoder.js`](reproductor/flow_decoder.js) puro, DSP Web Audio para iPhone y AirPods/AutoEq).
- **Adaptador Universal (`adaptador_universal.py`):** implementa $F_{2c+1,c}$, `deshacerFFamilia` y `T_{C4}` / `deshacerC4` ($k \in \{8, 16, 24, 32\}$) para convertir entre `.flow`, `.wav`, `.flac`, `.m4a` (ALAC), `.aiff`, `.mp3`, `.opus`, `.ogg` y `.aac` verificando `PCM SHA-256` y huella `C-4`.

| Pista | Escuchar / Móvil | Sin pérdida estándar (`.flac` / `.m4a` ALAC) | Archivo reversible `.flow` |
| :--- | :--- | :--- | :--- |
| **04 · *Regalo V.I.D.A. para la Humanidad*** *(Orquestal en Re♭, 2:40)* | [MP3](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/04_Regalo_VIDA_Humanidad.mp3) · [ALAC `.m4a`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/04_Regalo_VIDA_Humanidad.m4a) | [FLAC](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/04_Regalo_VIDA_Humanidad.flac) (`9 873 120 B`) | [`04_Regalo_VIDA_Humanidad.flow`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/04_Regalo_VIDA_Humanidad.flow) (`9 873 283 B`) |
| **03 · *Clair de lune* — Claude Debussy** *(Piano: Laurens Goedhart, 5:04)* | [ALAC `.m4a`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/03_ObraMaestra_ClairDeLune.m4a) | [FLAC](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/03_ObraMaestra_ClairDeLune.flac) (`15 562 521 B`) | [`03_ObraMaestra_ClairDeLune.flow`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/03_ObraMaestra_ClairDeLune.flow) (`15 562 684 B`) |
| **02 · *Original Toroide V.I.D.A.*** *(Síntesis $F_{3,1}/F_{73,36}$, 0:30)* | [ALAC `.m4a`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/02_Original_Toroide_VIDA.m4a) | *`.flow` vence a FLAC en `-6.95 %`* | [`02_Original_Toroide_VIDA.flow`](02_Original_Toroide_VIDA.flow) ([Release](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/02_Original_Toroide_VIDA.flow), `904 701 B`) |
| **01 · *Monkeys Spinning Monkeys*** *(Kevin MacLeod, 0:30)* | [ALAC `.m4a`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/01_Viral_RoyaltyFree.m4a) | [FLAC](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/01_Viral_RoyaltyFree.flac) (`1 943 239 B`) | [`01_Viral_RoyaltyFree.flow`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/01_Viral_RoyaltyFree.flow) (`1 943 401 B`) |

---

## 1. Licencias verificadas y créditos explícitos

1. **Pista 4 — *«Regalo V.I.D.A. para la Humanidad»*** (`160.03 s` / `2:40`, Re bemol mayor, `48 kHz / 16-bit` estéreo PCM, `30 725 094 B` WAV, `mean = -17.0 dB`, `max = -0.7 dB`):
   - **Créditos y transparencia:** Dirección artística y dedicatoria por **Miguel Elías Flores & Pathfinder** (Instituto ODM — Programa V.I.D.A.), bajo licencia **CC BY 4.0**. Síntesis instrumental generada con **ElevenLabs Music v2.5** (Higgsfield CLI), convertida a WAV maestro `48 kHz / 16-bit`, verificada bit a bit con `FLOW V.I.D.A.` y firmada con huella Toroide `C-4`.
2. **Pista 3 — *«Clair de lune»*** (*Suite bergamasque*, No. 3, `1905`, `304.09 s` / `5:04`, `48 kHz / 16-bit` estéreo PCM, `58 385 078 B` WAV, `mean = -26.0 dB`, `max = -0.9 dB`):
   - **Autores y licencia:** Composición de **Claude Debussy** (`1862–1918`, **Dominio Público** `PD-old-auto-expired`); interpretación al piano de concierto por **Laurens Goedhart** (`2011`), bajo **CC BY 3.0**.
   - **Fuente:** [Wikimedia Commons — *Clair de lune (Claude Debussy) Suite bergamasque.ogg*](https://commons.wikimedia.org/wiki/File:Clair_de_lune_(Claude_Debussy)_Suite_bergamasque.ogg).
3. **Pista 2 — *«Original Toroide V.I.D.A.»*** (`30 s`, `48 kHz / 16-bit` estéreo PCM, `5 760 078 B` WAV):
   - **Autor y licencia:** **Miguel Elías Flores** (Instituto ODM — Programa V.I.D.A.), **CC BY 4.0**. Progresión armónica (`Am – Fmaj7 – C – G`) con arpegio pentatónico y paneo estéreo impulsados determinísticamente por las órbitas biyectivas sin ancillas $F_{3,1}$ y $F_{73,36}$ sobre $\operatorname{Fin}(2^{16})$.
4. **Pista 1 — *«Monkeys Spinning Monkeys»*** (fragmento de `30 s`, `48 kHz / 16-bit` estéreo PCM, `5 760 078 B` WAV):
   - **Autor y licencia:** **Kevin MacLeod** (`incompetech.com`), bajo **CC BY 4.0**.

---

## 2. Resultados exactos medidos y verificación bit a bit (`0` errores)

| Pista | WAV original (B) | `.flow` (B) | FLAC (B) | ALAC `.m4a` (B) | Ganador perfil `archivo` | Diferencia WAV original vs reconstruida |
| :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| **`01_Viral_RoyaltyFree`** | `5 760 078` | `1 943 401` (`pcm_flac`; nativo `2 105 846`) | **`1 943 239`** | `2 123 823` | `flac` (`flow` a `+162 B`, conservando cabecera WAV exacta) | **`0 B` (`sha256` idéntico)** |
| **`02_Original_Toroide_VIDA`** | `5 760 078` | **`904 701`** (`enigma_bands` nativo, **−84.3 %** vs WAV) | `972 307` | `1 421 308` | **`flow`** (**−6.95 % más chico que FLAC** y **−36.3 % vs ALAC**) | **`0 B` (`sha256` idéntico)** |
| **`03_ObraMaestra_ClairDeLune`** | `58 385 078` | `15 562 684` (`pcm_flac`, **−73.3 %** vs WAV; nativo `enigma_bands` `16 993 704`) | **`15 562 521`** | `17 732 307` | `flac` (`flow` a `+163 B`, conservando cabecera WAV exacta) | **`0 B` (`sha256` idéntico)** |
| **`04_Regalo_VIDA_Humanidad`** | `30 725 094` | `9 873 283` (`pcm_flac`, **−67.9 %** vs WAV; nativo `block_rice` `11 766 463`) | **`9 873 120`** | `11 742 512` | `flac` (`flow` a `+163 B`, conservando cabecera WAV exacta) | **`0 B` (`sha256` idéntico)** |

### Huellas criptográficas (`SHA-256`) y mecanismo Toroide `C-4` (`R_16` + `{1, 36, 221, 250}`)
- **`01_Viral_RoyaltyFree`**
  - `WAV SHA-256`: `fab563ecca87413750559ad79e4f8e0eb389a6186a0c72d16dc7f00e581fc007`
  - `Huella base F_{3,1}`: `e3b68a0438085227338e0338af300b3e0c01e9a5981dab6f66e8d68b4c6ab0b3`
  - `Huella Toroide C-4`: `b6dd6ff6250c757189e3a92c0ca48eda5d0166e1cf9c34c6533c2c4d967f44aa`
- **`02_Original_Toroide_VIDA`**
  - `WAV SHA-256`: `07e0edc19194103a59384ad1bf74f6579f0d3460b43ab603babd4e7f2f1e2526`
  - `Huella base F_{3,1}`: `e6fe20d4ea620fcd72851b2cadeb71d58f2f819533fe3b0613233f81b9882a74`
  - `Huella Toroide C-4`: `af1ac6df40ef5e22ef1b91a14d745d1607cffcb5daf3f7a2f5476870cfd52ccc`
- **`03_ObraMaestra_ClairDeLune`**
  - `WAV SHA-256`: `ff11bd191c80179b0e3cc08a9a8fe0ce95e95bfcffdc7650c1b4c11630e59a0f`
  - `Huella base F_{3,1}`: `bd6c30571951b1a00f09c0b5f1317554ec0f58efa8d6c5c5b89c273b1a98d992`
  - `Huella Toroide C-4`: `294fad55662c9bf6a8aafb7fb65d6e6a9859dccc88f9d10b2ffc35c4f748289f`
- **`04_Regalo_VIDA_Humanidad`**
  - `WAV SHA-256`: `15645c1a6c7065c7c42e7ee8c101b78404f35159b1b8846897dea527c0ccc6c9`
  - `Huella base F_{3,1}`: `59577495f36424fd818167c8e683d6934c6522736a8ac3cfb96e43d1b295c953`
  - `Huella Toroide C-4`: `37402538eccfc06910a8edbc3b867682a89e21cbe205a7ff24fe10451260ea43`

Los manifiestos completos generados por `portatil.py` se encuentran en [`manifiestos/`](manifiestos/) y el resumen consolidado en [`resumen_verificacion.json`](resumen_verificacion.json).
