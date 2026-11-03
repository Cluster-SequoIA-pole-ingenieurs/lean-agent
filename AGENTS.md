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
* Do not remove imports or change other parts of the file outside the designated editable regions.
* Do not add imports, unless explicitly asked by the human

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

Auxiliary declarations must not introduce `sorry`, `admit`, or other mechanisms that circumvent proof obligations.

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

Do not treat `sorry` or `admit` as a completed proof. They are only placeholders indicating where the proof must be supplied.

### Editing restrictions

**Each `edit` operation must modify only one editable region.**

The auxiliary-declaration region and the proof region are separate, even though both belong to the same theorem-solving task.

Consequently:

* An edit entirely inside the auxiliary-declaration region is permitted.
* An edit entirely inside the proof region is permitted.
* A single edit that spans both regions is not permitted.
* An edit that modifies text outside the editable regions is not permitted.
The two-edit restriction exists because an editing guard prevents modification of the theorem statement, which lies between the two editable regions. An edit spanning both regions could alter or bypass that guard.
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

1. Identify the requested benchmark file and inspect its theorem statement and name.
2. Call `experiment_start` with the benchmark path, target theorem name, and desired runner. For example:

   ```text
   experiment_start({
     benchmark_file: "lean/benchmarks/level_2/sum_squares.lean",
     theorem_name: "sum_squares",
     runner: "direct"
   })
   ```

3. Let `experiment_start` copy the benchmark into `lean/Main.lean` and prepare the editable regions. **Do not copy the file manually or modify the original benchmark.**
4. If initialization succeeds, inspect `lean/Main.lean` to confirm the fixed theorem statement and prepared editable regions.
5. Modify only the permitted editable regions, following the editing restrictions below.
6. Use `lean_check` with the returned `run_id` to verify each proof attempt.
7. Iterate based on the actual Lean output.
8. When Lean accepts the proof and it satisfies the experiment's success criteria, call `experiment_finish` with the same `run_id` and status `success`.
9. If the theorem cannot be completed, finish the run with status `failure` or `aborted`, as appropriate.

| Status | Meaning |
|---|---|
| `success` | Lean accepts the proof, with no disallowed placeholders or assumptions, and all experiment success criteria are satisfied. |
| `failure` | The agent attempted the task but could not complete a valid proof. |
| `aborted` | The experiment was interrupted, cancelled, or stopped before a meaningful conclusion could be reached. |


The benchmark source must remain unchanged throughout the experiment. Copying and preparing the working file are responsibilities of `experiment_start`, not the agent.

For non-benchmark experiments, the human may provide a fixed theorem in an existing Lean file. In that case, call `experiment_start` with `theorem_file` and `theorem_name`. The `theorem_file` argument is required for non-benchmark tasks; do not use `benchmark_file` for them. The tool prepares the working file and its editable regions.

Exactly one of `benchmark_file` and `theorem_file` must be supplied to `experiment_start`.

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

Call `experiment_start` to create a run before attempting proofs.

- Supply the correct target theorem name. Inspect the benchmark or working file rather than guessing.
- For benchmarks, supply `benchmark_file`; for non-benchmark tasks, supply `theorem_file`.
- Use the returned `run_id` for every `lean_check` call belonging to that experiment.
- When the experiment ends, call `experiment_finish` with the same `run_id` and the appropriate status: `success`, `failure`, or `aborted`.
- Do not reuse a `run_id` across different theorem-solving tasks.
- If initialization fails, resolve the reported issue and retry setup. Do not bypass experiment initialization or manually perform its file-preparation steps.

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

## Mathlib lemma discovery

Do not rely on guessed Mathlib lemma names when their existence or type is uncertain.

When needed:

1. Place temporary `#check <name>` commands in the auxiliary-declaration region, not inside the proof's tactic block.
2. Run `lean_check` and inspect the output to confirm that the constants exist and understand their types.
3. Use the confirmed declarations in the proof.
4. Remove temporary diagnostic commands before marking the experiment successful.

For theorem discovery, prefer checking a small number of relevant candidates rather than exhaustively guessing names.

Use Lean's proof-search facilities, such as `exact?`, `apply?`, or `aesop?`, where appropriate.

Do not introduce unnecessary checking steps when the relevant declarations are already known with sufficient confidence.

## Lean checking

The `lean_check` tool supports two runners:

* `direct`: checks the file directly using the project's Lake environment.
* `kern`: checks the file inside the isolated Kern sandbox.

Use the runner requested by the experiment configuration.

When no runner is explicitly requested, use the default configured by the tool.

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
