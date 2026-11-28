/-
  TeoremasVolumen.lean — Demostraciones formales en Lean 4 (sin Mathlib, solo núcleo Lean 4)
  para el dictamen de la caja G-JUEZ.

  Incluye literalmente las definiciones y teoremas T1–T5 de material/herramientas/Teoremas.lean
  (sin modificar nada dentro de material/) y demuestra:
    V1a: deshace_redondear_g_ge_1         — para todo g = p/q >= 1, redondear p q tiene inversa exacta redondear q p.
    V1b: sin_gemelos_g_ge_1               — para todo g = p/q >= 1, redondear p q NO tiene gemelos en Z.
    V1c: deshace_cualquier_redondeo_g_gt_1 — para g > 1, CUALQUIER regla de redondeo al entero más cercano es reversible.
    V2a: gemelos_g_lt_1                   — para todo 0 <= g = p/q < 1, redondear p q SÍ tiene gemelos (por T3 Palomar).
    V2b: irreversible_g_lt_1              — para todo 0 <= g = p/q < 1, ninguna R deshace redondear p q (por T1).
    V3a: gemelos_por_recorte_superior     — dos muestras distintas que saturan el techo son gemelos tras recortar.
    V3b: gemelos_16bits_dominio_completo  — en 16 bits [-32768, 32767], g >= 65533/65532 crea gemelos (32766 y 32767).
    V3c: flujo_reversible_no_salva_gemelos — ninguna biyección antes o después (FLOW, bandas, Toroide C-4) quita gemelos (T1+T2).
    V4a: recupera_exacto_en_margen        — dentro del margen libre con g >= 1, recortar ∘ redondear se deshace exacto.
    V4b: recupera_senal_completa_en_margen — lo mismo muestra a muestra sobre toda una señal de N muestras.
    V4c: original_supera_menos1_dbfs      — con pico 30081 > 29204 (-1 dBFS), ninguna g >= 1 cabe bajo -1 dBFS sin recortar.
    V4d: original_cabe_en_0_dbfs          — con g = 32767/30081 (+0.7429 dB), todo x en [-28249, 30081] cabe en int16 y vuelve exacto.
    V5:  metadato_ganancia_reversible     — añadir metadato de ganancia a un códec sin pérdida conserva la reversibilidad exacta.
    V6:  ficha_minima_saturacion          — si k entradas distintas colapsan al techo recortado, la ficha necesita t >= k valores (T4).
-/

-- ============================================================================
-- Bloque 0: Definiciones y teoremas base (idénticos a material/herramientas/Teoremas.lean)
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

-- ============================================================================
-- Bloque 1: Multiplicar por g = p/q y redondear (sin recorte, en Z)
-- ============================================================================

/-- Redondeo al entero más cercano (empate hacia +∞) de (p/q) * x, con q > 0:
    floor((p*x)/q + 1/2) = Int.ediv (2*p*x + q) (2*q). -/
def redondear (p q x : Int) : Int :=
  Int.ediv (2 * p * x + q) (2 * q)

/-- Recorte (saturación) a un rango entero cerrado [lo, hi]. -/
def recortar (lo hi x : Int) : Int :=
  if x < lo then lo else if hi < x then hi else x

/-- Lema auxiliar: si `d > 0` y `d * a < d * b`, entonces `a < b`. -/
theorem lt_of_mul_lt_mul_pos_left {d a b : Int} (hd : 0 < d) (h : d * a < d * b) : a < b := by
  if hlt : a < b then
    exact hlt
  else
    have hge : b ≤ a := by omega
    have hmul : d * b ≤ d * a := Int.mul_le_mul_of_nonneg_left hge (by omega)
    omega

/-- Lema auxiliar: caracterización por cotas de `Int.ediv a d` cuando `d > 0`. -/
theorem ediv_eq_of_bounds {a d k : Int} (hd : 0 < d)
    (hlo : d * k ≤ a) (hhi : a < d * (k + 1)) : Int.ediv a d = k := by
  have hmod : d * Int.ediv a d + Int.emod a d = a := Int.mul_ediv_add_emod a d
  have hr0 : 0 ≤ Int.emod a d := Int.emod_nonneg a (by omega)
  have hrd : Int.emod a d < d := Int.emod_lt_of_pos a hd
  have h1 : d * Int.ediv a d ≤ a := by omega
  have h2 : a < d * (Int.ediv a d + 1) := by
    rw [Int.mul_add, Int.mul_one]
    omega
  have hle1 : Int.ediv a d < k + 1 := lt_of_mul_lt_mul_pos_left hd (by omega)
  have hle2 : k < Int.ediv a d + 1 := lt_of_mul_lt_mul_pos_left hd (by omega)
  omega

