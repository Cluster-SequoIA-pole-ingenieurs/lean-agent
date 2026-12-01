/-
MiniF2F problem `mathd_numbertheory_239` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/--
Determine the modulo 4 remainder of the following sum: $$ 1 + 2 + 3 + 4 + 5 + 6 + 7 + 8 + 9 + 10 + 11 + 12. $$ -/
theorem mathd_numbertheory_239 : (∑ k ∈ Finset.Icc 1 12, k) % 4 = 2 := by
  sorry
