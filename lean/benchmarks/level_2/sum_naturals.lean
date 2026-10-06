import Mathlib

/-!
Benchmark L2.1 — Sum of the first natural numbers.

The theorem statement is fixed.
Only the proof may be modified.
-/

theorem sum_naturals (n : ℕ) :
    2 * (Finset.range (n + 1)).sum (fun k => k) = n * (n + 1) := by
  sorry
