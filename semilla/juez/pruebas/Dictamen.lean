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


/-
  Dictamen formal del Juez (caja JUEZ-SEMILLA).
  Se concatena a continuación de la copia intacta de material/herramientas/Teoremas.lean.
  No utiliza sorry, admit, axiom ni native_decide; solo axiomas estándar de Lean 4
  (y constructivo sin Classical.choice siempre que es posible).
-/

namespace Dictamen

/-- Número de cadenas de bytes de longitud estrictamente menor que `n`. -/
def semillasCortas : Nat → Nat
  | 0 => 0
  | n + 1 => semillasCortas n + 256 ^ n

theorem cuenta_exacta_bytes (n : Nat) : 255 * semillasCortas n + 1 = 256 ^ n := by
  induction n with
  | zero => simp [semillasCortas]
  | succ n ih =>
    simp only [semillasCortas, Nat.pow_succ]
    omega

theorem semillas_cortas_insuficientes (n : Nat) : semillasCortas n < 256 ^ n := by
  have h := cuenta_exacta_bytes n
  omega

/-- Número de cadenas de bits de longitud estrictamente menor que `a`. -/
def semillasCortasBits : Nat → Nat
  | 0 => 0
  | a + 1 => semillasCortasBits a + 2 ^ a

theorem cuenta_exacta_bits (a : Nat) : semillasCortasBits a + 1 = 2 ^ a := by
  induction a with
  | zero => simp [semillasCortasBits]
  | succ a ih =>
    simp only [semillasCortasBits, Nat.pow_succ]
    omega

theorem semillas_cortas_bits_insuficientes (a : Nat) : semillasCortasBits a < 2 ^ a := by
  have h := cuenta_exacta_bits a
  omega

/-- Capacidad de un decodificador parcial (`Option`): rechazar semillas inválidas o
    no terminar en algunas entradas nunca aumenta el número de objetos cubiertos. -/
theorem capacidad_parcial {m t : Nat} (D : Fin t → Option (Fin m))
    (h : ∀ x, ∃ s, D s = some x) : m ≤ t := by
  classical
  let E : Fin m → Fin t := fun x => Classical.choose (h x)
  have hE : ∀ x, D (E x) = some x := fun x => Classical.choose_spec (h x)
  apply cota_inyectiva E
  intro x y he
  have hsome : some x = some y := calc
    some x = D (E x) := (hE x).symm
    _ = D (E y) := congrArg D he
    _ = some y := hE y
  exact Option.some.inj hsome

/-- Capacidad de un decodificador total sobreyectivo. -/
theorem capacidad_sobreyectiva {m t : Nat} (D : Fin t → Fin m)
    (h : ∀ x, ∃ s, D s = x) : m ≤ t := by
  apply capacidad_parcial (fun s => some (D s))
  intro x
  obtain ⟨s, hs⟩ := h x
  exact ⟨s, congrArg some hs⟩

/-! ### D1: Semilla sin restricción de brevedad (decodificador identidad) -/

/-- D1. Sin exigir acortamiento, toda cadena finita de bytes tiene semilla (ella misma). -/
theorem semilla_sin_cota_cubre_todo :
    ∃ D : List UInt8 → List UInt8, ∀ x : List UInt8, ∃ s : List UInt8, D s = x := by
  exact ⟨fun s => s, fun x => ⟨x, rfl⟩⟩

/-! ### D2: Imposibilidad de acortar universalmente todos los archivos de `n` bytes -/

/-- D2 (bytes, decodificador parcial). Ningún decodificador determinista fijo (incluso
    parcial) cubre todos los archivos de `n` bytes usando semillas de menos de `n` bytes. -/
theorem imposible_acortar_todos_bytes_parcial (n : Nat)
    (D : Fin (semillasCortas n) → Option (Fin (256 ^ n))) :
    ¬ (∀ x, ∃ s, D s = some x) := by
  intro h
  have hc := capacidad_parcial D h
  have hf := semillas_cortas_insuficientes n
  omega

