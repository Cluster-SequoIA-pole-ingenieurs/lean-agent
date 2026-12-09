#!/usr/bin/env python3
"""Plan, preflight, and summarize chunked-session MiniF2F evaluations.

The *proving* is done by the Pi agent, one theorem per experiment run
(experiment_start -> solve -> experiment_finish), executed in chunked
sessions (many runs sharing a Pi conversation, but each run isolated by the
harness). This tool manages the campaign so it is reproducible and cheap to
inspect:

  plan     select an ordered theorem subset, assign a per-theorem truncation
           budget, and write campaign.jsonl (the contract the agent follows).
  check    preflight that each selected statement elaborates under local
           Mathlib (same check as scripts/smoke_test_minif2f.py).
  report   aggregate results from experiments/events.jsonl into per-category
           stats, including how many theorems were solved within the checks
           budget, and print a README-ready table. With --audit it also splits
           solved proofs into 'auto' (trivially dispatched by omega/ring/
           norm_num/simp...) vs 'substantive', by scanning the captured proof
           bodies in lean/proofs/ (see classify_proof).

Terminology (important for reporting)
-------------------------------------
A "pass" (pass@k) is one *independent solve attempt* per problem. It is NOT a
Lean check. In a chunked single-session harness each theorem's run is a single
attempt that may perform many `lean_check` round-trips; therefore the
measurable budget is the number of checks, not independent passes. This script
enforces and reports a *checks budget* (how many lean_check round-trips a run
is allowed before it must be finished with status `failure`). Genuine pass@k
would require fresh, state-free attempts per problem, which do not fit one
chunked session.

Reporting unit (report command)
-------------------------------
The report collapses all experiment runs onto *problems* (one per benchmark
file). A problem that was attempted several times counts as solved as soon as
at least one of its attempts (runs) succeeded ("best of n"); its reported
checks/time-to-success are those of the best (fewest checks) successful
attempt, and "mean attempts" is the average number of runs per problem in a
group. The TOTAL row additionally reports the *overall* median checks and
median time-to-success computed across all solved problems (all categories
combined).

Example workflow
----------------
1. python3 scripts/evaluate_minif2f.py plan --category mathd_algebra \\
       --limit 10 --max-checks 20 -o campaign.jsonl
2. Run the campaign in a Pi session: for each row of campaign.jsonl, do
   experiment_start -> solve (stop when Lean verifies, or after the row's
   max_checks lean_check calls) -> experiment_finish (success | failure).
3. python3 scripts/evaluate_minif2f.py report --budget-checks 20

Categories
----------
compute_metrics.py assigns each theorem to a *coarse* category (aime, algebra,
amc12, imo, imo-shortlist, induction, mathd-algebra, mathd-numbertheory,
numbertheory, other). The README results table uses *finer* name prefixes
(amc12 / amc12a / amc12b, imoshortlist). report can group either way:
--group category (coarse, matches summary.json by.category) or
--group prefix (finer, matches the README rows).
"""
import argparse
import json
import random
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

from compute_metrics import (
    build_runs,
    classify_benchmark,
    classify_category,
    compute_run_metrics,
    load_events,
)

PROJECT = Path(__file__).resolve().parent.parent
BENCH_ROOT = lambda: PROJECT / "lean" / "benchmarks" / "minif2f"


def raw_prefix(theorem_name: str) -> str:
    """Finer grouping: the leading token before the first underscore."""
    if not theorem_name:
        return "unknown"
    return theorem_name.split("_", 1)[0].lower()


# --------------------------------------------------------------------------
# proof audit (heuristic split of solved proofs into auto vs substantive)
# --------------------------------------------------------------------------
# Commands that dispatch a goal by arithmetic/algebra/simplification
# automation, which can collapse an otherwise olympiad-level statement.
AUTO_TACTICS = {
    "omega",
    "linarith",
    "nlinarith",
    "ring",
    "ring_nf",
    "norm_num",
    "simp",
}

# Captured final proofs (written by the harness on experiment_finish).
PROOF_DIR = PROJECT / "lean" / "proofs"

# A solved proof counts as "auto" only when its (comment-stripped) body is at
# most this many command lines. This is a cheap proxy, not a Lean parser.
AUTO_MAX_CMD_LINES = 3


