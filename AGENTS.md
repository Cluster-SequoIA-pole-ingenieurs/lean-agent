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

> **Call `experiment_start` first — before any reasoning.**
>
> The moment you have identified the benchmark file and read the theorem name and
> statement, call `experiment_start` immediately. Do **not** start reasoning about
> the proof, do **not** plan strategies, do **not** look up lemmas or names, and
> do **not** try to write a proof that depends on Lean's feedback before the run is
> initialized. `experiment_start` is a cheap bookkeeping call: it records the run
> and prepares `lean/Main.lean`. Until it returns a valid `run_id` there is nothing
> to check, `lean/Main.lean` is not yet the working file, and any Lean-dependent
> reasoning you do beforehand is wasted context — it can neither be verified nor
> inform the proof. Initialize first; assign the returned `run_id`; only then read
> `lean/Main.lean` and begin proof development.

Steps:

1. Identify the requested benchmark file and inspect its theorem name and statement.
2. Call `experiment_start` with the benchmark path, theorem name, and requested runner.
3. Let `experiment_start` copy the benchmark into `lean/Main.lean` and prepare the editable regions.
4. Do not manually copy the benchmark or modify its source file.
5. After successful initialization, inspect `lean/Main.lean` to confirm the theorem statement and editable regions.

For example:

```text
experiment_start({
  benchmark_file: "lean/benchmarks/custom/level_2/sum_squares.lean",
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

On `experiment_finish`, the harness best-effort snapshots the run's final
working file to `lean/proofs/` (gitignored): a `<run_id>.lean` copy (with a
context header) and a `<run_id>.json` metadata sidecar. This is write-only
output for human inspection; the working file itself (e.g. `lean/Main.lean`)
remains unmodified by the copy.

Proof capture is **enabled by default** and can be turned off by the user via
the `LEAN_CAPTURE_PROOFS` environment variable (any of `0`/`false`/`no`/`off`).
The output directory can be overridden with `LEAN_PROOFS_DIR` (default
`lean/proofs`).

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

### Mathlib API discovery — do this BEFORE starting the proof

The single biggest source of wasted check rounds is guessing Mathlib lemma names, types, and argument order.

**Rule: if you're uncertain about a lemma's name, type, or argument order, `#check` it in the auxiliary-declaration region *before* writing any proof code.**

```lean
#check <lemma_name>
```

**When checking declarations:**
1. Place `#check <name>` in the auxiliary-declaration region (outside the proof)
2. Run `lean_check` to see the type signature
3. Note the argument order and return type
4. Remove the `#check` line before the final submission

**Key principles:**

- **Mathlib naming doesn't always match intuition.** There is no `eq_two_or_one` for primes — the actual name is `eq_two_or_odd`. When a lemma name feels wrong, try `#check` or search with `grep` before assuming you've misremembered.

- **`#check` is free.** A single `#check` costs zero proof attempts but can prevent multiple failed rounds. Always use it when in doubt.

- **Note the argument order.** Mathlib lemma signatures are not always obvious from their names. For example, `eq_one_or_self_of_dvd` takes the divisor `m` as a separate argument *before* the divisibility proof `hm`.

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

### Timeout handling and runner selection

A `lean_check` timeout does not necessarily indicate an incorrect or overly complex proof.

In particular, `timeout` with `Exit code: none` does not establish whether the time was spent initializing the environment, loading dependencies, elaborating the proof, executing tactics, or checking the resulting term.

When a check times out:

1. Inspect the available execution output and determine whether the failure appears related to environment initialization, dependency loading, proof elaboration, or tactic execution.
2. If the cause is unclear, retry with the same runner and a reasonable timeout increase, provided the experiment configuration allows it.
3. Keep the runner selected for the experiment. Do not switch between `direct` and `kern` during an experiment to work around a timeout. If a runner-specific issue is suspected, report it and request or wait for an explicitly configured comparison.
4. If the timeout appears related to proof elaboration or tactic execution, inspect the proof and consider simpler alternatives.
5. Use theorem-discovery tactics such as `exact?` and `apply?` when they are likely to identify an existing Mathlib result, not as automatic remedies for timeouts.

Prefer simple proofs and avoid unnecessary dependencies, expensive automation, or repeated searches.

