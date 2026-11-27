/-!
# Torre alternante de capas `M_L`, no-compatibilidad 2-ádica, simetría de complemento e involuciones de `F_{2c+1, c}`

Formalización completa en Lean 4.36.0 puro (sin Mathlib, solo axiomas estándar)
para la caja ciega `T1-lean`.

Contenido:
1. Lemas base sobre bits, potencias de 2, XOR y recuperación prefijo (adaptados de
   `material/ReversibleAffineXor.lean`, que no se modifica).
2. Operaciones elementales `FFamilia`, `deshacerFFamilia`, `comp` y `revBits`, con
   sus involuciones y propiedades algebraicas exactas.
3. Encargo 1: No-compatibilidad 2-ádica de `FFamilia` al pasar de ancho `k + 1` a `k`,
   fórmula exacta del defecto y testigo universal `h = 2 ^ k` para todo `k ≥ 1`.
4. Encargo 2: Torre constructiva `torre` / `deshacerTorre` sobre listas arbitrarias
   de `PasoCapa` (`fDirecta`, `fInversa`, `revBits`, `comp`, `fConjugada`,
   `fConjugadaInversa`), torre alternante `M_L` y envolturas tipadas en `Fin (2 ^ k)`,
   con biyectividad exacta a 0 bits auxiliares para todo `k ≥ 1`.
5. Encargo 3: Análisis completo de la simetría de complemento `h ↦ comp k h`:
   - (a) Conservación universal en 2 capas sin `revBits` con constante explícita
     `2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)` (y ruptura en 3 capas para `k = 4`).
   - (b) Conservación en 1 capa conjugada (constante `1`); ruptura universal en
     `F ∘ revBits ∘ F` y en composiciones alternantes con conjugada para todo `k ≥ 4`
     (con `c₂ = 1` y todo `c₁`, testigo concreto en `k = 4`); más exactitud del umbral
     (conservación para `k ∈ {1, 2, 3}` y para el caso lineal `c₂ = 0`).
   - (c) Comportamiento exacto de `comp` precedido o seguido por `FFamilia`, relación
     de conmutación (`conmutan ↔ k = 1`) e intercalado entre dos capas `F`.
6. Encargo 4: Clasificación completa de involuciones en la familia `FFamilia`:
   - `k = 1`: involución para todo `c`.
   - `k = 2`: involución si y solo si `c % 4 < 2`.
   - `k ≥ 3`: jamás identidad (`F_{c₂} ∘ F_{c₁} ≠ id`) ni involución para ningún `c`
     (dimensión mínima universal de fallo `k = 3`, testigo `{0, 2^k - 1}`),
     refutando la existencia de un `c` involutivo universal.
7. Auditoría obligatoria de axiomas (`#print axioms`) sobre todos los teoremas.
-/

namespace ToroideCapas

/-! ## 1. Lemas base de bits, potencias de 2 y XOR -/

/-- Bit `i`-ésimo (0 o 1) de un natural `y`. -/
def bit (y i : Nat) : Nat := (y >>> i) % 2

theorem pow2_pos (n : Nat) : 0 < 2 ^ n :=
  Nat.pow_pos (by decide : 0 < 2)

theorem pow2_eq_two_mul {k : Nat} (hk : 1 ≤ k) : 2 ^ k = 2 * 2 ^ (k - 1) := by
  match k, hk with
  | m + 1, _ => rw [Nat.add_sub_cancel, Nat.pow_succ, Nat.mul_comm]

theorem pow2_eq_add_self {k : Nat} (hk : 1 ≤ k) : 2 ^ k = 2 ^ (k - 1) + 2 ^ (k - 1) := by
  rw [pow2_eq_two_mul hk]
  omega

theorem pow2_pred_lt {k : Nat} (hk : 1 ≤ k) : 2 ^ (k - 1) < 2 ^ k := by
  have h1 := pow2_eq_add_self hk
  have h2 := pow2_pos (k - 1)
  omega

theorem lt_of_mul_lt_mul_left' {a b c : Nat} (h : a * b < a * c) : b < c := by
  rcases Decidable.em (b < c) with hlt | hge
  · exact hlt
  · have : a * c ≤ a * b := Nat.mul_le_mul_left a (by omega)
    omega

theorem bit_lt_two (y i : Nat) : bit y i < 2 :=
  Nat.mod_lt _ (by decide : 0 < 2)

theorem bit_eq_div_mod (y i : Nat) : bit y i = (y / 2 ^ i) % 2 := by
  simp [bit, Nat.shiftRight_eq_div_pow]

theorem bit_zero (i : Nat) : bit 0 i = 0 := by
  simp [bit_eq_div_mod]

theorem bit_pow2_lt {m i : Nat} (hi : i < m) : bit (2 ^ m) i = 0 := by
  rw [bit_eq_div_mod]
  have hsub : 2 ^ m = 2 ^ i * 2 ^ (m - i) := by
    rw [← Nat.pow_add]; congr 1; omega
  rw [hsub, Nat.mul_div_cancel_left _ (pow2_pos i), pow2_eq_two_mul (by omega)]
  exact Nat.mul_mod_right 2 _

theorem bit_pow2_self (m : Nat) : bit (2 ^ m) m = 1 := by
  rw [bit_eq_div_mod, Nat.div_self (pow2_pos m)]

theorem bit_eq_iff_testBit (y i : Nat) :
    bit y i = if y.testBit i then 1 else 0 := by
  unfold bit
  rw [Nat.testBit, Nat.and_comm, Nat.and_one_is_mod]
  have hlt : (y >>> i) % 2 < 2 := Nat.mod_lt _ (by decide)
  match h : (y >>> i) % 2 with
  | 0 => rfl
  | 1 => rfl
  | _ + 2 => exact absurd hlt (by omega)

theorem bit_eq_of_testBit_eq {x y i : Nat} (h : x.testBit i = y.testBit i) :
    bit x i = bit y i := by
  rw [bit_eq_iff_testBit, bit_eq_iff_testBit, h]

theorem testBit_eq_of_bit_eq {x y i : Nat} (h : bit x i = bit y i) :
    x.testBit i = y.testBit i := by
  rw [bit_eq_iff_testBit, bit_eq_iff_testBit] at h
  cases hx : x.testBit i <;> cases hy : y.testBit i <;> simp_all

theorem xor_bit_lt_two {u v : Nat} (hu : u < 2) (hv : v < 2) : u ^^^ v < 2 := by
  have hu' : u = 0 ∨ u = 1 := by omega
  have hv' : v = 0 ∨ v = 1 := by omega
  rcases hu' with rfl | rfl <;> rcases hv' with rfl | rfl <;> decide

theorem bit_xor (x y i : Nat) : bit (x ^^^ y) i = bit x i ^^^ bit y i := by
  rw [bit_eq_iff_testBit, bit_eq_iff_testBit, bit_eq_iff_testBit, Nat.testBit_xor]
  cases x.testBit i <;> cases y.testBit i <;> decide

theorem bit_shiftRight (x s i : Nat) : bit (x >>> s) i = bit x (i + s) := by
  rw [bit_eq_iff_testBit, bit_eq_iff_testBit, Nat.testBit_shiftRight]
  have : s + i = i + s := Nat.add_comm s i
  rw [this]

theorem bit_div_two (x i : Nat) : bit (x / 2) i = bit x (i + 1) := by
  have h : x / 2 = x >>> 1 := by
    rw [Nat.shiftRight_eq_div_pow, Nat.pow_one]
  rw [h, bit_shiftRight]

theorem shiftRight_xor (x y s : Nat) : (x ^^^ y) >>> s = (x >>> s) ^^^ (y >>> s) := by
  apply Nat.eq_of_testBit_eq
  intro i
  rw [Nat.testBit_shiftRight, Nat.testBit_xor, Nat.testBit_xor,
      Nat.testBit_shiftRight, Nat.testBit_shiftRight]

theorem bit_mod_two_pow_of_lt {x k i : Nat} (hi : i < k) :
    bit (x % 2 ^ k) i = bit x i := by
  rw [bit_eq_iff_testBit, bit_eq_iff_testBit, Nat.testBit_mod_two_pow]
  simp [hi]

theorem bit_mod_two_pow_of_ge {x k i : Nat} (hi : k ≤ i) :
    bit (x % 2 ^ k) i = 0 := by
  rw [bit_eq_iff_testBit, Nat.testBit_mod_two_pow]
  have hnot : ¬ (i < k) := by omega
  simp [hnot]

theorem bit_eq_zero_of_lt {x m i : Nat} (hx : x < 2 ^ m) (hi : m ≤ i) :
    bit x i = 0 := by
  rw [← Nat.mod_eq_of_lt hx, bit_mod_two_pow_of_ge hi]

theorem bit_eq_of_mod_eq {x y m i : Nat} (hi : i < m) (hmod : x % 2 ^ m = y % 2 ^ m) :
    bit x i = bit y i := by
  rw [← bit_mod_two_pow_of_lt hi, hmod, bit_mod_two_pow_of_lt hi]

theorem xor_lt_two_pow {x y k : Nat} (hx : x < 2 ^ k) (hy : y < 2 ^ k) :
    x ^^^ y < 2 ^ k :=
  Nat.xor_lt_two_pow hx hy

theorem mod_two_pow_succ (h i : Nat) :
    h % 2 ^ (i + 1) = h % 2 ^ i + 2 ^ i * bit h i := by
  rw [bit_eq_div_mod, Nat.pow_succ]
  have h1 : h = h % 2 ^ i + 2 ^ i * (h / 2 ^ i) := (Nat.mod_add_div h (2 ^ i)).symm
  have h2 : h / 2 ^ i = (h / 2 ^ i) % 2 + 2 * ((h / 2 ^ i) / 2) := (Nat.mod_add_div (h / 2 ^ i) 2).symm
  have hrew : h = (h % 2 ^ i + 2 ^ i * ((h / 2 ^ i) % 2)) + (2 ^ i * 2) * ((h / 2 ^ i) / 2) := by
    calc
      h = h % 2 ^ i + 2 ^ i * (h / 2 ^ i) := h1
      _ = h % 2 ^ i + 2 ^ i * ((h / 2 ^ i) % 2 + 2 * ((h / 2 ^ i) / 2)) := by rw [← h2]
      _ = h % 2 ^ i + (2 ^ i * ((h / 2 ^ i) % 2) + 2 ^ i * (2 * ((h / 2 ^ i) / 2))) := by
            rw [Nat.mul_add]
      _ = (h % 2 ^ i + 2 ^ i * ((h / 2 ^ i) % 2)) + (2 ^ i * 2) * ((h / 2 ^ i) / 2) := by
            rw [← Nat.add_assoc, Nat.mul_assoc]
  have hlt : h % 2 ^ i + 2 ^ i * ((h / 2 ^ i) % 2) < 2 ^ i * 2 := by
    have hr : h % 2 ^ i < 2 ^ i := Nat.mod_lt _ (pow2_pos i)
    have hb : (h / 2 ^ i) % 2 < 2 := Nat.mod_lt _ (by decide)
    have hmul : 2 ^ i * ((h / 2 ^ i) % 2) ≤ 2 ^ i := by
      have : (h / 2 ^ i) % 2 ≤ 1 := by omega
      calc
        2 ^ i * ((h / 2 ^ i) % 2) ≤ 2 ^ i * 1 := Nat.mul_le_mul_left _ this
        _ = 2 ^ i := Nat.mul_one _
    omega
  calc
    h % (2 ^ i * 2)
        = ((h % 2 ^ i + 2 ^ i * ((h / 2 ^ i) % 2)) + (2 ^ i * 2) * ((h / 2 ^ i) / 2)) % (2 ^ i * 2) := by
          rw [← hrew]
    _ = (h % 2 ^ i + 2 ^ i * ((h / 2 ^ i) % 2)) % (2 ^ i * 2) := Nat.add_mul_mod_self_left _ _ _
    _ = h % 2 ^ i + 2 ^ i * ((h / 2 ^ i) % 2) := Nat.mod_eq_of_lt hlt

theorem add_mul_pow_mod_self {r b m : Nat} (hr : r < 2 ^ m) :
    (r + 2 ^ m * b) % 2 ^ m = r := by
  rw [Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hr]

theorem add_mul_pow_div_self {r b m : Nat} (hr : r < 2 ^ m) :
    (r + 2 ^ m * b) / 2 ^ m = b := by
  rw [Nat.add_mul_div_left _ _ (pow2_pos m), Nat.div_eq_of_lt hr, Nat.zero_add]

theorem add_mul_pow_bit_self {r b m : Nat} (hr : r < 2 ^ m) (hb : b < 2) :
    bit (r + 2 ^ m * b) m = b := by
  rw [bit_eq_div_mod, add_mul_pow_div_self hr, Nat.mod_eq_of_lt hb]

theorem add_mul_pow_bit_lt {r b m i : Nat} (hr : r < 2 ^ m) (hi : i < m) :
    bit (r + 2 ^ m * b) i = bit r i := by
  rw [← bit_mod_two_pow_of_lt hi, add_mul_pow_mod_self hr]

