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