Do not classify a proof as mathematically unsuccessful solely because a runner timed out. If the timeout prevents verification, report the experiment as unresolved or `aborted`, according to the experiment's outcome.

Keep the runner and timeout configuration fixed throughout an experiment. Record any configuration changes explicitly. Results obtained with different runners or configurations should be treated as separate experimental conditions.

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

## 7.5. Proof development best practices

When developing proofs, follow these guidelines to minimize failed check rounds:

### Avoid nested `have` blocks where inner tactics close their own goals

When a tactic block fully closes its subgoal, Lean reports `"No goals to be solved"` — a diagnostic artifact that clutters output and wastes a check round.

**Bad — nested `by` blocks leaving nothing for the parent:**
```lean
have hk : ∃ k, n = 2 * k + 1 := by
  use (n - 1) / 2
  have : n = 2 * ((n - 1) / 2) + 1 := by
    omega  -- closes here, parent block has nothing left
  omega  -- same
```

**Better — flatten into a single block or keep facts flat when referenced later:**
```lean
have hk : ∃ k, n = 2 * k + 1 := by use (n - 1) / 2; omega
have h_even : 2 ∣ n ^ 2 + 1 := by rw [hk]; use _; ring
```

### Use pipe syntax for `rcases` / `cases` branches

When branching on a disjunction `P ∨ Q`, use `|` to separate case names:

**Correct:**
```lean
rcases Nat.Prime.eq_two_or_odd hn with hn2 | hnodd  -- pipe separator
cases h_disj with h1 h2  -- two-line form is also valid
```

**Incorrect (silent parse, later error):**
```lean
rcases h_disj with h1 h2  -- missing |, causes "unexpected identifier" later
```

### Confirm lemma argument order before applying

Mathlib lemma signatures can be non-obvious. When a tactic reports a type mismatch, check:
1. Does the lemma take the value as the first or second argument?
2. Is the hypothesis (e.g., a divisibility proof) the first or second argument?

For `Nat.Prime.eq_one_or_self_of_dvd`: the divisor `Nat` comes first, then the divisibility hypothesis:
```lean
hprime.eq_one_or_self_of_dvd 2 h_even  -- 2 is the divisor, h_even proves 2 ∣ n^2+1
```

### Prefer direct tactics over named intermediate facts

Each `have` declaration introduces a name that must be referenced later. For proofs that only need the fact once, prefer inline tactics:

**Over-engineered:**
```lean
have hn3 : n ≥ 3 := by linarith
have hn9 : n ^ 2 ≥ 9 := by nlinarith
omega  -- references nothing above, they were just dead weight
```

**Leaner:**
```lean
omega  -- omega can use all available hypotheses directly
```

### Read the full error output before editing

The Lean output interleaves `"No goals to be solved"` (from empty tactic blocks) with the actual unsolved goal. Always locate the `unsolved goals` section to find the real error. Chasing empty-block errors in isolation wastes check rounds.

### `norm_num` and `ring` have known limitations

`norm_num` cannot evaluate expressions containing free variables.
`ring` and `ring_nf` do not handle `Nat` division (`/`) because
it is not a ring operation in `Nat`. When a rewrite has not yet
substituted away free terms, these tactics will fail.

**Workarounds:** substitute away free variables first with `rw [hk]`,
then use `ring`. When `ring` cannot handle the expression (e.g.
`Nat` division), provide an explicit witness via `use <polynomial>`.

```lean
have h : 2 ∣ n ^ 2 + 1 := by
  rw [hk]; use 2 * k ^ 2 + 2 * k + 1; ring
```

### Beware of `simp` loops on rewrite-heavy lemmas

Many Mathlib lemmas (e.g., `Nat.add_mod`, `Nat.mul_mod`) are `simp` rules.
`simp` can loop on expressions like `(a + b) % n` where each expansion
produces a sub-expression matching the same pattern.

**Bad — unbounded `simp` can loop:**
```lean
simp [Nat.add_mod, Nat.mul_mod]  -- may loop
```

**Good — use `rw` for one-shot rewrites:**
```lean
rw [Nat.add_mod, Nat.mul_mod]
norm_num
```

**Good — `simp only` with the minimal set (no global simp lemmas used):**
```lean
simp only [Nat.pow_two]
norm_num
```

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