theorem eq_mod_of_bits_lt {x y m : Nat} (h : ∀ i, i < m → bit x i = bit y i) :
    x % 2 ^ m = y % 2 ^ m := by
  apply Nat.eq_of_testBit_eq
  intro i
  rw [Nat.testBit_mod_two_pow, Nat.testBit_mod_two_pow]
  rcases Decidable.em (i < m) with hi | hi
  · simp [hi, testBit_eq_of_bit_eq (h i hi)]
  · simp [hi]

theorem eq_of_lt_pow_of_bits {x y k : Nat} (hx : x < 2 ^ k) (hy : y < 2 ^ k)
    (h : ∀ i, i < k → bit x i = bit y i) : x = y := by
  have hm := eq_mod_of_bits_lt h
  rwa [Nat.mod_eq_of_lt hx, Nat.mod_eq_of_lt hy] at hm

theorem eq_of_mod_and_top_bit {x y k : Nat} (hk : 1 ≤ k) (hx : x < 2 ^ k) (hy : y < 2 ^ k)
    (hmod : x % 2 ^ (k - 1) = y % 2 ^ (k - 1))
    (htop : bit x (k - 1) = bit y (k - 1)) : x = y := by
  have h1 : x = x % 2 ^ k := (Nat.mod_eq_of_lt hx).symm
  have h2 : y = y % 2 ^ k := (Nat.mod_eq_of_lt hy).symm
  have hk' : k = (k - 1) + 1 := by omega
  rw [h1, h2, hk', mod_two_pow_succ, mod_two_pow_succ, hmod, htop]

theorem xor_cancel_left_nat (a b : Nat) : (a ^^^ b) ^^^ a = b := by
  rw [Nat.xor_comm (a ^^^ b) a, ← Nat.xor_assoc, Nat.xor_self, Nat.zero_xor]

theorem xor_cancel_right_nat (a b : Nat) : (a ^^^ b) ^^^ b = a := by
  rw [Nat.xor_assoc, Nat.xor_self, Nat.xor_zero]

theorem bit_affine_mod_of_lt {a c h m i : Nat} (hi : i < m) :
    bit (a * (h % 2 ^ m) + c) i = bit (a * h + c) i := by
  apply bit_eq_of_mod_eq (m := m) hi
  have h1 : (a * (h % 2 ^ m)) % 2 ^ m = (a * h) % 2 ^ m := by
    rw [Nat.mul_mod, Nat.mod_mod, ← Nat.mul_mod]
  rw [Nat.add_mod, h1, ← Nat.add_mod]

theorem bit_affine_mod_eq (a c h i : Nat) :
    bit (a * (h % 2 ^ (i + 1)) + c) i = bit (a * h + c) i :=
  bit_affine_mod_of_lt (by omega)

theorem bit_pow_sub_one (m i : Nat) :
    bit (2 ^ m - 1) i = if i < m then 1 else 0 := by
  rw [bit_eq_div_mod]
  rcases Decidable.em (i < m) with hi | hi
  · simp only [hi, ↓reduceIte]
    have hsplit : 2 ^ m = 2 ^ i * 2 ^ (m - i) := by
      rw [← Nat.pow_add]; congr 1; omega
    have hpos : 1 ≤ 2 ^ (m - i) := pow2_pos (m - i)
    have hpi : 1 ≤ 2 ^ i := pow2_pos i
    have hrew : 2 ^ m - 1 = (2 ^ i - 1) + 2 ^ i * (2 ^ (m - i) - 1) := by
      rw [hsplit, Nat.mul_sub_left_distrib, Nat.mul_one]
      have hle : 2 ^ i ≤ 2 ^ i * 2 ^ (m - i) := Nat.le_mul_of_pos_right _ hpos
      omega
    rw [hrew, add_mul_pow_div_self (by omega)]
    have heven : 2 ^ (m - i) = 2 * 2 ^ (m - i - 1) := pow2_eq_two_mul (by omega)
    omega
  · simp only [hi, ↓reduceIte]
    have hle : 2 ^ m ≤ 2 ^ i := Nat.pow_le_pow_right (by decide : 0 < 2) (by omega)
    have hlt : 2 ^ m - 1 < 2 ^ i := by
      have : 1 ≤ 2 ^ m := pow2_pos m
      omega
    rw [Nat.div_eq_of_lt hlt]

theorem comp_eq_xor_mask {m x : Nat} (hx : x < 2 ^ m) :
    (2 ^ m - 1) - x = x ^^^ (2 ^ m - 1) := by
  have hlhs : (2 ^ m - 1) - x < 2 ^ m := by
    have : 1 ≤ 2 ^ m := pow2_pos m
    omega
  have hrhs : x ^^^ (2 ^ m - 1) < 2 ^ m := by
    have : 1 ≤ 2 ^ m := pow2_pos m
    exact xor_lt_two_pow hx (by omega)
  apply eq_of_lt_pow_of_bits hlhs hrhs
  intro i hi
  rw [bit_xor, bit_pow_sub_one]
  simp only [hi, ↓reduceIte]
  rw [bit_eq_div_mod, bit_eq_div_mod]
  have hsplit : 2 ^ m = 2 ^ i * 2 ^ (m - i) := by
    rw [← Nat.pow_add]; congr 1; omega
  have hsub : ((2 ^ m - 1) - x) / 2 ^ i = (2 ^ (m - i) - 1) - (x / 2 ^ i) := by
    have hdivmod := Nat.mod_add_div x (2 ^ i)
    have hrem : x % 2 ^ i < 2 ^ i := Nat.mod_lt _ (pow2_pos i)
    have hq_lt : x / 2 ^ i < 2 ^ (m - i) := by
      have h1 : 2 ^ i * (x / 2 ^ i) ≤ x := by omega
      have h2 : 2 ^ i * (x / 2 ^ i) < 2 ^ i * 2 ^ (m - i) := by
        rw [← hsplit]; omega
      exact lt_of_mul_lt_mul_left' h2
    have hrew : (2 ^ m - 1) - x = ((2 ^ i - 1) - x % 2 ^ i) + 2 ^ i * ((2 ^ (m - i) - 1) - x / 2 ^ i) := by
      rw [hsplit]
      have h1 : 2 ^ i * (2 ^ (m - i) - 1) = 2 ^ i * 2 ^ (m - i) - 2 ^ i := by
        rw [Nat.mul_sub_left_distrib, Nat.mul_one]
      have h2 : 2 ^ i * ((2 ^ (m - i) - 1) - x / 2 ^ i) =
          2 ^ i * (2 ^ (m - i) - 1) - 2 ^ i * (x / 2 ^ i) := Nat.mul_sub_left_distrib _ _ _
      have hpi : 1 ≤ 2 ^ i := pow2_pos i
      have hpm : 1 ≤ 2 ^ (m - i) := pow2_pos (m - i)
      have hle1 : 2 ^ i ≤ 2 ^ i * 2 ^ (m - i) := Nat.le_mul_of_pos_right _ hpm
      have hle2 : 2 ^ i * (x / 2 ^ i) ≤ 2 ^ i * (2 ^ (m - i) - 1) :=
        Nat.mul_le_mul_left _ (by omega)
      omega
    rw [hrew, add_mul_pow_div_self (by omega)]
  rw [hsub]
  have heven : 2 ^ (m - i) = 2 * 2 ^ (m - i - 1) := pow2_eq_two_mul (by omega)
  have hq_lt : x / 2 ^ i < 2 ^ (m - i) := by
    have h1 : 2 ^ i * (x / 2 ^ i) ≤ x := Nat.mul_div_le x (2 ^ i)
    have h2 : 2 ^ i * (x / 2 ^ i) < 2 ^ i * 2 ^ (m - i) := by
      rw [← hsplit]; omega
    exact lt_of_mul_lt_mul_left' h2
  have hbit : x / 2 ^ i % 2 = 0 ∨ x / 2 ^ i % 2 = 1 := by omega
  rcases hbit with h0 | h1
  · have : ((2 ^ (m - i) - 1) - x / 2 ^ i) % 2 = 1 := by omega
    rw [this, h0]; decide
  · have : ((2 ^ (m - i) - 1) - x / 2 ^ i) % 2 = 0 := by omega
    rw [this, h1]; decide

theorem add_top_bit_mod_eq_xor {x k : Nat} (hk : 1 ≤ k) :
    (x + 2 ^ (k - 1)) % 2 ^ k = (x % 2 ^ k) ^^^ 2 ^ (k - 1) := by
  have hpow : 2 ^ k = 2 ^ (k - 1) + 2 ^ (k - 1) := pow2_eq_add_self hk
  apply eq_of_lt_pow_of_bits (Nat.mod_lt _ (pow2_pos k))
  · exact xor_lt_two_pow (Nat.mod_lt _ (pow2_pos k)) (by have := pow2_pos (k - 1); omega)
  · intro i hi
    rw [bit_xor, bit_mod_two_pow_of_lt hi, bit_mod_two_pow_of_lt hi]
    rcases Decidable.em (i = k - 1) with htop | htop
    · subst htop
      rw [bit_pow2_self, bit_eq_div_mod, bit_eq_div_mod]
      rw [Nat.add_div_right _ (pow2_pos (k - 1))]
      have h1 : (x / 2 ^ (k - 1)) % 2 = 0 ∨ (x / 2 ^ (k - 1)) % 2 = 1 := by omega
      rcases h1 with h_eq | h_eq
      · have hsucc : (x / 2 ^ (k - 1) + 1) % 2 = 1 := by omega
        rw [hsucc, h_eq]; decide
      · have hsucc : (x / 2 ^ (k - 1) + 1) % 2 = 0 := by omega
        rw [hsucc, h_eq]; decide
    · have hilt : i < k - 1 := by omega
      rw [bit_pow2_lt hilt, Nat.xor_zero]
      apply bit_eq_of_mod_eq (m := k - 1) hilt
      rw [Nat.add_mod_right]

theorem xor_masks_eq_top_bit {k : Nat} (hk : 1 ≤ k) :
    (2 ^ k - 1) ^^^ (2 ^ (k - 1) - 1) = 2 ^ (k - 1) := by
  have hlt1 : 2 ^ k - 1 < 2 ^ k := by have := pow2_pos k; omega
  have hlt2 : 2 ^ (k - 1) - 1 < 2 ^ k := by
    have := pow2_pred_lt hk
    omega
  have hlt3 : 2 ^ (k - 1) < 2 ^ k := pow2_pred_lt hk
  apply eq_of_lt_pow_of_bits (xor_lt_two_pow hlt1 hlt2) hlt3
  intro i hi
  rw [bit_xor, bit_pow_sub_one, bit_pow_sub_one]
  simp only [hi, ↓reduceIte]
  rcases Decidable.em (i = k - 1) with htop | htop
  · subst htop
    simp only [Nat.lt_irrefl, ↓reduceIte]
    rw [bit_pow2_self]
    decide
  · have hilt : i < k - 1 := by omega
    simp only [hilt, ↓reduceIte]
    rw [bit_pow2_lt hilt]
    decide

/-! ## 2. Operaciones elementales: `FFamilia`, `deshacerFFamilia`, `comp`, `revBits` -/

/-- Operación elemental de la familia `F_{2c+1, c}` en ancho `k`. -/
def FFamilia (k c h : Nat) : Nat :=
  (((2 * c + 1) * h + c) % 2 ^ k) ^^^ (h >>> 1)

/-- Complemento bit a bit en `k` bits: `comp k h = (2^k - 1) - h`. -/
def comp (k h : Nat) : Nat :=
  (2 ^ k - 1) - h

/-- Inversión del orden de los `k` bits inferiores de `h`. -/
def revBits : Nat → Nat → Nat
  | 0, _ => 0
  | k + 1, h => revBits k (h / 2) + 2 ^ k * (h % 2)

/-- Variante conjugada por inversión de bits: `revBits k ∘ FFamilia k c ∘ revBits k`. -/
def FConjugada (k c h : Nat) : Nat :=
  revBits k (FFamilia k c (revBits k h))

/-! ### 2.1. Propiedades de `comp` -/

theorem comp_lt {k h : Nat} : comp k h < 2 ^ k := by
  unfold comp
  have : 1 ≤ 2 ^ k := pow2_pos k
  omega

theorem comp_comp {k h : Nat} (hh : h < 2 ^ k) : comp k (comp k h) = h := by
  unfold comp
  omega

theorem comp_mod_two {k h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    comp k h % 2 = 1 - h % 2 := by
  unfold comp
  have hpow : 2 ^ k = 2 * 2 ^ (k - 1) := pow2_eq_two_mul hk
  omega

theorem comp_eq_xor {k h : Nat} (hh : h < 2 ^ k) :
    comp k h = h ^^^ (2 ^ k - 1) :=
  comp_eq_xor_mask hh

theorem bit_comp_of_lt {k h i : Nat} (hh : h < 2 ^ k) (hi : i < k) :
    bit (comp k h) i = bit h i ^^^ 1 := by
  rw [comp_eq_xor hh, bit_xor, bit_pow_sub_one]
  simp [hi]

theorem comp_shiftRight {k h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    comp k h >>> 1 = (h >>> 1) ^^^ (2 ^ (k - 1) - 1) := by
  rw [Nat.shiftRight_eq_div_pow, Nat.shiftRight_eq_div_pow, Nat.pow_one]
  unfold comp
  have hpow : 2 ^ k = 2 * 2 ^ (k - 1) := pow2_eq_two_mul hk
  have hdiv : ((2 ^ k - 1) - h) / 2 = (2 ^ (k - 1) - 1) - h / 2 := by omega
  rw [hdiv]
  have hlt : h / 2 < 2 ^ (k - 1) := by omega
  exact comp_eq_xor_mask hlt

/-! ### 2.2. Propiedades de `revBits` e involución `revBits_revBits` -/

theorem revBits_lt (k h : Nat) : revBits k h < 2 ^ k := by
  induction k generalizing h with
  | zero => simp [revBits]
  | succ m ih =>
    simp only [revBits]
    have hm := ih (h / 2)
    have hbit : h % 2 < 2 := Nat.mod_lt _ (by decide)
    have hpow : 2 ^ (m + 1) = 2 ^ m + 2 ^ m := by rw [Nat.pow_succ]; omega
    have hmul : 2 ^ m * (h % 2) ≤ 2 ^ m := by
      have : h % 2 ≤ 1 := by omega
      calc
        2 ^ m * (h % 2) ≤ 2 ^ m * 1 := Nat.mul_le_mul_left _ this
        _ = 2 ^ m := Nat.mul_one _
    omega

theorem bit_revBits_of_lt : ∀ k h i, i < k → bit (revBits k h) i = bit h (k - 1 - i)
  | 0, _, _, hi => by omega
  | m + 1, h, i, hi => by
    simp only [revBits]
    rcases Decidable.em (i = m) with hi_eq | hne
    · rw [hi_eq, add_mul_pow_bit_self (revBits_lt m (h / 2)) (Nat.mod_lt _ (by decide))]
      have hsub : m + 1 - 1 - m = 0 := by omega
      rw [hsub]
      simp [bit]
    · have hilt : i < m := by omega
      rw [add_mul_pow_bit_lt (revBits_lt m (h / 2)) hilt,
          bit_revBits_of_lt m (h / 2) i hilt, bit_div_two]
      congr 1
      omega

theorem bit_revBits_of_ge {k h i : Nat} (hi : k ≤ i) : bit (revBits k h) i = 0 :=
  bit_eq_zero_of_lt (revBits_lt k h) hi

/-- Involución formal de `revBits`: para todo `k` y `h < 2^k`, `revBits k (revBits k h) = h`. -/
theorem revBits_revBits {k h : Nat} (hh : h < 2 ^ k) : revBits k (revBits k h) = h := by
  apply eq_of_lt_pow_of_bits (revBits_lt k _) hh
  intro i hi
  rw [bit_revBits_of_lt k (revBits k h) i hi,
      bit_revBits_of_lt k h (k - 1 - i) (by omega)]
  congr 1
  omega

theorem revBits_xor (k x y : Nat) : revBits k (x ^^^ y) = revBits k x ^^^ revBits k y := by
  apply eq_of_lt_pow_of_bits (revBits_lt k _) (xor_lt_two_pow (revBits_lt k _) (revBits_lt k _))
  intro i hi
  rw [bit_xor, bit_revBits_of_lt k (x ^^^ y) i hi, bit_xor,
      bit_revBits_of_lt k x i hi, bit_revBits_of_lt k y i hi]

theorem revBits_comp {k h : Nat} (hh : h < 2 ^ k) :
    revBits k (comp k h) = comp k (revBits k h) := by
  apply eq_of_lt_pow_of_bits (revBits_lt k _) comp_lt
  intro i hi
  rw [bit_revBits_of_lt k (comp k h) i hi, bit_comp_of_lt hh (by omega),
      bit_comp_of_lt (revBits_lt k h) hi, bit_revBits_of_lt k h i hi]

theorem revBits_pow2_pred {k : Nat} (hk : 1 ≤ k) : revBits k (2 ^ (k - 1)) = 1 := by
  have h1lt : 1 < 2 ^ k := by
    have : 2 ^ 1 ≤ 2 ^ k := Nat.pow_le_pow_right (by decide : 0 < 2) hk
    omega
  apply eq_of_lt_pow_of_bits (revBits_lt k _) h1lt
  intro i hi
  rw [bit_revBits_of_lt k (2 ^ (k - 1)) i hi]
  rcases Decidable.em (i = 0) with rfl | hne
  · have hsub : k - 1 - 0 = k - 1 := by omega
    rw [hsub, bit_pow2_self]
    decide
  · have hsub : k - 1 - i < k - 1 := by omega
    rw [bit_pow2_lt hsub]
    have h1lt2 : (1 : Nat) < 2 ^ 1 := by decide
    have hge : 1 ≤ i := by omega
    exact (bit_eq_zero_of_lt h1lt2 hge).symm

theorem revBits_one {k : Nat} (hk : 1 ≤ k) : revBits k 1 = 2 ^ (k - 1) := by
  have h := congrArg (revBits k) (revBits_pow2_pred hk)
  rw [revBits_revBits (pow2_pred_lt hk)] at h
  exact h.symm

/-! ### 2.3. Propiedades e inversa explícita de `FFamilia` -/

theorem FFamilia_lt {k c h : Nat} (hh : h < 2 ^ k) : FFamilia k c h < 2 ^ k := by
  unfold FFamilia
  have hsr : h >>> 1 < 2 ^ k := by
    rw [Nat.shiftRight_eq_div_pow]
    exact Nat.lt_of_le_of_lt (Nat.div_le_self h 2) hh
  exact xor_lt_two_pow (Nat.mod_lt _ (pow2_pos k)) hsr

theorem bit_FFamilia {k c h i : Nat} (hi : i < k) :
    bit (FFamilia k c h) i = bit ((2 * c + 1) * h + c) i ^^^ bit h (i + 1) := by
  unfold FFamilia
  rw [bit_xor, bit_mod_two_pow_of_lt hi, bit_shiftRight]

/-- `FFamilia k c h` depende de `c` únicamente módulo `2^k`. -/
theorem FFamilia_mod_c (k c h : Nat) : FFamilia k c h = FFamilia k (c % 2 ^ k) h := by
  unfold FFamilia
  congr 1
  have hrearr : ∀ x, (2 * x + 1) * h + x = x * (2 * h + 1) + h := by
    intro x
    rw [Nat.add_mul, Nat.one_mul, Nat.mul_add, Nat.mul_one]
    have h1 : 2 * x * h = x * (2 * h) := by
      rw [Nat.mul_comm 2 x, Nat.mul_assoc]
    omega
  rw [hrearr c, hrearr (c % 2 ^ k)]
  have hmul : (c * (2 * h + 1)) % 2 ^ k = ((c % 2 ^ k) * (2 * h + 1)) % 2 ^ k := by
    calc
      (c * (2 * h + 1)) % 2 ^ k
          = ((c % 2 ^ k) * ((2 * h + 1) % 2 ^ k)) % 2 ^ k := Nat.mul_mod _ _ _
      _ = (((c % 2 ^ k) % 2 ^ k) * ((2 * h + 1) % 2 ^ k)) % 2 ^ k := by rw [Nat.mod_mod]
      _ = ((c % 2 ^ k) * (2 * h + 1)) % 2 ^ k := (Nat.mul_mod _ _ _).symm
  rw [Nat.add_mod, hmul, ← Nat.add_mod]

/-- Simetría de complemento de una capa `FFamilia`:
`FFamilia k c (comp k h) = FFamilia k c h ^^^ 2 ^ (k - 1)`. -/
theorem FFamilia_comp {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c (comp k h) = FFamilia k c h ^^^ 2 ^ (k - 1) := by
  unfold FFamilia
  let u := ((2 * c + 1) * h + c) % 2 ^ k
  let v := ((2 * c + 1) * comp k h + c) % 2 ^ k
  have hu : u < 2 ^ k := Nat.mod_lt _ (pow2_pos k)
  have hv : v < 2 ^ k := Nat.mod_lt _ (pow2_pos k)
  have hsum_raw :
      ((2 * c + 1) * comp k h + c) + ((2 * c + 1) * h + c) =
      (2 ^ k - 1) + 2 ^ k * (2 * c) := by
    unfold comp
    have h1 : (2 * c + 1) * ((2 ^ k - 1) - h) + (2 * c + 1) * h = (2 * c + 1) * (2 ^ k - 1) := by
      rw [← Nat.mul_add]
      congr 1
      omega
    have h2 : (2 * c + 1) * (2 ^ k - 1) + 2 * c = (2 ^ k - 1) + 2 ^ k * (2 * c) := by
      rw [Nat.mul_sub_left_distrib, Nat.mul_one, Nat.add_mul, Nat.one_mul]
      have hpos : 1 ≤ 2 ^ k := pow2_pos k
      have hge : 2 * c ≤ 2 * c * 2 ^ k := Nat.le_mul_of_pos_right _ hpos
      have hcomm : 2 * c * 2 ^ k = 2 ^ k * (2 * c) := Nat.mul_comm _ _
      omega
    omega
  have hsum_mod : (v + u) % 2 ^ k = 2 ^ k - 1 := by
    have : (v + u) % 2 ^ k =
        (((2 * c + 1) * comp k h + c) + ((2 * c + 1) * h + c)) % 2 ^ k :=
      (Nat.add_mod _ _ _).symm
    rw [this, hsum_raw, Nat.add_mul_mod_self_left]
    exact Nat.mod_eq_of_lt (by have := pow2_pos k; omega)
  have hv_eq : v = u ^^^ (2 ^ k - 1) := by
    have hvu : v = (2 ^ k - 1) - u := by
      have hle : v + u < 2 * 2 ^ k - 1 := by have := pow2_pos k; omega
      have hdiv := Nat.mod_add_div (v + u) (2 ^ k)
      have hq0 : (v + u) / 2 ^ k = 0 := by
        cases hq : (v + u) / 2 ^ k with
        | zero => rfl
        | succ q =>
          have hge1 : 1 ≤ q + 1 := by omega
          have : 2 ^ k * 1 ≤ 2 ^ k * (q + 1) := Nat.mul_le_mul_left _ hge1
          rw [hq] at hdiv
          omega
      rw [hq0, Nat.mul_zero, Nat.add_zero] at hdiv
      omega
    rw [hvu]
    exact comp_eq_xor_mask hu
  change v ^^^ (comp k h >>> 1) = (u ^^^ (h >>> 1)) ^^^ 2 ^ (k - 1)
  rw [hv_eq, comp_shiftRight hk hh]
  calc
    (u ^^^ (2 ^ k - 1)) ^^^ ((h >>> 1) ^^^ (2 ^ (k - 1) - 1))
        = (u ^^^ (h >>> 1)) ^^^ ((2 ^ k - 1) ^^^ (2 ^ (k - 1) - 1)) := by
          rw [Nat.xor_assoc, ← Nat.xor_assoc (2 ^ k - 1) (h >>> 1),
              Nat.xor_comm (2 ^ k - 1) (h >>> 1), Nat.xor_assoc, ← Nat.xor_assoc]
    _ = (u ^^^ (h >>> 1)) ^^^ 2 ^ (k - 1) := by rw [xor_masks_eq_top_bit hk]

theorem FFamilia_comp_mod {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c (comp k h) % 2 ^ (k - 1) = FFamilia k c h % 2 ^ (k - 1) := by
  rw [FFamilia_comp hk hh]
  apply eq_mod_of_bits_lt
  intro i hi
  rw [bit_xor, bit_pow2_lt hi, Nat.xor_zero]

theorem bit_FFamilia_comp_top {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    bit (FFamilia k c (comp k h)) (k - 1) = bit (FFamilia k c h) (k - 1) ^^^ 1 := by
  rw [FFamilia_comp hk hh, bit_xor, bit_pow2_self]

/-- Recuperación recursiva bit a bit del prefijo `h mod 2^(m + 1)` dada la salida `y` y paridad `s`. -/
def recuperarPrefijo (a c y' s : Nat) : Nat → Nat
  | 0 => s % 2
  | i + 1 =>
    let prev := recuperarPrefijo a c y' s i
    let nextBit := bit y' i ^^^ bit (a * prev + c) i
    prev + 2 ^ (i + 1) * nextBit

theorem recuperarPrefijo_zero (a c y' s : Nat) :
    recuperarPrefijo a c y' s 0 = s % 2 := rfl

theorem recuperarPrefijo_succ (a c y' s i : Nat) :
    recuperarPrefijo a c y' s (i + 1) =
    recuperarPrefijo a c y' s i +
      2 ^ (i + 1) * (bit y' i ^^^ bit (a * recuperarPrefijo a c y' s i + c) i) := rfl

theorem recuperarPrefijo_lt (a c y' s : Nat) :
    ∀ m, recuperarPrefijo a c y' s m < 2 ^ (m + 1)
  | 0 => Nat.mod_lt _ (by decide)
  | i + 1 => by
    rw [recuperarPrefijo_succ]
    have ih := recuperarPrefijo_lt a c y' s i
    have hbit : bit y' i ^^^ bit (a * recuperarPrefijo a c y' s i + c) i < 2 :=
      xor_bit_lt_two (bit_lt_two _ _) (bit_lt_two _ _)
    have hpow : 2 ^ (i + 2) = 2 ^ (i + 1) + 2 ^ (i + 1) := by
      rw [Nat.pow_succ]; omega
    have hmul : 2 ^ (i + 1) * (bit y' i ^^^ bit (a * recuperarPrefijo a c y' s i + c) i) ≤ 2 ^ (i + 1) := by
      have : bit y' i ^^^ bit (a * recuperarPrefijo a c y' s i + c) i ≤ 1 := by omega
      calc
        2 ^ (i + 1) * (bit y' i ^^^ bit (a * recuperarPrefijo a c y' s i + c) i)
            ≤ 2 ^ (i + 1) * 1 := Nat.mul_le_mul_left _ this
        _ = 2 ^ (i + 1) := Nat.mul_one _
    omega

theorem recuperarPrefijo_eq_mod {k c h y' : Nat} :
    ∀ m, m < k →
      (∀ i, i < m → bit y' i = bit (FFamilia k c h) i) →
      recuperarPrefijo (2 * c + 1) c y' (h % 2) m = h % 2 ^ (m + 1)
  | 0, _, _ => by
    simp [recuperarPrefijo_zero]
  | i + 1, hm, hbits => by
    rw [recuperarPrefijo_succ]
    have ih : recuperarPrefijo (2 * c + 1) c y' (h % 2) i = h % 2 ^ (i + 1) :=
      recuperarPrefijo_eq_mod i (by omega) (fun j hj => hbits j (by omega))
    rw [ih]
    have hyi : bit y' i = bit (FFamilia k c h) i := hbits i (by omega)
    rw [hyi, bit_FFamilia (by omega), bit_affine_mod_eq, xor_cancel_left_nat]
    rw [← mod_two_pow_succ]

theorem recuperarPrefijo_congr (a c y1 y2 s : Nat) :
    ∀ m, (∀ i, i < m → bit y1 i = bit y2 i) →
      recuperarPrefijo a c y1 s m = recuperarPrefijo a c y2 s m
  | 0, _ => rfl
  | i + 1, hbits => by
    rw [recuperarPrefijo_succ, recuperarPrefijo_succ]
    have ih := recuperarPrefijo_congr a c y1 y2 s i (fun j hj => hbits j (by omega))
    rw [ih, hbits i (by omega)]

theorem recuperarPrefijo_mod_le (a c y' s : Nat) :
    ∀ m j, j ≤ m →
      recuperarPrefijo a c y' s m % 2 ^ (j + 1) = recuperarPrefijo a c y' s j
  | 0, j, hj => by
    have : j = 0 := by omega
    subst this
    exact Nat.mod_eq_of_lt (recuperarPrefijo_lt a c y' s 0)
  | m + 1, j, hj => by
    rcases Decidable.em (j = m + 1) with hjm | hjm
    · subst hjm
      exact Nat.mod_eq_of_lt (recuperarPrefijo_lt a c y' s (m + 1))
    · have hjle : j ≤ m := by omega
      have hdiv : 2 ^ (j + 1) ∣ 2 ^ (m + 1) := Nat.pow_dvd_pow 2 (by omega)
      rcases hdiv with ⟨q, hq⟩
      have hstep :
          recuperarPrefijo a c y' s (m + 1) % 2 ^ (j + 1) =
          recuperarPrefijo a c y' s m % 2 ^ (j + 1) := by
        rw [recuperarPrefijo_succ, hq, Nat.mul_assoc, Nat.add_mul_mod_self_left]
      rw [hstep]
      exact recuperarPrefijo_mod_le a c y' s m j hjle

theorem bit_recuperarPrefijo_succ (a c y' s : Nat) {m i : Nat} (hi : i < m) :
    bit (recuperarPrefijo a c y' s m) (i + 1) =
    bit y' i ^^^ bit (a * (recuperarPrefijo a c y' s m % 2 ^ (i + 1)) + c) i := by
  have hmod_i1 : recuperarPrefijo a c y' s m % 2 ^ (i + 2) = recuperarPrefijo a c y' s (i + 1) :=
    recuperarPrefijo_mod_le a c y' s m (i + 1) (by omega)
  have hmod_i : recuperarPrefijo a c y' s m % 2 ^ (i + 1) = recuperarPrefijo a c y' s i :=
    recuperarPrefijo_mod_le a c y' s m i (by omega)
  rw [hmod_i, ← bit_mod_two_pow_of_lt (k := i + 2) (by omega), hmod_i1, recuperarPrefijo_succ]
  exact add_mul_pow_bit_self (recuperarPrefijo_lt a c y' s i)
    (xor_bit_lt_two (bit_lt_two _ _) (bit_lt_two _ _))

theorem FFamilia_unico_misma_paridad {k c h1 h2 : Nat} (hk : 1 ≤ k)
    (hh1 : h1 < 2 ^ k) (hh2 : h2 < 2 ^ k)
    (hmod : FFamilia k c h1 % 2 ^ (k - 1) = FFamilia k c h2 % 2 ^ (k - 1))
    (hpar : h1 % 2 = h2 % 2) : h1 = h2 := by
  have hk' : (k - 1) + 1 = k := by omega
  have hr1 : recuperarPrefijo (2 * c + 1) c (FFamilia k c h1) (h1 % 2) (k - 1) = h1 := by
    have h := recuperarPrefijo_eq_mod (k := k) (c := c) (h := h1)
      (y' := FFamilia k c h1) (k - 1) (by omega) (fun _ _ => rfl)
    rwa [hk', Nat.mod_eq_of_lt hh1] at h
  have hr2 : recuperarPrefijo (2 * c + 1) c (FFamilia k c h2) (h2 % 2) (k - 1) = h2 := by
    have h := recuperarPrefijo_eq_mod (k := k) (c := c) (h := h2)
      (y' := FFamilia k c h2) (k - 1) (by omega) (fun _ _ => rfl)
    rwa [hk', Nat.mod_eq_of_lt hh2] at h
  have hcongr :
      recuperarPrefijo (2 * c + 1) c (FFamilia k c h1) (h1 % 2) (k - 1) =
      recuperarPrefijo (2 * c + 1) c (FFamilia k c h2) (h2 % 2) (k - 1) := by
    rw [hpar]
    exact recuperarPrefijo_congr (2 * c + 1) c (FFamilia k c h1) (FFamilia k c h2) (h2 % 2) (k - 1)
      (fun i hi => bit_eq_of_mod_eq hi hmod)
  rw [← hr1, ← hr2]
  exact hcongr

theorem FFamilia_inyectiva {k c h1 h2 : Nat} (hk : 1 ≤ k)
    (hh1 : h1 < 2 ^ k) (hh2 : h2 < 2 ^ k)
    (heq : FFamilia k c h1 = FFamilia k c h2) : h1 = h2 := by
  rcases Decidable.em (h1 % 2 = h2 % 2) with hpar | hpar
  · exact FFamilia_unico_misma_paridad hk hh1 hh2 (congrArg (· % 2 ^ (k - 1)) heq) hpar
  · have hpar_comp : comp k h1 % 2 = h2 % 2 := by
      rw [comp_mod_two hk hh1]
      omega
    have hmod_comp :
        FFamilia k c (comp k h1) % 2 ^ (k - 1) = FFamilia k c h2 % 2 ^ (k - 1) := by
      rw [FFamilia_comp_mod hk hh1, heq]
    have hcomp_eq : comp k h1 = h2 :=
      FFamilia_unico_misma_paridad hk comp_lt hh2 hmod_comp hpar_comp
    have htop := congrArg (fun x => bit x (k - 1)) heq
    rw [← hcomp_eq, bit_FFamilia_comp_top hk hh1] at htop
    have hb : bit (FFamilia k c h1) (k - 1) = 0 ∨ bit (FFamilia k c h1) (k - 1) = 1 := by
      have := bit_lt_two (FFamilia k c h1) (k - 1); omega
    rcases hb with hb_eq | hb_eq <;> rw [hb_eq] at htop <;> exact absurd htop (by decide)

/-- Inversa explícita constructiva de `FFamilia k c` con 0 bits auxiliares. -/
def deshacerFFamilia (k c y : Nat) : Nat :=
  let h0 := recuperarPrefijo (2 * c + 1) c y 0 (k - 1)
  if bit (FFamilia k c h0) (k - 1) = bit y (k - 1) then
    h0
  else
    comp k h0

theorem deshacerFFamilia_lt {k c y : Nat} (hk : 1 ≤ k) :
    deshacerFFamilia k c y < 2 ^ k := by
  unfold deshacerFFamilia
  dsimp only
  split
  · have hlt := recuperarPrefijo_lt (2 * c + 1) c y 0 (k - 1)
    have hk' : (k - 1) + 1 = k := by omega
    rwa [hk'] at hlt
  · exact comp_lt

theorem FFamilia_deshacerFFamilia {k c y : Nat} (hk : 1 ≤ k) (hy : y < 2 ^ k) :
    FFamilia k c (deshacerFFamilia k c y) = y := by
  unfold deshacerFFamilia
  dsimp only
  let h0 := recuperarPrefijo (2 * c + 1) c y 0 (k - 1)
  have hh0 : h0 < 2 ^ k := by
    have hlt := recuperarPrefijo_lt (2 * c + 1) c y 0 (k - 1)
    have hk' : (k - 1) + 1 = k := by omega
    rwa [hk'] at hlt
  have hlow : FFamilia k c h0 % 2 ^ (k - 1) = y % 2 ^ (k - 1) := by
    apply eq_mod_of_bits_lt
    intro i hi
    rw [bit_FFamilia (by omega)]
    have hrec_bit : bit h0 (i + 1) = bit y i ^^^ bit ((2 * c + 1) * (h0 % 2 ^ (i + 1)) + c) i :=
      bit_recuperarPrefijo_succ (2 * c + 1) c y 0 hi
    rw [hrec_bit, bit_affine_mod_eq, Nat.xor_comm (bit y i), ← Nat.xor_assoc, Nat.xor_self, Nat.zero_xor]
  change FFamilia k c
      (if bit (FFamilia k c h0) (k - 1) = bit y (k - 1) then h0 else comp k h0) = y
  split
  · rename_i htop
    exact eq_of_mod_and_top_bit hk (FFamilia_lt hh0) hy hlow htop
  · rename_i hne
    apply eq_of_mod_and_top_bit hk (FFamilia_lt comp_lt) hy
    · rw [FFamilia_comp_mod hk hh0, hlow]
    · rw [bit_FFamilia_comp_top hk hh0]
      have hb1 : bit (FFamilia k c h0) (k - 1) < 2 := bit_lt_two _ _
      have hb2 : bit y (k - 1) < 2 := bit_lt_two _ _
      have hcases1 : bit (FFamilia k c h0) (k - 1) = 0 ∨ bit (FFamilia k c h0) (k - 1) = 1 := by omega
      have hcases2 : bit y (k - 1) = 0 ∨ bit y (k - 1) = 1 := by omega
      rcases hcases1 with h1 | h1 <;> rcases hcases2 with h2 | h2
      · exact absurd (h1.trans h2.symm) hne
      · rw [h1, h2]; decide
      · rw [h1, h2]; decide
      · exact absurd (h1.trans h2.symm) hne

theorem deshacerFFamilia_FFamilia {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    deshacerFFamilia k c (FFamilia k c h) = h := by
  apply FFamilia_inyectiva hk (deshacerFFamilia_lt hk) hh
  exact FFamilia_deshacerFFamilia hk (FFamilia_lt hh)

/-! ## 3. Encargo 1: No-compatibilidad 2-ádica de `FFamilia` -/

/-- Fórmula exacta del defecto 2-ádico al reducir de ancho `k + 1` a `k`:
el desplazamiento `h >>> 1` inyecta el bit superior `bit h k` en la posición `k - 1`. -/
theorem FFamilia_succ_mod_exact {k c h : Nat} (hk : 1 ≤ k) :
    FFamilia (k + 1) c h % 2 ^ k =
    FFamilia k c (h % 2 ^ k) ^^^ (2 ^ (k - 1) * bit h k) := by
  have hlhs : FFamilia (k + 1) c h % 2 ^ k < 2 ^ k := Nat.mod_lt _ (pow2_pos k)
  have hterm : 2 ^ (k - 1) * bit h k < 2 ^ k := by
    have hlt := pow2_pred_lt hk
    have hb : bit h k ≤ 1 := by have := bit_lt_two h k; omega
    have hle : 2 ^ (k - 1) * bit h k ≤ 2 ^ (k - 1) := by
      calc
        2 ^ (k - 1) * bit h k ≤ 2 ^ (k - 1) * 1 := Nat.mul_le_mul_left _ hb
        _ = 2 ^ (k - 1) := Nat.mul_one _
    omega
  have hrhs : FFamilia k c (h % 2 ^ k) ^^^ (2 ^ (k - 1) * bit h k) < 2 ^ k :=
    xor_lt_two_pow (FFamilia_lt (Nat.mod_lt _ (pow2_pos k))) hterm
  apply eq_of_lt_pow_of_bits hlhs hrhs
  intro i hi
  rw [bit_mod_two_pow_of_lt hi, bit_FFamilia (by omega),
      bit_xor, bit_FFamilia hi, bit_affine_mod_of_lt hi]
  rcases Decidable.em (i = k - 1) with htop | htop
  · subst htop
    have hk1 : k - 1 + 1 = k := by omega
    rw [hk1, bit_mod_two_pow_of_ge (Nat.le_refl k), Nat.xor_zero]
    have hb : bit h k = 0 ∨ bit h k = 1 := by have := bit_lt_two h k; omega
    rcases hb with h0 | h1
    · rw [h0, Nat.mul_zero, bit_zero]
    · rw [h1, Nat.mul_one, bit_pow2_self]
  · have hilt : i < k - 1 := by omega
    rw [bit_mod_two_pow_of_lt (by omega)]
    have hb : bit h k = 0 ∨ bit h k = 1 := by have := bit_lt_two h k; omega
    rcases hb with h0 | h1
    · rw [h0, Nat.mul_zero, bit_zero, Nat.xor_zero]
    · rw [h1, Nat.mul_one, bit_pow2_lt hilt, Nat.xor_zero]

/-- Testigo explícito universal de no-compatibilidad 2-ádica para todo `k ≥ 1` y todo `c`:
`h = 2 ^ k < 2 ^ (k + 1)` satisface `FFamilia (k + 1) c (2 ^ k) % 2 ^ k ≠ FFamilia k c (2 ^ k % 2 ^ k)`. -/
theorem FFamilia_no_compatible_2adica_testigo {k c : Nat} (hk : 1 ≤ k) :
    2 ^ k < 2 ^ (k + 1) ∧
    FFamilia (k + 1) c (2 ^ k) % 2 ^ k = FFamilia k c (2 ^ k % 2 ^ k) ^^^ 2 ^ (k - 1) ∧
    FFamilia (k + 1) c (2 ^ k) % 2 ^ k ≠ FFamilia k c (2 ^ k % 2 ^ k) := by
  have hlt : 2 ^ k < 2 ^ (k + 1) := by
    have hp := pow2_pos k
    rw [Nat.pow_succ]
    omega
  have heq : FFamilia (k + 1) c (2 ^ k) % 2 ^ k = FFamilia k c (2 ^ k % 2 ^ k) ^^^ 2 ^ (k - 1) := by
    rw [FFamilia_succ_mod_exact hk, bit_pow2_self, Nat.mul_one]
  refine ⟨hlt, heq, ?_⟩
  intro hcontra
  rw [heq] at hcontra
  have htop := congrArg (fun x => bit x (k - 1)) hcontra
  rw [bit_xor, bit_pow2_self] at htop
  have hb : bit (FFamilia k c (2 ^ k % 2 ^ k)) (k - 1) = 0 ∨
            bit (FFamilia k c (2 ^ k % 2 ^ k)) (k - 1) = 1 := by
    have := bit_lt_two (FFamilia k c (2 ^ k % 2 ^ k)) (k - 1); omega
  rcases hb with hb_eq | hb_eq <;> rw [hb_eq] at htop <;> exact absurd htop (by decide)

/-- Refutación formal de compatibilidad 2-ádica bajo reducción `mod 2^k` para todo `k ≥ 1` y todo `c`. -/
theorem FFamilia_no_compatible_2adica (k c : Nat) (hk : 1 ≤ k) :
    ¬ (∀ h, h < 2 ^ (k + 1) → FFamilia (k + 1) c h % 2 ^ k = FFamilia k c (h % 2 ^ k)) := by
  intro hcompat
  obtain ⟨hlt, _, hne⟩ := FFamilia_no_compatible_2adica_testigo (k := k) (c := c) hk
  exact hne (hcompat (2 ^ k) hlt)

/-- Además, `FFamilia (k + 1) c` ni siquiera desciende a una función bien definida en `ℤ / 2^k ℤ`
(no es 1-Lipschitz 2-ádica): `0 ≡ 2^k (mod 2^k)` pero sus imágenes difieren en el bit `k - 1`. -/
theorem FFamilia_no_bien_definida_mod (k c : Nat) (hk : 1 ≤ k) :
    ∃ h1 h2, h1 < 2 ^ (k + 1) ∧ h2 < 2 ^ (k + 1) ∧
      h1 % 2 ^ k = h2 % 2 ^ k ∧
      FFamilia (k + 1) c h1 % 2 ^ k ≠ FFamilia (k + 1) c h2 % 2 ^ k := by
  obtain ⟨hlt, heq, hne⟩ := FFamilia_no_compatible_2adica_testigo (k := k) (c := c) hk
  refine ⟨0, 2 ^ k, pow2_pos (k + 1), hlt, ?_, ?_⟩
  · simp
  · have h0 : FFamilia (k + 1) c 0 % 2 ^ k = FFamilia k c 0 := by
      rw [FFamilia_succ_mod_exact hk, bit_zero, Nat.mul_zero, Nat.xor_zero, Nat.zero_mod]
    rw [h0]
    intro heq0
    rw [Nat.mod_self] at hne
    exact hne heq0.symm

/-- Compatibilidad parcial que sí sobrevive: reducción módulo `2^(k - 1)`. -/
theorem FFamilia_compatible_mod_pred {k c h : Nat} (hk : 1 ≤ k) :
    FFamilia (k + 1) c h % 2 ^ (k - 1) = FFamilia k c (h % 2 ^ k) % 2 ^ (k - 1) := by
  apply eq_mod_of_bits_lt
  intro i hi
  rw [← bit_mod_two_pow_of_lt (k := k) (by omega), FFamilia_succ_mod_exact hk, bit_xor]
  have hb : bit h k = 0 ∨ bit h k = 1 := by have := bit_lt_two h k; omega
  rcases hb with h0 | h1
  · rw [h0, Nat.mul_zero, bit_zero, Nat.xor_zero]
  · rw [h1, Nat.mul_one, bit_pow2_lt hi, Nat.xor_zero]

/-! ## 4. Encargo 2: Torre constructiva de capas `PasoCapa`, `torre`, `M_L` y `Fin (2 ^ k)` -/

/-- Catálogo de capas elementales reversibles con 0 bits auxiliares. -/
inductive PasoCapa where
  | fDirecta (c : Nat)
  | fInversa (c : Nat)
  | revBits
  | comp
  | fConjugada (c : Nat)
  | fConjugadaInversa (c : Nat)
  deriving Repr, DecidableEq

/-- Paso inverso de cada capa elemental. -/
def inversoPaso : PasoCapa → PasoCapa
  | .fDirecta c          => .fInversa c
  | .fInversa c          => .fDirecta c
  | .revBits             => .revBits
  | .comp                => .comp
  | .fConjugada c        => .fConjugadaInversa c
  | .fConjugadaInversa c => .fConjugada c

/-- Evaluación de una capa elemental en ancho `k`. -/
def aplicarPaso (k : Nat) : PasoCapa → Nat → Nat
  | .fDirecta c, h          => FFamilia k c h
  | .fInversa c, y          => deshacerFFamilia k c y
  | .revBits, h             => revBits k h
  | .comp, h                => comp k h
  | .fConjugada c, h        => revBits k (FFamilia k c (revBits k h))
  | .fConjugadaInversa c, y => revBits k (deshacerFFamilia k c (revBits k y))

theorem aplicarPaso_lt {k : Nat} (hk : 1 ≤ k) (p : PasoCapa) {h : Nat} (hh : h < 2 ^ k) :
    aplicarPaso k p h < 2 ^ k := by
  cases p with
  | fDirecta c          => exact FFamilia_lt hh
  | fInversa c          => exact deshacerFFamilia_lt hk
  | revBits             => exact revBits_lt k h
  | comp                => exact comp_lt
  | fConjugada c        => exact revBits_lt k _
  | fConjugadaInversa c => exact revBits_lt k _

theorem aplicarPaso_inversoPaso_left {k : Nat} (hk : 1 ≤ k) (p : PasoCapa) {h : Nat} (hh : h < 2 ^ k) :
    aplicarPaso k (inversoPaso p) (aplicarPaso k p h) = h := by
  cases p with
  | fDirecta c =>
    exact deshacerFFamilia_FFamilia hk hh
  | fInversa c =>
    exact FFamilia_deshacerFFamilia hk hh
  | revBits =>
    exact revBits_revBits hh
  | comp =>
    exact comp_comp hh
  | fConjugada c =>
    simp only [inversoPaso, aplicarPaso]
    rw [revBits_revBits (FFamilia_lt (revBits_lt k h)),
        deshacerFFamilia_FFamilia hk (revBits_lt k h),
        revBits_revBits hh]
  | fConjugadaInversa c =>
    simp only [inversoPaso, aplicarPaso]
    rw [revBits_revBits (deshacerFFamilia_lt hk),
        FFamilia_deshacerFFamilia hk (revBits_lt k h),
        revBits_revBits hh]

theorem aplicarPaso_inversoPaso_right {k : Nat} (hk : 1 ≤ k) (p : PasoCapa) {y : Nat} (hy : y < 2 ^ k) :
    aplicarPaso k p (aplicarPaso k (inversoPaso p) y) = y := by
  cases p with
  | fDirecta c =>
    exact FFamilia_deshacerFFamilia hk hy
  | fInversa c =>
    exact deshacerFFamilia_FFamilia hk hy
  | revBits =>
    exact revBits_revBits hy
  | comp =>
    exact comp_comp hy
  | fConjugada c =>
    simp only [inversoPaso, aplicarPaso]
    rw [revBits_revBits (deshacerFFamilia_lt hk),
        FFamilia_deshacerFFamilia hk (revBits_lt k y),
        revBits_revBits hy]
  | fConjugadaInversa c =>
    simp only [inversoPaso, aplicarPaso]
    rw [revBits_revBits (FFamilia_lt (revBits_lt k y)),
        deshacerFFamilia_FFamilia hk (revBits_lt k y),
        revBits_revBits hy]

/-- Torre constructiva de capas aplicadas en orden `capas = [p₁, p₂, ..., p_L]`. -/
def torre (k : Nat) : List PasoCapa → Nat → Nat
  | [], h      => h
  | p :: ps, h => torre k ps (aplicarPaso k p h)

/-- Inversa explícita de `torre`: deshace cada capa en orden inverso, con 0 bits auxiliares. -/
def deshacerTorre (k : Nat) : List PasoCapa → Nat → Nat
  | [], y      => y
  | p :: ps, y => aplicarPaso k (inversoPaso p) (deshacerTorre k ps y)

theorem torre_lt {k : Nat} (hk : 1 ≤ k) :
    ∀ capas : List PasoCapa, ∀ {h : Nat}, h < 2 ^ k → torre k capas h < 2 ^ k
  | [], _, hh      => hh
  | p :: ps, _, hh => torre_lt hk ps (aplicarPaso_lt hk p hh)

theorem deshacerTorre_lt {k : Nat} (hk : 1 ≤ k) :
    ∀ capas : List PasoCapa, ∀ {y : Nat}, y < 2 ^ k → deshacerTorre k capas y < 2 ^ k
  | [], _, hy      => hy
  | p :: ps, _, hy => aplicarPaso_lt hk (inversoPaso p) (deshacerTorre_lt hk ps hy)

/-- Inversa izquierda exacta de la torre para todo `k ≥ 1` y toda lista arbitraria de capas. -/
theorem deshacerTorre_torre {k : Nat} (hk : 1 ≤ k) :
    ∀ capas : List PasoCapa, ∀ {h : Nat}, h < 2 ^ k →
      deshacerTorre k capas (torre k capas h) = h
  | [], _, _       => rfl
  | p :: ps, _, hh => by
    simp only [torre, deshacerTorre]
    rw [deshacerTorre_torre hk ps (aplicarPaso_lt hk p hh),
        aplicarPaso_inversoPaso_left hk p hh]

/-- Inversa derecha exacta de la torre para todo `k ≥ 1` y toda lista arbitraria de capas. -/
theorem torre_deshacerTorre {k : Nat} (hk : 1 ≤ k) :
    ∀ capas : List PasoCapa, ∀ {y : Nat}, y < 2 ^ k →
      torre k capas (deshacerTorre k capas y) = y
  | [], _, _       => rfl
  | p :: ps, _, hy => by
    simp only [torre, deshacerTorre]
    rw [aplicarPaso_inversoPaso_right hk p (deshacerTorre_lt hk ps hy),
        torre_deshacerTorre hk ps hy]

/-- Biyectividad completa sobre `{0, ..., 2^k - 1}` (0 bits auxiliares) para todo `k ≥ 1` y toda lista de capas. -/
theorem torre_biyectiva {k : Nat} (hk : 1 ≤ k) (capas : List PasoCapa) :
    (∀ h, h < 2 ^ k → torre k capas h < 2 ^ k) ∧
    (∀ h1 h2, h1 < 2 ^ k → h2 < 2 ^ k → torre k capas h1 = torre k capas h2 → h1 = h2) ∧
    (∀ y, y < 2 ^ k → ∃ h, h < 2 ^ k ∧ torre k capas h = y) ∧
    (∀ h, h < 2 ^ k → deshacerTorre k capas (torre k capas h) = h) ∧
    (∀ y, y < 2 ^ k → torre k capas (deshacerTorre k capas y) = y) := by
  refine ⟨fun _ hh => torre_lt hk capas hh, ?_, ?_,
          fun _ hh => deshacerTorre_torre hk capas hh,
          fun _ hy => torre_deshacerTorre hk capas hy⟩
  · intro h1 h2 hh1 hh2 heq
    have h := congrArg (deshacerTorre k capas) heq
    rwa [deshacerTorre_torre hk capas hh1, deshacerTorre_torre hk capas hh2] at h
  · intro y hy
    exact ⟨deshacerTorre k capas y, deshacerTorre_lt hk capas hy, torre_deshacerTorre hk capas hy⟩

/-- Construcción explícita de la torre alternante `M_L` que alterna capas directas y conjugadas
(`fDirecta c₀`, `fConjugada c₁`, `fDirecta c₂`, ...). -/
def pasosAlternantes : Bool → List Nat → List PasoCapa
  | _, []          => []
  | false, c :: cs => .fDirecta c :: pasosAlternantes true cs
  | true, c :: cs  => .fConjugada c :: pasosAlternantes false cs

/-- Torre alternante `M_L` de `L = cs.length` capas. -/
def M_L (k : Nat) (cs : List Nat) (h : Nat) : Nat :=
  torre k (pasosAlternantes false cs) h

/-- Inversa explícita de `M_L` con 0 bits auxiliares. -/
def deshacerM_L (k : Nat) (cs : List Nat) (y : Nat) : Nat :=
  deshacerTorre k (pasosAlternantes false cs) y

theorem deshacerM_L_M_L {k : Nat} (hk : 1 ≤ k) (cs : List Nat) {h : Nat} (hh : h < 2 ^ k) :
    deshacerM_L k cs (M_L k cs h) = h :=
  deshacerTorre_torre hk (pasosAlternantes false cs) hh

theorem M_L_deshacerM_L {k : Nat} (hk : 1 ≤ k) (cs : List Nat) {y : Nat} (hy : y < 2 ^ k) :
    M_L k cs (deshacerM_L k cs y) = y :=
  torre_deshacerTorre hk (pasosAlternantes false cs) hy

/-! ### 4.1. Envolturas tipadas sobre `Fin (2 ^ k)` -/

def FFamiliaFin {k : Nat} (c : Nat) (h : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨FFamilia k c h.val, FFamilia_lt h.isLt⟩

def deshacerFFamiliaFin {k : Nat} (hk : 1 ≤ k) (c : Nat) (y : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨deshacerFFamilia k c y.val, deshacerFFamilia_lt hk⟩

def revBitsFin {k : Nat} (h : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨revBits k h.val, revBits_lt k h.val⟩

def compFin {k : Nat} (h : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨comp k h.val, comp_lt⟩

def torreFin {k : Nat} (hk : 1 ≤ k) (capas : List PasoCapa) (h : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨torre k capas h.val, torre_lt hk capas h.isLt⟩

def deshacerTorreFin {k : Nat} (hk : 1 ≤ k) (capas : List PasoCapa) (y : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨deshacerTorre k capas y.val, deshacerTorre_lt hk capas y.isLt⟩

theorem revBitsFin_revBitsFin {k : Nat} (h : Fin (2 ^ k)) :
    revBitsFin (revBitsFin h) = h :=
  Fin.ext (revBits_revBits h.isLt)

theorem compFin_compFin {k : Nat} (h : Fin (2 ^ k)) :
    compFin (compFin h) = h :=
  Fin.ext (comp_comp h.isLt)

theorem deshacerFFamiliaFin_FFamiliaFin {k : Nat} (hk : 1 ≤ k) (c : Nat) (h : Fin (2 ^ k)) :
    deshacerFFamiliaFin hk c (FFamiliaFin c h) = h :=
  Fin.ext (deshacerFFamilia_FFamilia hk h.isLt)

theorem FFamiliaFin_deshacerFFamiliaFin {k : Nat} (hk : 1 ≤ k) (c : Nat) (y : Fin (2 ^ k)) :
    FFamiliaFin c (deshacerFFamiliaFin hk c y) = y :=
  Fin.ext (FFamilia_deshacerFFamilia hk y.isLt)

theorem deshacerTorreFin_torreFin {k : Nat} (hk : 1 ≤ k) (capas : List PasoCapa) (h : Fin (2 ^ k)) :
    deshacerTorreFin hk capas (torreFin hk capas h) = h :=
  Fin.ext (deshacerTorre_torre hk capas h.isLt)

theorem torreFin_deshacerTorreFin {k : Nat} (hk : 1 ≤ k) (capas : List PasoCapa) (y : Fin (2 ^ k)) :
    torreFin hk capas (deshacerTorreFin hk capas y) = y :=
  Fin.ext (torre_deshacerTorre hk capas y.isLt)

theorem torreFin_biyectiva {k : Nat} (hk : 1 ≤ k) (capas : List PasoCapa) :
    (∀ h1 h2 : Fin (2 ^ k), torreFin hk capas h1 = torreFin hk capas h2 → h1 = h2) ∧
    (∀ y : Fin (2 ^ k), ∃ h : Fin (2 ^ k), torreFin hk capas h = y) := by
  constructor
  · intro h1 h2 heq
    have h := congrArg (deshacerTorreFin hk capas) heq
    rwa [deshacerTorreFin_torreFin, deshacerTorreFin_torreFin] at h
  · intro y
    exact ⟨deshacerTorreFin hk capas y, torreFin_deshacerTorreFin hk capas y⟩

/-! ## 5. Encargo 3: Simetría de complemento `h ↦ comp k h` -/

/-! ### 5(a). Dos capas `FFamilia k c2 ∘ FFamilia k c1` sin `revBits` -/

/-- Lema clave: voltear el bit superior `2^(k - 1)` a la entrada de `FFamilia` produce un XOR
constante `2^(k - 1) ^^^ (2^(k - 1) >>> 1)` a la salida, sin acarreos internos módulo `2^k`. -/
theorem FFamilia_xor_top_bit {k c y : Nat} (hk : 1 ≤ k) (hy : y < 2 ^ k) :
    FFamilia k c (y ^^^ 2 ^ (k - 1)) =
    FFamilia k c y ^^^ (2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)) := by
  unfold FFamilia
  have hy_top : y ^^^ 2 ^ (k - 1) = (y + 2 ^ (k - 1)) % 2 ^ k := by
    rw [add_top_bit_mod_eq_xor hk, Nat.mod_eq_of_lt hy]
  have haff :
      ((2 * c + 1) * (y ^^^ 2 ^ (k - 1)) + c) % 2 ^ k =
      (((2 * c + 1) * y + c) % 2 ^ k) ^^^ 2 ^ (k - 1) := by
    rw [hy_top]
    have hmod_in :
        ((2 * c + 1) * ((y + 2 ^ (k - 1)) % 2 ^ k) + c) % 2 ^ k =
        ((2 * c + 1) * (y + 2 ^ (k - 1)) + c) % 2 ^ k := by
      rw [Nat.add_mod, Nat.mul_mod, Nat.mod_mod, ← Nat.mul_mod, ← Nat.add_mod]
    rw [hmod_in]
    have hpow : 2 ^ k = 2 * 2 ^ (k - 1) := pow2_eq_two_mul hk
    have hmul_top : (2 * c + 1) * 2 ^ (k - 1) = 2 ^ (k - 1) + 2 ^ k * c := by
      have h1 : 2 * c * 2 ^ (k - 1) = 2 * 2 ^ (k - 1) * c := by
        rw [Nat.mul_assoc, Nat.mul_comm c (2 ^ (k - 1)), ← Nat.mul_assoc]
      calc
        (2 * c + 1) * 2 ^ (k - 1)
            = 2 * c * 2 ^ (k - 1) + 2 ^ (k - 1) := by rw [Nat.add_mul, Nat.one_mul]
        _ = 2 ^ k * c + 2 ^ (k - 1) := by rw [h1, ← hpow]
        _ = 2 ^ (k - 1) + 2 ^ k * c := Nat.add_comm _ _
    have hexp :
        (2 * c + 1) * (y + 2 ^ (k - 1)) + c =
        (((2 * c + 1) * y + c) + 2 ^ (k - 1)) + 2 ^ k * c := by
      rw [Nat.mul_add, hmul_top]
      omega
    rw [hexp, Nat.add_mul_mod_self_left, add_top_bit_mod_eq_xor hk]
  rw [haff, shiftRight_xor]
  rw [Nat.xor_assoc, ← Nat.xor_assoc (2 ^ (k - 1)) (y >>> 1),
      Nat.xor_comm (2 ^ (k - 1)) (y >>> 1), Nat.xor_assoc, ← Nat.xor_assoc]

/-- Encargo 3(a): La simetría de complemento SÍ se conserva en dos capas `F_{c₂} ∘ F_{c₁}`
sin `revBits`, para todo `k ≥ 1`, todo `c₁, c₂` y todo `h < 2^k`, con constante explícita
`2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)`. -/
theorem FFamilia_dos_capas_comp {k c1 c2 h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c2 (FFamilia k c1 (comp k h)) =
    FFamilia k c2 (FFamilia k c1 h) ^^^ (2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)) := by
  rw [FFamilia_comp hk hh, FFamilia_xor_top_bit hk (FFamilia_lt hh)]

/-- Nota complementaria a 3(a): con 3 capas sin `revBits`, la constancia ya se rompe en `k = 4`
(para `c₁ = c₂ = c₃ = 1`, los testigos `h = 6` y `h = 1` dan diferenciales `10 ≠ 2`). -/
theorem FFamilia_tres_capas_rompe_k4 :
    ¬ ∃ C, ∀ h, h < 2 ^ 4 →
      FFamilia 4 1 (FFamilia 4 1 (FFamilia 4 1 (comp 4 h))) =
      FFamilia 4 1 (FFamilia 4 1 (FFamilia 4 1 h)) ^^^ C := by
  rintro ⟨C, hC⟩
  have h6 := hC 6 (by decide)
  have h1 := hC 1 (by decide)
  have hv6a : FFamilia 4 1 (FFamilia 4 1 (FFamilia 4 1 (comp 4 6))) = 14 := by decide
  have hv6b : FFamilia 4 1 (FFamilia 4 1 (FFamilia 4 1 6)) = 4 := by decide
  have hv1a : FFamilia 4 1 (FFamilia 4 1 (FFamilia 4 1 (comp 4 1))) = 11 := by decide
  have hv1b : FFamilia 4 1 (FFamilia 4 1 (FFamilia 4 1 1)) = 9 := by decide
  rw [hv6a, hv6b] at h6
  rw [hv1a, hv1b] at h1
  have hC1 : C = 10 := by
    have := congrArg (· ^^^ 4) h6
    rw [xor_cancel_left_nat] at this
    exact this.symm.trans (by decide)
  have hC2 : C = 2 := by
    have := congrArg (· ^^^ 9) h1
    rw [xor_cancel_left_nat] at this
    exact this.symm.trans (by decide)
  rw [hC1] at hC2
  exact absurd hC2 (by decide)

/-! ### 5(b). Simetría de complemento al intercalar `revBits k` y en variantes conjugadas -/

/-- Una sola capa conjugada `FConjugada k c = revBits k ∘ FFamilia k c ∘ revBits k`
conserva la simetría de complemento con constante `1` para todo `k ≥ 1`. -/
theorem FConjugada_comp {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FConjugada k c (comp k h) = FConjugada k c h ^^^ 1 := by
  unfold FConjugada
  rw [revBits_comp hh, FFamilia_comp hk (revBits_lt k h), revBits_xor, revBits_pow2_pred hk]

/-- Dos capas conjugadas consecutivas `FConjugada k c2 ∘ FConjugada k c1` también conservan
la simetría de complemento (pues los `revBits` internos se cancelan). -/
theorem FConjugada_dos_capas_comp {k c1 c2 h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FConjugada k c2 (FConjugada k c1 (comp k h)) =
    FConjugada k c2 (FConjugada k c1 h) ^^^ revBits k (2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)) := by
  unfold FConjugada
  rw [revBits_comp hh, revBits_revBits (FFamilia_lt (revBits_lt k h)),
      revBits_revBits (FFamilia_lt comp_lt),
      FFamilia_dos_capas_comp hk (revBits_lt k h), revBits_xor]

/-- Efecto exacto de `comp` al intercalar `revBits k`: el bit superior `2^(k - 1)` pasa al bit 0 (`1`). -/
theorem FFamilia_revBits_FFamilia_comp {k c1 c2 h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c2 (revBits k (FFamilia k c1 (comp k h))) =
    FFamilia k c2 (revBits k (FFamilia k c1 h) ^^^ 1) := by
  rw [FFamilia_comp hk hh, revBits_xor, revBits_pow2_pred hk]

/-- Encargo 3(b) — Refutación universal para todo `k ≥ 4` y todo `c₁` (con `c₂ = 1`):
al intercalar `revBits k` en `FFamilia k 1 ∘ revBits k ∘ FFamilia k c1`, se rompe la constancia
de `T(comp k h) ^^^ T(h)` (toma al menos los valores distintos `5` y `13`). -/
theorem FFamilia_revBits_FFamilia_rompe_ge4 {k c1 : Nat} (hk : 4 ≤ k) :
    ¬ ∃ C, ∀ h, h < 2 ^ k →
      FFamilia k 1 (revBits k (FFamilia k c1 (comp k h))) =
      FFamilia k 1 (revBits k (FFamilia k c1 h)) ^^^ C := by
  rintro ⟨C, hC⟩
  have hk1 : 1 ≤ k := by omega
  have h16 : 16 ≤ 2 ^ k := by
    have : 2 ^ 4 ≤ 2 ^ k := Nat.pow_le_pow_right (by decide : 0 < 2) hk
    exact this
  let h1 := deshacerFFamilia k c1 (revBits k 0)
  let h2 := deshacerFFamilia k c1 (revBits k 2)
  have hh1 : h1 < 2 ^ k := deshacerFFamilia_lt hk1
  have hh2 : h2 < 2 ^ k := deshacerFFamilia_lt hk1
  have hz1 : revBits k (FFamilia k c1 h1) = 0 := by
    dsimp only [h1]
    rw [FFamilia_deshacerFFamilia hk1 (revBits_lt k 0), revBits_revBits (by omega)]
  have hz2 : revBits k (FFamilia k c1 h2) = 2 := by
    dsimp only [h2]
    rw [FFamilia_deshacerFFamilia hk1 (revBits_lt k 2), revBits_revBits (by omega)]
  have heq1 := hC h1 hh1
  rw [FFamilia_revBits_FFamilia_comp hk1 hh1, hz1] at heq1
  have heq2 := hC h2 hh2
  rw [FFamilia_revBits_FFamilia_comp hk1 hh2, hz2] at heq2
  have hf0 : FFamilia k 1 0 = 1 := by
    unfold FFamilia
    rw [Nat.mod_eq_of_lt (by omega)]; decide
  have hf1 : FFamilia k 1 1 = 4 := by
    unfold FFamilia
    rw [Nat.mod_eq_of_lt (by omega)]; decide
  have hf2 : FFamilia k 1 2 = 6 := by
    unfold FFamilia
    rw [Nat.mod_eq_of_lt (by omega)]; decide
  have hf3 : FFamilia k 1 3 = 11 := by
    unfold FFamilia
    rw [Nat.mod_eq_of_lt (by omega)]; decide
  have h0x1 : (0 : Nat) ^^^ 1 = 1 := by decide
  have h2x1 : (2 : Nat) ^^^ 1 = 3 := by decide
  rw [h0x1, hf1, hf0] at heq1
  rw [h2x1, hf3, hf2] at heq2
  have hC5 : C = 5 := by
    have := congrArg (· ^^^ 1) heq1
    rw [xor_cancel_left_nat] at this
    exact this.symm.trans (by decide)
  have hC13 : C = 13 := by
    have := congrArg (· ^^^ 6) heq2
    rw [xor_cancel_left_nat] at this
    exact this.symm.trans (by decide)
  rw [hC5] at hC13
  exact absurd hC13 (by decide)

/-- Testigo concreto en `k = 4, c₁ = c₂ = 1`: `h = 6` da diferencial `5` y `h = 1` da `13`. -/
theorem FFamilia_revBits_FFamilia_contraejemplo_k4 :
    6 < 2 ^ 4 ∧ 1 < 2 ^ 4 ∧
    (FFamilia 4 1 (revBits 4 (FFamilia 4 1 (comp 4 6))) ^^^
     FFamilia 4 1 (revBits 4 (FFamilia 4 1 6))) = 5 ∧
    (FFamilia 4 1 (revBits 4 (FFamilia 4 1 (comp 4 1))) ^^^
     FFamilia 4 1 (revBits 4 (FFamilia 4 1 1))) = 13 := by
  decide

/-- Encargo 3(b) — También se rompe en la composición alternante `FConjugada k 1 ∘ FFamilia k c1`
para todo `k ≥ 4` y todo `c₁`. -/
theorem FConjugada_FFamilia_rompe_ge4 {k c1 : Nat} (hk : 4 ≤ k) :
    ¬ ∃ C, ∀ h, h < 2 ^ k →
      FConjugada k 1 (FFamilia k c1 (comp k h)) =
      FConjugada k 1 (FFamilia k c1 h) ^^^ C := by
  rintro ⟨C, hC⟩
  apply FFamilia_revBits_FFamilia_rompe_ge4 (c1 := c1) hk
  refine ⟨revBits k C, ?_⟩
  intro h hh
  have heq := congrArg (revBits k) (hC h hh)
  unfold FConjugada at heq
  rw [revBits_revBits (FFamilia_lt (revBits_lt k _)),
      revBits_xor,
      revBits_revBits (FFamilia_lt (revBits_lt k _))] at heq
  exact heq

/-- Encargo 3(b) — Y también se rompe en `FFamilia k 1 ∘ FConjugada k c1`
para todo `k ≥ 4` y todo `c₁`. -/
theorem FFamilia_FConjugada_rompe_ge4 {k c1 : Nat} (hk : 4 ≤ k) :
    ¬ ∃ C, ∀ h, h < 2 ^ k →
      FFamilia k 1 (FConjugada k c1 (comp k h)) =
      FFamilia k 1 (FConjugada k c1 h) ^^^ C := by
  rintro ⟨C, hC⟩
  apply FFamilia_revBits_FFamilia_rompe_ge4 (c1 := c1) hk
  refine ⟨C, ?_⟩
  intro h hh
  have heq := hC (revBits k h) (revBits_lt k h)
  unfold FConjugada at heq
  rw [← revBits_comp hh, revBits_revBits comp_lt, revBits_revBits hh] at heq
  exact heq

/-- Caso lineal degenerado `c₂ = 0`: `FFamilia k 0` es el código de Gray `z ↦ z ^^^ (z >>> 1)`,
por lo que `FFamilia k 0 ∘ revBits k ∘ FFamilia k c1` sí conserva la simetría con constante `1`
para todo `k ≥ 1` y todo `c₁`. -/
theorem FFamilia_zero_xor_one {k z : Nat} (hk : 1 ≤ k) (hz : z < 2 ^ k) :
    FFamilia k 0 (z ^^^ 1) = FFamilia k 0 z ^^^ 1 := by
  have h1lt : 1 < 2 ^ k := by
    have : 2 ^ 1 ≤ 2 ^ k := Nat.pow_le_pow_right (by decide : 0 < 2) hk
    omega
  have hz1 : z ^^^ 1 < 2 ^ k := xor_lt_two_pow hz h1lt
  unfold FFamilia
  simp only [Nat.mul_zero, Nat.zero_add, Nat.one_mul, Nat.add_zero]
  rw [Nat.mod_eq_of_lt hz1, Nat.mod_eq_of_lt hz, shiftRight_xor]
  have hsr1 : (1 : Nat) >>> 1 = 0 := by decide
  rw [hsr1, Nat.xor_zero, Nat.xor_assoc, Nat.xor_comm 1 (z >>> 1), ← Nat.xor_assoc]

theorem FFamilia_revBits_FFamilia_c2_zero {k c1 h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k 0 (revBits k (FFamilia k c1 (comp k h))) =
    FFamilia k 0 (revBits k (FFamilia k c1 h)) ^^^ 1 := by
  rw [FFamilia_revBits_FFamilia_comp hk hh]
  exact FFamilia_zero_xor_one hk (revBits_lt k _)

/-- Exactitud del umbral `k = 4` en 3(b): para `k = 1`, `k = 2` y `k = 3`,
`FFamilia k c2 ∘ revBits k ∘ FFamilia k c1` todavía conserva una constante XOR para todo `c₁, c₂`. -/
private theorem FFamilia_xor1_k1_fin :
    ∀ c2 : Fin 2, ∀ z : Fin 2,
      FFamilia 1 c2.val (z.val ^^^ 1) = FFamilia 1 c2.val z.val ^^^ 1 := by
  decide

private theorem FFamilia_xor1_k2_fin :
    ∀ c2 : Fin 4, ∀ z : Fin 4,
      FFamilia 2 c2.val (z.val ^^^ 1) = FFamilia 2 c2.val z.val ^^^ 1 := by
  decide

private theorem FFamilia_xor1_k3_fin :
    ∀ c2 : Fin 8, ∀ z : Fin 8,
      FFamilia 3 c2.val (z.val ^^^ 1) =
      FFamilia 3 c2.val z.val ^^^ (FFamilia 3 c2.val 0 ^^^ FFamilia 3 c2.val 1) := by
  decide

theorem FFamilia_revBits_FFamilia_conserva_k1 (c1 c2 h : Nat) (hh : h < 2 ^ 1) :
    FFamilia 1 c2 (revBits 1 (FFamilia 1 c1 (comp 1 h))) =
    FFamilia 1 c2 (revBits 1 (FFamilia 1 c1 h)) ^^^ 1 := by
  rw [FFamilia_revBits_FFamilia_comp (by decide) hh, FFamilia_mod_c 1 c2, FFamilia_mod_c 1 c2]
  exact FFamilia_xor1_k1_fin ⟨c2 % 2, Nat.mod_lt _ (by decide)⟩
    ⟨revBits 1 (FFamilia 1 c1 h), revBits_lt 1 _⟩

theorem FFamilia_revBits_FFamilia_conserva_k2 (c1 c2 h : Nat) (hh : h < 2 ^ 2) :
    FFamilia 2 c2 (revBits 2 (FFamilia 2 c1 (comp 2 h))) =
    FFamilia 2 c2 (revBits 2 (FFamilia 2 c1 h)) ^^^ 1 := by
  rw [FFamilia_revBits_FFamilia_comp (by decide) hh, FFamilia_mod_c 2 c2, FFamilia_mod_c 2 c2]
  exact FFamilia_xor1_k2_fin ⟨c2 % 4, Nat.mod_lt _ (by decide)⟩
    ⟨revBits 2 (FFamilia 2 c1 h), revBits_lt 2 _⟩

theorem FFamilia_revBits_FFamilia_conserva_k3 (c1 c2 h : Nat) (hh : h < 2 ^ 3) :
    FFamilia 3 c2 (revBits 3 (FFamilia 3 c1 (comp 3 h))) =
    FFamilia 3 c2 (revBits 3 (FFamilia 3 c1 h)) ^^^
      (FFamilia 3 c2 0 ^^^ FFamilia 3 c2 1) := by
  rw [FFamilia_revBits_FFamilia_comp (by decide) hh,
      FFamilia_mod_c 3 c2, FFamilia_mod_c 3 c2, FFamilia_mod_c 3 c2 0, FFamilia_mod_c 3 c2 1]
  exact FFamilia_xor1_k3_fin ⟨c2 % 8, Nat.mod_lt _ (by decide)⟩
    ⟨revBits 3 (FFamilia 3 c1 h), revBits_lt 3 _⟩

/-! ### 5(c). Comportamiento de `comp` seguido o precedido por `FFamilia` -/

/-- `comp` seguido por `FFamilia` conserva la misma simetría de complemento con constante `2^(k - 1)`. -/
theorem FFamilia_tras_comp_simetria {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c (comp k (comp k h)) = FFamilia k c (comp k h) ^^^ 2 ^ (k - 1) := by
  rw [comp_comp hh, FFamilia_comp hk hh, xor_cancel_right_nat]

/-- `comp` precedido por `FFamilia` equivale a voltear los `k` bits de la salida (`^^^ (2^k - 1)`). -/
theorem comp_tras_FFamilia_eval {k c h : Nat} (hh : h < 2 ^ k) :
    comp k (FFamilia k c h) = FFamilia k c h ^^^ (2 ^ k - 1) :=
  comp_eq_xor_mask (FFamilia_lt hh)

/-- `comp` precedido por `FFamilia` también conserva la simetría de complemento con constante `2^(k - 1)`. -/
theorem comp_tras_FFamilia_simetria {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    comp k (FFamilia k c (comp k h)) = comp k (FFamilia k c h) ^^^ 2 ^ (k - 1) := by
  rw [comp_eq_xor (FFamilia_lt comp_lt), comp_eq_xor (FFamilia_lt hh),
      FFamilia_comp hk hh, Nat.xor_assoc, Nat.xor_comm (2 ^ (k - 1)) (2 ^ k - 1), ← Nat.xor_assoc]

/-- Relación exacta de no-conmutación entre `FFamilia` y `comp`:
difieren exactamente en los `k - 1` bits inferiores (`2^(k - 1) - 1`). -/
theorem FFamilia_comp_dif_conmutacion {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c (comp k h) = comp k (FFamilia k c h) ^^^ (2 ^ (k - 1) - 1) := by
  rw [FFamilia_comp hk hh, comp_eq_xor (FFamilia_lt hh), Nat.xor_assoc,
      xor_masks_eq_top_bit hk]

/-- Para `k = 1`, `FFamilia` y `comp` sí conmutan. -/
theorem FFamilia_comp_conmuta_k1 (c h : Nat) (hh : h < 2 ^ 1) :
    FFamilia 1 c (comp 1 h) = comp 1 (FFamilia 1 c h) := by
  rw [FFamilia_comp_dif_conmutacion (by decide) hh]
  simp

/-- Para todo `k ≥ 2`, `FFamilia` y `comp` no conmutan en ningún punto `h < 2^k`. -/
theorem FFamilia_comp_no_conmuta_ge2 {k c h : Nat} (hk : 2 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c (comp k h) ≠ comp k (FFamilia k c h) := by
  intro heq
  rw [FFamilia_comp_dif_conmutacion (by omega) hh] at heq
  have hzero := congrArg (· ^^^ comp k (FFamilia k c h)) heq
  rw [xor_cancel_left_nat, Nat.xor_self] at hzero
  have hge2 : 2 ≤ 2 ^ (k - 1) := by
    have : 2 ^ 1 ≤ 2 ^ (k - 1) := Nat.pow_le_pow_right (by decide : 0 < 2) (by omega)
    exact this
  omega

/-- Caracterización exacta: `FFamilia k c` y `comp k` conmutan sobre `{0, ..., 2^k - 1}` si y solo si `k = 1`. -/
theorem FFamilia_comp_conmuta_iff {k c : Nat} (hk : 1 ≤ k) :
    (∀ h, h < 2 ^ k → FFamilia k c (comp k h) = comp k (FFamilia k c h)) ↔ k = 1 := by
  constructor
  · intro hcomm
    rcases Decidable.em (k = 1) with rfl | hne
    · rfl
    · exact absurd (hcomm 0 (pow2_pos k)) (FFamilia_comp_no_conmuta_ge2 (by omega) (pow2_pos k))
  · rintro rfl
    exact FFamilia_comp_conmuta_k1 c

/-- Intercalar `comp` entre dos capas `FFamilia` equivale solo a voltear el bit superior de la salida
y conserva la simetría de complemento con la misma constante `2^(k - 1) ^^^ (2^(k - 1) >>> 1)`. -/
theorem FFamilia_comp_intercalado {k c1 c2 h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c2 (comp k (FFamilia k c1 h)) =
    FFamilia k c2 (FFamilia k c1 h) ^^^ 2 ^ (k - 1) :=
  FFamilia_comp hk (FFamilia_lt hh)

theorem FFamilia_comp_intercalado_simetria {k c1 c2 h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    FFamilia k c2 (comp k (FFamilia k c1 (comp k h))) =
    FFamilia k c2 (comp k (FFamilia k c1 h)) ^^^ (2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)) := by
  rw [FFamilia_comp_intercalado hk comp_lt, FFamilia_comp_intercalado hk hh,
      FFamilia_dos_capas_comp hk hh, Nat.xor_assoc,
      Nat.xor_comm (2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)) (2 ^ (k - 1)), ← Nat.xor_assoc]

/-! ## 6. Encargo 4: Involuciones en la familia `FFamilia` -/

private theorem FFamilia_involucion_k1_fin :
    ∀ c : Fin 2, ∀ h : Fin 2, FFamilia 1 c.val (FFamilia 1 c.val h.val) = h.val := by
  decide

/-- Para `k = 1`, `FFamilia 1 c` es involución para todo `c`. -/
theorem FFamilia_involucion_k1 (c h : Nat) (hh : h < 2 ^ 1) :
    FFamilia 1 c (FFamilia 1 c h) = h := by
  rw [FFamilia_mod_c 1 c, FFamilia_mod_c 1 c]
  exact FFamilia_involucion_k1_fin ⟨c % 2, Nat.mod_lt _ (by decide)⟩ ⟨h, hh⟩

private theorem FFamilia_involucion_k2_si_fin :
    ∀ c : Fin 4, c.val < 2 → ∀ h : Fin 4, FFamilia 2 c.val (FFamilia 2 c.val h.val) = h.val := by
  decide

private theorem FFamilia_no_involucion_k2_fin :
    ∀ c : Fin 4, 2 ≤ c.val → FFamilia 2 c.val (FFamilia 2 c.val 0) ≠ 0 := by
  decide

/-- Para `k = 2` y `c % 4 < 2`, `FFamilia 2 c` es involución. -/
theorem FFamilia_involucion_k2_si {c h : Nat} (hc : c % 4 < 2) (hh : h < 2 ^ 2) :
    FFamilia 2 c (FFamilia 2 c h) = h := by
  rw [FFamilia_mod_c 2 c, FFamilia_mod_c 2 c]
  exact FFamilia_involucion_k2_si_fin ⟨c % 4, Nat.mod_lt _ (by decide)⟩ hc ⟨h, hh⟩

/-- Para `k = 2` y `c % 4 ≥ 2`, `FFamilia 2 c` falla en `h = 0`. -/
theorem FFamilia_no_involucion_k2_contraejemplo {c : Nat} (hc : 2 ≤ c % 4) :
    0 < 2 ^ 2 ∧ FFamilia 2 c (FFamilia 2 c 0) ≠ 0 := by
  refine ⟨by decide, ?_⟩
  rw [FFamilia_mod_c 2 c, FFamilia_mod_c 2 c]
  exact FFamilia_no_involucion_k2_fin ⟨c % 4, Nat.mod_lt _ (by decide)⟩ hc

/-- Clasificación exacta en `k = 2`: `FFamilia 2 c` es involución si y solo si `c % 4 < 2`. -/
theorem FFamilia_involucion_k2_iff (c : Nat) :
    (∀ h, h < 2 ^ 2 → FFamilia 2 c (FFamilia 2 c h) = h) ↔ c % 4 < 2 := by
  constructor
  · intro hinv
    rcases Decidable.em (c % 4 < 2) with hlt | hge
    · exact hlt
    · obtain ⟨h0lt, hne⟩ := FFamilia_no_involucion_k2_contraejemplo (c := c) (by omega)
      exact absurd (hinv 0 h0lt) hne
  · intro hc h hh
    exact FFamilia_involucion_k2_si hc hh

/-- Lema clave para `k ≥ 3`: el bit 0 de la constante `2^(k - 1) ^^^ (2^(k - 1) >>> 1)` es `0`,
mientras que el bit 0 de `2^k - 1` es `1`. -/
theorem bit0_const_dos_capas {k : Nat} (hk : 3 ≤ k) :
    bit (2 ^ (k - 1) ^^^ (2 ^ (k - 1) >>> 1)) 0 = 0 := by
  rw [bit_xor, bit_shiftRight, Nat.zero_add, bit_pow2_lt (by omega), bit_pow2_lt (by omega)]
  decide

/-- Teorema fuerte para todo `k ≥ 3`: la composición de dos capas cualesquiera `F_{c₂} ∘ F_{c₁}`
jamás es la identidad sobre `{0, ..., 2^k - 1}` (testigo en el par `{0, 2^k - 1}`). -/
theorem FFamilia_dos_capas_no_identidad {k : Nat} (hk : 3 ≤ k) (c1 c2 : Nat) :
    ¬ (∀ h, h < 2 ^ k → FFamilia k c2 (FFamilia k c1 h) = h) := by
  intro hid
  have h0 : FFamilia k c2 (FFamilia k c1 0) = 0 := hid 0 (pow2_pos k)
  have hmax : FFamilia k c2 (FFamilia k c1 (comp k 0)) = comp k 0 := hid (comp k 0) comp_lt
  have hsym := FFamilia_dos_capas_comp (k := k) (c1 := c1) (c2 := c2) (h := 0) (by omega) (pow2_pos k)
  rw [hmax, h0, Nat.zero_xor] at hsym
  have hcomp0 : comp k 0 = 2 ^ k - 1 := by simp [comp]
  rw [hcomp0] at hsym
  have hbit0 := congrArg (fun x => bit x 0) hsym
  rw [bit_pow_sub_one, bit0_const_dos_capas hk] at hbit0
  have h0lt : 0 < k := by omega
  simp only [h0lt, ↓reduceIte] at hbit0
  exact absurd hbit0 (by decide)

/-- Encargo 4 (caso general `k ≥ 3`): ningún `c` hace involutivo a `FFamilia k c` para `k ≥ 3`. -/
theorem FFamilia_no_involucion_ge3 {k : Nat} (hk : 3 ≤ k) (c : Nat) :
    ¬ (∀ h, h < 2 ^ k → FFamilia k c (FFamilia k c h) = h) :=
  FFamilia_dos_capas_no_identidad hk c c

/-- Testigo constructivo explícito en la dimensión mínima universal `k = 3`:
para todo `c`, falla `h = 0` o falla `h = 7 = 2^3 - 1`. -/
theorem FFamilia_no_involucion_k3_testigo (c : Nat) :
    FFamilia 3 c (FFamilia 3 c 0) ≠ 0 ∨ FFamilia 3 c (FFamilia 3 c 7) ≠ 7 := by
  rcases Decidable.em (FFamilia 3 c (FFamilia 3 c 0) = 0) with h0 | h0
  · right
    intro h7
    have hsym := FFamilia_dos_capas_comp (k := 3) (c1 := c) (c2 := c) (h := 0) (by decide) (by decide)
    have hc0 : comp 3 0 = 7 := by decide
    rw [hc0, h7, h0] at hsym
    exact absurd hsym (by decide)
  · left
    exact h0

/-- Encargo 4 (conclusión principal): no existe ningún `c` tal que `FFamilia k c` sea involución
para todo `k ≥ 1`. -/
theorem no_existe_c_involucion_universal :
    ¬ ∃ c, ∀ k, 1 ≤ k → ∀ h, h < 2 ^ k → FFamilia k c (FFamilia k c h) = h := by
  rintro ⟨c, hc⟩
  exact FFamilia_no_involucion_ge3 (k := 3) (by decide) c (hc 3 (by decide))

/-! ## 7. Auditoría obligatoria de axiomas (`#print axioms`) -/

#print axioms comp_lt
#print axioms comp_comp
#print axioms revBits_lt
#print axioms bit_revBits_of_lt
#print axioms bit_revBits_of_ge
#print axioms revBits_revBits
#print axioms revBits_xor
#print axioms revBits_comp
#print axioms revBits_pow2_pred
#print axioms revBits_one
#print axioms FFamilia_lt
#print axioms FFamilia_mod_c
#print axioms FFamilia_comp
#print axioms FFamilia_inyectiva
#print axioms deshacerFFamilia_lt
#print axioms FFamilia_deshacerFFamilia
#print axioms deshacerFFamilia_FFamilia
#print axioms FFamilia_succ_mod_exact
#print axioms FFamilia_no_compatible_2adica_testigo
#print axioms FFamilia_no_compatible_2adica
#print axioms FFamilia_no_bien_definida_mod
#print axioms FFamilia_compatible_mod_pred
#print axioms aplicarPaso_lt
#print axioms aplicarPaso_inversoPaso_left
#print axioms aplicarPaso_inversoPaso_right
#print axioms torre_lt
#print axioms deshacerTorre_lt
#print axioms deshacerTorre_torre
#print axioms torre_deshacerTorre
#print axioms torre_biyectiva
#print axioms deshacerM_L_M_L
#print axioms M_L_deshacerM_L
#print axioms revBitsFin_revBitsFin
#print axioms compFin_compFin
#print axioms deshacerFFamiliaFin_FFamiliaFin
#print axioms FFamiliaFin_deshacerFFamiliaFin
#print axioms deshacerTorreFin_torreFin
#print axioms torreFin_deshacerTorreFin
#print axioms torreFin_biyectiva
#print axioms FFamilia_xor_top_bit
#print axioms FFamilia_dos_capas_comp
#print axioms FFamilia_tres_capas_rompe_k4
#print axioms FConjugada_comp
#print axioms FConjugada_dos_capas_comp
#print axioms FFamilia_revBits_FFamilia_comp
#print axioms FFamilia_revBits_FFamilia_rompe_ge4
#print axioms FFamilia_revBits_FFamilia_contraejemplo_k4
#print axioms FConjugada_FFamilia_rompe_ge4
#print axioms FFamilia_FConjugada_rompe_ge4
#print axioms FFamilia_zero_xor_one
#print axioms FFamilia_revBits_FFamilia_c2_zero
#print axioms FFamilia_revBits_FFamilia_conserva_k1
#print axioms FFamilia_revBits_FFamilia_conserva_k2
#print axioms FFamilia_revBits_FFamilia_conserva_k3
#print axioms FFamilia_tras_comp_simetria
#print axioms comp_tras_FFamilia_eval
#print axioms comp_tras_FFamilia_simetria
#print axioms FFamilia_comp_dif_conmutacion
#print axioms FFamilia_comp_conmuta_k1
#print axioms FFamilia_comp_no_conmuta_ge2
#print axioms FFamilia_comp_conmuta_iff
#print axioms FFamilia_comp_intercalado
#print axioms FFamilia_comp_intercalado_simetria
#print axioms FFamilia_involucion_k1
#print axioms FFamilia_involucion_k2_si
#print axioms FFamilia_no_involucion_k2_contraejemplo
#print axioms FFamilia_involucion_k2_iff
#print axioms bit0_const_dos_capas
#print axioms FFamilia_dos_capas_no_identidad
#print axioms FFamilia_no_involucion_ge3
#print axioms FFamilia_no_involucion_k3_testigo
#print axioms no_existe_c_involucion_universal

end ToroideCapas
