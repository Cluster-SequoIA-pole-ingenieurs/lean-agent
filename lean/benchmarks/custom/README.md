# custom/ — hand-authored benchmark suite

This folder holds the repository's original, hand-authored benchmark problems,
organized by increasing difficulty:

```
custom/
├── level_0/   elementary algebraic identities and small rewrites
├── level_1/   basic number-theoretic facts and simple inequalities
├── level_2/   modest proof obligations (e.g. sum-of-squares, parity)
├── level_3/   results requiring a few auxiliary lemmas (gcd, primes)
└── level_4/   more involved statements (infinitely many primes, pigeonhole)
```

The files here are **immutable reference problems**. They are only ever read
by the experiment harness (copied into `lean/Main.lean`); they must never be
edited during an experiment. Only the proof regions of the working copy
(`lean/Main.lean`) are modified.

Each file follows the harness single-theorem format:

- an `-- EVOLVE-BLOCK-START/END` auxiliary-declaration region, and
- a theorem whose `EVOLVE-BLOCK` proof region is filled in by the agent.

For sourced, per-problem benchmark suites (e.g. MiniF2F), see the sibling
`../minif2f/` directory. This `custom/` suite complements those with
hand-written problems of controlled difficulty.