/-- D2 (bits, decodificador parcial). Equivalente exacto en espacio de bits. -/
theorem imposible_acortar_todos_bits_parcial (a : Nat)
    (D : Fin (semillasCortasBits a) → Option (Fin (2 ^ a))) :
    ¬ (∀ x, ∃ s, D s = some x) := by
  intro h
  have hc := capacidad_parcial D h
  have hf := semillas_cortas_bits_insuficientes a
  omega

/-! ### D3: Una sola semilla fija no reconstruye dos archivos distintos -/

/-- D3. Bajo un decodificador determinista fijo, una misma semilla sin otra entrada
    no puede producir dos objetos distintos. -/
theorem una_semilla_no_reconstruye_dos_distintos {S X : Type} (D : S → X)
    (s : S) (x y : X) (hxy : x ≠ y) : ¬ (D s = x ∧ D s = y) := by
  intro ⟨hx, hy⟩
  exact hxy (hx.symm.trans hy)

/-! ### D4a y D4b: Enumeración constructiva de cadenas finitas y coste del índice -/

/-- Representación exacta de todas las cadenas finitas de bytes con longitud explícita. -/
def CadenaFinita := (n : Nat) × Fin (256 ^ n)

/-- Suma de bloques de tamaños `256^j, 256^(j+1), ..., 256^(j+d-1)`. -/
def sumaBloques (j : Nat) : Nat → Nat
  | 0 => 0
  | d + 1 => 256 ^ j + sumaBloques (j + 1) d

theorem sumaBloques_cero_eq (n : Nat) : sumaBloques 0 n = semillasCortas n := by
  have aux : ∀ (j d : Nat), sumaBloques j (d + 1) = sumaBloques j d + 256 ^ (j + d) := by
    intro j d
    induction d generalizing j with
    | zero => simp [sumaBloques]
    | succ d ih =>
      calc
        sumaBloques j (d + 2)
            = 256 ^ j + sumaBloques (j + 1) (d + 1) := rfl
        _ = 256 ^ j + (sumaBloques (j + 1) d + 256 ^ (j + 1 + d)) := by rw [ih (j + 1)]
        _ = (256 ^ j + sumaBloques (j + 1) d) + 256 ^ (j + (d + 1)) := by
              have h : j + 1 + d = j + (d + 1) := by omega
              rw [h, Nat.add_assoc]
        _ = sumaBloques j (d + 1) + 256 ^ (j + (d + 1)) := rfl
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [aux 0 n, Nat.zero_add, ih]
    rfl

theorem n_le_semillasCortas (n : Nat) : n ≤ semillasCortas n := by
  induction n with
  | zero => exact Nat.le_refl 0
  | succ n ih =>
    simp only [semillasCortas]
    have hp : 1 ≤ 256 ^ n := Nat.one_le_pow n 256 (by decide)
    omega

/-- Decodificador constructivo que recorre bloques de longitud `j, j+1, ...`. -/
def buscarLongitudAux (j : Nat) : Nat → Nat → CadenaFinita
  | 0, _ => ⟨0, ⟨0, by decide⟩⟩
  | fuel + 1, k =>
    if h : k < 256 ^ j then ⟨j, ⟨k, h⟩⟩
    else buscarLongitudAux (j + 1) fuel (k - 256 ^ j)

private theorem buscarLongitudAux_lt (j fuel k : Nat) (h : k < 256 ^ j) :
    buscarLongitudAux j (fuel + 1) k = ⟨j, ⟨k, h⟩⟩ := by
  simp [buscarLongitudAux, h]
  rfl

private theorem buscarLongitudAux_ge (j fuel k : Nat) (h : ¬ k < 256 ^ j) :
    buscarLongitudAux j (fuel + 1) k = buscarLongitudAux (j + 1) fuel (k - 256 ^ j) := by
  simp [buscarLongitudAux, h]

