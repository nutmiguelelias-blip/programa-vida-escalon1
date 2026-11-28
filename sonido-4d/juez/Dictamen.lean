/-
DICTAMEN DEL JUEZ
Procedencia: se incorporan sin cambiar sus enunciados las demostraciones del archivo
material/oculta/pruebas/Teoremas4D.lean. Su seccion 1 procede a su vez de
material/herramientas/Teoremas.lean. Ambos originales fueron copiados y recompilados
en auditoria_formal/; las huellas y salidas constan en compilacion.txt.

Alcance: los tipos Fin modelan conjuntos finitos de palabras; Int modela enteros
sin limite de amplitud. Ningun teorema declara una medicion perceptual ni demuestra
el numero de dimensiones de nuestro universo. Los teoremas adicionales al final
hacen explicitos esos limites y separan necesidad de suficiencia.
-/

/-
  Teoremas4D.lean — Demostraciones formales a nivel de bits sobre «sonido 4D».
  Caja G-OCULTA.

  Incluye los cinco teoremas base (T1–T5) y controles de `material/herramientas/Teoremas.lean`
  (sin modificar ninguna definición ni enunciado base), y demuestra las consecuencias exactas
  para las definiciones D1–D5 de «sonido 4D», la invarianza frente a biyecciones reversibles
  (como F_{2c+1,c} y Toroide C-4), la constructividad exacta de la arquitectura de dos capas
  (estéreo + ficha espacial mínima de 32 bits/trama), el compromiso de resolución en 32 bits
  y la reversibilidad exacta del lifting multicanal propuesto para FLOW.

  Sin `sorry`. Solo axiomas estándar de Lean 4.
-/

-- ============================================================================
-- SECCIÓN 1: Teoremas base (copiados de material/herramientas/Teoremas.lean)
-- ============================================================================

/-- `R` deshace a `L`: de la salida siempre recupera la entrada exacta. -/
def Deshace {α β : Type} (L : α → β) (R : β → α) : Prop :=
  ∀ x, R (L x) = x

/-- Gemelos: dos entradas distintas a las que `L` da la misma salida. -/
def Gemelos {α β : Type} (L : α → β) (x y : α) : Prop :=
  x ≠ y ∧ L x = L y

/-- T1. Si `L` tiene un par de gemelos, ninguna `R` la deshace. -/
theorem gemelos_impiden_deshacer {α β : Type} (L : α → β) (x y : α)
    (h : Gemelos L x y) : ¬ ∃ R : β → α, Deshace L R := by
  intro ⟨R, hR⟩
  have he : x = y := calc
    x = R (L x) := (hR x).symm
    _ = R (L y) := congrArg R h.2
    _ = y := hR y
  exact h.1 he

/-- T2. Poner un paso reversible antes de `L` y cualquier paso después no quita los gemelos. -/
theorem pasos_reversibles_no_quitan_gemelos {α β γ δ : Type}
    (L : α → β) (antes : δ → α) (antesInv : α → δ) (despues : β → γ)
    (hAntes : ∀ a, antes (antesInv a) = a)
    (x y : α) (h : Gemelos L x y) :
    Gemelos (fun d => despues (L (antes d))) (antesInv x) (antesInv y) := by
  constructor
  · intro he
    apply h.1
    calc
      x = antes (antesInv x) := (hAntes x).symm
      _ = antes (antesInv y) := congrArg antes he
      _ = y := hAntes y
  · dsimp
    rw [hAntes x, hAntes y, h.2]

