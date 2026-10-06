import Mathlib

/-!
Benchmark L4.4 — Pigeonhole principle for finite types.

The theorem statement is fixed.
Only the proof may be modified.
-/

theorem pigeonhole
    {n m : ℕ} (h : m < n) :
    ∀ f : Fin n → Fin m, ¬Function.Injective f := by
  sorry
