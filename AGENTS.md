# Lean Agent Project

This repository is a small experimental environment for using Pi as an agent to solve Lean 4 theorem-proving tasks.

## Project setup

* Lean 4 is used with Mathlib.
* The Lean project is located in `lean/`.
* The main experiment file is `lean/Main.lean`.
* Use the Lean toolchain specified by `lean/lean-toolchain`.
* The project uses Lake for dependency management and builds.

## Problem statement

The theorem statement in `lean/Main.lean` is provided and fixed by the human.

**Do not modify, weaken, strengthen, or otherwise change the theorem statement.**

In particular:

* Do not change the theorem's name.
* Do not change its hypotheses.
* Do not change its conclusion.
* Do not add assumptions.
* Do not remove assumptions.
* Do not replace the problem with an easier equivalent problem unless explicitly instructed.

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

A proof is successful only when Lean accepts the proof.

## Experiment workflow

Each experiment run corresponds to one theorem-solving task.

A Pi session may contain multiple experiment runs. Do not treat the lifetime of the Pi session as an experiment run.

When starting a new theorem-solving task:

1. Call `experiment_start` to create a new experiment run.
2. Record the returned `run_id`.
3. Use the same `run_id` for every `lean_check` call belonging to that theorem-solving task.
4. When the task is completed, abandoned, or explicitly stopped, call `experiment_finish` with the appropriate status.

Use:

* `success` when Lean has accepted the proof of the fixed theorem.
* `failure` when the agent gives up on the theorem without completing it.
* `aborted` when the task is interrupted before completion, for example by the user.

Do not start a new experiment run merely because another proof attempt is made. Multiple `lean_check` calls belong to the same run as long as they are attempts to solve the same theorem.

When the user asks to solve a new theorem, start a new experiment run, even if the same Pi session is still active.

If `experiment_start` has not been called, `lean_check` may still be used, but the check will not be associated with an experiment run.

## Lean commands

For the initial experiments, prefer checking the target file directly:

```bash
cd lean
lake env lean Main.lean
```

Use `lake build` when explicitly asked to verify the whole Lean project.

When using the `lean_check` tool, prefer the `kern` runner when the experiment is intended to measure the isolated execution environment. Use the `direct` runner when explicitly comparing against the non-sandboxed baseline.

## Experiment logging

Experiment events are recorded in `experiments/events.jsonl`.

The log contains:

* `run_start` events for the beginning of theorem-solving tasks;
* `lean_check` events for individual Lean verification attempts;
* `run_finish` events for the end of theorem-solving tasks.

Do not manually edit or delete experiment events during an experiment unless explicitly instructed.

The event log is raw experimental data. Derived metrics such as success rate, checks to success, and time to success should be computed separately rather than written into the event log.

## Scope

Keep changes minimal.

Do not introduce additional frameworks, agents, external services, web searches, or custom automation unless explicitly requested.

The purpose of this experiment is to study a simple, instrumented Pi → Lean feedback loop, including:

* iterative Lean verification;
* isolated execution with Kern;
* reproducible experiment logging;
* baseline performance measurements.

Do not add additional instrumentation or experiment metrics unless explicitly requested.

## Reporting

When a proof succeeds, report that Lean accepted the proof.

When a proof cannot be completed, report:

* what was attempted;
* the latest Lean error;
* what remains unresolved.

Do not claim mathematical success without Lean verification.

When completing an experiment run, report whether the run ended in `success`, `failure`, or `aborted`.
