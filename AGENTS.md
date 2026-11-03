# Lean Agent Project

This repository is a small experimental environment for using Pi as an agent to solve Lean 4 theorem-proving tasks.

## 1. Project setup

* Lean 4 is used with Mathlib.
* The Lean project is located in `lean/`.
* The main working file is `lean/Main.lean`.
* Benchmark theorem statements are stored in `lean/benchmarks/`.
* The project uses the Lean toolchain specified in `lean/lean-toolchain`.
* Lake manages the Lean project and its dependencies.

## 2. Problem integrity

The theorem statement being solved is fixed by the human or by the selected benchmark.

**Never modify, weaken, strengthen, or otherwise change the target theorem.**

In particular:

* Do not change the theorem's name, hypotheses, or conclusion.
* Do not add or remove assumptions.
* Do not replace the problem with an easier equivalent problem.
* Do not modify benchmark source files.
* Do not modify imports or any content outside the designated editable regions, unless explicitly authorized by the human.

Only modify the permitted auxiliary-declaration and proof regions described below.

## 3. Editable regions

The experiment setup prepares the target theorem file with two designated editable regions:

1. **Auxiliary-declaration region:** for helper lemmas, definitions, and other supporting declarations.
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

### Auxiliary declarations

Use this region for supporting declarations needed by the proof, such as helper lemmas and definitions.

Auxiliary declarations must:

- Support the original problem without replacing it with an easier one.
- Not introduce `sorry`, `admit`, or other mechanisms that circumvent proof obligations.
- Not introduce unapproved axioms or use `unsafe` declarations to bypass verification.

### Proof region

Use this region for the target theorem's proof.

The initial `sorry` is only a placeholder. Replace it with an actual proof.

Neither `sorry` nor `admit` is an acceptable final proof, whether used directly or hidden behind auxiliary declarations.

### Editing restrictions

**Each `edit` operation must modify only one editable region.**

* An edit entirely inside either region is permitted.
* A single edit spanning both regions is not permitted.
* An edit modifying content outside the editable regions is not permitted.
* Do not remove, rename, move, or modify the boundary markers.
* Do not include `-- EVOLVE-BLOCK-START` or `-- EVOLVE-BLOCK-END` in an edit's `oldText`. Target only the content lines between markers.
* Do not use another tool or editing mechanism to modify protected content or bypass the editing guard.

If both regions need changes, perform two separate edits.

Keep edits as small and localized as practical. If an edit is rejected, inspect the current file and revise it to remain within one permitted region.

If the markers are missing, malformed, duplicated, or inconsistent, do not attempt unrestricted repairs. Report the problem so the experiment setup can be corrected.

## 4. Experiment lifecycle

An experiment run corresponds to one theorem-solving task. A Pi session may contain multiple independent runs.

### Initialization

When asked to solve a benchmark:

1. Identify the requested benchmark file and inspect its theorem name and statement.
2. Call `experiment_start` with the benchmark path, theorem name, and requested runner.
3. Let `experiment_start` copy the benchmark into `lean/Main.lean` and prepare the editable regions.
4. Do not manually copy the benchmark or modify its source file.
5. After successful initialization, inspect `lean/Main.lean` to confirm the theorem statement and editable regions.

For example:

```text
experiment_start({
  benchmark_file: "lean/benchmarks/level_2/sum_squares.lean",
  theorem_name: "sum_squares",
  runner: "direct"
})
```

For non-benchmark experiments, the human may provide a fixed theorem in an existing Lean file. In that case, use `theorem_file` and `theorem_name` instead of `benchmark_file`.

Exactly one of `benchmark_file` and `theorem_file` must be supplied.

Do not modify the working file until initialization succeeds and a valid `run_id` has been returned. If initialization fails, resolve the reported issue and retry. Do not bypass experiment initialization or manually perform its file-preparation steps.

### Run management

* Use the returned `run_id` for every `lean_check` call belonging to that experiment.
* Do not reuse a `run_id` across different theorem-solving tasks.
* Call `experiment_finish` exactly once for each successfully initialized run.
* Use the same `run_id` when finishing the experiment.

The final status must reflect the actual outcome:

| Status    | Meaning                                                                                                                      |
| --------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `success` | Lean accepts the proof, no disallowed placeholders or assumptions remain, and all experiment success criteria are satisfied. |
| `failure` | The agent attempted the task but could not complete a valid proof.                                                           |
| `aborted` | The experiment was interrupted, cancelled, or stopped before a meaningful conclusion could be reached.                       |

