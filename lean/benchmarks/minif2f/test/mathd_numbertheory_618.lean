/-
MiniF2F problem `mathd_numbertheory_618` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/--
Euler discovered that the polynomial $p(n) = n^2 - n + 41$ yields prime numbers for many small positive integer values of $n$. What is the smallest positive integer $n$ for which $p(n)$ and $p(n+1)$ share a common factor greater than $1$? -/
theorem mathd_numbertheory_618 (n : ℕ) (p : ℕ → ℕ) (h₀ : ∀ x, p x = x ^ 2 - x + 41)
    (h₁ : n > 0) (h₂ : 1 < Nat.gcd (p n) (p (n + 1))) : 41 ≤ n := by
  sorry