/-- Lema de error de redondeo: para `q > 0`, `y = redondear p q x` cumple
    `2*q*y ≤ 2*p*x + q < 2*q*(y + 1)`. -/
theorem redondear_cotas (p : Int) {q : Int} (hq : 0 < q) (x : Int) :
    2 * q * redondear p q x ≤ 2 * p * x + q ∧
    2 * p * x + q < 2 * q * (redondear p q x + 1) := by
  unfold redondear
  have hd : (0 : Int) < 2 * q := by omega
  have hmod : (2 * q) * Int.ediv (2 * p * x + q) (2 * q) + Int.emod (2 * p * x + q) (2 * q) =
      2 * p * x + q := Int.mul_ediv_add_emod (2 * p * x + q) (2 * q)
  have hr0 : 0 ≤ Int.emod (2 * p * x + q) (2 * q) := Int.emod_nonneg _ (by omega)
  have hrd : Int.emod (2 * p * x + q) (2 * q) < 2 * q := Int.emod_lt_of_pos _ hd
  constructor
  · omega
  · rw [Int.mul_add, Int.mul_one]
    omega

/-- V1a. Si g = p/q ≥ 1 (0 < q ≤ p), redondear por g tiene inversa izquierda exacta `redondear q p`. -/
theorem deshace_redondear_g_ge_1 {p q : Int} (hq : 0 < q) (hge : q ≤ p) :
    Deshace (redondear p q) (redondear q p) := by
  intro x
  have hc := redondear_cotas p hq x
  have h2qy_upper : 2 * q * redondear p q x ≤ 2 * p * x + q := hc.1
  have h2qy_lower : 2 * p * x - q < 2 * q * redondear p q x := by
    have h := hc.2
    rw [Int.mul_add, Int.mul_one] at h
    omega
  unfold redondear
  apply ediv_eq_of_bounds (by omega : (0 : Int) < 2 * p)
  · change 2 * p * x ≤ 2 * q * redondear p q x + p
    omega
  · rw [Int.mul_add, Int.mul_one]
    change 2 * q * redondear p q x + p < 2 * p * x + 2 * p
    cases Int.lt_or_eq_of_le hge with
    | inl hlt => omega
    | inr heq =>
      subst heq
      have hyx : redondear q q x = x := by
        unfold redondear
        apply ediv_eq_of_bounds (by omega : (0 : Int) < 2 * q)
        · omega
        · rw [Int.mul_add, Int.mul_one]; omega
      rw [hyx]
      omega

/-- V1b. Consecuencia directa: si g = p/q ≥ 1, `redondear p q` NO tiene gemelos en Z. -/
theorem sin_gemelos_g_ge_1 {p q : Int} (hq : 0 < q) (hge : q ≤ p) :
    ¬ ∃ x y : Int, Gemelos (redondear p q) x y := by
  intro ⟨x, y, hgem⟩
  exact gemelos_impiden_deshacer (redondear p q) x y hgem
    ⟨redondear q p, deshace_redondear_g_ge_1 hq hge⟩

/-- V1c. Generalización a CUALQUIER regla de redondeo al entero más cercano (par, lejos de cero, etc.):
    si g = p/q > 1 (0 < q < p) y `f` cumple `|2*q*(f x) - 2*p*x| ≤ q` (error ≤ 1/2 LSB),
    entonces `redondear q p` deshace exactamente a `f` y `f` NO tiene gemelos. -/
theorem deshace_cualquier_redondeo_g_gt_1 {p q : Int} (hq : 0 < q) (hgt : q < p)
    (f : Int → Int)
    (herr : ∀ x, 2 * p * x - q ≤ 2 * q * f x ∧ 2 * q * f x ≤ 2 * p * x + q) :
    Deshace f (redondear q p) := by
  intro x
  unfold redondear
  have ⟨h1, h2⟩ := herr x
  apply ediv_eq_of_bounds (by omega : (0 : Int) < 2 * p)
  · omega
  · rw [Int.mul_add, Int.mul_one]; omega

