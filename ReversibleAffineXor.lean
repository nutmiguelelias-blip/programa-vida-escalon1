/-!
# Reversibilidad exacta de pasos afín-XOR con y sin bit auxiliar

Formalización en Lean 4.36.0 puro (sin Mathlib) de las especificaciones en
`material/ESPECIFICACION.md`:

1. `g k a c h = ((a * h + c) % 2 ^ k) ^^^ h`
2. `F k a c h = ((a * h + c) % 2 ^ k) ^^^ (h >>> 1)`
3. `Phi k a c h b = ((y % 2 ^ (k - 1)) + 2 ^ (k - 1) * (bit y (k - 1) ^^^ b), h % 2)`
   donde `y = F k a c h` y `bit y i = (y >>> i) % 2`.
4. Caso particular `F31 k h = F k 3 1 h = ((3 * h + 1) % 2 ^ k) ^^^ (h >>> 1)`.

Demostración completamente verificada por el núcleo de Lean 4, sin huecos ni
postulados externos.
-/

namespace ReversibleAffineXor

/-! ## 1. Definiciones principales -/

/-- Bit `i`-ésimo (0 o 1) de un natural `y`. -/
def bit (y i : Nat) : Nat := (y >>> i) % 2

/-- Paso afín-XOR original: `g_{a,c}(h) = ((a * h + c) mod 2^k) ⊕ h`. -/
def g (k a c h : Nat) : Nat :=
  ((a * h + c) % 2 ^ k) ^^^ h

/-- Variante desplazada: `F_{a,c}(h) = ((a * h + c) mod 2^k) ⊕ (h >>> 1)`. -/
def F (k a c h : Nat) : Nat :=
  ((a * h + c) % 2 ^ k) ^^^ (h >>> 1)

/-- Extensión reversible con 1 bit auxiliar sobre `{0, ..., 2^k - 1} × {0, 1}`. -/
def Phi (k a c h b : Nat) : Nat × Nat :=
  let y := F k a c h
  ((y % 2 ^ (k - 1)) + 2 ^ (k - 1) * (bit y (k - 1) ^^^ b), h % 2)

/-- Caso particular `F_{3,1}(h) = ((3 * h + 1) mod 2^k) ⊕ (h >>> 1)`. -/
def F31 (k h : Nat) : Nat := F k 3 1 h

/-- Versión sobre enteros con signo `a, c : Int` (usando resto euclídeo `%` = `Int.emod` en `[0, 2^k)`). -/
def FInt (k : Nat) (a c : Int) (h : Nat) : Nat :=
  ((a * (h : Int) + c) % (2 ^ k : Int)).toNat ^^^ (h >>> 1)

/-- Extensión `Phi` para multiplicador entero con signo `a : Int` y constante `c : Int`. -/
def PhiInt (k : Nat) (a c : Int) (h b : Nat) : Nat × Nat :=
  let y := FInt k a c h
  ((y % 2 ^ (k - 1)) + 2 ^ (k - 1) * (bit y (k - 1) ^^^ b), h % 2)

/-- Complemento bit a bit en `k` bits: `comp k h = (2^k - 1) - h`. -/
def comp (k h : Nat) : Nat := (2 ^ k - 1) - h

/-- Comprobación de que `%` en `Int` coincide definicionalmente con el resto euclídeo `Int.emod`. -/
theorem int_mod_eq_emod (a b : Int) : a % b = Int.emod a b := rfl

/-! ## 2. Lemas auxiliares sobre bits, potencias de 2 y XOR -/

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

theorem bit_mod_two_pow_of_lt {x k i : Nat} (hi : i < k) :
    bit (x % 2 ^ k) i = bit x i := by
  rw [bit_eq_iff_testBit, bit_eq_iff_testBit, Nat.testBit_mod_two_pow]
  simp [hi]

theorem bit_mod_two_pow_of_ge {x k i : Nat} (hi : k ≤ i) :
    bit (x % 2 ^ k) i = 0 := by
  rw [bit_eq_iff_testBit, Nat.testBit_mod_two_pow]
  have hnot : ¬ (i < k) := by omega
  simp [hnot]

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

/-! ## 3. Propiedades de cierre de dominio -/

theorem g_lt {k a c h : Nat} (hh : h < 2 ^ k) : g k a c h < 2 ^ k :=
  xor_lt_two_pow (Nat.mod_lt _ (pow2_pos k)) hh

theorem F_lt {k a c h : Nat} (hh : h < 2 ^ k) : F k a c h < 2 ^ k := by
  unfold F
  have hsr : h >>> 1 < 2 ^ k := by
    rw [Nat.shiftRight_eq_div_pow]
    exact Nat.lt_of_le_of_lt (Nat.div_le_self h 2) hh
  exact xor_lt_two_pow (Nat.mod_lt _ (pow2_pos k)) hsr

theorem Phi_mem {k a c h b : Nat} (hk : 1 ≤ k) (_hh : h < 2 ^ k) (hb : b < 2) :
    (Phi k a c h b).1 < 2 ^ k ∧ (Phi k a c h b).2 < 2 := by
  unfold Phi
  dsimp only
  have hpow : 2 ^ k = 2 ^ (k - 1) + 2 ^ (k - 1) := pow2_eq_add_self hk
  have hrem : F k a c h % 2 ^ (k - 1) < 2 ^ (k - 1) := Nat.mod_lt _ (pow2_pos (k - 1))
  have hbit : bit (F k a c h) (k - 1) ^^^ b < 2 := xor_bit_lt_two (bit_lt_two _ _) hb
  constructor
  · have hmul : 2 ^ (k - 1) * (bit (F k a c h) (k - 1) ^^^ b) ≤ 2 ^ (k - 1) := by
      have : bit (F k a c h) (k - 1) ^^^ b ≤ 1 := by omega
      calc
        2 ^ (k - 1) * (bit (F k a c h) (k - 1) ^^^ b) ≤ 2 ^ (k - 1) * 1 := Nat.mul_le_mul_left _ this
        _ = 2 ^ (k - 1) := Nat.mul_one _
    omega
  · exact Nat.mod_lt _ (by decide)

theorem bit_F {k a c h i : Nat} (hi : i < k) :
    bit (F k a c h) i = bit (a * h + c) i ^^^ bit h (i + 1) := by
  unfold F
  rw [bit_xor, bit_mod_two_pow_of_lt hi, bit_shiftRight]

theorem bit_Phi_fst_lt {k a c h b i : Nat} (hi : i < k - 1) :
    bit (Phi k a c h b).1 i = bit (F k a c h) i := by
  unfold Phi
  dsimp only
  have hrem : F k a c h % 2 ^ (k - 1) < 2 ^ (k - 1) := Nat.mod_lt _ (pow2_pos (k - 1))
  rw [add_mul_pow_bit_lt hrem hi, bit_mod_two_pow_of_lt hi]

theorem bit_Phi_fst_top {k a c h b : Nat} (hb : b < 2) :
    bit (Phi k a c h b).1 (k - 1) = bit (F k a c h) (k - 1) ^^^ b := by
  unfold Phi
  dsimp only
  have hrem : F k a c h % 2 ^ (k - 1) < 2 ^ (k - 1) := Nat.mod_lt _ (pow2_pos (k - 1))
  have hbit : bit (F k a c h) (k - 1) ^^^ b < 2 := xor_bit_lt_two (bit_lt_two _ _) hb
  exact add_mul_pow_bit_self hrem hbit

