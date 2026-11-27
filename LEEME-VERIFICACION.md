# External Verification & Refutation Kit (Program V.I.D.A. — Stage 1)

Objective, self-contained package designed for independent mathematicians, Lean 4 formalizers, and researchers to verify, stress-test, or refute the core mathematical claims and datasets.

## Contents
- `ReversibleAffineXor.lean` — Standalone Lean 4.36.0 proof (35 theorems, standard axioms only, 0 `sorry`, 0 `bv_decide`, no external dependencies): proves bijectivity of $\Phi_{a,c}$ on `Fin (2^k) × Fin 2` for all integers $a, c$ and all $k \ge 1$, and zero-ancilla bijectivity of the infinite family $F_{2c+1,c}(h) = (((2c+1)h + c)\bmod 2^k) \oplus (h \gg 1)$ via $F(\bar{h}) = F(h) \oplus 2^{k-1}$.
- `caja-B-zt.json` — Raw branching simulation data ($2\times 10^6$ samples, seed `20261125`) documenting the failure of Yaglom's exponential limit law (`CV ≈ 3.06`).
- `clases-equivalencia.json`, `METRICAS-METODOLOGIA.csv`, `CAJAS.csv` — Equivalence-class and pre-registered experimental methodology datasets.
- `verificar_rapido.py` — Zero-dependency Python 3 quick verification script.

## Reproduce in 2 commands
```bash
python verificar_rapido.py
lean ReversibleAffineXor.lean
```
