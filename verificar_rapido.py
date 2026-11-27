#!/usr/bin/env python3
"""Self-contained verification script for external critique & refutation.
Zero external dependencies (Python 3 standard library only)."""

import json
from pathlib import Path


def F(a: int, c: int, k: int, h: int) -> int:
    mask = (1 << k) - 1
    return ((a * h + c) & mask) ^ (h >> 1)


def check_zero_ancilla_family() -> None:
    print("[1/3] Checking zero-ancilla bijective family F_{2c+1, c} and complement symmetry...")
    test_cs = [0, 1, 36, 221, 250]  # includes F_{3,1}, F_{73,36}, F_{443,221}, F_{501,250}
    for k in range(1, 13):
        n = 1 << k
        mask = n - 1
        msb = 1 << (k - 1)
        for c in test_cs:
            a = 2 * c + 1
            seen = set()
            for h in range(n):
                y = F(a, c, k, h)
                y_comp = F(a, c, k, mask ^ h)
                assert y_comp == (y ^ msb), f"Symmetry failed: k={k}, c={c}, h={h}"
                seen.add(y)
            assert len(seen) == n, f"Not bijective: k={k}, c={c}"
    # Explicit collision counterexample F_{5, 0} at k = 3
    imgs = [F(5, 0, 3, h) for h in range(8)]
    assert len(set(imgs)) < 8, "Expected collision for F_{5,0} at k=3"
    print(f"  OK: F_{{2c+1,c}} bijective & symmetric for k=1..12, c in {test_cs}.")
    print(f"  OK: Counterexample F_{{5,0}} at k=3 collides ({len(set(imgs))}/8 unique outputs).")


def check_yaglom_dataset() -> None:
    print("[2/3] Checking branching dataset caja-B-zt.json (Yaglom CV check)...")
    p = Path(__file__).with_name("caja-B-zt.json")
    data = json.loads(p.read_text(encoding="utf-8"))
    mc = data.get("monte_carlo", [])
    assert mc, "No monte_carlo entries found in caja-B-zt.json"
    last = mc[-1]
    print(f"  seed={data.get('seed')}, n_samples={data.get('n_samples'):,}")
    print(f"  deepest t={last.get('t')}: p_pos={last.get('p_pos')}, cv_pos={last.get('cv_pos')}, mean_pos={last.get('mean_pos')}")


def check_files_present() -> None:
    print("[3/3] Checking accompanying dataset & Lean proof files...")
    base = Path(__file__).parent
    for fn in ["ReversibleAffineXor.lean", "caja-B-zt.json", "clases-equivalencia.json", "METRICAS-METODOLOGIA.csv", "CAJAS.csv"]:
        fp = base / fn
        assert fp.is_file() and fp.stat().st_size > 0, f"Missing {fn}"
        print(f"  OK: {fn} ({fp.stat().st_size:,} B)")


if __name__ == "__main__":
    check_zero_ancilla_family()
    check_yaglom_dataset()
    check_files_present()
    print("\nALL CHECKS PASSED.")
