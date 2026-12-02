# MiniF2F campaign prompt

A short, generic instruction to run a chunked-session evaluation campaign.
Adapt the placeholders per campaign; the harness rules (target theorems,
`EVOLVE` regions, sorry-free proofs, one active run at a time) live in
`AGENTS.md`, so they are not repeated here.

```text
Evaluate the chunked MiniF2F campaign in <campaign>.jsonl (see AGENTS.md for
harness rules — target theorems, EVOLVE regions, sorry-free, one run at a time).

Read the manifest and run the rows with "chunk": <N>, in ascending "index"
order. For each row, call `experiment_start` **immediately — before any proof
reasoning** — the instant you have read the row's theorem name and statement. Do
not plan the proof, look up lemmas, or attempt anything Lean-dependent before
the run is initialized; reasoning prior to `experiment_start` cannot be verified
and wastes context. Then for each row:
  experiment_start(benchmark_file=<row.benchmark_file>, theorem_name=<row.theorem_name>)
  → prove it (edit only the EVOLVE blocks) with lean_check, stopping after
    <row.budget.max_checks> checks or <row.budget.max_seconds>s elapsed
  → experiment_finish(run_id, "success") if Lean verifies, else "failure".

Solve each theorem independently; don't read lean/proofs/ or reuse prior proofs.
Keep the runner (direct) fixed. Afterward, report a per-theorem table of
status + checks used (no aggregation — just the results).
```

The Python aggregation steps are run by the human outside the prover session
(the prover has no `bash`/`write` access).

## Placeholders
- `<campaign>.jsonl` — the manifest produced by `evaluate_minif2f.py plan`.
- `<N>` (chunk) — session number to run (default chunk size 25).

## Workflow
```bash
# 1. Select a subset and assign budgets -> campaign.jsonl
python3 scripts/evaluate_minif2f.py plan --category mathd_algebra \
    --limit 10 --max-checks 100 -o campaign.jsonl

# 2. Paste the prompt above into the prover's Pi session; the prover runs
#    each row's experiment, finishes with success/failure, and reports the
#    per-theorem table.

# 3. Aggregate and report (run by the human, outside the prover session)
python3 scripts/compute_metrics.py
python3 scripts/evaluate_minif2f.py report --budget-checks 100
```