def read_proof_body(run_id: str) -> str | None:
    """Return the text of the proof EVOLVE block (the last marker pair in the
    captured file), or None if the file/block cannot be found."""
    pf = PROOF_DIR / f"{run_id}.lean"
    if not pf.is_file():
        return None
    lines = pf.read_text(encoding="utf-8").splitlines()
    starts = [i for i, ln in enumerate(lines) if "-- EVOLVE-BLOCK-START" in ln]
    ends = [i for i, ln in enumerate(lines) if "-- EVOLVE-BLOCK-END" in ln]
    if not starts or not ends:
        return None
    s, e = starts[-1], ends[-1]
    if e <= s:
        return None
    return "\n".join(lines[s + 1:e])


def classify_proof(body: str | None) -> str:
    """Classify a solved proof body as one of 'auto', 'substantive' or
    'unknown' (no captured proof body).

    Heuristic: strip comments/blank lines and look at the remaining command
    lines. A proof is 'auto' when it is short (<= AUTO_MAX_CMD_LINES command
    lines) and mentions an AUTO_TACTICS automation command anywhere in the
    body (so e.g. ``rw [...]; norm_num`` and ``omega`` count, while a long
    proof containing a stray sub-proof ``by omega`` does not).
    """
    if body is None:
        return "unknown"
    commands = []
    words = []
    for raw in body.splitlines():
        line = raw.split("--", 1)[0].strip()
        if not line:
            continue
        commands.append(line)
        words.extend(
            line.replace("(", " ").replace(")", " ")
                .replace(";", " ").split()
        )
    has_auto = any(w in AUTO_TACTICS for w in words)
    if len(commands) <= AUTO_MAX_CMD_LINES and has_auto:
        return "auto"
    return "substantive"


# --------------------------------------------------------------------------
# plan
# --------------------------------------------------------------------------
def cmd_plan(args):
    split_dir = BENCH_ROOT() / args.split
    if not split_dir.is_dir():
        raise SystemExit(f"split dir not found: {split_dir}")

    files = sorted(split_dir.glob("*.lean"))

    rows = []
    for f in files:
        theorem = f.stem
        rows.append(
            {
                "split": args.split,
                "category": classify_category(theorem),
                "prefix": raw_prefix(theorem),
                "benchmark_file": str(f.relative_to(PROJECT)),
                "theorem_name": theorem,
            }
        )

    if args.category:
        def norm(s):
            return s.lower().replace("_", "-")

        c = norm(args.category)

        def matches(r):
            name = r["theorem_name"]
            tokens = name.lower().split("_")
            coarse = norm(r["category"])          # e.g. "mathd-algebra"
            tok1 = norm(tokens[0])                 # e.g. "mathd"
            tok2 = norm("_".join(tokens[:2]))     # e.g. "mathd-algebra", "amc12a-2019"
            return c in {coarse, tok1, tok2}

        rows = [r for r in rows if matches(r)]

    if args.seed is not None:
        # Shuffle within the selection; deterministic given the seed.
        random.Random(args.seed).shuffle(rows)

    if args.limit is not None:
        rows = rows[: args.limit]

    for i, r in enumerate(rows, 1):
        r["index"] = i
        r["chunk"] = (i - 1) // args.chunk_size + 1
        r["budget"] = {
            "max_checks": args.max_checks,
            "max_seconds": args.max_seconds,
        }

    out = Path(args.out)
    with out.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")

    # Print order for the agent.
    print(f"wrote {len(rows)} problems -> {out}")
    print(f"chunks (size {args.chunk_size}): "
          f"{max((r['chunk'] for r in rows), default=0)}")
    print("\nRun order (give these to the agent, in order):")
    for r in rows:
        print(f"  [{r['chunk']:>2}] #{r['index']:>3} {r['benchmark_file']} "
              f"(max {r['budget']['max_checks']} checks)")


