/-
MiniF2F problem `amc12b_2020_p22` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/-- What is the maximum value of $\frac{(2^t-3t)t}{4^t}$ for real values of $t?$

$\textbf{(A)}\ \frac{1}{16} \qquad\textbf{(B)}\ \frac{1}{15} \qquad\textbf{(C)}\ \frac{1}{12} \qquad\textbf{(D)}\ \frac{1}{10} \qquad\textbf{(E)}\ \frac{1}{9}$ -/
theorem amc12b_2020_p22 :
    IsGreatest
      { ((2^t - 3 * t) * t) / (4^t) | (t : ℝ)}
      (1 / 12) := by
  sorry
