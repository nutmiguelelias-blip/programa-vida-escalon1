/-
  Embudo, gemelos y ficha.
  No cambies ninguna definición ni ningún enunciado.
  Solo reemplaza cada `sorry` por una demostración (puedes añadir lemas auxiliares).
-/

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
  apply h.1
  calc
    x = R (L x) := (hR x).symm
    _ = R (L y) := congrArg R h.2
    _ = y := hR y

/-- T2. Poner un paso reversible antes de `L` y cualquier paso después no quita los gemelos. -/
theorem pasos_reversibles_no_quitan_gemelos {α β γ δ : Type}
    (L : α → β) (antes : δ → α) (antesInv : α → δ) (despues : β → γ)
    (hAntes : ∀ a, antes (antesInv a) = a)
    (x y : α) (h : Gemelos L x y) :
    Gemelos (fun d => despues (L (antes d))) (antesInv x) (antesInv y) := by
  refine ⟨?_, ?_⟩
  · intro heq
    apply h.1
    calc
      x = antes (antesInv x) := (hAntes x).symm
      _ = antes (antesInv y) := congrArg antes heq
      _ = y := hAntes y
  · dsimp
    rw [hAntes x, hAntes y, h.2]

private theorem busca_en_prefijo {m n : Nat} (L : Fin m → Fin n) (v : Fin n) :
    ∀ (k : Nat), k ≤ m →
      (∃ i : Fin m, i.val < k ∧ L i = v) ∨ (∀ i : Fin m, i.val < k → L i ≠ v)
  | 0, _ => Or.inr (fun i hi => absurd hi (Nat.not_lt_zero i.val))
  | k + 1, hk =>
    match busca_en_prefijo L v k (Nat.le_of_succ_le hk) with
    | Or.inl ⟨i, hi, hLi⟩ => Or.inl ⟨i, Nat.lt_succ_of_lt hi, hLi⟩
    | Or.inr hall =>
      let elem : Fin m := ⟨k, hk⟩
      if heq : L elem = v then
        Or.inl ⟨elem, Nat.lt_succ_self k, heq⟩
      else
        Or.inr fun i hi => by
          cases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ hi) with
          | inl hkeq =>
            have hfeq : i = elem := Fin.ext hkeq
            rw [hfeq]
            exact heq
          | inr hlt => exact hall i hlt

private def quitar_valor {n : Nat} (v y : Fin (n + 1)) (hy : y ≠ v) : Fin n :=
  if hlt : y.val < v.val then
    ⟨y.val, Nat.lt_of_lt_of_le hlt (Nat.le_of_lt_succ v.isLt)⟩
  else
    ⟨y.val - 1, by
      have hvlt : v.val < y.val := by
        cases Nat.lt_or_ge y.val v.val with
        | inl h => exact absurd h hlt
        | inr hge =>
          cases Nat.eq_or_lt_of_le hge with
          | inl heq => exact absurd (Fin.ext heq.symm) hy
          | inr hgt => exact hgt
      have hpos : 0 < y.val := Nat.lt_of_le_of_lt (Nat.zero_le v.val) hvlt
      have hlt' : y.val < 1 + n := Nat.add_comm n 1 ▸ y.isLt
      exact Nat.sub_lt_left_of_lt_add hpos hlt'⟩

private theorem quitar_valor_inj {n : Nat} (v y1 y2 : Fin (n + 1))
    (hy1 : y1 ≠ v) (hy2 : y2 ≠ v)
    (heq : quitar_valor v y1 hy1 = quitar_valor v y2 hy2) : y1 = y2 := by
  have hval : (quitar_valor v y1 hy1).val = (quitar_valor v y2 hy2).val :=
    congrArg Fin.val heq
  unfold quitar_valor at hval
  split at hval
  · rename_i h1
    split at hval
    · rename_i h2
      exact Fin.ext hval
    · rename_i h2
      have hvlt2 : v.val < y2.val := by
        cases Nat.eq_or_lt_of_le (Nat.le_of_not_lt h2) with
        | inl h => exact absurd (Fin.ext h.symm) hy2
        | inr h => exact h
      have hle : v.val ≤ y2.val - 1 := Nat.le_sub_one_of_lt hvlt2
      have : y1.val < y2.val - 1 := Nat.lt_of_lt_of_le h1 hle
      exact absurd hval (Nat.ne_of_lt this)
  · rename_i h1
    have hvlt1 : v.val < y1.val := by
      cases Nat.eq_or_lt_of_le (Nat.le_of_not_lt h1) with
      | inl h => exact absurd (Fin.ext h.symm) hy1
      | inr h => exact h
    split at hval
    · rename_i h2
      have hle : v.val ≤ y1.val - 1 := Nat.le_sub_one_of_lt hvlt1
      have : y2.val < y1.val - 1 := Nat.lt_of_lt_of_le h2 hle
      exact absurd hval.symm (Nat.ne_of_lt this)
    · rename_i h2
      have hvlt2 : v.val < y2.val := by
        cases Nat.eq_or_lt_of_le (Nat.le_of_not_lt h2) with
        | inl h => exact absurd (Fin.ext h.symm) hy2
        | inr h => exact h
      have h1pos : 1 ≤ y1.val := Nat.succ_le_of_lt (Nat.lt_of_le_of_lt (Nat.zero_le v.val) hvlt1)
      have h2pos : 1 ≤ y2.val := Nat.succ_le_of_lt (Nat.lt_of_le_of_lt (Nat.zero_le v.val) hvlt2)
      have hy1eq : y1.val = y1.val - 1 + 1 := (Nat.sub_add_cancel h1pos).symm
      have hy2eq : y2.val = y2.val - 1 + 1 := (Nat.sub_add_cancel h2pos).symm
      dsimp at hval
      apply Fin.ext
      rw [hy1eq, hy2eq, hval]