/-- Una aplicación que distingue todas las entradas necesita suficientes salidas. -/
theorem cota_inyectiva {m n : Nat} (F : Fin m → Fin n)
    (hi : ∀ x y, F x = F y → x = y) : m ≤ n := by
  induction m generalizing n with
  | zero => omega
  | succ m ih =>
    cases n with
    | zero => exact False.elim (Nat.not_lt_zero _ (F ⟨0, by omega⟩).isLt)
    | succ n =>
      let origen : Fin (m + 1) := ⟨0, by omega⟩
      let pivote := F origen
      have distinto (i : Fin m) : (F i.succ).val ≠ pivote.val := by
        intro heq
        have he := hi i.succ origen (Fin.ext heq)
        have hv := congrArg Fin.val he
        dsimp [origen] at hv
        omega
      let G : Fin m → Fin n := fun i =>
        ⟨if (F i.succ).val < pivote.val then (F i.succ).val else (F i.succ).val - 1,
         by
          have hn := distinto i
          have hf := (F i.succ).isLt
          have hp := pivote.isLt
          split <;> omega⟩
      have hG : ∀ x y, G x = G y → x = y := by
        intro x y heq
        have hv := congrArg Fin.val heq
        have hx := distinto x
        have hy := distinto y
        have hxy : (F x.succ).val = (F y.succ).val := by
          dsimp [G] at hv
          split at hv <;> split at hv <;> omega
        have he := hi x.succ y.succ (Fin.ext hxy)
        have hs := congrArg Fin.val he
        apply Fin.ext
        dsimp at hs
        omega
      have hc := ih G hG
      omega

/-- T3. Palomar: si hay más entradas posibles que salidas posibles, existen gemelos. -/
theorem mas_entradas_que_salidas {m n : Nat} (h : n < m) (L : Fin m → Fin n) :
    ∃ x y : Fin m, Gemelos L x y := by
  classical
  apply Classical.byContradiction
  intro hno
  have hi : ∀ x y, L x = L y → x = y := by
    intro x y he
    apply Classical.byContradiction
    intro hn
    exact hno ⟨x, y, hn, he⟩
  have hc := cota_inyectiva L hi
  omega

/-- T4. Ficha mínima: si con una ficha de `t` valores posibles siempre se recupera la entrada,
    entonces `m ≤ t * n`. -/
theorem ficha_minima {m n t : Nat} (L : Fin m → Fin n) (ficha : Fin m → Fin t)
    (R : Fin n → Fin t → Fin m) (h : ∀ x, R (L x) (ficha x) = x) : m ≤ t * n := by
  let codigo : Fin m → Fin (t * n) := fun x =>
    ⟨(ficha x).val * n + (L x).val, by
      have hf : (ficha x).val + 1 ≤ t := (ficha x).isLt
      have hm := Nat.mul_le_mul_right n hf
      have hL := (L x).isLt
      rw [Nat.add_mul, Nat.one_mul] at hm
      omega⟩
  apply cota_inyectiva codigo
  intro x y he
  have hv := congrArg Fin.val he
  dsimp [codigo] at hv
  have hL : (L x).val = (L y).val := by
    have hr := congrArg (fun z : Nat => z % n) hv
    simpa [Nat.add_mod, Nat.mul_mod, Nat.mod_eq_of_lt (L x).isLt,
      Nat.mod_eq_of_lt (L y).isLt] using hr
  have hn : 0 < n := by have := (L x).isLt; omega
  have hm : (ficha x).val * n = (ficha y).val * n := by omega
  have hf : (ficha x).val = (ficha y).val := Nat.mul_right_cancel hn hm
  calc
    x = R (L x) (ficha x) := (h x).symm
    _ = R (L y) (ficha y) := by rw [Fin.ext hL, Fin.ext hf]
    _ = y := h y

