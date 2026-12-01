/-
MiniF2F problem `imo_1992_p1` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/--
Find all integers $\,a,b,c\,$ with $\,1< a< b< c\,$ such that \[ (a-1)(b-1)(c-1)  \] is a divisor of $abc-1.$ -/
theorem imo_1992_p1 :
    { (p, q, r) | (p : ℤ) (q : ℤ) (r : ℤ) (h₀ : 1 < p ∧ p < q ∧ q < r)
      (h₁ : (p - 1) * (q - 1) * (r - 1) ∣ p * q * r - 1) } =
    {(2, 4, 8), (3, 5, 15)} := by
  sorry
