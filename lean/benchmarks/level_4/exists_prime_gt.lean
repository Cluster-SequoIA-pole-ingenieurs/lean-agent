import Mathlib

/-!
Benchmark L4.2 — There exists a prime greater than any natural number.

The theorem statement is fixed.
Only the proof may be modified.
-/

theorem exists_prime_gt (n : ℕ) :
    ∃ p : ℕ, Nat.Prime p ∧ n < p := by
  sorry
