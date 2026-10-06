import Mathlib

/-!
Benchmark L4.1 — Every natural number greater than one has a prime divisor.

The theorem statement is fixed.
Only the proof may be modified.
-/

theorem exists_prime_dvd {n : ℕ} (h : 2 ≤ n) :
    ∃ p : ℕ, Nat.Prime p ∧ p ∣ n := by
  sorry
