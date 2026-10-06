import Mathlib

open BigOperators

/-!
Benchmark L2.2 — Sum of squares.

The theorem statement is fixed.
Only the proof may be modified.
-/

theorem sum_squares (n : ℕ) :
    6 * ∑ k in Finset.range (n + 1), k ^ 2 =
      n * (n + 1) * (2 * n + 1) := by
  sorry
