/-
  Embudo, gemelos y ficha.
  No cambies ninguna definición ni ningún enunciado.
  Demostraciones completas con un lema auxiliar de conteo.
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
      -- Quitamos la primera entrada y su salida; cerramos el hueco en las salidas.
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
  -- Cada pareja de salida y ficha ocupa una casilla de un total de t * n.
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

/-- Control 1 (para que T1 no sea vacío): una función reversible sí se deshace. -/
theorem control_reversible : ∃ R : Fin 4 → Fin 4, Deshace (fun x : Fin 4 => x) R := by
  exact ⟨fun x => x, fun _ => rfl⟩

/-- Control 2 (para que T4 no sea vacío): con ficha suficiente sí se recupera la entrada. -/
theorem control_ficha :
    ∃ (L : Fin 4 → Fin 2) (ficha : Fin 4 → Fin 2) (R : Fin 2 → Fin 2 → Fin 4),
      ∀ x, R (L x) (ficha x) = x := by
  -- La salida guarda el resto al dividir por dos y la ficha guarda el cociente.
  let L : Fin 4 → Fin 2 := fun x => ⟨x.val % 2, by omega⟩
  let ficha : Fin 4 → Fin 2 := fun x => ⟨x.val / 2, by omega⟩
  let R : Fin 2 → Fin 2 → Fin 4 := fun s f =>
    ⟨f.val * 2 + s.val, by have := f.isLt; have := s.isLt; omega⟩
  refine ⟨L, ficha, R, ?_⟩
  intro x
  apply Fin.ext
  dsimp [L, ficha, R]
  omega

#print axioms gemelos_impiden_deshacer
#print axioms pasos_reversibles_no_quitan_gemelos
#print axioms mas_entradas_que_salidas
#print axioms ficha_minima
#print axioms ficha_minima_en_bits
#print axioms control_reversible
#print axioms control_ficha
