# Lean Agent

Minimal local-first experiment using Pi as an agent to solve fixed Lean 4 theorems, with Lean providing formal verification and Kern providing isolated execution.

The project investigates how far a deliberately small, local, security-conscious agent harness can go before introducing more sophisticated mechanisms such as planning, recursive decomposition, multi-agent workflows, or parallel proof search.

---

## Overview

The core loop is:

```text
                 Human

                   │
                   │ fixed theorem statement
                   ▼
              ┌─────────┐
              │   Pi    │
              │  Agent  │
              └────┬────┘
                   │
                   │ modify proof
                   ▼
              lean_check
                   │
                   ▼
              ┌─────────┐
              │  Kern   │
              │ sandbox │
              └────┬────┘
                   │
                   ▼
             Lean 4 + Mathlib
                   │
                   ▼
              Lean result
                   │
                   └──────► Pi
                              │
                              └── iterate
```

The **human fixes the mathematical statement**.

The agent may modify the proof, but the theorem statement is authoritative and must not be changed.

A proof is considered formally successful only when Lean accepts it.

A Lean-accepted proof is still only a **candidate result**: human verification is required to determine whether the formal statement correctly represents the intended mathematics.

---

## Project structure

```text
.
├── .pi/
│   └── extensions/
│       └── lean_check.ts
├── AGENTS.md
├── README.md
├── lean/
│   ├── Containerfile
│   ├── Main.lean
│   ├── lakefile.toml
│   ├── lake-manifest.json
│   └── lean-toolchain
└── runs/
```

### Main components

| Component        | Role                                                      |
| ---------------- | --------------------------------------------------------- |
| **Pi**           | Agent runtime and LLM interaction                         |
| **lean_check**   | Controlled interface for checking Lean files              |
| **DirectRunner** | Runs Lean directly through the project's Lake environment |
| **KernRunner**   | Runs Lean inside an isolated Kern sandbox                 |
| **Lean 4**       | Formal language and proof checker                         |
| **Mathlib**      | Mathematical library                                      |
| **Kern**         | Execution isolation and resource boundary                 |

---

# Setup

## 1. Lean environment

The Lean project is pinned to:

```text
Lean 4.35.0-rc3
Mathlib commit: 282fbb865d53622ef7f9ef29f6763a0327ee6b5f
```

The exact dependency revisions are stored in `lean/lake-manifest.json`.

From the project directory:

```bash
cd lean
lake exe cache get
lake env lean Main.lean
```

`lake env` ensures that Lean uses the project's configured toolchain and dependencies. It is preferred rather than invoking `lean` directly.

---

## 2. Kern

Kern is used as the execution boundary for Lean.

Check that it is available:

```bash
which kern
kern --version
kern doctor
```

Build the reproducible Lean image:

```bash
cd lean

kern build \
  -t lean-agent:4.35.0-rc3 \
  -f Containerfile \
  .
```

The image contains:

* the Lean toolchain;
* Lake;
* Mathlib;
* pinned dependencies;
* compiled Mathlib artifacts.

The current theorem file remains outside the image and is mounted into the sandbox when Lean is executed.

The current image is approximately 10.8 GB because it contains the Lean/Mathlib build environment. This should not be confused with the runtime memory requirement.

---

## 3. Pi

Pi should be started from the **repository root**, not from `lean/`.

```bash
cd /path/to/lean_agent
pi
```

The current `lean_check` extension determines the project root from `process.cwd()` and expects the Lean project to be located in:

```text
<project-root>/lean/
```

The extension is therefore currently intended to be used with Pi launched from the repository root.

---

## 4. Configure a custom LLM provider

Pi supports custom endpoints through:

```text
~/.pi/agent/models.json
```

Credentials can be stored in:

```text
~/.pi/agent/auth.json
```

Do **not** commit `auth.json` or API keys to the repository.

### Example: RAGaRenn

RAGaRenn provides an OpenAI-compatible endpoint. For this project we configured it using the OpenAI Chat Completions protocol.


### `~/.pi/agent/auth.json`

