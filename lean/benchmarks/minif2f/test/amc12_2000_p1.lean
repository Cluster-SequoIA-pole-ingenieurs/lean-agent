/-
MiniF2F problem `amc12_2000_p1` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/-
Facebook attempted a fix in
https://github.com/facebookresearch/miniF2F/compare/4e433ff5cadff23f9911a2bb5bbab2d351ce5554...main#diff-0aa6d8e7465113002ebaaa13249ac2a343c6366fbf34f7630035534cf6ffd707L1667
but still gave an easier version than the real question.
-/
/--
In the year $ 2001$, the United States will host the International Mathematical Olympiad. Let $ I$, $ M$, and $ O$ be distinct positive integers such that the product $ I\cdot M \cdot O ={} 2001$. What's the largest possible value of the sum $ I +{} M +{} O$?

$ \textbf{(A)}\  23 \qquad \textbf{(B)}\ 55 \qquad \textbf{(C)}\  99 \qquad \textbf{(D)}\  111 \qquad \textbf{(E)}\ 671$ -/
theorem amc12_2000_p1 :
    IsGreatest
      { i + m + o |
        (i : ℕ) (m : ℕ) (o : ℕ)
        (h₀ : i ≠ 0 ∧ m ≠ 0 ∧ o ≠ 0 ∧ i ≠ m ∧ i ≠ o ∧ m ≠ o)
        (h₁ : i*m*o = 2001)}
      671 := by
  sorry
