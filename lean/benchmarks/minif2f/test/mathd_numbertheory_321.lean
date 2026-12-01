/-
MiniF2F problem `mathd_numbertheory_321` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/--
Notice that  \[35\cdot40=1400.\]Find some integer $n$ with $0\leq n< 1399$ such that $n$ is the multiplicative inverse to 160 modulo 1399. -/
theorem mathd_numbertheory_321 (n : ZMod 1399) (h₁ : n = 160⁻¹) : n = 1058 := by
  sorry
