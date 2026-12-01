/-
MiniF2F problem `mathd_numbertheory_343` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/-- What is the units digit of the product of all of the odd integers between 0 and 12? -/
theorem mathd_numbertheory_343 : (∏ k ∈ Finset.range 6, (2 * k + 1)) % 10 = 5 := by
  sorry
