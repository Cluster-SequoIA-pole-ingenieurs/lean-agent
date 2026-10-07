# Lean Agent Project

This repository is a small experimental environment for using Pi as an agent to solve Lean 4 theorem-proving tasks.

## Project setup

* Lean 4 is used with Mathlib.
* The Lean project is located in `lean/`.
* The main working file is `lean/Main.lean`.
* Benchmark theorem statements are stored in `lean/benchmarks/`.
* The project uses the Lean toolchain specified by `lean/lean-toolchain`.
* Lake manages the Lean project and its dependencies.

## Problem statement

The theorem statement being solved is fixed by the human or by the selected benchmark.

**Do not modify, weaken, strengthen, or otherwise change the theorem statement.**

In particular:

* Do not change the theorem's name.
* Do not change its hypotheses.
* Do not change its conclusion.
* Do not add assumptions.
* Do not remove assumptions.
* Do not replace the problem with an easier equivalent problem.
* Do not modify benchmark source files.

Only modify the proof of the theorem in the working file.

## Benchmark workflow

Benchmarks are immutable reference problems stored under:

```text
lean/benchmarks/
├── level_0/
├── level_1/
├── level_2/
├── level_3/
└── level_4/
```

When the user asks to solve a benchmark, for example:

```text
Solve benchmarks/level_2/sum_squares.lean
```

follow this workflow:

1. Identify the requested benchmark file.
2. Inspect the benchmark statement.
3. Copy the benchmark file to `lean/Main.lean`.
4. Do not modify the original benchmark file.
5. Start an experiment run using `experiment_start`.
6. Inspect the fixed theorem statement in `lean/Main.lean`.
7. Modify only its proof.
8. Use `lean_check` to verify each proof attempt.
9. Iterate based on the actual Lean output.
10. When the theorem is accepted by Lean, finish the experiment with `experiment_finish` and status `success`.
11. If the theorem cannot be completed, finish the experiment with status `failure` or `aborted` as appropriate.

The benchmark should therefore remain unchanged throughout the experiment.

The copy into `Main.lean` is part of experiment setup, but the experiment run itself starts after the benchmark has been instantiated in the working file.

For non-benchmark experiments, the human may provide a fixed theorem directly in `Main.lean`. In that case, start the experiment on the existing working file.

## Experiment runs

An experiment run corresponds to one theorem-solving task.

A Pi session may contain multiple experiment runs:

```text
Pi session
├── Run 1 — sum_squares
│   ├── Lean check 1
│   ├── Lean check 2
│   └── Lean check 3 → success
├── Run 2 — gcd_commutative
│   ├── Lean check 1
│   └── Lean check 2 → success
└── Run 3 — ...
```

Use `experiment_start` to create a run before attempting proofs.

The returned `run_id` must be passed to every subsequent `lean_check` call belonging to that experiment.

When the experiment ends, call `experiment_finish` with the same `run_id`.

Do not reuse a `run_id` across different theorem-solving tasks.

## Proof workflow

For every proof attempt:

1. Inspect the current Lean file and theorem statement.
2. Propose or modify the proof.
3. Run `lean_check`.
4. Inspect the actual Lean output.
5. If Lean reports an error, correct the proof based on that error.
6. Repeat until Lean accepts the proof or a genuine blocker is reached.

Do not consider a proof successful because it looks mathematically plausible.

A proof is successful only when Lean accepts it.

Do not silently change the theorem statement to make a proof succeed.

## Lean checking

The `lean_check` tool supports two runners:

* `direct`: checks the file directly using the project's Lake environment.
* `kern`: checks the file inside the isolated Kern sandbox.

Use the runner requested by the experiment configuration.

When no runner is explicitly requested, use the default configured by the tool.

For direct manual checking, from the project root:

```bash
cd lean
lake env lean Main.lean
```

Use `lake build` only when explicitly asked to verify the whole Lean project.

## Kern isolation

The Kern runner provides an isolated execution environment for Lean checks.

The Lean/Mathlib environment is contained in the prebuilt Kern image. The theorem file is mounted into the container as read-only.

Do not attempt to install dependencies or access the network from inside the proof-checking environment.

The absence of network access is intentional and is part of the local-first experiment design.

## Experiment logging

Experiments are logged to:

```text
experiments/events.jsonl
```

The log contains raw events such as:

* `run_start`
* `lean_check`
* `run_finish`

Every `lean_check` event should reference its experiment `run_id` when it belongs to an active experiment.

Raw event logs are measurement data. Do not manually edit them during an experiment.

Derived metrics such as success rate, checks to success, and time to success should be computed separately from the raw event log.

## Scope

The purpose of this experiment is to study a simple, instrumented Pi → Lean feedback loop.

The initial scope includes:

* iterative LLM → Lean verification;
* benchmark-based evaluation;
* reproducible experiment runs;
* raw experiment logging;
* direct versus Kern execution;
* baseline performance measurements.

Do not introduce additional frameworks, agents, external services, web searches, or custom automation unless explicitly requested.

The project should remain deliberately small and understandable.

## Reporting

When a proof succeeds:

* report that Lean accepted the proof;
* report the experiment result;
* preserve the corresponding experiment log.

When a proof cannot be completed, report:

* what was attempted;
* the latest Lean error;
* what remains unresolved;
* the final experiment status.

Do not claim mathematical success without Lean verification.

A successful Lean check establishes that Lean accepts the formal artifact. It does not by itself establish that the formalization matches the intended mathematical statement; that remains subject to human verification.