/-- V2a. Si 0 ≤ g = p/q < 1 (en naturales: p < q), `redondear p q` SÍ tiene gemelos en Z.
    Demostrado mediante T3 (`mas_entradas_que_salidas` / Palomar) sobre {0, ..., q}. -/
theorem gemelos_g_lt_1 {p q : Nat} (hlt : p < q) :
    ∃ x y : Int, Gemelos (redondear (p : Int) (q : Int)) x y := by
  have hq : 0 < q := by omega
  let L : Fin (q + 1) → Fin (p + 1) := fun i =>
    ⟨(2 * p * i.val + q) / (2 * q), by
      have hi : i.val ≤ q := Nat.lt_succ_iff.mp i.isLt
      have hmul : 2 * p * i.val ≤ 2 * p * q := Nat.mul_le_mul_left (2 * p) hi
      have hnum : 2 * p * i.val + q < 2 * q * (p + 1) := by
        have : 2 * q * (p + 1) = 2 * p * q + 2 * q := by
          rw [Nat.mul_add, Nat.mul_one]
          have : 2 * q * p = 2 * p * q := by
            rw [Nat.mul_assoc, Nat.mul_comm q p, ← Nat.mul_assoc]
          omega
        omega
      exact Nat.div_lt_of_lt_mul hnum⟩
  have ⟨a, b, hne, heq⟩ := mas_entradas_que_salidas (by omega : p + 1 < q + 1) L
  refine ⟨(a.val : Int), (b.val : Int), ?_, ?_⟩
  · intro he
    apply hne
    exact Fin.ext (Int.ofNat.inj he)
  · have hv := congrArg Fin.val heq
    dsimp [L] at hv
    unfold redondear
    have hcast : ∀ n : Nat,
        Int.ediv (2 * (p : Int) * (n : Int) + (q : Int)) (2 * (q : Int)) =
        (((2 * p * n + q) / (2 * q) : Nat) : Int) := by
      intro n
      have h1 : (2 : Int) * (p : Int) * (n : Int) + (q : Int) = ((2 * p * n + q : Nat) : Int) := by
        push_cast; rfl
      have h2 : (2 : Int) * (q : Int) = ((2 * q : Nat) : Int) := by
        push_cast; rfl
      rw [h1, h2]
      rfl
    rw [hcast a.val, hcast b.val, hv]

/-- V2b. Consecuencia por T1: si 0 ≤ g = p/q < 1, ninguna función `R` deshace `redondear p q`. -/
theorem irreversible_g_lt_1 {p q : Nat} (hlt : p < q) :
    ¬ ∃ R : Int → Int, Deshace (redondear (p : Int) (q : Int)) R := by
  have ⟨x, y, hgem⟩ := gemelos_g_lt_1 hlt
  exact gemelos_impiden_deshacer _ x y hgem

-- ============================================================================
-- Bloque 2: Recorte (saturación) en PCM acotado y margen libre (headroom)
-- ============================================================================

/-- Lema auxiliar: si `hi ≤ z` y `lo ≤ hi`, entonces `recortar lo hi z = hi`. -/
theorem recortar_eq_hi {lo hi z : Int} (hlo : lo ≤ hi) (hz : hi ≤ z) :
    recortar lo hi z = hi := by
  unfold recortar
  split
  · omega
  · split
    · rfl
    · omega

/-- Lema auxiliar: si `lo ≤ z ≤ hi`, entonces `recortar lo hi z = z`. -/
theorem recortar_eq_self {lo hi z : Int} (hlo : lo ≤ z) (hhi : z ≤ hi) :
    recortar lo hi z = z := by
  unfold recortar
  split
  · omega
  · split
    · omega
    · rfl

/-- V3a. Cualquier par de muestras distintas que saturen por arriba (≥ hi) son gemelos tras recortar. -/
theorem gemelos_por_recorte_superior {p q lo hi x y : Int}
    (hlo : lo ≤ hi) (hne : x ≠ y)
    (hx : hi ≤ redondear p q x) (hy : hi ≤ redondear p q y) :
    Gemelos (fun z => recortar lo hi (redondear p q z)) x y := by
  refine ⟨hne, ?_⟩
  dsimp
  rw [recortar_eq_hi hlo hx, recortar_eq_hi hlo hy]

