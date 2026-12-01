/-
MiniF2F problem `mathd_numbertheory_451` extracted from google-deepmind/miniF2F.
Pinned commit: f0a20e14c1eeccd859d51bb4c2b3ee487889c303. Statement is fixed; only the proof may be edited.
-/

import Mathlib

open scoped Nat
open scoped Real

/--
A positive integer $n$ is nice if there is a positive integer $m$ with exactly four positive divisors (including $1$ and $m$) such that the sum of the four divisors is equal to $n.$ Find the sum of all the nice numbers in the set $\{ 2010,2011,2012,\dots,2019 \}.$ -/
theorem mathd_numbertheory_451 (S : Finset ℕ)
    (h₀ :
      ∀ n : ℕ,
        n ∈ S ↔
          2010 ≤ n ∧ n ≤ 2019 ∧ ∃ m, (Nat.divisors m).card = 4 ∧ ∑ p ∈ Nat.divisors m, p = n) :
    ∑ k ∈ S, k = 2016 := by
  sorry
