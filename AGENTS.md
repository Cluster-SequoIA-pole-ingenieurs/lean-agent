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
* Do not change imports or other parts of the file outside the designated editable regions.

Only modify the permitted auxiliary-declaration and proof regions described below.

## Editable regions

The experiment setup prepares the target theorem file with two designated editable regions:

1. **Auxiliary-declaration region:** for additional declarations needed by the proof, such as helper lemmas and definitions.
2. **Proof region:** for the body of the target theorem's proof.

These regions are delimited by explicit markers:

```lean
-- EVOLVE-BLOCK-START
-- Auxiliary declarations go here.
-- EVOLVE-BLOCK-END

theorem target_theorem : target_statement := by
  -- EVOLVE-BLOCK-START
  sorry
  -- EVOLVE-BLOCK-END
```

The actual theorem name and statement depend on the selected task.

### Auxiliary-declaration region

Use this region for supporting declarations required to prove the target theorem.

Examples include:

- Helper lemmas.
- Auxiliary theorems.
- Definitions needed by the proof.
- Other supporting declarations that do not alter the target problem.

Do not use this region to replace or redefine the target problem with an easier one.

### Proof region

Use this region for the target theorem's proof.

The initial proof placeholder is `sorry`. Replace it with an actual proof attempt.

For example:

```lean
theorem my_theorem (n : ℕ) : n + 0 = n := by
  -- EVOLVE-BLOCK-START
  sorry
  -- EVOLVE-BLOCK-END
```

Do not treat `sorry` as a completed proof. It is only a placeholder indicating where the proof must be supplied.

### Editing restrictions

**Each `edit` operation must modify only one editable region.**

The auxiliary-declaration region and the proof region are separate, even though both belong to the same theorem-solving task.

Consequently:

* An edit entirely inside the auxiliary-declaration region is permitted.
* An edit entirely inside the proof region is permitted.
* A single edit that spans both regions is not permitted.
* An edit that modifies text outside the editable regions is not permitted.
* Do not remove, rename, move, or modify the boundary markers.
* Do not attempt to modify protected content by using another tool or an alternative editing mechanism.

If both regions need changes, perform **two separate edits**, one for each region.

Keep each edit as small and localized as practical. If an edit is rejected, inspect the current file and revise the edit so that it remains entirely within one permitted region.

The editing guard enforces these restrictions. Do not attempt to bypass it.

If the markers are missing, malformed, duplicated, or inconsistent, do not attempt to repair the file by unrestricted editing. Report the problem so that the experiment setup can be corrected.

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
5. Start an experiment run using `experiment_start`, supplying the target theorem's name.
6. Allow the experiment setup to prepare the working file and its editable regions.
7. Inspect the fixed theorem statement and the prepared editable regions in `lean/Main.lean`.
8. Modify only the permitted editable regions.
9. Use `lean_check` to verify each proof attempt.
10. Iterate based on the actual Lean output.
11. When the theorem is accepted by Lean and the proof satisfies the experiment's success criteria, finish the experiment with `experiment_finish` and status `success`.
12. If the theorem cannot be completed, finish the experiment with status `failure` or `aborted`, as appropriate.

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

Supply the correct target theorem name when starting an experiment. Do not guess the theorem name if it can be inspected in the working file or benchmark.

The returned `run_id` must be passed to every subsequent `lean_check` call belonging to that experiment.

When the experiment ends, call `experiment_finish` with the same `run_id`.

Do not reuse a `run_id` across different theorem-solving tasks.

## Proof workflow

For every proof attempt:

1. Inspect the current Lean file and theorem statement.
2. Identify whether the required change belongs in the auxiliary-declaration region, the proof region, or both.
3. If both regions need changes, make two separate edits.
4. Run `lean_check`.
5. Inspect the actual Lean output.
6. If Lean reports an error, correct the proof based on that error.
7. Repeat until Lean accepts the proof or a genuine blocker is reached.

Do not consider a proof successful because it looks mathematically plausible.

A proof is successful only when Lean accepts it and the experiment's success criteria are satisfied.

Do not silently change the theorem statement to make a proof succeed.

Do not claim success solely because the file compiles if the target theorem still relies on `sorry` or another mechanism that violates the experiment's proof requirements.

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

A successful Lean check establishes that Lean accepts the checked file. It does not, by itself, establish that the target theorem has been proved without placeholders or other disallowed assumptions. Inspect the final proof and apply the experiment's success criteria before reporting success.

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

* Iterative LLM → Lean verification.
* Benchmark-based evaluation.
* Reproducible experiment runs.
* Raw experiment logging.
* Direct versus Kern execution.
* Baseline performance measurements.

Do not introduce additional frameworks, agents, external services, web searches, or custom automation unless explicitly requested.

The project should remain deliberately small and understandable.

## Reporting

When a proof succeeds:

* Report that Lean accepted the proof.
* Report the experiment result.
* Preserve the corresponding experiment log.

When a proof cannot be completed, report:

* What was attempted.
* The latest Lean error.
* What remains unresolved.
* The final experiment status.

Do not claim mathematical success without Lean verification.

A successful Lean check establishes that Lean accepts the formal artifact. It does not by itself establish that the formalization matches the intended mathematical statement; that remains subject to human verification.