## 5. Proof development and verification

For each proof attempt:

1. Inspect the current Lean file and target theorem.
2. Determine whether changes are needed in the auxiliary-declaration region, the proof region, or both.
3. Make separate edits if both regions need changes.
4. Run `lean_check` using the active `run_id`.
5. Inspect the actual Lean output.
6. Correct errors based on the reported diagnostics.
7. Repeat until Lean accepts the proof or a genuine blocker is reached.

Do not consider a proof successful because it looks mathematically plausible.

A proof is successful only when:

* Lean accepts the final artifact.
* The target theorem is genuinely proved.
* No disallowed placeholders, assumptions, or verification shortcuts remain.
* The experiment's success criteria are satisfied.

Do not claim success solely because the file compiles. In particular, inspect the final proof and its auxiliary declarations to ensure that the target theorem does not rely on `sorry`, `admit`, or another disallowed mechanism.

### Mathlib lemma discovery

Do not rely on guessed Mathlib lemma names when their existence or type is uncertain.

When needed:

1. Place temporary `#check <name>` commands in the auxiliary-declaration region, not inside the proof's tactic block.
2. Run `lean_check` and inspect the output to confirm that the declarations exist and understand their types.
3. Use confirmed declarations in the proof.
4. Remove temporary diagnostic commands before marking the experiment successful.

Prefer checking a small number of relevant candidates over exhaustively guessing names. Do not introduce unnecessary checking steps when the relevant declarations are already known with sufficient confidence.

### Proof automation

Standard Lean and Mathlib tactics are allowed, including:

* Theorem application and rewriting: `exact`, `apply`, `rw`.
* Simplification: `simp`.
* Arithmetic automation: `omega`, `linarith`, `norm_num`.
* Algebraic normalization: `ring`.
* Automated proof search: `aesop`.
* Theorem discovery and proof suggestions: `exact?`, `apply?`, `aesop?`.

These are legitimate parts of the Lean/Mathlib environment and are not considered cheating.

Do not use external LLMs, web searches, or external proof databases to obtain solutions unless explicitly authorized by the human.

When practical, preserve information about the tactics used so benchmark results can distinguish explicit proof construction, theorem retrieval, and automated proof search.

## 6. Lean execution environment

The `lean_check` tool supports two runners:

* `direct`: checks the file using the project's Lake environment.
* `kern`: checks the file inside the isolated Kern sandbox.

Use the runner requested by the experiment configuration. If none is explicitly requested, use the tool's configured default.

### Kern isolation

The Kern runner provides an isolated execution environment:

* The Lean/Mathlib environment is contained in the prebuilt Kern image.
* The theorem file is mounted into the container as read-only.
* Do not attempt to install dependencies or access the network from inside the proof-checking environment.

Network isolation is intentional and part of the local-first experiment design.

## 7. Experiment logging and reproducibility

Experiments are logged to:

```text
experiments/events.jsonl
```

The log contains raw events such as:

* `run_start`
* `lean_check`
* `run_finish`

Every `lean_check` event belonging to an active experiment should reference its `run_id`.

Raw event logs are measurement data:

* Do not manually edit them during an experiment.
* Preserve the corresponding log when an experiment finishes.
* Compute derived metrics separately from the raw event log.

Examples of derived metrics include success rate, checks to success, and time to success.

## 8. Project scope and reporting

The purpose of this project is to study a simple, instrumented Pi → Lean feedback loop.

The initial scope includes:

* Iterative LLM → Lean verification.
* Benchmark-based evaluation.
* Reproducible experiment runs.
* Raw experiment logging.
* Direct versus Kern execution.
* Baseline performance measurements.

Do not introduce additional frameworks, agents, external services, web searches, or custom automation unless explicitly requested.

Keep the project deliberately small and understandable.

### Reporting results

When a proof succeeds, report:

* That Lean accepted the proof.
* The experiment result and final status.
* The number of Lean checks and elapsed time, when available.
* The corresponding experiment log.

When a proof cannot be completed, report:

* What was attempted.
* The latest relevant Lean error.
* What remains unresolved.
* The final experiment status.

**Do not claim mathematical success without Lean verification.**

A successful Lean check establishes that Lean accepts the formal artifact. It does not by itself establish that the formalization faithfully captures the intended mathematical statement or that the result is mathematically significant. These aspects remain subject to human verification.