/-- Lema auxiliar: si `2*q*k ≤ 2*p*x + q` con `q > 0`, entonces `k ≤ redondear p q x`. -/
theorem le_redondear_of_le {p q k x : Int} (hq : 0 < q) (h : 2 * q * k ≤ 2 * p * x + q) :
    k ≤ redondear p q x := by
  have hc := (redondear_cotas p hq x).2
  have hlt : 2 * q * k < 2 * q * (redondear p q x + 1) := by omega
  have hkl : k < redondear p q x + 1 := lt_of_mul_lt_mul_pos_left (by omega : (0 : Int) < 2 * q) hlt
  omega

/-- Lema auxiliar: si `2*p*x + q < 2*q*(k + 1)` con `q > 0`, entonces `redondear p q x ≤ k`. -/
theorem redondear_le_of_lt {p q k x : Int} (hq : 0 < q) (h : 2 * p * x + q < 2 * q * (k + 1)) :
    redondear p q x ≤ k := by
  have hc := (redondear_cotas p hq x).1
  have hlt : 2 * q * redondear p q x < 2 * q * (k + 1) := by omega
  have hkl : redondear p q x < k + 1 := lt_of_mul_lt_mul_pos_left (by omega : (0 : Int) < 2 * q) hlt
  omega

/-- V3b. En PCM de 16 bits ([-32768, 32767]), si una ganancia g = p/q lleva a 32766 al techo 32767
    (i.e. 2*p*32766 + q ≥ 2*q*32767, equivalente a g ≥ 65533/65532 ≈ +0.00013 dB),
    entonces 32766 y 32767 son gemelos en el dominio completo de 16 bits y no existe inversa. -/
theorem gemelos_16bits_dominio_completo {p q : Int} (hq : 0 < q)
    (hsat : 2 * q * 32767 ≤ 2 * p * 32766 + q) :
    ¬ ∃ R : Int → Int, Deshace (fun z => recortar (-32768) 32767 (redondear p q z)) R := by
  have h1 : 32767 ≤ redondear p q 32766 := le_redondear_of_le hq hsat
  have h2 : 32767 ≤ redondear p q 32767 := le_redondear_of_le hq (by omega)
  have hgem := gemelos_por_recorte_superior (lo := -32768) (hi := 32767)
    (by omega) (by omega : (32766 : Int) ≠ 32767) h1 h2
  exact gemelos_impiden_deshacer _ 32766 32767 hgem

/-- V3c. Ninguna transformación reversible antes (p. ej. Toroide C-4, F_{2c+1,c}, bandas de FLOW)
    ni ningún paso posterior (p. ej. compresión sin pérdida FLOW) elimina los gemelos del recorte
    ni de g < 1. Instanciación directa de T1 + T2. -/
theorem flujo_reversible_no_salva_gemelos {α β γ δ : Type}
    (L : α → β) (antes : δ → α) (antesInv : α → δ) (despues : β → γ)
    (hAntes : ∀ a, antes (antesInv a) = a)
    (x y : α) (h : Gemelos L x y) :
    ¬ ∃ R : γ → δ, Deshace (fun d => despues (L (antes d))) R := by
  have hgem := pasos_reversibles_no_quitan_gemelos L antes antesInv despues hAntes x y h
  exact gemelos_impiden_deshacer _ (antesInv x) (antesInv y) hgem

/-- V4a. Dentro del margen libre: si g = p/q ≥ 1 y una muestra `x` no satura
    (`lo ≤ redondear p q x ≤ hi`), entonces `redondear q p` recupera `x` exactamente
    después de aplicar `recortar lo hi ∘ redondear p q`. -/
theorem recupera_exacto_en_margen {p q lo hi x : Int} (hq : 0 < q) (hge : q ≤ p)
    (hlo : lo ≤ redondear p q x) (hhi : redondear p q x ≤ hi) :
    redondear q p (recortar lo hi (redondear p q x)) = x := by
  rw [recortar_eq_self hlo hhi]
  exact deshace_redondear_g_ge_1 hq hge x

/-- V4b. Para un archivo completo de `N` muestras dentro del margen libre, aplicar `recortar ∘ redondear`
    muestra a muestra con g = p/q ≥ 1 es reversible exacto sobre toda la señal. -/