# --------------------------------------------------------------------------
# check
# --------------------------------------------------------------------------
def _lake_elaborates(proj: Path, text: str, timeout: int) -> tuple[bool, str]:
    """True if a bare `import Mathlib` + text elaborates under this project."""
    with tempfile.NamedTemporaryFile(
        "w", suffix=".lean", dir=str(proj), delete=False
    ) as f:
        f.write(text)
        tmp = Path(f.name)
    try:
        r = subprocess.run(
            ["lake", "env", "lean", tmp.name],
            cwd=str(proj),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return r.returncode == 0, r.stderr[-2000:]
    finally:
        tmp.unlink(missing_ok=True)


def cmd_check(args):
    rows = _load_rows(args.infile)
    if args.limit:
        rows = rows[: args.limit]

    fails = []
    for i, r in enumerate(rows, 1):
        f = PROJECT / r["benchmark_file"]
        ok, err = _lake_elaborates(
            PROJECT / "lean", f.read_text(encoding="utf-8"), args.timeout
        )
        print(f"[{'ok' if ok else 'FAIL'}] {r['theorem_name']}"
              f"  ({i}/{len(rows)})")
        if not ok:
            fails.append((r["theorem_name"], err))

    print(f"\npass={len(rows) - len(fails)} fail={len(fails)}")
    if fails:
        print("\nNeed porting to local Mathlib:")
        for name, err in fails:
            print(f"  {name}: {err.splitlines()[0] if err else ''}")


def _load_rows(infile: Path) -> list[dict]:
    if not Path(infile).is_file():
        raise SystemExit(f"manifest not found: {infile}")
    with open(infile, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


# --------------------------------------------------------------------------
# report
# --------------------------------------------------------------------------
def group_value(run: dict, group: str) -> str:
    if group == "prefix":
        return raw_prefix(run["theorem_name"])
    return run["category"]  # coarse, matches compute_metrics.py


def cmd_report(args):
    events = load_events(args.input)
    runs = build_runs(events)

    metrics = []
    for run in runs:
        m = compute_run_metrics(run)
        if classify_benchmark(m["benchmark_file"])["benchmark"] != "minif2f":
            continue
        if args.split and m["split"] != args.split:
            continue
        metrics.append(m)

    if not metrics:
        print("no completed minif2f runs found in", args.input)
        return

    # Solved with respect to the checks budget (if any).
    def solved_in_budget(m):
        if not m["measured_success"]:
            return False
        if args.budget_checks is None:
            return True
        return m["checks_to_success"] is not None and \
            m["checks_to_success"] <= args.budget_checks

    # Collapse runs onto *problems* (distinct benchmark files): a problem is
    # solved as soon as ANY of its attempts (runs) succeeds. When several
    # attempts succeeded, the "best" one (fewest checks) carries the reported
    # checks/time-to-success. "Mean attempts" is the average number of runs
    # per problem.
    problems = {}
    for m in metrics:
        key = m["benchmark_file"] or m["theorem_name"]
        problems.setdefault(key, {"attempts": []})["attempts"].append(m)

    groups = defaultdict(list)
    for p in problems.values():
        p["solved"] = [m for m in p["attempts"] if solved_in_budget(m)]
        p["best"] = (
            min(p["solved"], key=lambda m: m["checks_to_success"])
            if p["solved"] else None
        )
        groups[group_value(p["attempts"][0], args.group)].append(p)

    print(f"Comment: report grouped by {args.group!r} "
          f"(coarse=compute_metrics; prefix=README rows)")
    print("Unit: problems (distinct benchmark files); a problem is solved if "
          "ANY of its attempts succeeded")
    print(f"budget: solved with best checks_to_success "
          f"<= {args.budget_checks if args.budget_checks is not None else 'any'}")
    if args.audit:
        print("audit: solved proofs split into 'auto' (<=3 command lines using "
              "omega/linarith/nlinarith/ring/ring_nf/norm_num/simp) vs "
              "'substantive'; 'unknown' proof files are excluded")

    def median(vals):
        if not vals:
            return None
        s = sorted(vals)
        mid = len(s) // 2
        return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2.0

    def fmt(x):
        return f"{x:.2f}" if x is not None else "\u2013"

    if args.audit:
        header = ("Category | #probs | solved | auto | subst | rate | "
                  "mean att | best checks | best time (s)")
    else:
        header = ("Category | #probs | solved | rate | mean att | "
                  "best checks | best time (s)")
    print(header)
    print("-" * len(header))

    total_probs = total_solved = total_att = total_auto = total_subst = 0
    total_mc_vals: list = []
    total_mt_vals: list = []
    for cat, group in sorted(groups.items()):
        n = len(group)
        solved_probs = [p for p in group if p["solved"]]
        rate = len(solved_probs) / n if n else 0.0
        mattempts = (
            sum(len(p["attempts"]) for p in group) / n
            if n else None
        )

        # checks / time are over *solved* problems, using the best attempt.
        mc_vals = [p["best"]["checks_to_success"] for p in solved_probs]
        mt_vals = [p["best"]["time_to_success_s"] for p in solved_probs]
        mc = median(mc_vals)
        mt = median(mt_vals)
        total_mc_vals += mc_vals
        total_mt_vals += mt_vals

        total_probs += n
        total_solved += len(solved_probs)
        total_att += sum(len(p["attempts"]) for p in group)

        if args.audit:
            auto = subst = unknown = 0
            for p in solved_probs:
                cls = classify_proof(read_proof_body(p["best"]["run_id"]))
                if cls == "auto":
                    auto += 1
                elif cls == "substantive":
                    subst += 1
                else:
                    unknown += 1
            total_auto += auto
            total_subst += subst
            print(
                f"{cat:<18} {n:<6} {len(solved_probs):<6} "
                f"{auto:<5} {subst:<6} {rate:>6.1%}   "
                f"{fmt(mattempts):<11} {fmt(mc):<11} {fmt(mt)}s"
                + (f"  (n/a={unknown})" if unknown else "")
            )
        else:
            print(
                f"{cat:<18} {n:<6} {len(solved_probs):<6} "
                f"{rate:>6.1%}   {fmt(mattempts):<11} {fmt(mc):<11} {fmt(mt)}s"
            )

    print("-" * len(header))
    # Overall medians across all solved problems (all categories combined).
    mc_all = median(total_mc_vals)
    mt_all = median(total_mt_vals)
    if args.audit:
        print(
            f"{'TOTAL':<18} {total_probs:<6} {total_solved:<6} "
            f"{total_auto:<5} {total_subst:<6} "
            f"{total_solved / total_probs if total_probs else 0.0:>6.1%}   "
            f"{fmt(total_att / total_probs if total_probs else None):<11}"
            f"{fmt(mc_all):<11} {fmt(mt_all)}s"
        )
    else:
        print(
            f"{'TOTAL':<18} {total_probs:<6} {total_solved:<6} "
            f"{total_solved / total_probs if total_probs else 0.0:>6.1%}   "
            f"{fmt(total_att / total_probs if total_probs else None):<11}"
            f"{fmt(mc_all):<11} {fmt(mt_all)}s"
        )


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    sub = ap.add_subparsers(dest="command", required=True)

    # plan
    p = sub.add_parser("plan", help="select subset + write campaign.jsonl")
    p.add_argument("--split", default="test", choices=["test", "valid"])
    p.add_argument(
        "--category",
        help="only include problems whose coarse category, first token, or "
             "first-two-token prefix equals this (case-insensitive; '_' and "
             "'-' interchangeable); e.g. mathd_algebra, mathd, aime, "
             "amc12a, algebra, imo",
    )
    p.add_argument("--limit", type=int, help="run at most N problems")
    p.add_argument(
        "--seed", type=int,
        help="optional RNG seed; if given, shuffle the (post-filter) order "
             "before taking --limit",
    )
    p.add_argument("--chunk-size", type=int, default=25,
                   help="problems per session chunk (report column only)")
    p.add_argument("--max-checks", type=int, default=100,
                   help="per-theorem truncation budget (lean_check calls)")
    p.add_argument("--max-seconds", type=int, default=1200,
                   help="per-theorem wall-clock budget (seconds)")
    p.add_argument("-o", "--out", default="campaign.jsonl")
    p.set_defaults(func=cmd_plan)

    # check
    c = sub.add_parser("check", help="preflight elaboration of the manifest")
    c.add_argument("infile", nargs="?", default="campaign.jsonl")
    c.add_argument("--limit", type=int)
    c.add_argument("--timeout", type=int, default=120)
    c.set_defaults(func=cmd_check)

    # report
    r = sub.add_parser("report", help="aggregate results from events.jsonl")
    r.add_argument("--input", type=Path,
                   default=PROJECT / "experiments" / "events.jsonl")
    r.add_argument("--split", choices=["test", "valid"])
    r.add_argument(
        "--group", default="category", choices=["category", "prefix"],
        help="category=coarse (matches summary.json); prefix=finer names "
             "(matches README rows)",
    )
    r.add_argument(
        "--budget-checks", type=int,
        help="count a problem as solved only if its best successful attempt "
             "used at most this many checks; omit to count any measured "
             "success",
    )
    r.add_argument(
        "--audit", action="store_true",
        help="also split solved proofs into 'auto' vs 'substantive' by "
             "scanning captured proof bodies in lean/proofs/ (heuristic; "
             "see classify_proof in this script)",
    )
    r.set_defaults(func=cmd_report)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