private theorem cadena_eq_len {a b w1 w2 : Nat} (he : a = b) (hw : w1 = w2)
    (h1 : w1 < 256 ^ a) (h2 : w2 < 256 ^ b) :
    (⟨a, ⟨w1, h1⟩⟩ : CadenaFinita) = ⟨b, ⟨w2, h2⟩⟩ := by
  subst he
  subst hw
  rfl

theorem buscarLongitudAux_exacto (d : Nat) :
    ∀ (j fuel v : Nat), d < fuel → ∀ (hv : v < 256 ^ (j + d)),
      buscarLongitudAux j fuel (sumaBloques j d + v) = ⟨j + d, ⟨v, hv⟩⟩ := by
  induction d with
  | zero =>
    intro j fuel v hfuel hv
    cases fuel with
    | zero => omega
    | succ fuel' =>
      have h0 : sumaBloques j 0 + v = v := by simp [sumaBloques]
      have hlt : sumaBloques j 0 + v < 256 ^ j := by rw [h0]; simpa using hv
      rw [buscarLongitudAux_lt j fuel' (sumaBloques j 0 + v) hlt]
      exact cadena_eq_len rfl h0 hlt hv
  | succ d ih =>
    intro j fuel v hfuel hv
    cases fuel with
    | zero => omega
    | succ fuel' =>
      have hnot : ¬ (sumaBloques j (d + 1) + v < 256 ^ j) := by
        simp only [sumaBloques]
        omega
      rw [buscarLongitudAux_ge j fuel' (sumaBloques j (d + 1) + v) hnot]
      have hsub : sumaBloques j (d + 1) + v - 256 ^ j = sumaBloques (j + 1) d + v := by
        simp only [sumaBloques]
        omega
      rw [hsub]
      have heq_exp : j + 1 + d = j + (d + 1) := by omega
      have hv' : v < 256 ^ (j + 1 + d) := by rw [heq_exp]; exact hv
      rw [ih (j + 1) fuel' v (by omega) hv']
      exact cadena_eq_len heq_exp rfl hv' hv

/-- Índice natural de una cadena finita de bytes. -/
def indiceCadena (x : CadenaFinita) : Nat := semillasCortas x.1 + x.2.val

/-- Enumerador constructivo computable (sin `Classical.choice`) de todas las cadenas finitas. -/
def enumConstructivo (k : Nat) : CadenaFinita :=
  buscarLongitudAux 0 (k + 1) k

/-- D4a. Existe un enumerador constructivo (sin axioma de elección) que alcanza toda cadena finita. -/
theorem enumerador_constructivo_sobreyectivo :
    ∀ x : CadenaFinita, enumConstructivo (indiceCadena x) = x := by
  intro ⟨n, ⟨v, hv⟩⟩
  dsimp [enumConstructivo, indiceCadena]
  have hle := n_le_semillasCortas n
  have hfuel : n < semillasCortas n + v + 1 := by omega
  have hv0 : v < 256 ^ (0 + n) := by simpa using hv
  have h := buscarLongitudAux_exacto n 0 (semillasCortas n + v + 1) v hfuel hv0
  rw [sumaBloques_cero_eq] at h
  exact h.trans (cadena_eq_len (Nat.zero_add n) rfl hv0 hv)

/-- D4b. Para seleccionar todos los archivos de `n` bytes en cualquier catálogo `cat : Nat → Fin (256^n)`,
    un presupuesto de índices `< B` obliga a `256^n ≤ B`; en particular `B = semillasCortas n` no basta. -/
theorem indice_catalogo_no_ahorra (n B : Nat) (cat : Nat → Fin (256 ^ n))
    (h : ∀ x : Fin (256 ^ n), ∃ k : Nat, k < B ∧ cat k = x) : 256 ^ n ≤ B := by
  let D : Fin B → Fin (256 ^ n) := fun i => cat i.val
  apply capacidad_sobreyectiva D
  intro x
  obtain ⟨k, hk, hcat⟩ := h x
  exact ⟨⟨k, hk⟩, hcat⟩

theorem indice_catalogo_no_acorta_bytes (n : Nat) (cat : Nat → Fin (256 ^ n)) :
    ¬ (∀ x : Fin (256 ^ n), ∃ k : Nat, k < semillasCortas n ∧ cat k = x) := by
  intro h
  have hc := indice_catalogo_no_ahorra n (semillasCortas n) cat h
  have hf := semillas_cortas_insuficientes n
  omega

/-! ### D5: Familia generadora (semilla constante reconstruye longitudes arbitrarias) -/

/-- Trayectoria determinista de un estado inicial bajo una transición fija. -/
def iterar {S : Type} (step : S → S) (x0 : S) : Nat → S
  | 0 => x0
  | k + 1 => step (iterar step x0 k)

/-- Prefijo finito de longitud `N` reconstruido desde una semilla `(x0, step)`. -/
def prefijoOrbita {S : Type} (step : S → S) (N : Nat) (x0 : S) : Fin N → S :=
  fun i => iterar step x0 i.val

/-- D5. Para cualquier longitud `N` (incluso millones de muestras), toda trayectoria en la imagen
    de un generador paramétrico fijo `G` se reconstruye exactamente desde su semilla de tamaño constante. -/
theorem familia_generadora_si_reconstruye {P S : Type} (step : P → S → S) (N : Nat)
    (p : P) (x0 : S) :
    let G : P × S → (Fin N → S) := fun sem => prefijoOrbita (step sem.1) N sem.2
    ∃ s : P × S, G s = prefijoOrbita (step p) N x0 := by
  exact ⟨(p, x0), rfl⟩

/-! ### D6: Semilla + ficha/residuo (condición necesaria Y suficiente `a ≤ f + b`) -/

/-- D6. La reconstrucción exacta de todos los archivos de `a` bits a partir de una salida de `b` bits
    y una ficha/residuo de `f` bits existe si y solo si `a ≤ f + b`. -/
theorem reconstruccion_con_ficha_sii (a b f : Nat) :
    (∃ (L : Fin (2 ^ a) → Fin (2 ^ b))
       (ficha : Fin (2 ^ a) → Fin (2 ^ f))
       (R : Fin (2 ^ b) → Fin (2 ^ f) → Fin (2 ^ a)),
       ∀ x, R (L x) (ficha x) = x) ↔ a ≤ f + b := by
  constructor
  · intro ⟨L, ficha, R, h⟩
    exact ficha_minima_en_bits L ficha R h
  · intro hab
    have hpos_a : 0 < 2 ^ a := Nat.two_pow_pos a
    have hpos_b : 0 < 2 ^ b := Nat.two_pow_pos b
    have hpow : 2 ^ a ≤ 2 ^ f * 2 ^ b := by
      rw [← Nat.pow_add]
      exact Nat.pow_le_pow_right (by decide : 0 < 2) hab
    let L : Fin (2 ^ a) → Fin (2 ^ b) := fun x => ⟨x.val % (2 ^ b), Nat.mod_lt _ hpos_b⟩
    let ficha : Fin (2 ^ a) → Fin (2 ^ f) := fun x =>
      ⟨x.val / (2 ^ b), by
        have hx : x.val < 2 ^ f * 2 ^ b := Nat.lt_of_lt_of_le x.isLt hpow
        exact Nat.div_lt_of_lt_mul (by rw [Nat.mul_comm]; exact hx)⟩
    let R : Fin (2 ^ b) → Fin (2 ^ f) → Fin (2 ^ a) := fun s t =>
      if hlt : t.val * 2 ^ b + s.val < 2 ^ a then ⟨t.val * 2 ^ b + s.val, hlt⟩
      else ⟨0, hpos_a⟩
    refine ⟨L, ficha, R, ?_⟩
    intro x
    dsimp [L, ficha, R]
    have hdivmod : x.val / 2 ^ b * 2 ^ b + x.val % 2 ^ b = x.val := by
      rw [Nat.mul_comm]
      exact Nat.div_add_mod x.val (2 ^ b)
    have hlt : x.val / 2 ^ b * 2 ^ b + x.val % 2 ^ b < 2 ^ a := by
      rw [hdivmod]; exact x.isLt
    split
    · exact Fin.ext hdivmod
    · rename_i hge
      exact False.elim (hge hlt)

/-! ### D7: Una biyección externa no crea semillas ni separa colisiones -/

/-- D7. Componer una biyección reversible (`T`, `I`) antes o después de un decodificador de
    semillas cortas no permite cubrir todos los archivos de `n` bytes. -/
theorem biyeccion_no_crea_semillas (n : Nat)
    (T I : Fin (256 ^ n) → Fin (256 ^ n)) (hIT : ∀ x, I (T x) = x)
    (D : Fin (semillasCortas n) → Option (Fin (256 ^ n))) :
    ¬ (∀ x, ∃ s, (D s).map T = some x) := by
  intro h
  apply imposible_acortar_todos_bytes_parcial n D
  intro y
  obtain ⟨s, hs⟩ := h (T y)
  cases hds : D s with
  | none => simp [hds] at hs
  | some z =>
    simp only [hds, Option.map_some, Option.some.injEq] at hs
    have hzy : z = y := by
      calc
        z = I (T z) := (hIT z).symm
        _ = I (T y) := congrArg I hs
        _ = y := hIT y
    exact ⟨s, by rw [hds, hzy]⟩

/-! ### D9: No-recurrencia de un estado de 16 bits bajo cualquier observación inyectiva/biyectiva -/

/-- D9. Si dos posiciones de una señal observada toman el mismo valor pero sus sucesoras
    difieren, ninguna recurrencia autónoma de un único estado observada mediante una
    función inyectiva (en particular cualquier biyección fija) puede generarla. -/
theorem no_recurrencia_un_estado_con_biyeccion {S O : Type}
    (obs : S → O) (obs_inj : ∀ a b, obs a = obs b → a = b)
    (y : Nat → O) (i j : Nat)
    (h_igual : y i = y j) (h_distinto : y (i + 1) ≠ y (j + 1)) :
    ¬ ∃ (f : S → S) (st : Nat → S),
      (∀ n, st (n + 1) = f (st n)) ∧ (∀ n, obs (st n) = y n) := by
  intro ⟨f, st, hstep, hobs⟩
  have hst_eq : st i = st j := by
    apply obs_inj
    calc
      obs (st i) = y i := hobs i
      _ = y j := h_igual
      _ = obs (st j) := (hobs j).symm
  apply h_distinto
  calc
    y (i + 1) = obs (st (i + 1)) := (hobs (i + 1)).symm
    _ = obs (f (st i)) := congrArg obs (hstep i)
    _ = obs (f (st j)) := congrArg (fun z => obs (f z)) hst_eq
    _ = obs (st (j + 1)) := congrArg obs (hstep j).symm
    _ = y (j + 1) := hobs (j + 1)

/-! ### D10: Diagonalización directa sobre cadenas finitas de bytes (`List UInt8`) -/

/-- Expande un entero `< 256^n` en `n` bytes little-endian. -/
def expandirBytes : Nat → Nat → List UInt8
  | 0, _ => []
  | n + 1, v => UInt8.ofNat (v % 256) :: expandirBytes n (v / 256)

/-- Valor entero en base 256 little-endian de una lista de bytes. -/
def valorBytes : List UInt8 → Nat
  | [] => 0
  | b :: bs => b.toNat + 256 * valorBytes bs

theorem valorBytes_lt (l : List UInt8) : valorBytes l < 256 ^ l.length := by
  induction l with
  | nil => simp [valorBytes]
  | cons b bs ih =>
    simp only [valorBytes, List.length_cons, Nat.pow_succ]
    have hb : b.toNat < 256 := b.toFin.isLt
    omega

theorem expandir_valorBytes (l : List UInt8) : expandirBytes l.length (valorBytes l) = l := by
  induction l with
  | nil => rfl
  | cons b bs ih =>
    simp only [List.length_cons, valorBytes, expandirBytes]
    have hb : b.toNat < 256 := b.toFin.isLt
    have hmod : (b.toNat + 256 * valorBytes bs) % 256 = b.toNat := by omega
    have hdiv : (b.toNat + 256 * valorBytes bs) / 256 = valorBytes bs := by omega
    rw [hmod, hdiv, ih]
    have hbyte : UInt8.ofNat b.toNat = b := by
      cases b with
      | ofBitVec bv =>
        simp [UInt8.ofNat, UInt8.toNat, BitVec.ofNat_toNat]
    rw [hbyte]

/-- Enumeración constructiva sobreyectiva `Nat → List UInt8`. -/
def enumListaBytes (k : Nat) : List UInt8 :=
  let c := enumConstructivo k
  expandirBytes c.1 c.2.val

theorem enumListaBytes_sobreyectiva (l : List UInt8) :
    ∃ k : Nat, enumListaBytes k = l := by
  let c : CadenaFinita := ⟨l.length, ⟨valorBytes l, valorBytes_lt l⟩⟩
  refine ⟨indiceCadena c, ?_⟩
  dsimp [enumListaBytes]
  rw [enumerador_constructivo_sobreyectivo c]
  exact expandir_valorBytes l

/-- D10. Ningún decodificador que reciba cadenas finitas de bytes (`List UInt8`) cubre todas
    las secuencias booleanas infinitas (`Nat → Bool`). Constructivo (cero `Classical.choice`). -/
theorem diagonal_infinita_bytes (D : List UInt8 → (Nat → Bool)) :
    ∃ x : Nat → Bool, ∀ s : List UInt8, D s ≠ x := by
  let x : Nat → Bool := fun k => !(D (enumListaBytes k) k)
  refine ⟨x, ?_⟩
  intro s he
  obtain ⟨k, hk⟩ := enumListaBytes_sobreyectiva s
  have h1 : D (enumListaBytes k) k = x k := by
    rw [hk]
    exact congrFun he k
  dsimp [x] at h1
  cases hb : D (enumListaBytes k) k <;> simp [hb] at h1

/-! ### D11: Secuencia infinita computable concreta evaluada posición por posición -/

/-- D11. Una semilla finita determina de forma exacta cada posición `k : Nat` (y cada
    prefijo finito) de una secuencia infinita concreta. -/
theorem semilla_finita_define_secuencia_concreta {S : Type} (step : S → S) (x0 : S) :
    ∃ seq : Nat → S, seq 0 = x0 ∧ ∀ k, seq (k + 1) = step (seq k) := by
  exact ⟨iterar step x0, rfl, fun _ => rfl⟩

/-! ### D12: El conteo universal NO refuta la existencia de una semilla corta para UN objeto concreto -/

/-- D12. Para cualquier objeto concreto `x₀` de `n` bytes, existe un decodificador con espacio de
    semillas de tamaño `1` (0 bits) que lo reconstruye; el argumento de conteo solo refuta la
    cobertura universal (`∀ x`), nunca a un objeto concreto aislado. -/
theorem conteo_no_refuta_objeto_concreto (n : Nat) (x0 : Fin (256 ^ n)) :
    ∃ D : Fin 1 → Fin (256 ^ n), ∃ s : Fin 1, D s = x0 := by
  exact ⟨fun _ => x0, ⟨0, by decide⟩, rfl⟩

/-! ### D13: Contabilidad honesta conjunta `(decodificador, semilla)` -/

/-- D13. Si se eligen entre `d` decodificadores y `t` semillas, el número total de archivos
    reconstruibles es a lo sumo `d * t`: esconder datos en un decodificador a medida no evade la cota. -/
theorem contar_decodificador_y_semilla {m d t : Nat}
    (eval : Fin d → Fin t → Fin m)
    (h : ∀ x : Fin m, ∃ (dec : Fin d) (s : Fin t), eval dec s = x) :
    m ≤ d * t := by
  classical
  let decOf : Fin m → Fin d := fun x => Classical.choose (h x)
  let semOf : Fin m → Fin t := fun x => Classical.choose (Classical.choose_spec (h x))
  have hok : ∀ x, eval (decOf x) (semOf x) = x :=
    fun x => Classical.choose_spec (Classical.choose_spec (h x))
  let R : Fin t → Fin d → Fin m := fun s dec => eval dec s
  exact ficha_minima semOf decOf R hok

theorem contar_decodificador_y_semilla_bits {a b_dec b_sem : Nat}
    (eval : Fin (2 ^ b_dec) → Fin (2 ^ b_sem) → Fin (2 ^ a))
    (h : ∀ x : Fin (2 ^ a), ∃ dec s, eval dec s = x) :
    a ≤ b_dec + b_sem := by
  have hc := contar_decodificador_y_semilla eval h
  rw [← Nat.pow_add] at hc
  exact (Nat.pow_le_pow_iff_right (by decide : 1 < 2)).mp hc

/-! ### D14: Contingencia lógica del enunciado sin definiciones -/

/-- D14. Sin fijar el espacio de semillas ni el dominio de reconstrucción, la frase
    «existe un decodificador sobreyectivo» admite modelos verdaderos y modelos falsos. -/
theorem contingencia_sin_definiciones :
    (∃ (S X : Type) (D : S → X), ∀ x, ∃ s, D s = x) ∧
    (∃ (S X : Type) (D : S → X), ¬ ∀ x, ∃ s, D s = x) := by
  constructor
  · exact ⟨Fin 2, Fin 2, fun s => s, fun x => ⟨x, rfl⟩⟩
  · refine ⟨Fin 1, Fin 2, fun _ => ⟨0, by decide⟩, ?_⟩
    intro h
    obtain ⟨s, hs⟩ := h ⟨1, by decide⟩
    have hv := congrArg Fin.val hs
    dsimp at hv
    omega

end Dictamen

#print axioms Dictamen.cuenta_exacta_bytes
#print axioms Dictamen.semillas_cortas_insuficientes
#print axioms Dictamen.cuenta_exacta_bits
#print axioms Dictamen.semillas_cortas_bits_insuficientes
#print axioms Dictamen.capacidad_parcial
#print axioms Dictamen.capacidad_sobreyectiva
#print axioms Dictamen.semilla_sin_cota_cubre_todo
#print axioms Dictamen.imposible_acortar_todos_bytes_parcial
#print axioms Dictamen.imposible_acortar_todos_bits_parcial
#print axioms Dictamen.una_semilla_no_reconstruye_dos_distintos
#print axioms Dictamen.enumerador_constructivo_sobreyectivo
#print axioms Dictamen.indice_catalogo_no_ahorra
#print axioms Dictamen.indice_catalogo_no_acorta_bytes
#print axioms Dictamen.familia_generadora_si_reconstruye
#print axioms Dictamen.reconstruccion_con_ficha_sii
#print axioms Dictamen.biyeccion_no_crea_semillas
#print axioms Dictamen.no_recurrencia_un_estado_con_biyeccion
#print axioms Dictamen.enumListaBytes_sobreyectiva
#print axioms Dictamen.diagonal_infinita_bytes
#print axioms Dictamen.semilla_finita_define_secuencia_concreta
#print axioms Dictamen.conteo_no_refuta_objeto_concreto
#print axioms Dictamen.contar_decodificador_y_semilla
#print axioms Dictamen.contar_decodificador_y_semilla_bits
#print axioms Dictamen.contingencia_sin_definiciones
