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


/- Pruebas nuevas. Se concatenan con la copia exacta de Teoremas.lean.
   Fin m representa una colección de m alternativas posibles. -/

namespace Negativa

/-- Un decodificador con inversa por la izquierda exige tantos códigos como objetos. -/
theorem capacidad_necesaria {m t : Nat}
    (E : Fin m → Fin t) (D : Fin t → Fin m)
    (h : ∀ x, D (E x) = x) : m ≤ t := by
  apply cota_inyectiva E
  intro x y he
  calc
    x = D (E x) := (h x).symm
    _ = D (E y) := congrArg D he
    _ = y := h y

/-- También vale cuando solo se postula que cada objeto tiene alguna semilla. -/
theorem capacidad_sobreyectiva {m t : Nat} (D : Fin t → Fin m)
    (h : ∀ x, ∃ s, D s = x) : m ≤ t := by
  classical
  exact capacidad_necesaria (fun x => Classical.choose (h x)) D
    (fun x => Classical.choose_spec (h x))

/-- Número de cadenas de bytes de longitud estrictamente menor que n. -/
def semillasCortas : Nat → Nat
  | 0 => 0
  | n + 1 => semillasCortas n + 256 ^ n

theorem cuenta_exacta (n : Nat) :
    255 * semillasCortas n + 1 = 256 ^ n := by
  induction n with
  | zero => simp [semillasCortas]
  | succ n ih =>
    simp only [semillasCortas, Nat.pow_succ]
    omega

theorem faltan_semillas (n : Nat) : semillasCortas n < 256 ^ n := by
  have h := cuenta_exacta n
  omega

/-- B1: ni todas las longitudes cortas juntas bastan para cubrir todos los objetos. -/
theorem no_cobertura_corta (n : Nat)
    (D : Fin (semillasCortas n) → Fin (256 ^ n)) :
    ¬ (∀ x, ∃ s, D s = x) := by
  intro h
  have hc := capacidad_sobreyectiva D h
  have hf := faltan_semillas n
  omega

/-- B2: dos objetos distintos no son la misma salida de una semilla fija. -/
theorem semilla_fija_unica {S X : Type} (D : S → X) (s : S) (x y : X)
    (hx : D s = x) (hy : D s = y) : x = y := by
  exact hx.symm.trans hy

/-- Dos apariciones del mismo estado no pueden tener sucesores distintos. -/
theorem no_recurrencia_un_estado {S : Type} (s : Nat → S) (i j : Nat)
    (igual : s i = s j) (distinto : s (i + 1) ≠ s (j + 1)) :
    ¬ ∃ f : S → S, ∀ n, f (s n) = s (n + 1) := by
  intro ⟨f, h⟩
  apply distinto
  calc
    s (i + 1) = f (s i) := (h i).symm
    _ = f (s j) := congrArg f igual
    _ = s (j + 1) := h j

/-- B3: reformulación del obstáculo de los gemelos. -/
theorem colisiones_irrecuperables {X S : Type} (E : X → S) (x y : X)
    (h : Gemelos E x y) : ¬ ∃ D : S → X, Deshace E D := by
  exact gemelos_impiden_deshacer E x y h

/-- B4: las transformaciones indicadas no separan salidas que ya eran iguales. -/
theorem transformar_no_separa {α β γ δ : Type}
    (L : α → β) (antes : δ → α) (antesInv : α → δ) (despues : β → γ)
    (hAntes : ∀ a, antes (antesInv a) = a)
    (x y : α) (h : Gemelos L x y) :
    Gemelos (fun d => despues (L (antes d))) (antesInv x) (antesInv y) := by
  exact pasos_reversibles_no_quitan_gemelos L antes antesInv despues hAntes x y h

/-- B5: la ficha y la salida se cuentan juntas. -/
theorem bits_laterales_necesarios {a b f : Nat}
    (L : Fin (2 ^ a) → Fin (2 ^ b)) (ficha : Fin (2 ^ a) → Fin (2 ^ f))
    (D : Fin (2 ^ b) → Fin (2 ^ f) → Fin (2 ^ a))
    (h : ∀ x, D (L x) (ficha x) = x) : a ≤ f + b := by
  exact ficha_minima_en_bits L ficha D h

/-- Una transformación reversible antes y después no cambia los puntos fijos
    de la condición de reconstrucción: la pérdida debe evitarse en el código. -/
theorem reversible_es_inyectiva {X Y : Type} (T : X → Y) (I : Y → X)
    (h : ∀ x, I (T x) = x) : ∀ x y, T x = T y → x = y := by
  intro x y he
  calc
    x = I (T x) := (h x).symm
    _ = I (T y) := congrArg I he
    _ = y := h y

/-- A1: la propia cadena siempre sirve como semilla sin restricción de tamaño. -/
theorem identidad_reconstruye (x : List UInt8) :
    (fun s : List UInt8 => s) x = x := by
  rfl

