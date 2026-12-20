# Program V.I.D.A. — Stage 1: Formal Verification, Reversible Affine-XOR Bijections & Double-Blind Study

> **[MIT + NO CLAUDE · MITNC-1.0](LICENSE)** — Miguel Elías Flores
>
> Esta licencia cubre únicamente el código y los escritos originales de mi exclusiva titularidad, salvo materiales con licencia propia. Excluye a Anthropic y a las partes definidas en la sección 2, incluido el uso para entrenamiento, evaluación y extracción de datos. Pido que se respete la autoría y se conserven los avisos de atribución.
>
> Se mantienen los permisos anteriores y las condiciones de terceros. Quedan fuera los materiales institucionales, de clientes y confidenciales, los datos personales, los medios y los pesos de modelos. [Origen de MITNC](https://github.com/the-shop/mitnc).
>
> **English.** This grant covers only original code and writing solely owned by Miguel Elías Flores unless separately licensed. Section 2 excludes Anthropic and related parties as defined there. Previous grants and third-party rights remain intact.


> *"Learning to trust that a simulation tells the truth"* — Machine-checked **Lean 4.36.0** proofs, **SHA-256 pre-registered double-blind experiments** (`PACTO.md`), classic **Lattice iCE40-HX8K FPGA** fault injection, exact **`complex128` quantum circuit** simulations, and **SI Landauer** physical accounting, reporting both verified discoveries and failed hypotheses openly without spin.

**No P vs NP claim:** P vs NP remains completely untouched (`DEMOSTRADO` inverting $g_{a,c}$ is polynomial; our complexity Lean modules only replicate classical results). No Millennium Prize claim is made.

---

## 1. Quick Verification in 2 Commands

Zero external Python dependencies (Python 3 stdlib only) and standalone Lean 4.36.0 (no Mathlib dependency):

```bash
python verificar_rapido.py
lean ReversibleAffineXor.lean
lean ToroideCapas.lean
```

---

## 2. The Core Finding — Blind Convergence of Five Independent Boxes

Under a strict pre-registered double-blind protocol (`PACTO.md` + SHA-256 sealed `.zip` envelopes), five isolated boxes—none able to read another's outputs—independently converged on the exact same infinite zero-ancilla bijective family on $\mathbb{Z}/2^k\mathbb{Z}$:

$$F_{2c+1, c}(h) = \bigl(((2c+1)h + c) \bmod 2^k\bigr) \oplus (h \gg 1)$$

1. **Lean 4 Formal Proof (`ReversibleAffineXor.lean`):** 35 theorems compiled cleanly (`EXIT_CODE=0`, standard axioms `[propext, Quot.sound]` / `[propext]` only, `0 sorry`, `0 bv_decide`), constructively proving:
   - universal 1-ancilla bijectivity of $\Phi_{a,c}$ on `Fin (2^k) × Fin 2` for **all** integers $a, c$ and **all** $k \ge 1$ (`deshacerPhi_Phi`, `Phi_deshacerPhi`, `PhiInt_biyectiva`);
   - exact **zero-ancilla bijectivity** of the entire infinite family $F_{2c+1, c}$ for **all** $k \ge 1$ via bitwise complement symmetry $F(\bar{h}) = F(h) \oplus 2^{k-1}$ (including $F_{3,1}$ and $F_{73,36}$), with explicit collision counterexample $F_{5,0}$ at $k = 3$.
2. **Exhaustive Oracle Search (`2,851,115,908` programs):** both the exact global $L=1$ optimum `F(501, 250)` and the exact global $L=2$ optimum `[F(443, 221), XSR(3)]` across $4.41\times 10^{12}$ length-2 pairs fall inside $a = 2c + 1$.
3. **Classic FPGA (`Lattice iCE40-HX8K`) & Quantum (`complex128`):** `F_{3,1}` cuts LUT4 area by **36.7%** ($k=8$: 31 vs. 49) and **40.3%** ($k=16$: 71 vs. 119) vs. Dual Modular Redundancy with **100.00%** fault detection on erroneous outputs, while holding a constant **12 peak qubits** across any number of quantum rounds $T$.

---

## 3. Honest Pros, Cons & Open Questions for Critique / Refutation

| What Works (`DEMOSTRADO` / `EXACTO` / `MEDIDO`) | What Failed & Hard Limits (`FALLA` reported openly) |
| :--- | :--- |
| 35 Lean 4 theorems with standard axioms only | Current CMOS/FPGA hardware incurs an energy overhead (**+62.7% to +138.9%** active cells; Landauer crossover lies at $0.01537\,k_B T$/cell; 15 mK cooling canceled by $20\,000\times$ Carnot factor) |
| 100.00% RTL fault detection on erroneous `y`; `F_{3,1}` beats DMR on LUT4 | Full re-forward V5 uses more LUT4s than $g$ on iCE40; DMR retains higher Fmax (`170.27` / `115.21 MHz`) |
| Exact `complex128` unitarity ($\le 1.6\times 10^{-15}$ bits residual) | Even-$a$ $g_{2,151}$ wins pure single-step quantum gate cost; V5 ties $g_{73,151}$ at 17 peak qubits in $k=8, T=1$ |
| Pre-registered ceiling exploration (`caja-negra-oraculo`) | Predicted ceiling `< 0.98` (`O1`) **failed**: exact $Q = 1.0000$ is reached at $L=4$ |
| 2,000,000-sample branching dataset (`caja-B-zt.json`) | **Yaglom's exponential limit law failed** (`CV = 3.0601` instead of `1`) |
| 191 randomness tests on $\pi$ | $\pi$ is indistinguishable from random ($p_{\text{KS}} = 0.5475$) |

**Open questions where refutation or prior-art pointers are warmly welcomed:**
1. *Full classification of $F_{a,c}$:* Which integer pairs $(a, c)$ outside $a = 2c + 1$ make $F_{a,c}$ bijective for all $k \ge 1$—and does $F_{2c+1,c}$ already appear in the $T$-function / ARX literature?
2. *Non-Yaglom branching scaling:* What explains the heavy-tailed scaling (`CV = 3.0601`) of the 2-adic preimage tree of $g_{a,c}$?

---

## 4. Repository Contents

| File | Description |
| :--- | :--- |
| [`PAPER-corregido.pdf`](PAPER-corregido.pdf) | Full audited manuscript (3.35 MB, 7 figures, 202/202 original prompts, 19/19 utilities, full bibliography & `[NO VERIFICADA]` paywall flags) |
| [`ReversibleAffineXor.lean`](ReversibleAffineXor.lean) | Standalone Lean 4.36.0 proof (35 theorems, standard axioms only, 0 `sorry`) |
| [`ToroideCapas.lean`](ToroideCapas.lean) | Standalone Lean 4.36.0 proof (`72` `#print axioms` in standard whitelist, 0 `sorry`) — 2-adic non-compatibility, arbitrary `M_L` towers, $k=4$ `revBits` threshold, no involutions for $k \ge 3$ |
| [`caja-B-zt.json`](caja-B-zt.json) | Raw branching-process dataset (`seed=20261125`, `n_samples=2,000,000`, `CV=3.0601`) |
| [`clases-equivalencia.json`](clases-equivalencia.json) | Equivalence-class dataset for affine-XOR maps |
| [`METRICAS-METODOLOGIA.csv`](METRICAS-METODOLOGIA.csv) | Pre-registered prediction & blind replication metrics ledger |
| [`CAJAS.csv`](CAJAS.csv) | Sealed experiment inventory |
| [`verificar_rapido.py`](verificar_rapido.py) | Zero-dependency Python 3 verification script |
| [`LEEME-VERIFICACION.md`](LEEME-VERIFICACION.md) | Quick reproduction instructions |
| [`VEREDICTO-DESTINO.md`](VEREDICTO-DESTINO.md) | Final four-layer closing verdict (`D1`–`D4` + `oraculo`) |
| [`VEREDICTO-TOROIDE.md`](VEREDICTO-TOROIDE.md) | Sealed double-blind Toroide verdict (`T1-lean`, `T2-mecanismo`, `T3-flow` vs `FLOW_VIDA_Milenario.zip`) |
| [`VEREDICTO-INCERTIDUMBRE.md`](VEREDICTO-INCERTIDUMBRE.md) | Sealed double-blind verdict on exhaustive bijective $(a,c)$ pairs ($k=2..8$) & Shannon limit |
| [`VEREDICTO-RECONSTRUCCION.md`](VEREDICTO-RECONSTRUCCION.md) | Sealed double-blind verdict (2026-11-28): can a worse codec rebuild the original? Derived case exact, token case exact, lossy-only case impossible (twins + 5 Lean theorems) |
| [`reconstruccion/`](reconstruccion/LEEME.md) | Evidence for that verdict: sealed prediction, blind briefs, each box's deliverables & sealed hypotheses, audit script and results, judge question & ruling |
| [`flor-que-regresa/`](flor-que-regresa/LEEME.md) | *The Returning Flower*: a 1,152-bit flower that the formula scrambles and that comes back by itself after 200,067,062 turns (interactive page, scripts, cycle structure) |
| [`universo-formula/`](universo-formula/LEEME.md) | *The Formula's Universe*: an interactive 3D page (one HTML file, plain WebGL) to see the shape of the formula on all 65,536 16-bit words — the box, the 10 wheels, the 3- and 4-bit cubes and the bit-dependence bars; it checks itself against reference numbers |
| [`VEREDICTO-VOLUMEN.md`](VEREDICTO-VOLUMEN.md) | Sealed verdict (2026-11-28): can FLOW raise the volume cleanly? *It depends* — not as it was; yes once extended, three clean ways (14 Lean theorems, 24-byte recipe) |
| [`volumen/`](volumen/LEEME.md) | Evidence for that verdict: sealed position, the judge's ruling and theorems, the audit, and the extended codec (`FLOWVOL1`) |
| [`VEREDICTO-SEMILLA.md`](VEREDICTO-SEMILLA.md) | Sealed verdict (2026-11-28): can a seed rebuild everything? *It depends* — 14 definitions, each with a Lean theorem or exact computation; 18 bytes rebuild 2,880,000 |
| [`semilla/`](semilla/LEEME.md) | Evidence for that verdict: sealed position, the opposing brief (Codex), the judge's ruling and theorems, the seed reconstructor, and tiny seed files anyone can expand |
| [`VEREDICTO-4D.md`](VEREDICTO-4D.md) | Sealed verdict (2026-11-28): can a 4D sound be built? *Both in part* — it was built; four channels do not fit in plain stereo without extra bits (36 Lean declarations); the improvement is a normal stereo file plus an exact token |
| [`sonido-4d/`](sonido-4d/LEEME.md) | Evidence for that verdict: sealed prediction, the hidden-hypothesis prototype (Gemini), the judge's ruling, theorems and corrected format, the audit with an independent decoder, and an audio-free demo |
| [`VEREDICTO-PANTALLA.md`](VEREDICTO-PANTALLA.md) | Sealed verdict (2026-11-28): can a better "driver" improve a laptop display? *It depends; both in part* — a simulator only, nothing measured on the real panel: 12.7% modelled saving (0.5 W of 4.1 W), reversed if the per-pixel work runs on the CPU; the formula adds nothing here |
| [`pantalla/`](pantalla/LEEME.md) | Evidence for that verdict: sealed position, the blind "surprise" box (Gemini), the judge's ruling, audit and tool (a simulator, plus a read-only observer nobody has run), the independent re-computation, and the synthetic recording |
| [`flow-unido/`](flow-unido/LEEME.md) | The three extensions (volume, seed mode, stereo + token) merged into one codec, with the three volume defects fixed; includes its tests and an independent review (`flow-unido/revision/`) |
| [`escucha/`](escucha/LEEME.md) | Listening tools: blind ABX test with sealed envelopes, and a labelled listening room across codecs |
| [`HUELLAS-sobres.txt`](HUELLAS-sobres.txt) | SHA-256 chain of custody log for all sealed `.zip` archives |
| [`musica-flow/`](musica-flow/README.md) | FLOW V.I.D.A. lossless audio showcase (4 tracks, manifests, `C-4` hashes & native Windows/Mac/iOS player + universal codec adapter) |

---

## 5. Credits, Prior Work & Governance

- **Principal Author:** **Miguel Elías Flores** (Instituto ODM — `nut.miguelelias@gmail.com`): scientific direction, hypotheses, double-blind protocol, and honesty criteria.
- **Participating AI Systems & Research Teams:** **Google DeepMind / Google Gemini** (Antigravity: Gemini 4 Neon, Argon, Hydrogen, Carbon), **Anthropic Claude** (Mythos 5.2, Opus 5.5, Sonnet 5.5), and **OpenAI Codex** (GPT-6.2 Astra), with **Lean 4.36.0** serving as formal verifier.
- **Human Collaborators:** **Isaac Cifuentes**, **Luis Ignacio Olivares Loo**, and **Ing. José Antonio González Muñoz** (independent technical/mathematical kit reviews remain pending; no validation is attributed on their behalf).
- **Prior Authors Explicitly Credited:** Bertrand, Mercier & Giambiasi (1974), Lipmaa, Wallén & Dumas (2004), Lipmaa & Moriai (2001), Lipmaa (2002), Klimov & Shamir (2002–2004), Anashin (1994–2014), Kolmogorov (1938), Yaglom (1947), Landauer (1961), Bennett (1973), Maslov & Dueck (2004), Earn & Tremaine (1992), Rein & Tamayo (2018), Russell & Burch (1959), and Kodathala, Pollishetty & Cargill (2026).
- **Previous license proposal:** `CC BY 4.0`, subject to the author's governance condition below:

> *Governance, Compute Cost, Prior-Work Respect, and Attribution Condition (Principal Author — Miguel Elías Flores, Instituto ODM):* This independent research was conducted and formally verified using commercial subscriptions, licenses, and compute credits funded directly by the author (Anthropic Claude, Google Gemini via Antigravity, and OpenAI Codex). Prior to any final licensing or downstream commercial arrangement, the author requests an explicit discussion with the teams behind the participating AI models and human collaborators (subject to explicit written consent from each person) regarding: (1) attribution, licensing, and whether any royalty, research-fund, or institutional recognition framework should apply to the participating AI models and their research teams, (2) compute-credit support or cost recognition accounting for the author's direct expenditure on licenses and usage credits, and (3) strict respect for prior-work authorship, academic citations, and any third-party licenses or rights over prior or derivative works.

---

## 6. FLOW V.I.D.A. Audio Showcase & Adaptive Player (Release [`v1.1-musica-flow`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/tag/v1.1-musica-flow))

A companion demonstration applying the lossless `FLOW V.I.D.A.` codec (`0` bit errors, verified `SHA-256` WAV roundtrip) and Toroide `C-4` (`R_16` + `{1, 36, 221, 250}`) fingerprint to 4 legally cleared / original tracks—featuring *Clair de lune* (Debussy PD / Laurens Goedhart `CC BY 3.0`) and an original orchestral piece (*Regalo V.I.D.A. para la Humanidad*, `CC BY 4.0`)—is documented in [`musica-flow/README.md`](musica-flow/README.md) with playable `.mp3`, `.m4a` (ALAC), `.flac`, and `.flow` binaries hosted in Release [`v1.1-musica-flow`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/tag/v1.1-musica-flow).

Native cross-platform playback (**Windows + macOS + iOS/iPadOS Safari PWA** in [`musica-flow/reproductor/`](musica-flow/reproductor/LEEME-REPRODUCTOR.md) and [`FLOW_Player_Windows_Mac_iOS.zip`](https://github.com/nutmiguelelias-blip/programa-vida-escalon1/releases/download/v1.1-musica-flow/FLOW_Player_Windows_Mac_iOS.zip)) includes hardware-adaptive speaker/headphone DSP (`Auto`, `Estudio Bit-Exact`, `Enhancer`, `Laptop`, `Audífonos`, `Bluetooth`, `Monitor`, `Mono`) plus the universal reversible formula & cross-codec converter [`adaptador_universal.py`](musica-flow/reproductor/adaptador_universal.py).

---

## 7. Addendum (2026-11-28) — Can a worse codec rebuild the original? The Returning Flower & listening tools

A one-day pre-registered wager — author: *yes*; Claude: *no*, sealed with SHA-256 before any measurement — run as **two blind teams on byte-identical boxes** (Gemini via Antigravity, OpenAI Codex), then **re-computed by an audit** and put to a judge through a neutral question. Full verdict (Spanish): [`VEREDICTO-RECONSTRUCCION.md`](VEREDICTO-RECONSTRUCCION.md).

```mermaid
flowchart LR
    A["Written wager"] --> B["Sealed prediction<br/>SHA-256"]
    B --> C["Identical blind boxes<br/>brief without hypothesis"]
    C --> G["Gemini team"]
    C --> X["Codex team"]
    G --> V["Audit: everything<br/>is recomputed"]
    X --> V
    V --> S["Sealed .zip envelopes"]
    V --> F["Verdict"]
    B --> J["Judge, neutral question"]
    J --> F
```

| Case | Result | Status |
| :--- | :--- | :--- |
| **Derived** — rebuild the 30.73 MB WAV of track 4 from the 2.56 MB MP3 it was made from | Bit-exact (same SHA-256) by both blind teams and by the audit; FLAC of the same WAV is 9.87 MB | `EXACTO` — the author's hypothesis holds here |
| **With a token** — MP3 64 kbps + a correction file | Bit-exact, re-run in a folder without the original; the best token (Codex team) makes MP3 + token 95.7% of direct FLAC on this excerpt | `EXACTO` |
| **Lossy file alone** — recover a 15 s excerpt from its MP3 64 kbps only | No team hit the target hash; both delivered *twins* (different PCM, byte-identical MP3); 99 of 100 single-bit flips of the original leave the MP3 unchanged | `EXACTO` — impossible in general |
| **Why** — five Lean 4 theorems (twins block inversion; bijections never remove twins; pigeonhole; minimum token size) | Proved independently by both teams, re-compiled: exit 0, standard axioms only, statements identical | `DEMOSTRADO` |

**What the reversible formula does and does not do.** $F_{2c+1,c}$ and Toroide `C-4` round-trip all 65,536 16-bit words with 0 errors. Applied to MP3-decoded samples they do not move them closer to the original (965 matching samples drop to 18–40, chance level). A bijection cannot restore bits that another codec discarded; a **token** can, and its size is now measured.

**The Returning Flower** ([`flor-que-regresa/`](flor-que-regresa/LEEME.md)). A 48×24-pixel flower goes through Toroide `C-4` and back with 0 differing pixels. Applied over and over *without ever undoing it*, the flower returns by itself at turn **200,067,062** = 61,711 × 3,242: the formula splits the 16-bit words into 10 closed wheels, the flower lives on the two largest, and since their lengths are coprime its journey is a single thread covering a whole torus. Every pair of wheels makes its own torus (21 in all), and any picture whatsoever returns by turn 78,117,384,760,272.

```
..........................######................
........................#########...............
.......................###########..............
........#######........###########..............
......############....###########...............
......##############..##########................
.......##############.#########.................
........##############.#######....######........
...........#################.###############....
...............##############################...
...............##############################...
...........#################.###############....
........##############.#######....######........
.......##############.#########.................
......##############..##########................
......############....###########...............
........#######........###########..............
.......................###########..............
.......................##########...............
.......................##.######................
```

**The Formula's Universe** ([`universo-formula/`](universo-formula/LEEME.md)). An interactive 3D page — one HTML file, plain WebGL, nothing to install — to *see* the shape of $F_{2c+1,c}$ and Toroide `C-4` at the level of bits. Everything that moves is computed in the browser from the formula itself, and on load the page checks itself against reference numbers produced separately by the original Python code (7 of 7). Four views: **the box** (all 65,536 16-bit words as points in a 64×32×32 lattice; applying the formula sends every point to another slot with 0 collisions, and undoing it brings each one back), **the wheels** (the 10 closed cycles as rings; three words never move: 41,184, 43,547 and 45,861), **the cube** (the same rule on 3-bit and 4-bit words, as arrows between the corners of a cube and of a hypercube) and **the bits** (flip one input bit and count how often each output bit flips). Two things it makes visible: a row of 64 neighbouring words lands on only 3 rows after the formula alone, and on 63 different rows after the full Toroide; and the input-to-output dependence goes from a staircase after one round (106 of 256 cells never change) to an average of 49.8% after four — not perfectly even, cells range from 24.1% to 60.4%.

![Six moments of the page: the box scrambled by Toroide C-4, the arrows of a row of 64 neighbours (formula alone, then full Toroide), the 10 wheels, the 3-bit cube and the one-round staircase](universo-formula/capturas/mosaico.jpg)

*Limits.* A finite toy universe of 16-bit words: it models nothing physical and is not a proof of security or of perfect randomness (the largest wheel has 61,711 words, not 65,536). Tested in one browser engine (Chromium) at desktop and phone sizes; for each animation the start, the middle and the end were checked, not the full motion. Built and checked by an AI system; human review is pending.

**Listening tools** ([`escucha/`](escucha/LEEME.md)). A blind ABX page with sealed envelopes (16 trials, pass at 12, no feedback until the end, one envelope is a bit-exact control) and a labelled listening room with the same excerpt in FLOW, MP3, Opus, AAC and Vorbis, time-aligned and loudness-matched within 0.05 LU.

**Honest limits.** The Gemini token box ran out of time (its exact quantities were audited and match). The judge was a stand-in (GPT-6 Astra, max reasoning); the named judge is still pending. Track 4's "original" itself came from a 128 kbps MP3. One excerpt of one piece: size figures do not generalize. Both teams and the orchestrator are AI systems; human review is pending. Nobody has listened yet: the listening pages were tested muted. The counting argument is classical (pigeonhole, Shannon 1948) and lossy-core-plus-correction formats already exist; the value here is measuring it blind, with hashes, on this codec.

**Three more wagers closed the same day** (verdicts in Spanish; one AI judge-and-builder each, then a full re-computation by the audit):

- [`VEREDICTO-VOLUMEN.md`](VEREDICTO-VOLUMEN.md) — *"FLOW can also raise the volume cleanly."* Ruling: **it depends.** FLOW as it was had no volume control. Extended ([`volumen/codec_nuevo/`](volumen/LEEME.md)), it does it three clean ways: a **24-byte recipe** that leaves the audio untouched, an **exactly reversible gain** inside the headroom (+0.74 dB on this excerpt), and a look-ahead limiter that keeps the original inside the file (+2.3 LU, peaks at or below −1 dBFS, exact undo). Fourteen Lean theorems: a gain of 1 or more never merges two samples; a gain below 1 always does; no bijection undoes clipping. All seven rows of the clipping sweep were re-computed and match.
- [`VEREDICTO-SEMILLA.md`](VEREDICTO-SEMILLA.md) — *"A seed can rebuild everything."* Ruling: **it depends**, split into 14 definitions. Yes for anything a known rule produced: an **18-byte seed rebuilds 2,880,000 bytes exactly** through Toroide `C-4`, every step re-checked against the original formula; the best general-purpose compressor needs 124,000 bytes because, without the rule, one turn of the 61,711-word wheel looks like noise. No as a universal promise: no fixed decoder shortens every file. For the real music excerpt the shortest seed found is 1,300,329 bytes (45.2% of the PCM) — for recorded music, a seed is simply its best lossless compression. The seed files are in [`semilla/semillas/`](semilla/LEEME.md); expand them yourself.

- [`VEREDICTO-4D.md`](VEREDICTO-4D.md) — *"A 4D sound can be built."* Ruling: **both in part.** It was built: a four-channel sound field (first-order Ambisonics) with sources moving in time, its headphone render and a head-rotated render. It does **not** fit in plain 16-bit stereo without extra bits (64 bits per frame against 32; no bijection helps). The improvement is **a normal stereo file plus a token**: together they return the four channels exactly; stored with FLOW the pair is 15.4% lighter than the four channels stored directly. The judge found an overflow bug in the prototype's integer transform and fixed it; the audit re-implemented the format from the specification (0 differing samples in 2,880,000; 0 failures in 2,000,000 random frames, against 26.8% for the original scheme) and found that, for this scene, the four channels regenerate exactly from the original stereo plus the recipe.

Limits of these three: one 15-second excerpt; nobody has listened to the louder or the spatial versions yet (the headphone render uses a simple synthetic head model); the three extensions were later merged into one codec in [`flow-unido/`](flow-unido/LEEME.md), which also fixes the three defects that an automated review found in the volume extension (the per-wager copies are kept unchanged as evidence; one edge case, a sustained tone exactly at the Nyquist frequency, still exceeds the limiter's ceiling and is documented there); all agents and the audit are AI systems, and human review is pending.

**A fifth wager, away from audio** ([`VEREDICTO-PANTALLA.md`](VEREDICTO-PANTALLA.md), evidence in [`pantalla/`](pantalla/LEEME.md)) — *"A better driver can improve this laptop's display."* Ruling: **it depends; both sides partly right.** There is no real driver here and **no watt was measured on a real panel**: it is a user-space simulator fed by a synthetic recording (four 10-second scenes, 1366×768 at 60 Hz) and an energy model whose electrical constants come from a sibling panel's data sheet or are plain assumptions. In that model the hypothetical driver — backlight dimming with pixel compensation, 40 Hz only for still text — saves **12.7%** of the display's energy on average (still text 4.7%, scrolling 0%, video 20.2%, game 26.1%), about 0.5 W of 4.1 W, with no frame dropped and at most 0.76% of pixels off by more than 2 L\* at the worst instant — though the brightest highlights are visibly dimmed. The blind "surprise" box (Gemini) put at the centre the variable that flips the answer: doing the per-pixel work on the CPU costs far more than it saves (about 7.8 W modelled against 0.5 W for the NumPy code that was timed; tighter code would cost less, and the 10 W per busy core is an assumption), so the gain exists only if display hardware does it. Turning the brightness down by hand from 90% to 50% saves 2.2 times as much in the same model (1.16 W). The reversible formula adds nothing here (0 of 20 dithering comparisons against Bayer; 0 W). The judge scored the sealed positive position 7 of 11 and the surprise 5 of 8; the audit re-ran the judge's tool (40 numbers identical) and recomputed its energy and quality along an independent path (largest energy difference 1.4×10⁻¹³ J). *Limits:* the judge was a stand-in (GPT-6 Astra, ultra reasoning; the account rejected the model that had been requested); the positive position, the orchestration and the audit all come from the same AI system (Claude), and the judge saw the position it was judging; the baseline is an invented "normal driver", not the installed one; the read-only live observer shipped with the tool has never been run against a real machine; human review is pending.

**Still open, hash published before the result:** a 600 nm light-wave table `36a9c8b4…f7c53c` (the three boxes have delivered; the comparison and the opening of the sealed prediction are pending).