If not already done, create you API key by navigating to [the Ragarenn web interface](https://ragarenn.eskemm-numerique.fr/sso/ch@t/app) and selecting the the `Account` tab within the settings. The key must start by `sk-`.

Store the API key under the provider name:

```json
{
  "rennes": {
    "type": "api_key",
    "key": "YOUR_RENNES_API_KEY"
  }
}
```

The file should remain private. Pi normally creates `auth.json` with user-only permissions.

### `~/.pi/agent/models.json`

Configure the provider and model:

```json
{
  "providers": {
    "rennes": {
      "baseUrl": "https://ragarenn.eskemm-numerique.fr/sso/ch@t/api",
      "api": "openai-completions",
      "apiKey": "YOUR_RENNES_API_KEY",
      "models": [
        {
          "id": "mistral-small-4-119b-reasoning",
          "name": "Mistral Small Reasoning (Rennes)",
          "api": "openai-completions",
          "reasoning": true,
          "contextWindow": 128000,
          "type": "chat"
        }
      ]
    }
  }
}
```

Please refer to the Ragarenn web interface for adding more models. 

After starting Pi, the model can be selected with:

```text
/model
```

*Warning*: the Ragarenn service is sometimes unavailable and thus likely to throw 503 errors. 

### Alternative: environment variable

Credentials can also be supplied through an environment variable instead of storing them in `auth.json`. For example:

```bash
export RENNES_API_KEY="YOUR_RENNES_API_KEY"
```

and reference the variable from the model configuration:

```json
{
  "providers": {
    "rennes": {
      "baseUrl": "YOUR_RAGARENN_BASE_URL",
      "api": "openai-completions",
      "apiKey": "$RENNES_API_KEY",
      "models": [
        {
          "id": "mistral-small-4-119b-reasoning",
          "name": "Mistral Small Reasoning (Rennes)",
          "api": "openai-completions",
          "reasoning": true,
          "contextWindow": 128000,
          "type": "chat"
        }
      ]
    }
  }
}
```

This is particularly convenient for machines where credentials should not be persisted by Pi.

---

# Using the agent

This section is intended for someone who wants to give the system a mathematical problem rather than work on the infrastructure.

## 1. Write the theorem in `lean/Main.lean`

The theorem statement must be written and fixed by the human.

For example:

```lean
import Mathlib

example (a b c : ℝ) : a * b * c = b * (a * c) := by
  sorry
```

The important part is the proposition:

```lean
(a b c : ℝ) : a * b * c = b * (a * c)
```

The agent is responsible for replacing:

```lean
by
  sorry
```

with a valid proof.

The agent must **not** change the theorem statement.

---

## 2. Start Pi from the repository root

```bash
cd /path/to/lean_agent
pi
```

Select the desired model.

The agent has access to the `lean_check` tool.

---

## 3. Ask the agent to solve the theorem

A typical prompt is:

```text
Solve the theorem in lean/Main.lean.

Use lean_check to verify every proof attempt.
If Lean reports an error, inspect the error and iterate.
Do not consider the theorem solved until Lean accepts the proof.
```

The expected loop is:

```text
Read theorem
    │
    ▼
Propose proof
    │
    ▼
Modify Main.lean
    │
    ▼
lean_check
    │
    ├── error ──► inspect Lean error
    │                 │
    │                 ▼
    │             revise proof
    │                 │
    │                 └──────► lean_check
    │
    └── success
```

The agent can therefore make several unsuccessful attempts before reaching a proof accepted by Lean.

---

## 4. Choosing the execution backend

`lean_check` extension currently supports two runners.

### Direct execution

```text
runner = "direct"
```

This executes:

```text
lake env lean Main.lean
```

directly on the host.

### Kern execution

```text
runner = "kern"
```

This executes Lean inside the reproducible Kern environment.

Conceptually:

```text
lean_check
    │
    ▼
Kern box
    │
    ▼
lake env lean Main.lean
```

The Kern runner currently uses:

```text
network:    disabled
filesystem: read-only
timeout:    30 seconds
memory:     1 GiB
```

Only the current Lean source file is mounted into the image. The Lean/Mathlib environment remains immutable.

The agent interface is the same regardless of the selected runner.

---

## 5. Human verification

A successful Lean check means:

```text
Lean kernel accepted the proof
```

It does **not** automatically mean:

```text
The intended mathematical theorem was formalized correctly.
```

A human reviewer should therefore check:

* Does the Lean statement represent the intended mathematical problem?
* Are the hypotheses correct?
* Are any assumptions missing?
* Has the problem accidentally been weakened?
* Does the formalization contain an unintended loophole?
* Does the proof establish the result that was actually intended?
* Is the result mathematically meaningful?

The project deliberately separates:

```text
Formal verification
        │
        ▼
Lean accepts proof
        │
        ▼
Candidate result
        │
        ▼
Human semantic verification
        │
        ▼
Accepted mathematical result
```

---

# The Lean environment

The project uses Lake for dependency management.

The preferred command is:

```bash
cd lean
lake env lean Main.lean
```

A successful check produces no error and exits with code `0`.

The project does not currently rely on `lake build` for theorem experiments because there is no build target that needs to be produced. The relevant operation is checking the theorem source directly.

---

# Kern execution model

The Lean environment is separated from the mutable theorem being developed.

```text
Immutable image
┌─────────────────────────────────────┐
│ Lean 4.35.0-rc3                    │
│ Lake                                │
│ Mathlib                             │
│ pinned dependencies                 │
│ compiled build artifacts            │
└──────────────────┬──────────────────┘
                   │
                   │ mount Main.lean :ro
                   ▼
             /workspace/
                   │
                   ▼
          lake env lean Main.lean
```

This means that changing a proof does not require rebuilding the image.

The image is built once, while the current theorem/proof can be changed repeatedly by Pi.

---

# `lean_check`

The current extension exposes structured execution results:

```text
success
error
timeout
cancelled
infrastructure_error
```

The interface is deliberately small.

```text
                 lean_check
                     │
              ┌──────┴──────┐
              │             │
        DirectRunner    KernRunner
              │             │
              ▼             ▼
       lake env lean    Kern → Lean
```

This allows the agent-facing interface to remain stable while the execution backend changes.

It also makes it possible to compare:

* direct execution overhead;
* Kern startup overhead;
* Lean execution time;
* failure rates;
* timeout behavior;
* resource consumption.

---

# Evaluation

The project distinguishes several levels of success.

## 1. Formal success

Lean accepts the generated proof.

## 2. Specification fidelity

The proof solves the theorem that the human actually intended to state.

## 3. Human acceptance

A human reviewer considers the formalization and proof acceptable.

## 4. Research usefulness

For open problems, a result may be partial or conditional and still constitute useful progress.

Potential metrics include:

* proof success rate;
* number of proof attempts;
* number of Lean checks;
* number and type of Lean errors;
* iterations to success;
* wall-clock time;
* Lean execution time;
* token usage;
* timeout rate;
* sandbox startup overhead;
* memory consumption;
* human acceptance rate.

---

# Experimental roadmap

The project is intentionally developed incrementally.

### Stage 1 — Minimal agent loop

```text
Pi + LLM + Lean
```

### Stage 2 — Structured checker

```text
Pi + LLM
     │
     ▼
lean_check
     │
     ▼
Lean
```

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

### Stage 4 — Instrumentation

Measure proof attempts, Lean checks, errors, timing, tokens, and sandbox overhead.

### Stage 5 — Human verification

Introduce a structured review process separating Lean acceptance from human acceptance.

### Stage 6 — Larger evaluations

Evaluate on:

* standard Lean/formal-mathematics benchmarks;
* progressively harder theorem collections;
* selected open problems;
* partial or conditional formalizations.

### Stage 7 — More sophisticated agents

Only after the minimal system has been measured, consider:

* subgoal tracking;
* proof-state extraction;
* proof planning;
* recursive decomposition;
* persistent experiment logs;
* parallel proof search;
* critic/reviewer agents;
* local open-weight LLMs;
* multi-agent workflows.

---

# Design principles

### 1. Human-fixed specification

The theorem statement is fixed before the agent starts.

The agent must not silently modify, weaken, strengthen, or replace the problem.

### 2. Formal verification

A candidate proof is successful only when Lean accepts it.

### 3. Human semantic verification

Lean acceptance does not replace human judgment about the mathematical statement or its meaning.

### 4. Local-first execution

Proof runs should not require external services or outbound network access.

### 5. Explicit security boundary

Model-generated code should execute inside Kern rather than directly on the host.

### 6. Reproducibility

Lean, Mathlib, and dependency versions are pinned.

### 7. Separation of environment and problem

The immutable image contains Lean and Mathlib; the current theorem and proof remain mutable.

### 8. Minimalism

Sophisticated agent mechanisms should only be introduced after simpler mechanisms have been measured.

---

# Status

**Current status: working early prototype**

```text
✓ Lean 4.35.0-rc3 + Mathlib environment
✓ Exact dependency manifest
✓ Pi theorem-solving loop
✓ Lean error → Pi iteration loop
✓ lean_check Pi extension
✓ DirectRunner
✓ Reproducible Lean/Kern image
✓ Mutable Main.lean mounted into immutable image
✓ KernRunner

□ Experiment logging
□ Baseline metrics
□ Human verification workflow
□ Local LLM
□ Benchmark evaluation
□ Open-problem experiments
```

The current prototype demonstrates the infrastructure and feedback loop.

It does **not yet demonstrate strong performance on difficult mathematics**. The next objective is to measure the minimal system before adding additional agent complexity.