theorem cada_objeto_tiene_semilla :
    ∀ x : List UInt8, ∃ s : List UInt8, (fun t : List UInt8 => t) s = x := by
  intro x
  exact ⟨x, rfl⟩

/-- A2: pertenecer a la imagen del generador es exactamente tener una semilla. -/
theorem generado_reconstruible {S X : Type} (G : S → X) (x : X)
    (h : ∃ s, G s = x) : ∃ s, G s = x := by
  exact h

/-- A3: una codificación inyectiva tiene decodificador exacto sobre su imagen.
    Este enunciado es matemático; no asegura un algoritmo eficiente. -/
theorem inyectiva_tiene_inversa {X S : Type} (E : X → S) (defecto : X)
    (hi : ∀ x y, E x = E y → x = y) : ∃ D : S → X, Deshace E D := by
  classical
  let D : S → X := fun s => if h : ∃ x, E x = s then Classical.choose h else defecto
  refine ⟨D, ?_⟩
  intro x
  dsimp [D]
  split
  · rename_i h
    exact hi _ x (Classical.choose_spec h)
  · rename_i h
    exact False.elim (h ⟨x, rfl⟩)

/-- Los intervalos de índices para longitudes sucesivas no se solapan. -/
theorem cuenta_monotona : ∀ m n : Nat, n ≤ m → semillasCortas n ≤ semillasCortas m := by
  intro m
  induction m with
  | zero =>
    intro n h
    have hn : n = 0 := by omega
    subst n
    exact Nat.le_refl _
  | succ m ih =>
    intro n h
    by_cases hn : n ≤ m
    · have hc := ih n hn
      simp only [semillasCortas]
      exact Nat.le_trans hc (Nat.le_add_right (semillasCortas m) (256 ^ m))
    · have he : n = m + 1 := by omega
      subst n
      exact Nat.le_refl _

/-- Modelo de todas las cadenas finitas de bytes, con longitud explícita. -/
def CadenaFinita := (n : Nat) × Fin (256 ^ n)

def indiceCadena (x : CadenaFinita) : Nat := semillasCortas x.1 + x.2.val

theorem indice_inyectivo : ∀ x y : CadenaFinita, indiceCadena x = indiceCadena y → x = y := by
  intro ⟨n, x⟩ ⟨m, y⟩ h
  have hx := x.isLt
  have hy := y.isLt
  have he : semillasCortas n + x.val = semillasCortas m + y.val := h
  have hnm : n = m := by
    rcases Nat.lt_trichotomy n m with hlt | heq | hgt
    · have hc := cuenta_monotona m (n + 1) (by omega)
      simp only [semillasCortas] at hc
      omega
    · exact heq
    · have hc := cuenta_monotona n (m + 1) (by omega)
      simp only [semillasCortas] at hc
      omega
  subst m
  have hxy : x = y := Fin.ext (by omega)
  cases hxy
  rfl

/-- A6: las cadenas finitas sí caben en un catálogo numerado. -/
theorem catalogo_finito :
    ∃ D : Nat → CadenaFinita, ∀ x : CadenaFinita, ∃ s : Nat, D s = x := by
  let vacia : CadenaFinita := ⟨0, ⟨0, by decide⟩⟩
  obtain ⟨D, h⟩ := inyectiva_tiene_inversa indiceCadena vacia indice_inyectivo
  exact ⟨D, fun x => ⟨indiceCadena x, h x⟩⟩

/-- A4: una receta finita sí define una secuencia infinita concreta. -/
theorem ceros_infinitos (i : Nat) : (fun _ : Nat => false) i = false := by
  rfl

/-- B8: ningún catálogo numerado cubre todas las secuencias booleanas infinitas. -/
theorem diagonal_infinita (D : Nat → Nat → Bool) :
    ∃ x : Nat → Bool, ∀ s, D s ≠ x := by
  let x : Nat → Bool := fun n => !(D n n)
  refine ⟨x, ?_⟩
  intro s he
  have h := congrFun he s
  dsimp [x] at h
  cases hc : D s s <;> simp [hc] at h

end Negativa

#print axioms Negativa.capacidad_necesaria
#print axioms Negativa.capacidad_sobreyectiva
#print axioms Negativa.cuenta_exacta
#print axioms Negativa.faltan_semillas
#print axioms Negativa.no_cobertura_corta
#print axioms Negativa.semilla_fija_unica
#print axioms Negativa.no_recurrencia_un_estado
#print axioms Negativa.colisiones_irrecuperables
#print axioms Negativa.transformar_no_separa
#print axioms Negativa.bits_laterales_necesarios
#print axioms Negativa.reversible_es_inyectiva
#print axioms Negativa.identidad_reconstruye
#print axioms Negativa.cada_objeto_tiene_semilla
#print axioms Negativa.generado_reconstruible
#print axioms Negativa.inyectiva_tiene_inversa
#print axioms Negativa.cuenta_monotona
#print axioms Negativa.indice_inyectivo
#print axioms Negativa.catalogo_finito
#print axioms Negativa.ceros_infinitos
#print axioms Negativa.diagonal_infinita
