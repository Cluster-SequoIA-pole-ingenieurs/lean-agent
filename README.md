# Lean Agent

Minimal local-first experiment using Pi as an agent to solve fixed Lean 4 theorems, with Lean providing formal verification and Kern providing isolated execution.

## Goal

The project investigates a deliberately small agent → verifier feedback loop before introducing more complex harness components such as planning, multi-agent workflows, or recursive proof search.

The current architecture is:

```text
Human-fixed theorem
        │
        ▼
       Pi
        │
        ▼
 modify Main.lean
        │
        ▼
   lean_check / Lean
        │
        ▼
      Kern
        │
        ▼
 Lean 4 + Mathlib
        │
        ▼
   Lean result
        │
        ▼
       Pi
        │
        └────── iterate ──────►
```

The human fixes the theorem statement. The agent may modify the proof, but the statement itself is authoritative and must not be changed.

A proof is considered successful only when Lean accepts it.

## Project structure

```text
.

├── AGENTS.md
├── README.md
├── lean/
│   ├── Containerfile
│   ├── Main.lean
│   ├── proof.lean
│   ├── lakefile.toml
│   ├── lake-manifest.json
│   └── lean-toolchain
└── runs/
```

### Lean environment

The Lean project is pinned to:

```text
Lean 4.35.0-rc3
Mathlib commit: 282fbb865d53622ef7f9ef29f6763a0327ee6b5f
```

The exact dependency revisions are resolved in `lake-manifest.json`.

The project uses Lake for dependency management and execution. The preferred command for checking a theorem is:

```bash
lake env lean Main.lean
```

`lake env` ensures that Lean runs with the project's configured toolchain and dependencies rather than relying on a global Lean environment.

## Current experiment

The theorem in `lean/Main.lean` is fixed by the human.

The agent may modify only its proof.

It must not:

* change the theorem name;
* change the hypotheses;
* change the conclusion;
* add or remove assumptions;
* weaken or strengthen the statement;
* replace the problem with an easier equivalent problem.

The current experiment is intentionally small:

1. inspect the theorem;
2. propose or modify a proof;
3. run Lean;
4. inspect the actual Lean output;
5. correct the proof if necessary;
6. repeat until Lean accepts it or a genuine blocker is reached.

The agent must not consider a proof successful merely because it looks plausible.

## Pi feedback loop

The first end-to-end experiment already demonstrated the core loop:

```text
LLM
 │
 ▼
modify proof
 │
 ▼
Lean
 │
 ├── error ──► LLM
 │              │
 │              └── modify proof
 │
 └── success
```

Pi was able to make an incorrect first attempt, inspect the resulting Lean error, revise the proof, and eventually obtain a proof accepted by Lean.

This is the fundamental behavior the project aims to measure before adding more sophisticated agent architecture.

## Lean verification

For local development, from the `lean/` directory:

```bash
lake env lean Main.lean
```

A successful check produces no error and exits with code `0`.

The project does not currently rely on `lake build` for the theorem experiment because there is no build target that needs to be produced. The relevant operation is checking the theorem source directly with the project's Lake environment.

## Kern sandbox

