# Lean Agent Project

This repository is a small experimental environment for using Pi as an agent to
solve Lean 4 theorem-proving tasks.

## Project setup

- Lean 4 is used with Mathlib.
- The Lean project is located in `lean/`.
- The main experiment file is `lean/Main.lean`.
- Use the Lean toolchain specified by `lean/lean-toolchain`.
- The project uses Lake for dependency management and builds.

## Problem statement

The theorem statement in `lean/Main.lean` is provided and fixed by the human.

**Do not modify, weaken, strengthen, or otherwise change the theorem statement.**

In particular:

- Do not change the theorem's name.
- Do not change its hypotheses.
- Do not change its conclusion.
- Do not add assumptions.
- Do not remove assumptions.
- Do not replace the problem with an easier equivalent problem unless explicitly instructed.

Only modify the proof of the given theorem.

## Proof workflow

For every proof attempt:

1. Inspect the current Lean file and theorem statement.
2. Propose or modify the proof.
3. Run Lean to check the result.
4. If Lean reports an error, inspect the actual error message.
5. Correct the proof based on the observed error.
6. Repeat until Lean accepts the proof or a genuine blocker is reached.

Do not consider a proof successful because it looks plausible.
A proof is successful only when Lean accepts it.

## Lean commands

For the initial experiments, prefer checking the target file directly:

```bash
cd lean
lake env lean Main.lean
```

Use `lake build` when explicitly asked to verify the whole Lean project.

## Scope

Keep changes minimal.

Do not introduce additional frameworks, agents, external services, web searches,
or custom automation unless explicitly requested.

The purpose of this experiment is to understand a simple Pi → Lean feedback loop.

## Reporting

When a proof succeeds, report that Lean accepted the proof.

When a proof cannot be completed, report:

- what was attempted;
- the latest Lean error;
- what remains unresolved.

Do not claim mathematical success without Lean verification.