/-- T5. En bits: entradas de `a` bits, salidas de `b` bits y ficha de `f` bits obligan a `a ≤ f + b`. -/
theorem ficha_minima_en_bits {a b f : Nat}
    (L : Fin (2 ^ a) → Fin (2 ^ b)) (ficha : Fin (2 ^ a) → Fin (2 ^ f))
    (R : Fin (2 ^ b) → Fin (2 ^ f) → Fin (2 ^ a))
    (h : ∀ x, R (L x) (ficha x) = x) : a ≤ f + b := by
  have hc := ficha_minima L ficha R h
  rw [← Nat.pow_add] at hc
  exact (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp hc

/-- Control 1: una función reversible sí se deshace. -/
theorem control_reversible : ∃ R : Fin 4 → Fin 4, Deshace (fun x : Fin 4 => x) R := by
  exact ⟨fun x => x, fun _ => rfl⟩

/-- Control 2: con ficha suficiente sí se recupera la entrada. -/
theorem control_ficha :
    ∃ (L : Fin 4 → Fin 2) (ficha : Fin 4 → Fin 2) (R : Fin 2 → Fin 2 → Fin 4),
      ∀ x, R (L x) (ficha x) = x := by
  let L : Fin 4 → Fin 2 := fun x => ⟨x.val % 2, by omega⟩
  let ficha : Fin 4 → Fin 2 := fun x => ⟨x.val / 2, by omega⟩
  let R : Fin 2 → Fin 2 → Fin 4 := fun s f =>
    ⟨f.val * 2 + s.val, by have := f.isLt; have := s.isLt; omega⟩
  refine ⟨L, ficha, R, ?_⟩
  intro x
  apply Fin.ext
  dsimp [L, ficha, R]
  omega

-- ============================================================================
-- SECCIÓN 2: Teoremas específicos sobre sonido 4D a nivel de bits
-- ============================================================================

/-- Lema auxiliar: si `b < a`, entonces `2 ^ b < 2 ^ a`. -/
theorem pow2_lt_pow2 {b a : Nat} (h : b < a) : 2 ^ b < 2 ^ a :=
  Nat.pow_lt_pow_right (by decide : 1 < 2) h

/-- T6a. General: si `b < a`, ningún mapeo de `a` bits a `b` bits es invertible. -/
theorem embudo_bits_sin_inversa {a b : Nat} (h : b < a) (L : Fin (2 ^ a) → Fin (2 ^ b)) :
    ¬ ∃ R : Fin (2 ^ b) → Fin (2 ^ a), Deshace L R := by
  obtain ⟨x, y, hgem⟩ := mas_entradas_que_salidas (pow2_lt_pow2 h) L
  exact gemelos_impiden_deshacer L x y hgem

/-- T6b (D1 / D3 / D4 a 16 bits): 4 canales de `k ≥ 1` bits (`4*k` bits/trama)
    no caben sin pérdida en estéreo de 2 canales (`2*k` bits/trama). -/
theorem cuatro_canales_no_caben_en_estereo {k : Nat} (hk : 1 ≤ k)
    (L : Fin (2 ^ (4 * k)) → Fin (2 ^ (2 * k))) :
    ¬ ∃ R : Fin (2 ^ (2 * k)) → Fin (2 ^ (4 * k)), Deshace L R := by
  apply embudo_bits_sin_inversa
  omega

/-- Especialización exacta a 16 bits: 64 bits/trama (4 canales) → 32 bits/trama (estéreo). -/
theorem foa16_no_cabe_en_estereo16 (L : Fin (2 ^ 64) → Fin (2 ^ 32)) :
    ¬ ∃ R : Fin (2 ^ 32) → Fin (2 ^ 64), Deshace L R :=
  cuatro_canales_no_caben_en_estereo (k := 16) (by omega) L

/-- T6c (D5 a 16 bits): un campo de primer orden en 4D espaciales (5 canales = 80 bits/trama)
    tampoco cabe sin pérdida en estéreo de 2 canales (32 bits/trama). -/
theorem cinco_canales_no_caben_en_estereo16 (L : Fin (2 ^ 80) → Fin (2 ^ 32)) :
    ¬ ∃ R : Fin (2 ^ 32) → Fin (2 ^ 80), Deshace L R :=
  embudo_bits_sin_inversa (by omega) L

/-- T7a (Ficha mínima para D1/D3): recuperar 4 canales de `k` bits desde estéreo (`2*k` bits)
    más una ficha de `f` bits obliga a `2 * k ≤ f`. -/
theorem ficha_minima_4D_a_estereo {k f : Nat}
    (L : Fin (2 ^ (4 * k)) → Fin (2 ^ (2 * k)))
    (ficha : Fin (2 ^ (4 * k)) → Fin (2 ^ f))
    (R : Fin (2 ^ (2 * k)) → Fin (2 ^ f) → Fin (2 ^ (4 * k)))
    (h : ∀ x, R (L x) (ficha x) = x) : 2 * k ≤ f := by
  have hc := ficha_minima_en_bits L ficha R h
  omega

/-- Especialización a 16 bits: la ficha mínima para recuperar 4 canales (64 bits/trama)
    desde estéreo (32 bits/trama) es al menos 32 bits/trama (2 canales de 16 bits). -/
theorem ficha_minima_foa16 {f : Nat}
    (L : Fin (2 ^ 64) → Fin (2 ^ 32))
    (ficha : Fin (2 ^ 64) → Fin (2 ^ f))
    (R : Fin (2 ^ 32) → Fin (2 ^ f) → Fin (2 ^ 64))
    (h : ∀ x, R (L x) (ficha x) = x) : 32 ≤ f :=
  ficha_minima_4D_a_estereo (k := 16) L ficha R h

/-- Especialización D5 a 16 bits: recuperar 5 canales (80 bits/trama) desde estéreo (32 bits)
    exige ficha de al menos 48 bits/trama (3 canales adicionales). -/
theorem ficha_minima_espacio4D_16 {f : Nat}
    (L : Fin (2 ^ 80) → Fin (2 ^ 32))
    (ficha : Fin (2 ^ 80) → Fin (2 ^ f))
    (R : Fin (2 ^ 32) → Fin (2 ^ f) → Fin (2 ^ 80))
    (h : ∀ x, R (L x) (ficha x) = x) : 48 ≤ f := by
  have hc := ficha_minima_en_bits L ficha R h
  omega

/-- T8 (Invarianza frente a F_{2c+1,c} / Toroide C-4 o cualquier biyección reversible):
    anteponer una biyección reversible antes del embudo y cualquier paso después
    sigue produciendo gemelos e impide recuperar los 4 canales desde el estéreo solo. -/
theorem reversible_antes_no_permite_4D_en_estereo {k : Nat} (hk : 1 ≤ k)
    (L : Fin (2 ^ (4 * k)) → Fin (2 ^ (2 * k)))
    (antes : Fin (2 ^ (4 * k)) → Fin (2 ^ (4 * k)))
    (antesInv : Fin (2 ^ (4 * k)) → Fin (2 ^ (4 * k)))
    (hAntes : ∀ a, antes (antesInv a) = a)
    (despues : Fin (2 ^ (2 * k)) → Fin (2 ^ (2 * k))) :
    ¬ ∃ R : Fin (2 ^ (2 * k)) → Fin (2 ^ (4 * k)),
        Deshace (fun d => despues (L (antes d))) R := by
  obtain ⟨x, y, hgem⟩ := mas_entradas_que_salidas (pow2_lt_pow2 (show 2 * k < 4 * k by omega)) L
  have hgem2 := pasos_reversibles_no_quitan_gemelos L antes antesInv despues hAntes x y hgem
  exact gemelos_impiden_deshacer _ (antesInv x) (antesInv y) hgem2

/-- T8b: aplicar una biyección palabra a palabra (como F_{2c+1,c} o Toroide C-4) sobre cada uno
    de los 4 canales define una biyección sobre cuádruplas de palabras. -/
theorem biyeccion_en_cuatro_canales {α : Type} (g gInv : α → α) (hg : ∀ a, g (gInv a) = a) :
    ∀ t : α × α × α × α,
      (fun (a, b, c, d) => (g a, g b, g c, g d))
        ((fun (a, b, c, d) => (gInv a, gInv b, gInv c, gInv d)) t) = t := by
  intro ⟨a, b, c, d⟩
  simp [hg]

/-- T9a (Control constructivo en bits para D3): con ficha exacta de `2*k` bits (32 bits a 16 bits/ch),
    SÍ existe un esquema reversible que separa `4*k` bits en salida estéreo de `2*k` bits
    y ficha de `2*k` bits, recuperando exactamente los `4*k` bits. -/
theorem construccion_D3_cota_alcanzable (k : Nat) :
    ∃ (L : Fin (2 ^ (4 * k)) → Fin (2 ^ (2 * k)))
      (ficha : Fin (2 ^ (4 * k)) → Fin (2 ^ (2 * k)))
      (R : Fin (2 ^ (2 * k)) → Fin (2 ^ (2 * k)) → Fin (2 ^ (4 * k))),
      ∀ x, R (L x) (ficha x) = x := by
  let B := 2 ^ (2 * k)
  have hB : 0 < B := Nat.pow_pos (by decide : 0 < 2)
  have hpow : 2 ^ (4 * k) = B * B := by
    dsimp [B]
    rw [← Nat.pow_add]
    congr 1
    omega
  let L : Fin (2 ^ (4 * k)) → Fin (2 ^ (2 * k)) := fun x =>
    ⟨x.val % B, Nat.mod_lt _ hB⟩
  let ficha : Fin (2 ^ (4 * k)) → Fin (2 ^ (2 * k)) := fun x =>
    ⟨x.val / B, by
      have hx : x.val < B * B := hpow ▸ x.isLt
      exact Nat.div_lt_of_lt_mul hx⟩
  let R : Fin (2 ^ (2 * k)) → Fin (2 ^ (2 * k)) → Fin (2 ^ (4 * k)) := fun s f =>
    ⟨f.val * B + s.val, by
      rw [hpow]
      have hf : f.val + 1 ≤ B := f.isLt
      have hm := Nat.mul_le_mul_right B hf
      have hs : s.val < B := s.isLt
      rw [Nat.add_mul, Nat.one_mul] at hm
      omega⟩
  refine ⟨L, ficha, R, ?_⟩
  intro x
  apply Fin.ext
  dsimp [L, ficha, R]
  have hdm := Nat.div_add_mod x.val B
  rw [Nat.mul_comm]
  exact hdm

/-- T9b (Lifting entero exacto del prototipo D3):
    Para cualquier regla entera `div2 : Int → Int` (en Python `// 2`) y cualesquiera filtros
    deterministas de optimización estéreo/binaural `gL gR : Int → Int → Int` dependientes de
    `(X, Z)`, la transformación `(W, X, Y, Z) ↔ ((L, R), (X, Z))` es una biyección exacta en `Int^4`. -/
def codificarLifting4D (div2 : Int → Int) (gL gR : Int → Int → Int)
    (W X Y Z : Int) : (Int × Int) × (Int × Int) :=
  let R0 := W - div2 Y
  let L0 := R0 + Y
  ((L0 + gL X Z, R0 + gR X Z), (X, Z))

def decodificarLifting4D (div2 : Int → Int) (gL gR : Int → Int → Int)
    (estereo : Int × Int) (ficha : Int × Int) : Int × Int × Int × Int :=
  let (L, R) := estereo
  let (X, Z) := ficha
  let L0 := L - gL X Z
  let R0 := R - gR X Z
  let Y := L0 - R0
  let W := R0 + div2 Y
  (W, X, Y, Z)

theorem lifting4D_ida_y_vuelta (div2 : Int → Int) (gL gR : Int → Int → Int)
    (W X Y Z : Int) :
    let p := codificarLifting4D div2 gL gR W X Y Z
    decodificarLifting4D div2 gL gR p.1 p.2 = (W, X, Y, Z) := by
  simp only [codificarLifting4D, decodificarLifting4D]
  have hY : (W - div2 Y + Y + gL X Z - gL X Z) - (W - div2 Y + gR X Z - gR X Z) = Y := by omega
  have hW : (W - div2 Y + gR X Z - gR X Z) + div2 Y = W := by omega
  rw [hY, hW]

theorem lifting4D_vuelta_e_ida (div2 : Int → Int) (gL gR : Int → Int → Int)
    (L R X Z : Int) :
    let (W, X', Y, Z') := decodificarLifting4D div2 gL gR (L, R) (X, Z)
    codificarLifting4D div2 gL gR W X' Y Z' = ((L, R), (X, Z)) := by
  simp only [codificarLifting4D, decodificarLifting4D]
  refine Prod.ext (Prod.ext ?_ ?_) rfl
  · dsimp; omega
  · dsimp; omega

/-- T9c (Extensión a señales completas con filtros espaciales arbitrarios FIR/ITD/HRTF):
    Incluso si los términos `gL, gR` son filtros enteros deterministas sobre las señales completas
    `X, Z : Nat → Int` (con retardos ITD, filtros de elevación/pabellón, etc.), la descomposición
    `(W, X, Y, Z) ↦ ((L, R), (X, Z))` sigue recuperando `(W, X, Y, Z)` muestra a muestra sin error. -/
def codificarLifting4DSenal (div2 : Int → Int)
    (gL gR : (Nat → Int) → (Nat → Int) → (Nat → Int))
    (W X Y Z : Nat → Int) : ((Nat → Int) × (Nat → Int)) × ((Nat → Int) × (Nat → Int)) :=
  let R0 : Nat → Int := fun t => W t - div2 (Y t)
  let L0 : Nat → Int := fun t => R0 t + Y t
  ((fun t => L0 t + gL X Z t, fun t => R0 t + gR X Z t), (X, Z))

def decodificarLifting4DSenal (div2 : Int → Int)
    (gL gR : (Nat → Int) → (Nat → Int) → (Nat → Int))
    (estereo ficha : (Nat → Int) × (Nat → Int)) :
    (Nat → Int) × (Nat → Int) × (Nat → Int) × (Nat → Int) :=
  let (L, R) := estereo
  let (X, Z) := ficha
  let L0 : Nat → Int := fun t => L t - gL X Z t
  let R0 : Nat → Int := fun t => R t - gR X Z t
  let Y : Nat → Int := fun t => L0 t - R0 t
  let W : Nat → Int := fun t => R0 t + div2 (Y t)
  (W, X, Y, Z)

theorem lifting4DSenal_exacto (div2 : Int → Int)
    (gL gR : (Nat → Int) → (Nat → Int) → (Nat → Int))
    (W X Y Z : Nat → Int) :
    let p := codificarLifting4DSenal div2 gL gR W X Y Z
    let (W', X', Y', Z') := decodificarLifting4DSenal div2 gL gR p.1 p.2
    ∀ t, W' t = W t ∧ X' t = X t ∧ Y' t = Y t ∧ Z' t = Z t := by
  dsimp only [codificarLifting4DSenal, decodificarLifting4DSenal]
  intro t
  have hY : (W t - div2 (Y t) + Y t + gL X Z t - gL X Z t) -
            (W t - div2 (Y t) + gR X Z t - gR X Z t) = Y t := by omega
  have hW : (W t - div2 (Y t) + gR X Z t - gR X Z t) + div2 (Y t) = W t := by omega
  refine ⟨?_, rfl, hY, rfl⟩
  rw [hY]
  exact hW

/-- T10 (D2 binaural estéreo): un render binaural de 2 canales × 16 bits (32 bits/trama)
    cabe exactamente en un archivo estéreo normal de 32 bits/trama. -/
theorem d2_binaural_cabe_en_estereo16 :
    ∃ R : Fin (2 ^ 32) → Fin (2 ^ 32), Deshace (fun x : Fin (2 ^ 32) => x) R :=
  ⟨fun x => x, fun _ => rfl⟩

/-- T11 (D4 objetos / metadatos independientes añadidos a 2 canales PCM libres):
    añadir `m ≥ 1` bits de metadatos espaciales independientes sobre `32 * N` bits PCM
    no cabe sin pérdida en `32 * N` bits PCM solos. -/
theorem d4_estereo_mas_metadatos_no_cabe (N m : Nat) (hm : 1 ≤ m)
    (L : Fin (2 ^ (32 * N + m)) → Fin (2 ^ (32 * N))) :
    ¬ ∃ R : Fin (2 ^ (32 * N)) → Fin (2 ^ (32 * N + m)), Deshace L R := by
  apply embudo_bits_sin_inversa
  omega

/-- T12 (Compromiso de resolución en 32 bits/trama): si 4 canales de anchuras `b1, b2, b3, b4`
    se empaquetan de forma invertible dentro de un estéreo de `2 * k` bits (sin ficha, `f = 0`),
    entonces `b1 + b2 + b3 + b4 ≤ 2 * k`. A 16 bits (`2 * k = 32`), si todos los canales tienen
    la misma anchura `b`, necesariamente `b ≤ 8` (se pierde al menos la mitad de los bits). -/
theorem compromiso_resolucion_cuatro_canales {b1 b2 b3 b4 k : Nat}
    (L : Fin (2 ^ (b1 + b2 + b3 + b4)) → Fin (2 ^ (2 * k)))
    (R : Fin (2 ^ (2 * k)) → Fin (2 ^ (b1 + b2 + b3 + b4)))
    (h : Deshace L R) : b1 + b2 + b3 + b4 ≤ 2 * k := by
  have hc := ficha_minima_en_bits (f := 0) L (fun _ => ⟨0, by decide⟩) (fun s _ => R s) (fun x => h x)
  omega

theorem compromiso_resolucion_igual_en_32bits {b : Nat}
    (L : Fin (2 ^ (b + b + b + b)) → Fin (2 ^ 32))
    (R : Fin (2 ^ 32) → Fin (2 ^ (b + b + b + b)))
    (h : Deshace L R) : b ≤ 8 := by
  have hc := compromiso_resolucion_cuatro_canales (k := 16) L R h
  omega

/-- T13 (Mejora FLOW — lifting triangular multicanal reversible):
    Predecir canales espaciales correlacionados `(X, Y, Z)` a partir de canales previos
    mediante predictores enteros arbitrarios por bloque es 100 % reversible bit a bit. -/
def codificarLiftingMulticanal
    (pX : Int → Int) (pY : Int → Int → Int) (pZ : Int → Int → Int → Int)
    (W X Y Z : Int) : Int × Int × Int × Int :=
  (W, X - pX W, Y - pY W X, Z - pZ W X Y)

def decodificarLiftingMulticanal
    (pX : Int → Int) (pY : Int → Int → Int) (pZ : Int → Int → Int → Int)
    (W eX eY eZ : Int) : Int × Int × Int × Int :=
  let X := eX + pX W
  let Y := eY + pY W X
  let Z := eZ + pZ W X Y
  (W, X, Y, Z)

theorem liftingMulticanal_reversible
    (pX : Int → Int) (pY : Int → Int → Int) (pZ : Int → Int → Int → Int)
    (W X Y Z : Int) :
    let (w, ex, ey, ez) := codificarLiftingMulticanal pX pY pZ W X Y Z
    decodificarLiftingMulticanal pX pY pZ w ex ey ez = (W, X, Y, Z) := by
  simp only [codificarLiftingMulticanal, decodificarLiftingMulticanal]
  have hX : X - pX W + pX W = X := by omega
  rw [hX]
  have hY : Y - pY W X + pY W X = Y := by omega
  rw [hY]
  have hZ : Z - pZ W X Y + pZ W X Y = Z := by omega
  rw [hZ]

-- ============================================================================
-- VERIFICACIÓN DE AXIOMAS (todos deben usar únicamente axiomas estándar)
-- ============================================================================

-- ============================================================================
-- SECCION 3: precisiones independientes del Juez
-- ============================================================================

/-- La cota 32 de ficha es necesaria. Para un render constante se necesitan 64.
No toda eleccion de render estereo alcanza la cota inferior 32. -/
theorem render_constante_exige_ficha64 {f : Nat}
    (ficha : Fin (2 ^ 64) → Fin (2 ^ f))
    (R : Fin (2 ^ 32) → Fin (2 ^ f) → Fin (2 ^ 64))
    (h : ∀ x, R ⟨0, by decide⟩ (ficha x) = x) : 64 ≤ f := by
  have hi : ∀ x y, ficha x = ficha y → x = y := by
    intro x y he
    calc
      x = R ⟨0, by decide⟩ (ficha x) := (h x).symm
      _ = R ⟨0, by decide⟩ (ficha y) := congrArg (R ⟨0, by decide⟩) he
      _ = y := h y
  have hc := cota_inyectiva ficha hi
  exact (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp hc

/-- La construccion abstracta alcanza 64=32+32. Esto no afirma calidad auditiva. -/
theorem reparto_exacto_64_en_32_mas_32 :
    ∃ (L : Fin (2 ^ 64) → Fin (2 ^ 32))
      (ficha : Fin (2 ^ 64) → Fin (2 ^ 32))
      (R : Fin (2 ^ 32) → Fin (2 ^ 32) → Fin (2 ^ 64)),
      ∀ x, R (L x) (ficha x) = x :=
  construccion_D3_cota_alcanzable 16

/-- Todos los canales de esta entrada estan en el rango de PCM16 con signo. -/
theorem contraejemplo_entrada_cabe_pcm16 :
    (-32768 : Int) ≤ 32767 ∧ (32767 : Int) ≤ 32767 ∧
    (-32768 : Int) ≤ 0 ∧ (0 : Int) ≤ 32767 := by decide

/-- Sin filtros, el lifting entero ya produce L=49151 con W=Y=32767.
Por tanto el teorema sobre Int no implica que la salida sea PCM16. -/
theorem contraejemplo_lifting_desborda_pcm16 :
    (codificarLifting4D (fun y => y / 2) (fun _ _ => 0) (fun _ _ => 0)
      32767 0 32767 0).1.1 = 49151 ∧ (49151 : Int) > 32767 := by
  decide

/-- Una base que no permite todas las palabras de 32 bits no puede recuperar
TODAS las entradas de 64 bits usando una ficha de solamente 32 bits.
Esto incluye cualquier restriccion de amplitud que reduzca ese alfabeto. -/
theorem base_restringida_mas_ficha32_insuficiente {n : Nat} (hn : n < 2 ^ 32)
    (L : Fin (2 ^ 64) → Fin n) (ficha : Fin (2 ^ 64) → Fin (2 ^ 32))
    (R : Fin n → Fin (2 ^ 32) → Fin (2 ^ 64)) :
    ¬ (∀ x, R (L x) (ficha x) = x) := by
  intro h
  have hc := ficha_minima L ficha R h
  have hm : 2 ^ 32 * n < 2 ^ 32 * 2 ^ 32 :=
    Nat.mul_lt_mul_of_pos_left hn (by decide)
  have he : 2 ^ 64 = 2 ^ 32 * 2 ^ 32 := by decide
  rw [← he] at hm
  exact Nat.not_le_of_gt hm hc

/-- Calculo exacto del numero de estados con |PCM| <= 29204:
hay 58409 estados por canal, y ficha de dos palabras de 65536 estados.
El total queda estrictamente por debajo de cuatro palabras libres. -/
theorem headroom_numero_estados :
    (58409 : Nat) ^ 2 * 65536 ^ 2 < 65536 ^ 4 := by decide

/-- El mismo calculo conectado al teorema de recuperacion universal. -/
theorem headroom_ficha32_no_universal
    (L : Fin (2 ^ 64) → Fin (58409 ^ 2))
    (ficha : Fin (2 ^ 64) → Fin (2 ^ 32))
    (R : Fin (58409 ^ 2) → Fin (2 ^ 32) → Fin (2 ^ 64)) :
    ¬ (∀ x, R (L x) (ficha x) = x) :=
  base_restringida_mas_ficha32_insuficiente (by decide) L ficha R

/-- Modelo discreto de la frase: cuatro ejes no caben en tres ejes disponibles.
No es una demostracion empirica sobre nuestro universo ni sobre toda teoria fisica. -/
theorem d5_modelo_tres_ejes : ¬ ((4 : Nat) ≤ 3) := by decide

/-- En un modelo que tiene al menos cuatro ejes, la obstruccion anterior desaparece.
El dato del modelo es una premisa, no un descubrimiento de la demostracion. -/
theorem d5_modelo_cuatro_ejes : (4 : Nat) ≤ 4 := by decide

-- Todos los teoremas del archivo, incluidos lemas y controles, muestran sus axiomas.
#print axioms gemelos_impiden_deshacer
#print axioms pasos_reversibles_no_quitan_gemelos
#print axioms cota_inyectiva
#print axioms mas_entradas_que_salidas
#print axioms ficha_minima
#print axioms ficha_minima_en_bits
#print axioms control_reversible
#print axioms control_ficha
#print axioms pow2_lt_pow2
#print axioms embudo_bits_sin_inversa
#print axioms cuatro_canales_no_caben_en_estereo
#print axioms foa16_no_cabe_en_estereo16
#print axioms cinco_canales_no_caben_en_estereo16
#print axioms ficha_minima_4D_a_estereo
#print axioms ficha_minima_foa16
#print axioms ficha_minima_espacio4D_16
#print axioms reversible_antes_no_permite_4D_en_estereo
#print axioms biyeccion_en_cuatro_canales
#print axioms construccion_D3_cota_alcanzable
#print axioms lifting4D_ida_y_vuelta
#print axioms lifting4D_vuelta_e_ida
#print axioms lifting4DSenal_exacto
#print axioms d2_binaural_cabe_en_estereo16
#print axioms d4_estereo_mas_metadatos_no_cabe
#print axioms compromiso_resolucion_cuatro_canales
#print axioms compromiso_resolucion_igual_en_32bits
#print axioms liftingMulticanal_reversible
#print axioms render_constante_exige_ficha64
#print axioms reparto_exacto_64_en_32_mas_32
#print axioms contraejemplo_entrada_cabe_pcm16
#print axioms contraejemplo_lifting_desborda_pcm16
#print axioms base_restringida_mas_ficha32_insuficiente
#print axioms headroom_numero_estados
#print axioms headroom_ficha32_no_universal
#print axioms d5_modelo_tres_ejes
#print axioms d5_modelo_cuatro_ejes