The project now uses [Kern](https://github.com/getkern/kern) as the execution boundary for Lean.

Kern provides rootless, kernel-enforced isolation with namespaces, cgroup resource limits, a read-only/overlay filesystem, and network isolation. It is therefore suitable for testing the project's local-first execution model.

The intended separation is:

```text
IMMUTABLE IMAGE
┌──────────────────────────────────┐
│ Lean 4.35.0-rc3                 │
│ Lake                             │
│ Mathlib                          │
│ Mathlib build cache              │
│ pinned dependencies              │
└────────────────┬─────────────────┘
                 │
                 │ current theorem
                 ▼
          Main.lean / workspace
                 │
                 ▼
        lake env lean Main.lean
```

The image contains the execution environment.

The theorem/proof being worked on should remain outside the image and eventually be mounted into the sandbox. This allows Pi to modify the proof without rebuilding the Lean environment.

## Reproducible Lean image

The image is built from:

```text
lean/Containerfile
```

It installs Lean through `elan`, copies the project configuration and manifest, retrieves the precompiled Mathlib cache, and verifies the project during the image build.

Mathlib recommends `lake exe cache get` to retrieve precompiled `.olean` artifacts rather than recompiling Mathlib from scratch.

Build:

```bash
cd lean

kern build \
  -t lean-agent:4.35.0-rc3 \
  -f Containerfile \
  .
```

The resulting image currently has a size of approximately:

```text
lean-agent:4.35.0-rc3    10.8G
```

The large image size is expected: it contains the Lean toolchain, Mathlib, and its compiled artifacts. Image size should not be confused with runtime memory consumption.

## Running Lean inside Kern

The image has been successfully tested through Kern.

A representative proof execution is:

```bash
kern box lean-test \
  --image lean-agent:4.35.0-rc3 \
  --memory 1g \
  --net none \
  --read-only \
  --timeout 30 \
  --verbose \
  -- lake env lean Main.lean
```

The default Kern memory limit was insufficient and caused the Linux OOM killer to terminate the Lean workload. Increasing the box limit to 1 GiB was sufficient for the current theorem.

The current validated execution constraints are therefore:

```text
network:       isolated / no outbound network
filesystem:    read-only
timeout:       30 seconds
memory:        1 GiB minimum validated
```

This is an important distinction from the image build: the build requires considerably more resources, while the actual theorem check currently works within a 1 GiB memory cap.

Kern's resource limits are part of the experimental setup rather than merely an implementation detail.

## Security boundary

The intended execution model is:

```text
Pi / LLM
   │
   │ candidate proof
   ▼
lean_check
   │
   ▼
Kern sandbox
   │
   ├── no outbound network
   ├── read-only root filesystem
   ├── CPU / memory limits
   ├── process limits
   └── isolated namespaces
   │
   ▼
Lean 4 + Mathlib
   │
   ▼
verified / rejected proof
```

The LLM should not be given unrestricted control over the host shell as part of the final architecture.

In particular, a future `lean_check` interface should expose a constrained operation such as:

```text
lean_check(file="Main.lean")
```

rather than allowing the model to provide an arbitrary shell command.

The checker itself should determine how Lean is executed inside Kern.

## Current `lean_check` design

A minimal `lean_check` extension has already been prototyped with explicit result states:

```text
success
error
timeout
cancelled
infrastructure_error
```

The current direct execution path is conceptually:

```text
Pi
 │
 ▼
lean_check
 │
 ▼
lake env lean Main.lean
```

The next execution backend is:

```text
Pi
 │
 ▼
lean_check
 │
 ▼
Kern
 │
 ▼
lake env lean Main.lean
```

The `lean_check` interface should eventually hide the difference between these runners:

```text
lean_check
   │
   ├── DirectRunner
   │       └── Lean
   │
   └── KernRunner
           └── Kern → Lean
```

This will make it possible to compare direct and sandboxed execution while keeping the agent interface unchanged.

## Initial validation

The current prototype has validated:

* Pi can autonomously iterate on a Lean proof;
* Lean detects incorrect proof attempts;
* Pi can use Lean's error output to revise the proof;
* the Lean project is pinned to a reproducible Lean/Mathlib environment;
* Mathlib's precompiled build cache can be embedded in the execution image;
* the Lean image builds successfully with Kern;
* Lean can execute inside a Kern box;
* outbound networking can be disabled;
* the filesystem can be made read-only;
* the Lean workload respects Kern's memory limit;
* a 1 GiB memory cap is sufficient for the current theorem;
* a 30-second execution timeout is supported.

These are infrastructure milestones, not yet evidence of performance on difficult mathematics.

## Experimental ladder

The project will grow incrementally:

### Stage 1 — Minimal agent loop

```text
Pi + LLM + Lean
```

Already demonstrated.

### Stage 2 — Structured Lean checker

```text
Pi + LLM
      │
      ▼
lean_check
      │
      ▼
Lean
```

The checker provides structured success/error/timeout results.

### Stage 3 — Sandboxed execution

```text
Pi + LLM
      │
      ▼
lean_check
      │
      ▼
Kern
      │
      ▼
Lean + Mathlib
```

The Kern execution path is now working.

### Stage 4 — Instrumentation

Record:

* proof attempts;
* Lean checks;
* Lean errors;
* number of iterations;
* wall-clock time;
* Lean execution time;
* timeout rate;
* memory limit;
* token usage;
* sandbox startup overhead.

### Stage 5 — Human verification

A Lean-accepted proof becomes a **candidate result**.

Human reviewers then assess:

* whether the formal statement corresponds to the intended mathematical problem;
* whether assumptions are appropriate;
* whether the proof is mathematically meaningful;
* whether the formalization contains unintended loopholes;
* whether the result is worth retaining.

Kernel acceptance and human acceptance are therefore separate evaluation layers.

### Stage 6 — Larger evaluations

Evaluate on:

* standard Lean/formal-mathematics benchmarks;
* collections of progressively harder theorems;
* selected open problems;
* partial or conditional formalizations where appropriate.

Only after the minimal system is measured should more sophisticated agent mechanisms be introduced.

## Future architecture

The longer-term target is:

```text
                 Human
                   │
                   │ fixed statement
                   ▼
             ┌───────────┐
             │    Pi     │
             │  Agent    │
             └─────┬─────┘
                   │
                   ▼
             ┌───────────┐
             │lean_check │
             └─────┬─────┘
                   │
                   ▼
             ┌───────────┐
             │   Kern    │
             │  sandbox  │
             └─────┬─────┘
                   │
                   ▼
          ┌─────────────────┐
          │ Lean 4 + Mathlib│
          └────────┬────────┘
                   │
                   ▼
              Lean result
                   │
                   ▼
                  Pi
                   │
              iterations
                   │
                   ▼
          Candidate proof
                   │
                   ▼
              Human review
```

Potential later extensions include:

* subgoal tracking;
* structured proof-state extraction;
* proof planning and decomposition;
* persistent experiment logs;
* multiple proof attempts;
* parallel proof search;
* reviewer/critic agents;
* local open-weight LLMs;
* benchmark evaluation;
* human-acceptance measurements.

These are deliberately postponed until the minimal loop and its execution characteristics are understood.

## Design principles

The project currently follows these principles:

1. **Human-fixed specification**
   The theorem statement is fixed before the agent starts.

2. **Formal verification**
   A candidate proof is successful only if Lean's kernel accepts it.

3. **Human semantic verification**
   Lean acceptance does not replace human judgment about the statement and its mathematical meaning.

4. **Local-first execution**
   Proof runs should not require external services or outbound network access.

5. **Explicit security boundary**
   Model-generated code should execute inside Kern rather than directly on the host.

6. **Reproducibility**
   Lean, Mathlib, and dependency versions are pinned.

7. **Minimalism**
   Do not introduce sophisticated agent infrastructure until simpler mechanisms have been measured.

8. **Separation of environment and problem**
   The immutable execution image contains Lean/Mathlib; the current theorem/proof remains mutable.

## Status

**Current status: early working prototype**

```text
✓ Lean 4.35.0-rc3 + Mathlib environment
✓ Exact dependency manifest
✓ Pi theorem-solving loop
✓ Lean error → Pi iteration loop
✓ Structured lean_check prototype
✓ Kern installation and host validation
✓ Reproducible Lean/Kern image
✓ Lean execution inside Kern
✓ Network isolation
✓ Read-only execution
✓ 30 s timeout
✓ 1 GiB memory cap validated
□ Mount mutable theorem workspace into immutable image
□ Kern-backed lean_check runner
□ Experiment logging
□ Baseline metrics
□ Local LLM
□ Human verification workflow
□ Benchmark evaluation
□ Open-problem experiments
```
