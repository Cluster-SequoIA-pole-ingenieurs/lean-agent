/-
MiniF2F problem `mathd_numbertheory_447` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/-- What is the sum of the units digits of all the multiples of $3$ between $0$ and $50$? -/
theorem mathd_numbertheory_447 :
    ∑ k ∈ Finset.filter (fun x => 3 ∣ x) (Finset.Icc 1 49), k % 10 = 78 := by
  sorry
