/-
MiniF2F problem `mathd_algebra_188` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/-- Suppose $f(x)$ is an invertible function, and suppose that $f(2)=f^{-1}(2)=4$.

What is the value of $f(f(2))$? -/
theorem mathd_algebra_188 (σ : ℝ ≃ ℝ) (h : σ 2 = σ.symm 2) : σ (σ 2) = 2 := by
  sorry