theorem recupera_senal_completa_en_margen {N : Nat} {p q lo hi : Int}
    (hq : 0 < q) (hge : q ≤ p)
    (s : Fin N → Int)
    (hmargen : ∀ i, lo ≤ redondear p q (s i) ∧ redondear p q (s i) ≤ hi) :
    ∀ i, redondear q p (recortar lo hi (redondear p q (s i))) = s i := by
  intro i
  exact recupera_exacto_en_margen hq hge (hmargen i).1 (hmargen i).2

/-- V4c. Hecho aritmético sobre el pico exacto de `original.pcm` (30081) frente al techo -1 dBFS (29204):
    para TODA ganancia g = p/q ≥ 1, la muestra 30081 supera el techo 29204. -/
theorem original_supera_menos1_dbfs {p q : Int} (hq : 0 < q) (hge : q ≤ p) :
    29204 < redondear p q 30081 := by
  have hge30081 : 30081 ≤ redondear p q 30081 := by
    apply le_redondear_of_le hq
    have hmul : 2 * q * 30081 ≤ 2 * p * 30081 := by
      have : 2 * q ≤ 2 * p := by omega
      exact Int.mul_le_mul_of_nonneg_right this (by omega)
    omega
  omega

/-- V4d. Hecho aritmético sobre el margen hasta 0 dBFS de `original.pcm` (rango [-28249, 30081]):
    con g = 32767/30081 (+0.7429 dB), toda muestra en [-28249, 30081] permanece en [-32768, 32767]
    y se recupera exactamente al aplicar `redondear 30081 32767`. -/
theorem original_cabe_en_0_dbfs (x : Int) (hmin : -28249 ≤ x) (hmax : x ≤ 30081) :
    (-32768 ≤ redondear 32767 30081 x ∧ redondear 32767 30081 x ≤ 32767) ∧
    redondear 30081 32767 (recortar (-32768) 32767 (redondear 32767 30081 x)) = x := by
  have hlo : -32768 ≤ redondear 32767 30081 x := by
    apply le_redondear_of_le (by omega)
    omega
  have hhi : redondear 32767 30081 x ≤ 32767 := by
    apply redondear_le_of_lt (by omega)
    omega
  exact ⟨⟨hlo, hhi⟩, recupera_exacto_en_margen (by omega) (by omega) hlo hhi⟩

-- ============================================================================
-- Bloque 3: Metadato de ganancia en FLOW y cota inferior de ficha en colisiones
-- ============================================================================

/-- V5. Si un códec sin pérdida cumple `Deshace enc dec`, añadir un metadato de ganancia `g`
    en la cabecera mantiene la reversibilidad exacta del original para CUALQUIER ganancia `g`. -/
theorem metadato_ganancia_reversible {A C G : Type}
    (enc : A → C) (dec : C → A) (hcodec : Deshace enc dec) (g : G) :
    Deshace (fun a : A => (enc a, g)) (fun pkg : C × G => dec pkg.1) := by
  intro a
  exact hcodec a

/-- V6. Si `k` entradas distintas (en `Fin k`) colapsan a un único valor de salida (p. ej. el techo
    de saturación `Fin 1`), cualquier esquema que las recupere con una ficha de `t` valores
    obliga a `k ≤ t` (aplicación directa de T4 `ficha_minima`). -/
theorem ficha_minima_saturacion {k t : Nat}
    (ficha : Fin k → Fin t)
    (R : Fin 1 → Fin t → Fin k)
    (h : ∀ x, R ⟨0, by omega⟩ (ficha x) = x) : k ≤ t := by
  have hc := ficha_minima (fun _ : Fin k => (⟨0, by omega⟩ : Fin 1)) ficha R h
  simpa using hc

-- ============================================================================
-- Verificación obligatoria de axiomas (sin sorry, solo axiomas estándar)
-- ============================================================================

#print axioms deshace_redondear_g_ge_1
#print axioms sin_gemelos_g_ge_1
#print axioms deshace_cualquier_redondeo_g_gt_1
#print axioms gemelos_g_lt_1
#print axioms irreversible_g_lt_1
#print axioms gemelos_por_recorte_superior
#print axioms gemelos_16bits_dominio_completo
#print axioms flujo_reversible_no_salva_gemelos
#print axioms recupera_exacto_en_margen
#print axioms recupera_senal_completa_en_margen
#print axioms original_supera_menos1_dbfs
#print axioms original_cabe_en_0_dbfs
#print axioms metadato_ganancia_reversible
#print axioms ficha_minima_saturacion
