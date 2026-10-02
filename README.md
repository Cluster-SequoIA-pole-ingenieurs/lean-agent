# Lean Agent

Minimal experiment using Pi as an agent to solve a fixed Lean 4 theorem.

## Goal

The first experiment is deliberately simple:

```text
Human-fixed theorem
        ↓
       Pi
        ↓
 modify Main.lean
        ↓
   run Lean
        ↓
   Lean result
        ↓
   Pi interprets result
        ↓
 modify proof
        ↓
      ...
```

The objective is to observe the basic agent → Lean feedback loop before adding
custom tools, sandboxing, planning, multi-agent workflows, or other harness
components.

## Repository structure

```text
.
├── AGENTS.md
├── README.md
├── lean/
│   ├── Main.lean
│   ├── lakefile.toml
│   └── lean-toolchain
└── runs/
```

## Current experiment

The theorem in `lean/Main.lean` is fixed by the human.

The agent may modify the proof but must not modify the theorem statement.

A successful result requires Lean to accept the proof.

## First experiment

From the repository root, start Pi in this directory and ask it to solve the
theorem in `lean/Main.lean`.

The agent should:

1. inspect the theorem;
2. modify only its proof;
3. run Lean;
4. inspect any errors;
5. iterate;
6. stop when Lean accepts the theorem.

## Next stages

This repository will eventually be extended with:

* a structured `lean_check` tool;
* execution through Kern;
* experiment logging and metrics;
* human verification;
* evaluation on larger sets of problems.

These components are intentionally not part of the first experiment.
