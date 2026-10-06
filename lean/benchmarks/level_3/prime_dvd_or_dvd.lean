import Mathlib

/-!
Benchmark L3.3 — A prime dividing a product divides one of the factors.

The theorem statement is fixed.
Only the proof may be modified.
-/

theorem prime_dvd_or_dvd {p a b : ℕ}
    (hp : Nat.Prime p) (h : p ∣ a * b) :
    p ∣ a ∨ p ∣ b := by
  sorry