theorem Phi_fst_mod {k a c h b : Nat} :
    (Phi k a c h b).1 % 2 ^ (k - 1) = F k a c h % 2 ^ (k - 1) := by
  unfold Phi
  dsimp only
  exact add_mul_pow_mod_self (Nat.mod_lt _ (pow2_pos (k - 1)))

/-! ## 4. Parte (a): Inversa explícita `deshacerPhi`, inyectividad y biyectividad de `Phi` -/

/-- Recuperación recursiva bit a bit del prefijo `h mod 2^(m + 1)` a partir de `y'` y `s = h mod 2`. -/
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

/-- Inversa explícita de `Phi k a c` sobre `{0, ..., 2^k - 1} × {0, 1}`. -/
def deshacerPhi (k a c : Nat) (p : Nat × Nat) : Nat × Nat :=
  let h := recuperarPrefijo a c p.1 p.2 (k - 1)
  let y := F k a c h
  let b := bit p.1 (k - 1) ^^^ bit y (k - 1)
  (h, b)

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

theorem deshacerPhi_mem {k a c : Nat} (hk : 1 ≤ k) (p : Nat × Nat) :
    (deshacerPhi k a c p).1 < 2 ^ k ∧ (deshacerPhi k a c p).2 < 2 := by
  unfold deshacerPhi
  dsimp only
  constructor
  · have hlt := recuperarPrefijo_lt a c p.1 p.2 (k - 1)
    have hk' : (k - 1) + 1 = k := by omega
    rwa [hk'] at hlt
  · exact xor_bit_lt_two (bit_lt_two _ _) (bit_lt_two _ _)

theorem bit_affine_mod_eq (a c h i : Nat) :
    bit (a * (h % 2 ^ (i + 1)) + c) i = bit (a * h + c) i := by
  apply bit_eq_of_mod_eq (m := i + 1) (by omega)
  have h1 : (a * (h % 2 ^ (i + 1))) % 2 ^ (i + 1) = (a * h) % 2 ^ (i + 1) := by
    rw [Nat.mul_mod, Nat.mod_mod, ← Nat.mul_mod]
  rw [Nat.add_mod, h1, ← Nat.add_mod]

/-- Invariante central de recuperación: si los `m` bits inferiores de `y'` coinciden con `F k a c h`
y `s = h % 2`, entonces `recuperarPrefijo` reconstruye exactamente `h % 2^(m + 1)`. -/
theorem recuperarPrefijo_eq_mod {k a c h y' : Nat} :
    ∀ m, m < k →
      (∀ i, i < m → bit y' i = bit (F k a c h) i) →
      recuperarPrefijo a c y' (h % 2) m = h % 2 ^ (m + 1)
  | 0, _, _ => by
    simp [recuperarPrefijo_zero]
  | i + 1, hm, hbits => by
    rw [recuperarPrefijo_succ]
    have ih : recuperarPrefijo a c y' (h % 2) i = h % 2 ^ (i + 1) :=
      recuperarPrefijo_eq_mod i (by omega) (fun j hj => hbits j (by omega))
    rw [ih]
    have hyi : bit y' i = bit (F k a c h) i := hbits i (by omega)
    rw [hyi, bit_F (by omega), bit_affine_mod_eq, xor_cancel_left_nat]
    rw [← mod_two_pow_succ]

theorem recuperarPrefijo_congr (a c y1 y2 s : Nat) :
    ∀ m, (∀ i, i < m → bit y1 i = bit y2 i) →
      recuperarPrefijo a c y1 s m = recuperarPrefijo a c y2 s m
  | 0, _ => rfl
  | i + 1, hbits => by
    rw [recuperarPrefijo_succ, recuperarPrefijo_succ]
    have ih := recuperarPrefijo_congr a c y1 y2 s i (fun j hj => hbits j (by omega))
    rw [ih, hbits i (by omega)]

/-- Propiedad de prefijo: `recuperarPrefijo ... m` coincide módulo `2^(j + 1)` con el paso `j`. -/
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

/-- Teorema de ida y vuelta exacta (inversa izquierda): `deshacerPhi (Phi a c h b) = (h, b)`.
Válido para todo `k ≥ 1`, todo `a` (impar o par) y todo `c`. -/
theorem deshacerPhi_Phi {k a c h b : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) (hb : b < 2) :
    deshacerPhi k a c (Phi k a c h b) = (h, b) := by
  unfold deshacerPhi
  dsimp only
  have hrec : recuperarPrefijo a c (Phi k a c h b).1 (Phi k a c h b).2 (k - 1) = h := by
    have hs : (Phi k a c h b).2 = h % 2 := rfl
    rw [hs]
    have hmod := recuperarPrefijo_eq_mod (k := k) (a := a) (c := c) (h := h)
      (y' := (Phi k a c h b).1) (k - 1) (by omega)
      (fun i hi => bit_Phi_fst_lt hi)
    have hk' : (k - 1) + 1 = k := by omega
    rw [hk', Nat.mod_eq_of_lt hh] at hmod
    exact hmod
  rw [hrec, bit_Phi_fst_top hb, xor_cancel_left_nat]

/-- Teorema de vuelta e ida exacta (inversa derecha): `Phi (deshacerPhi (y', s)) = (y', s)`.
Válido para todo `k ≥ 1`, todo `a` y todo `c`. -/
theorem Phi_deshacerPhi {k a c y' s : Nat} (hk : 1 ≤ k) (hy' : y' < 2 ^ k) (hs : s < 2) :
    let r := deshacerPhi k a c (y', s)
    Phi k a c r.1 r.2 = (y', s) := by
  dsimp only [deshacerPhi]
  let h := recuperarPrefijo a c y' s (k - 1)
  have hmod_s : h % 2 = s := by
    have h0 := recuperarPrefijo_mod_le a c y' s (k - 1) 0 (Nat.zero_le _)
    simpa [h, recuperarPrefijo_zero, Nat.mod_eq_of_lt hs] using h0
  have hlow : F k a c h % 2 ^ (k - 1) = y' % 2 ^ (k - 1) := by
    apply eq_mod_of_bits_lt
    intro i hi
    rw [bit_F (by omega)]
    have hrec_bit : bit h (i + 1) = bit y' i ^^^ bit (a * (h % 2 ^ (i + 1)) + c) i :=
      bit_recuperarPrefijo_succ a c y' s hi
    rw [hrec_bit, bit_affine_mod_eq, Nat.xor_comm (bit y' i), ← Nat.xor_assoc, Nat.xor_self, Nat.zero_xor]
  change ((F k a c h % 2 ^ (k - 1)) +
      2 ^ (k - 1) * (bit (F k a c h) (k - 1) ^^^ (bit y' (k - 1) ^^^ bit (F k a c h) (k - 1))),
      h % 2) = (y', s)
  rw [hmod_s, hlow]
  have htop_xor : bit (F k a c h) (k - 1) ^^^ (bit y' (k - 1) ^^^ bit (F k a c h) (k - 1)) = bit y' (k - 1) := by
    rw [Nat.xor_comm (bit y' (k - 1)), ← Nat.xor_assoc, Nat.xor_self, Nat.zero_xor]
  rw [htop_xor]
  have hy'_split : y' % 2 ^ (k - 1) + 2 ^ (k - 1) * bit y' (k - 1) = y' := by
    rw [← mod_two_pow_succ]
    have hk' : (k - 1) + 1 = k := by omega
    rw [hk', Nat.mod_eq_of_lt hy']
  rw [hy'_split]

/-- Inyectividad de `Phi` para todo `k ≥ 2`, todo `a` y todo `c`. -/
theorem Phi_inyectiva {k a c h1 b1 h2 b2 : Nat} (hk : 2 ≤ k)
    (hh1 : h1 < 2 ^ k) (hb1 : b1 < 2) (hh2 : h2 < 2 ^ k) (hb2 : b2 < 2)
    (heq : Phi k a c h1 b1 = Phi k a c h2 b2) : h1 = h2 ∧ b1 = b2 := by
  have h := congrArg (deshacerPhi k a c) heq
  rw [deshacerPhi_Phi (by omega) hh1 hb1, deshacerPhi_Phi (by omega) hh2 hb2] at h
  exact Prod.mk.inj h

/-- Sobreyectividad de `Phi` sobre `{0, ..., 2^k - 1} × {0, 1}` para todo `k ≥ 2`. -/
theorem Phi_sobreyectiva {k a c y' s : Nat} (hk : 2 ≤ k) (hy' : y' < 2 ^ k) (hs : s < 2) :
    ∃ h b, h < 2 ^ k ∧ b < 2 ∧ Phi k a c h b = (y', s) := by
  refine ⟨(deshacerPhi k a c (y', s)).1, (deshacerPhi k a c (y', s)).2, ?_, ?_, ?_⟩
  · exact (deshacerPhi_mem (by omega) (y', s)).1
  · exact (deshacerPhi_mem (by omega) (y', s)).2
  · exact Phi_deshacerPhi (by omega) hy' hs

/-- Biyectividad completa de `Phi` para todo `k ≥ 2`, todo `a` impar y todo `c`
(enunciado pedido explícitamente en `encargo.txt`). -/
theorem Phi_biyectiva_impar {k a c : Nat} (hk : 2 ≤ k) (_ha : a % 2 = 1) :
    (∀ h b, h < 2 ^ k → b < 2 → (Phi k a c h b).1 < 2 ^ k ∧ (Phi k a c h b).2 < 2) ∧
    (∀ h1 b1 h2 b2, h1 < 2 ^ k → b1 < 2 → h2 < 2 ^ k → b2 < 2 →
      Phi k a c h1 b1 = Phi k a c h2 b2 → h1 = h2 ∧ b1 = b2) ∧
    (∀ y' s, y' < 2 ^ k → s < 2 → ∃ h b, h < 2 ^ k ∧ b < 2 ∧ Phi k a c h b = (y', s)) ∧
    (∀ h b, h < 2 ^ k → b < 2 → deshacerPhi k a c (Phi k a c h b) = (h, b)) :=
  ⟨fun _ _ hh hb => Phi_mem (by omega) hh hb,
   fun _ _ _ _ hh1 hb1 hh2 hb2 heq => Phi_inyectiva hk hh1 hb1 hh2 hb2 heq,
   fun _ _ hy' hs => Phi_sobreyectiva hk hy' hs,
   fun _ _ hh hb => deshacerPhi_Phi (by omega) hh hb⟩

/-! ### Extensión de `Phi` a enteros con signo `a, c : Int` -/

theorem FInt_eq_F (k : Nat) (a c : Int) (h : Nat) :
    FInt k a c h = F k (a % (2 ^ k : Int)).toNat (c % (2 ^ k : Int)).toNat h := by
  unfold FInt F
  congr 1
  have hpos_nat : 0 < 2 ^ k := pow2_pos k
  have hpow_cast : (2 ^ k : Int) = ((2 ^ k : Nat) : Int) := by simp
  have hne : (2 ^ k : Int) ≠ 0 := by
    rw [hpow_cast]
    omega
  have ha0 : 0 ≤ a % (2 ^ k : Int) := Int.emod_nonneg a hne
  have hc0 : 0 ≤ c % (2 ^ k : Int) := Int.emod_nonneg c hne
  have heq_int :
      (a * (h : Int) + c) % (2 ^ k : Int) =
      ((a % (2 ^ k : Int)) * (h : Int) + c % (2 ^ k : Int)) % (2 ^ k : Int) := by
    calc
      (a * (h : Int) + c) % (2 ^ k : Int)
          = ((a * (h : Int)) % (2 ^ k : Int) + c % (2 ^ k : Int)) % (2 ^ k : Int) := Int.add_emod _ _ _
      _ = (((a % (2 ^ k : Int)) * ((h : Int) % (2 ^ k : Int))) % (2 ^ k : Int) +
            c % (2 ^ k : Int)) % (2 ^ k : Int) := by rw [Int.mul_emod]
      _ = (((a % (2 ^ k : Int)) % (2 ^ k : Int) * ((h : Int) % (2 ^ k : Int))) % (2 ^ k : Int) +
            (c % (2 ^ k : Int)) % (2 ^ k : Int)) % (2 ^ k : Int) := by
            rw [Int.emod_emod, Int.emod_emod]
      _ = (((a % (2 ^ k : Int)) * (h : Int)) % (2 ^ k : Int) +
            (c % (2 ^ k : Int)) % (2 ^ k : Int)) % (2 ^ k : Int) := by rw [← Int.mul_emod]
      _ = ((a % (2 ^ k : Int)) * (h : Int) + c % (2 ^ k : Int)) % (2 ^ k : Int) := by rw [← Int.add_emod]
  rw [heq_int]
  let an : Nat := (a % (2 ^ k : Int)).toNat
  let cn : Nat := (c % (2 ^ k : Int)).toNat
  have han : (an : Int) = a % (2 ^ k : Int) := Int.toNat_of_nonneg ha0
  have hcn : (cn : Int) = c % (2 ^ k : Int) := Int.toNat_of_nonneg hc0
  rw [← han, ← hcn]
  have hcast : ((an : Int) * (h : Int) + (cn : Int)) = ((an * h + cn : Nat) : Int) := by
    simp
  rw [hcast, hpow_cast, ← Int.natCast_emod, Int.toNat_natCast, Int.toNat_natCast, Int.toNat_natCast]

theorem PhiInt_eq_Phi (k : Nat) (a c : Int) (h b : Nat) :
    PhiInt k a c h b = Phi k (a % (2 ^ k : Int)).toNat (c % (2 ^ k : Int)).toNat h b := by
  unfold PhiInt Phi
  rw [FInt_eq_F]

/-- Inversa explícita de `PhiInt` para enteros arbitrarios `a, c : Int`. -/
def deshacerPhiInt (k : Nat) (a c : Int) (p : Nat × Nat) : Nat × Nat :=
  deshacerPhi k (a % (2 ^ k : Int)).toNat (c % (2 ^ k : Int)).toNat p

/-- Ida y vuelta exacta de `PhiInt` para todo `k ≥ 2` y cualesquiera enteros `a, c : Int`. -/
theorem deshacerPhiInt_PhiInt {k h b : Nat} {a c : Int} (hk : 2 ≤ k) (hh : h < 2 ^ k) (hb : b < 2) :
    deshacerPhiInt k a c (PhiInt k a c h b) = (h, b) := by
  unfold deshacerPhiInt
  rw [PhiInt_eq_Phi]
  exact deshacerPhi_Phi (by omega) hh hb

/-- Inyectividad y sobreyectividad de `PhiInt` para todo `k ≥ 2` y todo entero `a, c : Int` (impar o par). -/
theorem PhiInt_biyectiva {k : Nat} (hk : 2 ≤ k) (a c : Int) :
    (∀ h1 b1 h2 b2, h1 < 2 ^ k → b1 < 2 → h2 < 2 ^ k → b2 < 2 →
      PhiInt k a c h1 b1 = PhiInt k a c h2 b2 → h1 = h2 ∧ b1 = b2) ∧
    (∀ y' s, y' < 2 ^ k → s < 2 → ∃ h b, h < 2 ^ k ∧ b < 2 ∧ PhiInt k a c h b = (y', s)) := by
  constructor
  · intro h1 b1 h2 b2 hh1 hb1 hh2 hb2 heq
    rw [PhiInt_eq_Phi, PhiInt_eq_Phi] at heq
    exact Phi_inyectiva hk hh1 hb1 hh2 hb2 heq
  · intro y' s hy' hs
    obtain ⟨h, b, hh, hb, hphi⟩ :=
      Phi_sobreyectiva (a := (a % (2 ^ k : Int)).toNat)
        (c := (c % (2 ^ k : Int)).toNat) hk hy' hs
    exact ⟨h, b, hh, hb, by rw [PhiInt_eq_Phi]; exact hphi⟩

/-! ## 5. Controles con `a` par (comportamiento de `g`, `F` y `Phi`) -/

/-- Recuperación bit a bit para `g k a c` cuando `a` es par. -/
def recuperarG (a c y : Nat) : Nat → Nat
  | 0 => 0
  | i + 1 =>
    let prev := recuperarG a c y i
    let nextBit := bit y i ^^^ bit (a * prev + c) i
    prev + 2 ^ i * nextBit

theorem recuperarG_zero (a c y : Nat) : recuperarG a c y 0 = 0 := rfl

theorem recuperarG_succ (a c y i : Nat) :
    recuperarG a c y (i + 1) =
    recuperarG a c y i + 2 ^ i * (bit y i ^^^ bit (a * recuperarG a c y i + c) i) := rfl

/-- Inversa explícita de `g k a c` cuando `a` es par. -/
def deshacerG (k a c y : Nat) : Nat :=
  recuperarG a c y k

theorem recuperarG_lt (a c y : Nat) : ∀ m, recuperarG a c y m < 2 ^ m
  | 0 => by simp [recuperarG_zero]
  | i + 1 => by
    rw [recuperarG_succ]
    have ih := recuperarG_lt a c y i
    have hbit : bit y i ^^^ bit (a * recuperarG a c y i + c) i < 2 :=
      xor_bit_lt_two (bit_lt_two _ _) (bit_lt_two _ _)
    have hpow : 2 ^ (i + 1) = 2 ^ i + 2 ^ i := by rw [Nat.pow_succ]; omega
    have hmul : 2 ^ i * (bit y i ^^^ bit (a * recuperarG a c y i + c) i) ≤ 2 ^ i := by
      have : bit y i ^^^ bit (a * recuperarG a c y i + c) i ≤ 1 := by omega
      calc
        2 ^ i * (bit y i ^^^ bit (a * recuperarG a c y i + c) i) ≤ 2 ^ i * 1 := Nat.mul_le_mul_left _ this
        _ = 2 ^ i := Nat.mul_one _
    omega

theorem bit_affine_par_mod_eq {a c h i : Nat} (ha : a % 2 = 0) :
    bit (a * (h % 2 ^ i) + c) i = bit (a * h + c) i := by
  apply bit_eq_of_mod_eq (m := i + 1) (by omega)
  have ha2 : a = 2 * (a / 2) := by omega
  have hdiv : h = h % 2 ^ i + 2 ^ i * (h / 2 ^ i) := (Nat.mod_add_div h (2 ^ i)).symm
  have hpow : 2 ^ (i + 1) = 2 * 2 ^ i := by rw [Nat.pow_succ, Nat.mul_comm]
  have hmul_eq : a * h = a * (h % 2 ^ i) + 2 ^ (i + 1) * ((a / 2) * (h / 2 ^ i)) := by
    calc
      a * h = a * (h % 2 ^ i + 2 ^ i * (h / 2 ^ i)) := by rw [← hdiv]
      _ = a * (h % 2 ^ i) + a * (2 ^ i * (h / 2 ^ i)) := Nat.mul_add _ _ _
      _ = a * (h % 2 ^ i) + (2 * (a / 2)) * (2 ^ i * (h / 2 ^ i)) := by rw [← ha2]
      _ = a * (h % 2 ^ i) + (2 * 2 ^ i) * ((a / 2) * (h / 2 ^ i)) := by
            congr 1
            rw [Nat.mul_assoc, ← Nat.mul_assoc (a / 2) (2 ^ i),
                Nat.mul_comm (a / 2) (2 ^ i), Nat.mul_assoc (2 ^ i), ← Nat.mul_assoc]
      _ = a * (h % 2 ^ i) + 2 ^ (i + 1) * ((a / 2) * (h / 2 ^ i)) := by rw [← hpow]
  rw [hmul_eq]
  have hrearr :
      a * (h % 2 ^ i) + 2 ^ (i + 1) * ((a / 2) * (h / 2 ^ i)) + c =
      (a * (h % 2 ^ i) + c) + 2 ^ (i + 1) * ((a / 2) * (h / 2 ^ i)) := by omega
  rw [hrearr, Nat.add_mul_mod_self_left]

theorem bit_g {k a c h i : Nat} (hi : i < k) :
    bit (g k a c h) i = bit (a * h + c) i ^^^ bit h i := by
  unfold g
  rw [bit_xor, bit_mod_two_pow_of_lt hi]

theorem recuperarG_eq_mod {k a c h : Nat} (ha : a % 2 = 0) :
    ∀ m, m ≤ k → recuperarG a c (g k a c h) m = h % 2 ^ m
  | 0, _ => by simp [recuperarG_zero, Nat.mod_one]
  | i + 1, hm => by
    rw [recuperarG_succ]
    have ih := recuperarG_eq_mod (k := k) (c := c) (h := h) ha i (by omega)
    rw [ih, bit_g (k := k) (i := i) (by omega), bit_affine_par_mod_eq ha, xor_cancel_left_nat, ← mod_two_pow_succ]

theorem recuperarG_mod_le (a c y : Nat) :
    ∀ m j, j ≤ m → recuperarG a c y m % 2 ^ j = recuperarG a c y j
  | 0, j, hj => by
    have : j = 0 := by omega
    subst this
    simp [recuperarG_zero]
  | m + 1, j, hj => by
    rcases Decidable.em (j = m + 1) with hjm | hjm
    · subst hjm
      exact Nat.mod_eq_of_lt (recuperarG_lt a c y (m + 1))
    · have hjle : j ≤ m := by omega
      have hdiv : 2 ^ j ∣ 2 ^ m := Nat.pow_dvd_pow 2 hjle
      rcases hdiv with ⟨q, hq⟩
      have hstep : recuperarG a c y (m + 1) % 2 ^ j = recuperarG a c y m % 2 ^ j := by
        rw [recuperarG_succ, hq, Nat.mul_assoc, Nat.add_mul_mod_self_left]
      rw [hstep]
      exact recuperarG_mod_le a c y m j hjle

theorem bit_recuperarG (a c y : Nat) {m i : Nat} (hi : i < m) :
    bit (recuperarG a c y m) i =
    bit y i ^^^ bit (a * (recuperarG a c y m % 2 ^ i) + c) i := by
  have hmod_i1 : recuperarG a c y m % 2 ^ (i + 1) = recuperarG a c y (i + 1) :=
    recuperarG_mod_le a c y m (i + 1) (by omega)
  have hmod_i : recuperarG a c y m % 2 ^ i = recuperarG a c y i :=
    recuperarG_mod_le a c y m i (by omega)
  rw [hmod_i, ← bit_mod_two_pow_of_lt (k := i + 1) (by omega), hmod_i1, recuperarG_succ]
  exact add_mul_pow_bit_self (recuperarG_lt a c y i) (xor_bit_lt_two (bit_lt_two _ _) (bit_lt_two _ _))

/-- Control H2a (parte 1): para todo `k ≥ 1`, todo `a` par y todo `c`, el paso original `g_{a,c}`
es biyectivo por sí solo, con inversa explícita `deshacerG`. -/
theorem g_biyectiva_par {k a c : Nat} (ha : a % 2 = 0) :
    (∀ h, h < 2 ^ k → deshacerG k a c (g k a c h) = h) ∧
    (∀ y, y < 2 ^ k → g k a c (deshacerG k a c y) = y) := by
  constructor
  · intro h hh
    unfold deshacerG
    rw [recuperarG_eq_mod ha k (Nat.le_refl k), Nat.mod_eq_of_lt hh]
  · intro y hy
    let h := deshacerG k a c y
    have hh : h < 2 ^ k := recuperarG_lt a c y k
    apply eq_of_lt_pow_of_bits (g_lt hh) hy
    intro i hi
    rw [bit_g hi]
    have hb : bit h i = bit y i ^^^ bit (a * (h % 2 ^ i) + c) i := bit_recuperarG a c y hi
    rw [hb, bit_affine_par_mod_eq ha, Nat.xor_comm (bit y i), ← Nat.xor_assoc, Nat.xor_self, Nat.zero_xor]

/-- Control H2a (parte 2 — fallo de paridad): para todo `k ≥ 1` y todo `a` impar, el bit 0 de
`g k a c h` es siempre `c % 2` y además `g k a c 0 = g k a c (2^(k - 1))` (colisión universal). -/
theorem g_paridad_constante_impar {k a c h : Nat} (hk : 1 ≤ k) (ha : a % 2 = 1) :
    bit (g k a c h) 0 = c % 2 := by
  rw [bit_g (by omega)]
  have h1 : bit (a * h + c) 0 = (a * h + c) % 2 := by simp [bit]
  have h2 : bit h 0 = h % 2 := by simp [bit]
  rw [h1, h2]
  have h3 : (a * h + c) % 2 = (h % 2 + c % 2) % 2 := by
    rw [Nat.add_mod, Nat.mul_mod, ha, Nat.one_mul, Nat.mod_mod]
  rw [h3]
  have hh : h % 2 = 0 ∨ h % 2 = 1 := by omega
  have hc : c % 2 = 0 ∨ c % 2 = 1 := by omega
  rcases hh with h_eq | h_eq <;> rcases hc with c_eq | c_eq <;> rw [h_eq, c_eq] <;> decide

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

theorem g_colision_impar {k a c : Nat} (hk : 1 ≤ k) (ha : a % 2 = 1) :
    0 < 2 ^ k ∧ 2 ^ (k - 1) < 2 ^ k ∧ 0 ≠ 2 ^ (k - 1) ∧ g k a c 0 = g k a c (2 ^ (k - 1)) := by
  have hlt : 2 ^ (k - 1) < 2 ^ k := pow2_pred_lt hk
  have hne : 0 ≠ 2 ^ (k - 1) := Nat.ne_of_lt (pow2_pos (k - 1))
  refine ⟨pow2_pos k, hlt, hne, ?_⟩
  unfold g
  simp only [Nat.mul_zero, Nat.zero_add, Nat.xor_zero]
  have ha_eq : a = 2 * (a / 2) + 1 := by omega
  have hpow : 2 ^ k = 2 * 2 ^ (k - 1) := pow2_eq_two_mul hk
  have hmul : a * 2 ^ (k - 1) + c = (c + 2 ^ (k - 1)) + 2 ^ k * (a / 2) := by
    have h1 : 2 * (a / 2) * 2 ^ (k - 1) = 2 * 2 ^ (k - 1) * (a / 2) := by
      rw [Nat.mul_assoc, Nat.mul_comm (a / 2) (2 ^ (k - 1)), ← Nat.mul_assoc]
    calc
      a * 2 ^ (k - 1) + c = (2 * (a / 2) + 1) * 2 ^ (k - 1) + c := by rw [← ha_eq]
      _ = 2 * (a / 2) * 2 ^ (k - 1) + 2 ^ (k - 1) + c := by rw [Nat.add_mul, Nat.one_mul]
      _ = 2 ^ k * (a / 2) + 2 ^ (k - 1) + c := by rw [h1, ← hpow]
      _ = (c + 2 ^ (k - 1)) + 2 ^ k * (a / 2) := by omega
  rw [hmul, Nat.add_mul_mod_self_left, add_top_bit_mod_eq_xor hk, xor_cancel_right_nat]

/-- Control H2b (parte 1): para `k = 1` y todo `a` par, `F k a c` colisiona en `0` y `1`. -/
theorem F_par_k1_colision {a c : Nat} (ha : a % 2 = 0) :
    F 1 a c 0 = F 1 a c 1 := by
  unfold F
  have h1 : (a + c) % 2 = c % 2 := by
    rw [Nat.add_mod, ha, Nat.zero_add, Nat.mod_mod]
  simp [h1]

/-- Control H2b (parte 2): para `a = 0` y todo `k ≥ 1`, `F k 0 c` colisiona en `0` y `1`. -/
theorem F_a0_colision {k c : Nat} (hk : 1 ≤ k) :
    0 < 2 ^ k ∧ 1 < 2 ^ k ∧ F k 0 c 0 = F k 0 c 1 := by
  refine ⟨pow2_pos k, ?_, ?_⟩
  · have : 2 ^ 1 ≤ 2 ^ k := Nat.pow_le_pow_right (by decide : 0 < 2) hk
    omega
  · unfold F
    simp

/-- Control H2b (parte 3): para `a = 2, c = 0, k = 2`, `F` con `a` par SÍ es biyectivo por sí solo. -/
theorem F_2_0_k2_biyectiva :
    (∀ h1 h2 : Fin 4, F 2 2 0 h1.val = F 2 2 0 h2.val → h1 = h2) ∧
    (∀ y : Fin 4, ∃ h : Fin 4, F 2 2 0 h.val = y.val) := by
  decide

/-- Control H2b (parte 4): para `a = 2, c = 0, k = 3`, `F` con `a` par vuelve a colisionar. -/
theorem F_2_0_k3_colision :
    0 < 2 ^ 3 ∧ 5 < 2 ^ 3 ∧ (0 : Nat) ≠ 5 ∧ F 3 2 0 0 = F 3 2 0 5 ∧
    1 < 2 ^ 3 ∧ 4 < 2 ^ 3 ∧ (1 : Nat) ≠ 4 ∧ F 3 2 0 1 = F 3 2 0 4 := by
  decide

/-- Control H2c: `Phi` sigue siendo biyectiva con `a` par (por ejemplo para cualquier `a % 2 = 0`). -/
theorem Phi_biyectiva_par {k a c : Nat} (hk : 2 ≤ k) (_ha : a % 2 = 0) :
    (∀ h b, h < 2 ^ k → b < 2 → deshacerPhi k a c (Phi k a c h b) = (h, b)) ∧
    (∀ y' s, y' < 2 ^ k → s < 2 → ∃ h b, h < 2 ^ k ∧ b < 2 ∧ Phi k a c h b = (y', s)) :=
  ⟨fun _ _ hh hb => deshacerPhi_Phi (by omega) hh hb,
   fun _ _ hy' hs => Phi_sobreyectiva hk hy' hs⟩

/-! ## 6. Parte (b): Biyección exacta sin bit auxiliar para `F_{3,1}` (y familia `a = 2c + 1`) -/

/-- Lema de unicidad con misma paridad (válido para todo `a, c` y `k ≥ 1`):
si dos entradas tienen igual prefijo `F k a c h % 2^(k - 1)` e igual paridad `h % 2`, son iguales. -/
theorem F_unico_misma_paridad {k a c h1 h2 : Nat} (hk : 1 ≤ k)
    (hh1 : h1 < 2 ^ k) (hh2 : h2 < 2 ^ k)
    (hmod : F k a c h1 % 2 ^ (k - 1) = F k a c h2 % 2 ^ (k - 1))
    (hpar : h1 % 2 = h2 % 2) : h1 = h2 := by
  have hk' : (k - 1) + 1 = k := by omega
  have hr1 : recuperarPrefijo a c (F k a c h1) (h1 % 2) (k - 1) = h1 := by
    have h := recuperarPrefijo_eq_mod (k := k) (a := a) (c := c) (h := h1)
      (y' := F k a c h1) (k - 1) (by omega) (fun _ _ => rfl)
    rwa [hk', Nat.mod_eq_of_lt hh1] at h
  have hr2 : recuperarPrefijo a c (F k a c h2) (h2 % 2) (k - 1) = h2 := by
    have h := recuperarPrefijo_eq_mod (k := k) (a := a) (c := c) (h := h2)
      (y' := F k a c h2) (k - 1) (by omega) (fun _ _ => rfl)
    rwa [hk', Nat.mod_eq_of_lt hh2] at h
  have hcongr :
      recuperarPrefijo a c (F k a c h1) (h1 % 2) (k - 1) =
      recuperarPrefijo a c (F k a c h2) (h2 % 2) (k - 1) := by
    rw [hpar]
    exact recuperarPrefijo_congr a c (F k a c h1) (F k a c h2) (h2 % 2) (k - 1)
      (fun i hi => bit_eq_of_mod_eq hi hmod)
  rw [← hr1, ← hr2]
  exact hcongr

/-- Propiedades básicas del complemento bit a bit `comp k h = (2^k - 1) - h`. -/
theorem comp_lt {k h : Nat} : comp k h < 2 ^ k := by
  unfold comp
  have : 1 ≤ 2 ^ k := pow2_pos k
  omega

theorem comp_involutive {k h : Nat} (hh : h < 2 ^ k) : comp k (comp k h) = h := by
  unfold comp
  omega

theorem comp_mod_two {k h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    comp k h % 2 = 1 - h % 2 := by
  unfold comp
  have hpow : 2 ^ k = 2 * 2 ^ (k - 1) := pow2_eq_two_mul hk
  omega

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

theorem comp_shiftRight {k h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    comp k h >>> 1 = (h >>> 1) ^^^ (2 ^ (k - 1) - 1) := by
  rw [Nat.shiftRight_eq_div_pow, Nat.shiftRight_eq_div_pow, Nat.pow_one]
  unfold comp
  have hpow : 2 ^ k = 2 * 2 ^ (k - 1) := pow2_eq_two_mul hk
  have hdiv : ((2 ^ k - 1) - h) / 2 = (2 ^ (k - 1) - 1) - h / 2 := by omega
  rw [hdiv]
  have hlt : h / 2 < 2 ^ (k - 1) := by omega
  exact comp_eq_xor_mask hlt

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

/-- Identidad estructural clave para toda la familia `a = 2 * c + 1` (en particular `F_{3,1}` con `c = 1`):
`F k (2*c + 1) c (comp k h) = F k (2*c + 1) c h ^^^ 2^(k - 1)`. -/
theorem F_familia_comp {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    F k (2 * c + 1) c (comp k h) = F k (2 * c + 1) c h ^^^ 2 ^ (k - 1) := by
  unfold F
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

theorem F_familia_comp_mod {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    F k (2 * c + 1) c (comp k h) % 2 ^ (k - 1) = F k (2 * c + 1) c h % 2 ^ (k - 1) := by
  rw [F_familia_comp hk hh]
  apply eq_mod_of_bits_lt
  intro i hi
  rw [bit_xor, bit_pow2_lt hi, Nat.xor_zero]

theorem bit_F_familia_comp_top {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    bit (F k (2 * c + 1) c (comp k h)) (k - 1) = bit (F k (2 * c + 1) c h) (k - 1) ^^^ 1 := by
  rw [F_familia_comp hk hh, bit_xor, bit_pow2_self]

/-- Inyectividad de toda la familia `F_{2c+1, c}` para todo `k ≥ 1` y todo `c`. -/
theorem F_familia_inyectiva {k c h1 h2 : Nat} (hk : 1 ≤ k)
    (hh1 : h1 < 2 ^ k) (hh2 : h2 < 2 ^ k)
    (heq : F k (2 * c + 1) c h1 = F k (2 * c + 1) c h2) : h1 = h2 := by
  rcases Decidable.em (h1 % 2 = h2 % 2) with hpar | hpar
  · exact F_unico_misma_paridad hk hh1 hh2 (congrArg (· % 2 ^ (k - 1)) heq) hpar
  · have hpar_comp : comp k h1 % 2 = h2 % 2 := by
      rw [comp_mod_two hk hh1]
      omega
    have hmod_comp :
        F k (2 * c + 1) c (comp k h1) % 2 ^ (k - 1) = F k (2 * c + 1) c h2 % 2 ^ (k - 1) := by
      rw [F_familia_comp_mod hk hh1, heq]
    have hcomp_eq : comp k h1 = h2 :=
      F_unico_misma_paridad hk comp_lt hh2 hmod_comp hpar_comp
    have htop := congrArg (fun x => bit x (k - 1)) heq
    rw [← hcomp_eq, bit_F_familia_comp_top hk hh1] at htop
    have hb : bit (F k (2 * c + 1) c h1) (k - 1) = 0 ∨ bit (F k (2 * c + 1) c h1) (k - 1) = 1 := by
      have := bit_lt_two (F k (2 * c + 1) c h1) (k - 1); omega
    rcases hb with hb_eq | hb_eq <;> rw [hb_eq] at htop <;> exact absurd htop (by decide)

/-- Inversa explícita constructiva para toda la familia `F_{2c+1, c}` sin bit auxiliar. -/
def deshacerFFamilia (k c y : Nat) : Nat :=
  let h0 := recuperarPrefijo (2 * c + 1) c y 0 (k - 1)
  if bit (F k (2 * c + 1) c h0) (k - 1) = bit y (k - 1) then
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

theorem F_familia_deshacer {k c y : Nat} (hk : 1 ≤ k) (hy : y < 2 ^ k) :
    F k (2 * c + 1) c (deshacerFFamilia k c y) = y := by
  unfold deshacerFFamilia
  dsimp only
  let h0 := recuperarPrefijo (2 * c + 1) c y 0 (k - 1)
  have hh0 : h0 < 2 ^ k := by
    have hlt := recuperarPrefijo_lt (2 * c + 1) c y 0 (k - 1)
    have hk' : (k - 1) + 1 = k := by omega
    rwa [hk'] at hlt
  have hlow : F k (2 * c + 1) c h0 % 2 ^ (k - 1) = y % 2 ^ (k - 1) := by
    apply eq_mod_of_bits_lt
    intro i hi
    rw [bit_F (by omega)]
    have hrec_bit : bit h0 (i + 1) = bit y i ^^^ bit ((2 * c + 1) * (h0 % 2 ^ (i + 1)) + c) i :=
      bit_recuperarPrefijo_succ (2 * c + 1) c y 0 hi
    rw [hrec_bit, bit_affine_mod_eq, Nat.xor_comm (bit y i), ← Nat.xor_assoc, Nat.xor_self, Nat.zero_xor]
  change F k (2 * c + 1) c
      (if bit (F k (2 * c + 1) c h0) (k - 1) = bit y (k - 1) then h0 else comp k h0) = y
  split
  · rename_i htop
    exact eq_of_mod_and_top_bit hk (F_lt hh0) hy hlow htop
  · rename_i hne
    apply eq_of_mod_and_top_bit hk (F_lt comp_lt) hy
    · rw [F_familia_comp_mod hk hh0, hlow]
    · rw [bit_F_familia_comp_top hk hh0]
      have hb1 : bit (F k (2 * c + 1) c h0) (k - 1) < 2 := bit_lt_two _ _
      have hb2 : bit y (k - 1) < 2 := bit_lt_two _ _
      have hcases1 : bit (F k (2 * c + 1) c h0) (k - 1) = 0 ∨ bit (F k (2 * c + 1) c h0) (k - 1) = 1 := by omega
      have hcases2 : bit y (k - 1) = 0 ∨ bit y (k - 1) = 1 := by omega
      rcases hcases1 with h1 | h1 <;> rcases hcases2 with h2 | h2
      · exact absurd (h1.trans h2.symm) hne
      · rw [h1, h2]; decide
      · rw [h1, h2]; decide
      · exact absurd (h1.trans h2.symm) hne

theorem deshacerFFamilia_F {k c h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    deshacerFFamilia k c (F k (2 * c + 1) c h) = h := by
  apply F_familia_inyectiva hk (deshacerFFamilia_lt hk) hh
  exact F_familia_deshacer hk (F_lt hh)

/-- Inversa explícita constructiva de `F_{3,1}` sin bit auxiliar. -/
def deshacerF31 (k y : Nat) : Nat := deshacerFFamilia k 1 y

/-- Simetría de complemento de `F_{3,1}`: `F31 k ((2^k - 1) - h) = F31 k h ⊕ 2^(k - 1)`. -/
theorem F31_comp {k h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    F31 k (comp k h) = F31 k h ^^^ 2 ^ (k - 1) :=
  F_familia_comp (c := 1) hk hh

/-- Inyectividad exacta de `F_{3,1}` sobre `{0, ..., 2^k - 1}` para todo `k ≥ 1`. -/
theorem F31_inyectiva {k h1 h2 : Nat} (hk : 1 ≤ k)
    (hh1 : h1 < 2 ^ k) (hh2 : h2 < 2 ^ k)
    (heq : F31 k h1 = F31 k h2) : h1 = h2 :=
  F_familia_inyectiva (c := 1) hk hh1 hh2 heq

/-- Sobreyectividad exacta de `F_{3,1}` sobre `{0, ..., 2^k - 1}` para todo `k ≥ 1`. -/
theorem F31_sobreyectiva {k y : Nat} (hk : 1 ≤ k) (hy : y < 2 ^ k) :
    ∃ h, h < 2 ^ k ∧ F31 k h = y :=
  ⟨deshacerF31 k y, deshacerFFamilia_lt hk, F_familia_deshacer (c := 1) hk hy⟩

/-- Ida y vuelta exacta de `F_{3,1}` y `deshacerF31` para todo `k ≥ 1`. -/
theorem deshacerF31_F31 {k h : Nat} (hk : 1 ≤ k) (hh : h < 2 ^ k) :
    deshacerF31 k (F31 k h) = h :=
  deshacerFFamilia_F (c := 1) hk hh

theorem F31_deshacerF31 {k y : Nat} (hk : 1 ≤ k) (hy : y < 2 ^ k) :
    F31 k (deshacerF31 k y) = y :=
  F_familia_deshacer (c := 1) hk hy

/-- Biyectividad completa de `F_{3,1}` sin bit auxiliar para todo `k ≥ 1`. -/
theorem F31_biyectiva {k : Nat} (hk : 1 ≤ k) :
    (∀ h, h < 2 ^ k → F31 k h < 2 ^ k) ∧
    (∀ h1 h2, h1 < 2 ^ k → h2 < 2 ^ k → F31 k h1 = F31 k h2 → h1 = h2) ∧
    (∀ y, y < 2 ^ k → ∃ h, h < 2 ^ k ∧ F31 k h = y) ∧
    (∀ h, h < 2 ^ k → deshacerF31 k (F31 k h) = h) :=
  ⟨fun _ hh => F_lt hh,
   fun _ _ hh1 hh2 heq => F31_inyectiva hk hh1 hh2 heq,
   fun _ hy => F31_sobreyectiva hk hy,
   fun _ hh => deshacerF31_F31 hk hh⟩

/-! ## 7. Contraejemplo formal: `F_{5,0}` en `k = 3` colisiona y requiere bit auxiliar -/

theorem F_5_0_k3_colision_0_7 :
    0 < 2 ^ 3 ∧ 7 < 2 ^ 3 ∧ (0 : Nat) ≠ 7 ∧ F 3 5 0 0 = F 3 5 0 7 := by
  decide

theorem F_5_0_k3_colision_3_4 :
    3 < 2 ^ 3 ∧ 4 < 2 ^ 3 ∧ (3 : Nat) ≠ 4 ∧ F 3 5 0 3 = F 3 5 0 4 := by
  decide

/-- Demostración formal de que `F_{5,0}` en `k = 3` NO es inyectiva. -/
theorem F_5_0_k3_no_inyectiva :
    ¬ (∀ h1 h2, h1 < 2 ^ 3 → h2 < 2 ^ 3 → F 3 5 0 h1 = F 3 5 0 h2 → h1 = h2) := by
  intro hinj
  have h := F_5_0_k3_colision_0_7
  exact h.2.2.1 (hinj 0 7 h.1 h.2.1 h.2.2.2)

/-- Mientras `F_{5,0}` colisiona en `k = 3`, `Phi_{5,0}` separa los pares colisionantes
gracias al bit auxiliar `h mod 2`. -/
theorem Phi_5_0_k3_separa :
    Phi 3 5 0 0 0 ≠ Phi 3 5 0 7 0 ∧ Phi 3 5 0 3 0 ≠ Phi 3 5 0 4 0 := by
  decide

/-! ## 8. Envolturas tipadas sobre conjuntos finitos `Fin (2 ^ k) × Fin 2` y `Fin (2 ^ k)` -/

/-- Versión tipada de `Phi` como función `Fin (2 ^ k) × Fin 2 → Fin (2 ^ k) × Fin 2` (para `k ≥ 1`). -/
def PhiFin {k : Nat} (hk : 1 ≤ k) (a c : Nat) (p : Fin (2 ^ k) × Fin 2) : Fin (2 ^ k) × Fin 2 :=
  let r := Phi k a c p.1.val p.2.val
  let hmem := Phi_mem hk p.1.isLt p.2.isLt
  (⟨r.1, hmem.1⟩, ⟨r.2, hmem.2⟩)

/-- Inversa tipada `deshacerPhiFin : Fin (2 ^ k) × Fin 2 → Fin (2 ^ k) × Fin 2`. -/
def deshacerPhiFin {k : Nat} (hk : 1 ≤ k) (a c : Nat) (q : Fin (2 ^ k) × Fin 2) : Fin (2 ^ k) × Fin 2 :=
  let r := deshacerPhi k a c (q.1.val, q.2.val)
  let hmem := deshacerPhi_mem hk (q.1.val, q.2.val)
  (⟨r.1, hmem.1⟩, ⟨r.2, hmem.2⟩)

theorem deshacerPhiFin_PhiFin {k : Nat} (hk : 1 ≤ k) (a c : Nat) (p : Fin (2 ^ k) × Fin 2) :
    deshacerPhiFin hk a c (PhiFin hk a c p) = p := by
  rcases p with ⟨⟨h, hh⟩, ⟨b, hb⟩⟩
  unfold deshacerPhiFin PhiFin
  dsimp only
  have hinv := deshacerPhi_Phi (k := k) (a := a) (c := c) hk hh hb
  have h1 : (deshacerPhi k a c (Phi k a c h b)).1 = h := congrArg Prod.fst hinv
  have h2 : (deshacerPhi k a c (Phi k a c h b)).2 = b := congrArg Prod.snd hinv
  exact Prod.ext (Fin.ext h1) (Fin.ext h2)

theorem PhiFin_deshacerPhiFin {k : Nat} (hk : 1 ≤ k) (a c : Nat) (q : Fin (2 ^ k) × Fin 2) :
    PhiFin hk a c (deshacerPhiFin hk a c q) = q := by
  rcases q with ⟨⟨y', hy'⟩, ⟨s, hs⟩⟩
  unfold PhiFin deshacerPhiFin
  dsimp only
  have hinv := Phi_deshacerPhi (k := k) (a := a) (c := c) hk hy' hs
  have h1 : (Phi k a c (deshacerPhi k a c (y', s)).1 (deshacerPhi k a c (y', s)).2).1 = y' :=
    congrArg Prod.fst hinv
  have h2 : (Phi k a c (deshacerPhi k a c (y', s)).1 (deshacerPhi k a c (y', s)).2).2 = s :=
    congrArg Prod.snd hinv
  exact Prod.ext (Fin.ext h1) (Fin.ext h2)

/-- Biyectividad tipada de `PhiFin` sobre `Fin (2 ^ k) × Fin 2` para todo `k ≥ 2`, todo `a` y todo `c`. -/
theorem PhiFin_biyectiva {k : Nat} (hk : 2 ≤ k) (a c : Nat) :
    (∀ p1 p2, PhiFin (by omega : 1 ≤ k) a c p1 = PhiFin (by omega : 1 ≤ k) a c p2 → p1 = p2) ∧
    (∀ q, ∃ p, PhiFin (by omega : 1 ≤ k) a c p = q) := by
  constructor
  · intro p1 p2 heq
    have h := congrArg (deshacerPhiFin (by omega : 1 ≤ k) a c) heq
    rwa [deshacerPhiFin_PhiFin, deshacerPhiFin_PhiFin] at h
  · intro q
    exact ⟨deshacerPhiFin (by omega : 1 ≤ k) a c q, PhiFin_deshacerPhiFin (by omega : 1 ≤ k) a c q⟩

/-- Versión tipada de `F_{3,1}` como función `Fin (2 ^ k) → Fin (2 ^ k)`. -/
def F31Fin {k : Nat} (h : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨F31 k h.val, F_lt h.isLt⟩

/-- Inversa tipada `deshacerF31Fin : Fin (2 ^ k) → Fin (2 ^ k)` (para `k ≥ 1`). -/
def deshacerF31Fin {k : Nat} (hk : 1 ≤ k) (y : Fin (2 ^ k)) : Fin (2 ^ k) :=
  ⟨deshacerF31 k y.val, deshacerFFamilia_lt hk⟩

theorem deshacerF31Fin_F31Fin {k : Nat} (hk : 1 ≤ k) (h : Fin (2 ^ k)) :
    deshacerF31Fin hk (F31Fin h) = h :=
  Fin.ext (deshacerF31_F31 hk h.isLt)

theorem F31Fin_deshacerF31Fin {k : Nat} (hk : 1 ≤ k) (y : Fin (2 ^ k)) :
    F31Fin (deshacerF31Fin hk y) = y :=
  Fin.ext (F31_deshacerF31 hk y.isLt)

/-- Biyectividad tipada de `F31Fin` sobre `Fin (2 ^ k)` para todo `k ≥ 1`. -/
theorem F31Fin_biyectiva {k : Nat} (hk : 1 ≤ k) :
    (∀ h1 h2 : Fin (2 ^ k), F31Fin h1 = F31Fin h2 → h1 = h2) ∧
    (∀ y : Fin (2 ^ k), ∃ h : Fin (2 ^ k), F31Fin h = y) := by
  constructor
  · intro h1 h2 heq
    have h := congrArg (deshacerF31Fin hk) heq
    rwa [deshacerF31Fin_F31Fin, deshacerF31Fin_F31Fin] at h
  · intro y
    exact ⟨deshacerF31Fin hk y, F31Fin_deshacerF31Fin hk y⟩

/-! ## 9. Auditoría obligatoria de axiomas (`#print axioms`) -/

#print axioms deshacerPhi_Phi
#print axioms Phi_deshacerPhi
#print axioms Phi_inyectiva
#print axioms Phi_sobreyectiva
#print axioms Phi_biyectiva_impar
#print axioms deshacerPhiFin_PhiFin
#print axioms PhiFin_deshacerPhiFin
#print axioms PhiFin_biyectiva
#print axioms deshacerPhiInt_PhiInt
#print axioms PhiInt_biyectiva
#print axioms g_biyectiva_par
#print axioms g_paridad_constante_impar
#print axioms g_colision_impar
#print axioms F_par_k1_colision
#print axioms F_a0_colision
#print axioms F_2_0_k2_biyectiva
#print axioms F_2_0_k3_colision
#print axioms Phi_biyectiva_par
#print axioms F_familia_comp
#print axioms F_familia_inyectiva
#print axioms deshacerFFamilia_F
#print axioms F_familia_deshacer
#print axioms F31_comp
#print axioms F31_inyectiva
#print axioms F31_sobreyectiva
#print axioms deshacerF31_F31
#print axioms F31_deshacerF31
#print axioms F31_biyectiva
#print axioms deshacerF31Fin_F31Fin
#print axioms F31Fin_deshacerF31Fin
#print axioms F31Fin_biyectiva
#print axioms F_5_0_k3_colision_0_7
#print axioms F_5_0_k3_colision_3_4
#print axioms F_5_0_k3_no_inyectiva
#print axioms Phi_5_0_k3_separa

end ReversibleAffineXor
