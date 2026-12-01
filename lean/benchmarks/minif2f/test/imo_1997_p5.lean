/-
MiniF2F problem `imo_1997_p5` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/-- Find all pairs $ (a,b)$ of positive integers that satisfy the equation: $ a^{b^2} ={} b^a$. -/
theorem imo_1997_p5 :
    {(x, y) | (x : ℕ) (y : ℕ) (h₀ : 0 < x ∧ 0 < y) (h₁ : x ^ y ^ 2 = y ^ x) }
      = {(1, 1), (16, 2), (27, 3)} := by
  sorry
