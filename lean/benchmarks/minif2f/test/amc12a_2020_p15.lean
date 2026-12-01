/-
MiniF2F problem `amc12a_2020_p15` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/--
In the complex plane, let $A$ be the set of solutions to $z^3 - 8 = 0$ and let $B$ be the set of solutions to $z^3 - 8z^2 - 8z + 64 = 0$. What is the greatest distance between a point of $A$ and a point of $B?$

$\textbf{(A) } 2\sqrt{3} \qquad \textbf{(B) } 6 \qquad \textbf{(C) } 9 \qquad \textbf{(D) } 2\sqrt{21} \qquad \textbf{(E) } 9 + \sqrt{3}$ -/
theorem amc12a_2020_p15 :
    IsGreatest
      { ‖a - b‖ |
        (a : ℂ) (b : ℂ)
        (h₀ : a^3 - 8 = 0)
        (h₁ : b^3 - 8 * b^2 - 8 * b + 64 = 0) } (2 * Real.sqrt 21) := by
  sorry
