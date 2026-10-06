import Mathlib

/-!
Benchmark L3.4 — A prime dividing a power divides its base.

The theorem statement is fixed.
Only the proof may be modified.
-/

theorem prime_dvd_of_dvd_pow {p a n : ℕ}
    (hp : Nat.Prime p) (h : p ∣ a ^ n) (hn : n ≠ 0) :
    p ∣ a := by
  sorry