/-- T3. Palomar: si hay más entradas posibles que salidas posibles, existen gemelos. -/
theorem mas_entradas_que_salidas {m n : Nat} (h : n < m) (L : Fin m → Fin n) :
    ∃ x y : Fin m, Gemelos L x y := by
  induction n generalizing m with
  | zero =>
    exact Fin.elim0 (L ⟨0, h⟩)
  | succ n ih =>
    cases m with
    | zero => exact absurd h (Nat.not_lt_zero (n + 1))
    | succ m' =>
      have h' : n < m' := Nat.lt_of_succ_lt_succ h
      let ultimo : Fin (m' + 1) := ⟨m', Nat.lt_succ_self m'⟩
      let v : Fin (n + 1) := L ultimo
      cases busca_en_prefijo L v m' (Nat.le_succ m') with
      | inl hex =>
        let ⟨i, hi, hLi⟩ := hex
        refine ⟨i, ultimo, ?_, hLi⟩
        intro heq
        have hveq : i.val = m' := congrArg Fin.val heq
        exact Nat.ne_of_lt hi hveq
      | inr hall =>
        let emb : Fin m' → Fin (m' + 1) := fun j => ⟨j.val, Nat.lt_succ_of_lt j.isLt⟩
        let L' : Fin m' → Fin n := fun j => quitar_valor v (L (emb j)) (hall (emb j) j.isLt)
        let ⟨a, b, hab, hL'ab⟩ := ih h' L'
        refine ⟨emb a, emb b, ?_, ?_⟩
        · intro heq
          apply hab
          have hval : a.val = b.val := congrArg (fun z : Fin (m' + 1) => z.val) heq
          exact Fin.ext hval
        · exact quitar_valor_inj v (L (emb a)) (L (emb b))
            (hall (emb a) a.isLt) (hall (emb b) b.isLt) hL'ab

private theorem empaquetar_cota {n t q r : Nat} (hq : q < t) (hr : r < n) :
    q * n + r < t * n := by
  have h1 : q * n + r < q * n + n := Nat.add_lt_add_left hr (q * n)
  have h2 : q * n + n = (q + 1) * n := (Nat.succ_mul q n).symm
  have h3 : (q + 1) * n ≤ t * n := Nat.mul_le_mul_right n hq
  rw [h2] at h1
  exact Nat.lt_of_lt_of_le h1 h3

private theorem desempaquetar_eq {n q1 q2 r1 r2 : Nat}
    (hr1 : r1 < n) (hr2 : r2 < n) (heq : q1 * n + r1 = q2 * n + r2) :
    q1 = q2 ∧ r1 = r2 := by
  have hq : q1 = q2 := by
    cases Nat.lt_trichotomy q1 q2 with
    | inl hlt =>
      have h1 : q1 * n + r1 < q2 * n := empaquetar_cota hlt hr1
      have h2 : q1 * n + r1 < q2 * n + r2 := Nat.lt_of_lt_of_le h1 (Nat.le_add_right (q2 * n) r2)
      exact absurd heq (Nat.ne_of_lt h2)
    | inr hrest =>
      cases hrest with
      | inl h => exact h
      | inr hgt =>
        have h1 : q2 * n + r2 < q1 * n := empaquetar_cota hgt hr2
        have h2 : q2 * n + r2 < q1 * n + r1 := Nat.lt_of_lt_of_le h1 (Nat.le_add_right (q1 * n) r1)
        exact absurd heq.symm (Nat.ne_of_lt h2)
  subst hq
  exact ⟨rfl, Nat.add_left_cancel heq⟩

/-- T4. Ficha mínima: si con una ficha de `t` valores posibles siempre se recupera la entrada,
    entonces `m ≤ t * n`. -/
theorem ficha_minima {m n t : Nat} (L : Fin m → Fin n) (ficha : Fin m → Fin t)
    (R : Fin n → Fin t → Fin m) (h : ∀ x, R (L x) (ficha x) = x) : m ≤ t * n := by
  by_cases hle : m ≤ t * n
  · exact hle
  · exfalso
    have hgt : t * n < m := Nat.lt_of_not_ge hle
    let emp : Fin m → Fin (t * n) := fun x =>
      ⟨(ficha x).val * n + (L x).val, empaquetar_cota (ficha x).isLt (L x).isLt⟩
    let ⟨x, y, hxy, hemp⟩ := mas_entradas_que_salidas hgt emp
    have hval : (ficha x).val * n + (L x).val = (ficha y).val * n + (L y).val :=
      congrArg Fin.val hemp
    have ⟨hfv, hlv⟩ := desempaquetar_eq (L x).isLt (L y).isLt hval
    have hgem : Gemelos (fun z => (L z, ficha z)) x y :=
      ⟨hxy, Prod.ext (Fin.ext hlv) (Fin.ext hfv)⟩
    exact gemelos_impiden_deshacer (fun z => (L z, ficha z)) x y hgem
      ⟨fun p => R p.1 p.2, fun z => h z⟩

private theorem pow_two_pos : ∀ k : Nat, 0 < 2 ^ k
  | 0 => Nat.zero_lt_one
  | k + 1 => by
    have hk := pow_two_pos k
    have hmul : 2 ^ (k + 1) = 2 ^ k * 2 := Nat.pow_succ 2 k
    rw [hmul]
    exact Nat.mul_pos hk (Nat.zero_lt_succ 1)

private theorem pow_two_mono_le : ∀ {x y : Nat}, x ≤ y → 2 ^ x ≤ 2 ^ y
  | x, _, h => by
    induction h with
    | refl => exact Nat.le_refl _
    | @step k _ ih =>
      have hmul : 2 ^ (k + 1) = 2 ^ k * 2 := Nat.pow_succ 2 k
      rw [hmul]
      have hle : 2 ^ k ≤ 2 ^ k * 2 := Nat.le_mul_of_pos_right (2 ^ k) (Nat.zero_lt_succ 1)
      exact Nat.le_trans ih hle

private theorem pow_two_lt_of_lt {x y : Nat} (h : x < y) : 2 ^ x < 2 ^ y := by
  have h1 : 2 ^ x < 2 ^ (x + 1) := by
    have hmul : 2 ^ (x + 1) = 2 ^ x * 2 := Nat.pow_succ 2 x
    rw [hmul, Nat.mul_two]
    exact Nat.lt_add_of_pos_right (pow_two_pos x)
  exact Nat.lt_of_lt_of_le h1 (pow_two_mono_le h)

private theorem le_of_pow_two_le {x y : Nat} (h : 2 ^ x ≤ 2 ^ y) : x ≤ y := by
  cases Nat.lt_or_ge y x with
  | inl hgt => exact absurd (pow_two_lt_of_lt hgt) (Nat.not_lt_of_ge h)
  | inr hle => exact hle

/-- T5. En bits: entradas de `a` bits, salidas de `b` bits y ficha de `f` bits obligan a `a ≤ f + b`. -/
theorem ficha_minima_en_bits {a b f : Nat}
    (L : Fin (2 ^ a) → Fin (2 ^ b)) (ficha : Fin (2 ^ a) → Fin (2 ^ f))
    (R : Fin (2 ^ b) → Fin (2 ^ f) → Fin (2 ^ a))
    (h : ∀ x, R (L x) (ficha x) = x) : a ≤ f + b := by
  have h1 : 2 ^ a ≤ 2 ^ f * 2 ^ b := ficha_minima L ficha R h
  have h2 : 2 ^ a ≤ 2 ^ (f + b) := by
    rw [Nat.pow_add]
    exact h1
  exact le_of_pow_two_le h2

/-- Control 1 (para que T1 no sea vacío): una función reversible sí se deshace. -/
theorem control_reversible : ∃ R : Fin 4 → Fin 4, Deshace (fun x : Fin 4 => x) R := by
  exact ⟨fun x => x, fun _ => rfl⟩

/-- Control 2 (para que T4 no sea vacío): con ficha suficiente sí se recupera la entrada. -/
theorem control_ficha :
    ∃ (L : Fin 4 → Fin 2) (ficha : Fin 4 → Fin 2) (R : Fin 2 → Fin 2 → Fin 4),
      ∀ x, R (L x) (ficha x) = x := by
  refine ⟨fun x => ⟨x.val % 2, Nat.mod_lt x.val (Nat.zero_lt_succ 1)⟩,
          fun x => ⟨x.val / 2, Nat.div_lt_of_lt_mul x.isLt⟩,
          fun l f => ⟨2 * f.val + l.val, ?_⟩,
          fun x => ?_⟩
  · have h1 : 2 * f.val + l.val < 2 * f.val + 2 := Nat.add_lt_add_left l.isLt (2 * f.val)
    have h2 : 2 * f.val + 2 = 2 * (f.val + 1) := (Nat.mul_succ 2 f.val).symm
    have h3 : 2 * (f.val + 1) ≤ 2 * 2 := Nat.mul_le_mul_left 2 f.isLt
    rw [h2] at h1
    exact Nat.lt_of_lt_of_le h1 h3
  · apply Fin.ext
    exact Nat.div_add_mod x.val 2

#print axioms gemelos_impiden_deshacer
#print axioms pasos_reversibles_no_quitan_gemelos
#print axioms mas_entradas_que_salidas
#print axioms ficha_minima
#print axioms ficha_minima_en_bits
#print axioms control_reversible
#print axioms control_ficha
