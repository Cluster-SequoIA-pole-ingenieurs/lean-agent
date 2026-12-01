/-
MiniF2F problem `mathd_numbertheory_427` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/--
If $A$ is the sum of the positive divisors of $500$, what is the sum of the distinct prime divisors of $A$? -/
theorem mathd_numbertheory_427 (a : ℕ) (h₀ : a = ∑ k ∈ Nat.divisors 500, k) :
    ∑ k ∈ Finset.filter (fun x => Nat.Prime x) (Nat.divisors a), k = 25 := by
  sorry
