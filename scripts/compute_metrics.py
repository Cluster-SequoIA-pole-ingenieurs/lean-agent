#!/usr/bin/env python3

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def classify_category(theorem_name: str) -> str:
    """Derive a MiniF2F problem category from its theorem name.

    Names look like `imo_1969_p2`, `aime_1983_p1`, `amc12a_2019_p21`,
    `mathd_algebra_478`, `numbertheory_4x3m7y3neq2003`, `induction_...`,
    `imosl_2008_...`.  Everything unmatched falls back to "other".
    """
    if not theorem_name:
        return "other"

    head = theorem_name.lower()

    if head.startswith("imosl") or head.startswith("imoshort"):
        return "imo-shortlist"
    if head.startswith("imo"):
        return "imo"
    if head.startswith("aime"):
        return "aime"
    if head.startswith("amc12"):
        return "amc12"
    if head.startswith("mathd_"):
        rest = head[len("mathd_"):]
        if rest.startswith("algebra"):
            return "mathd-algebra"
        if rest.startswith("number"):
            return "mathd-numbertheory"
        return "mathd-other"
    if head.startswith("induction"):
        return "induction"
    if head.startswith("algebra"):
        return "algebra"
    if head.startswith("number"):
        return "numbertheory"
    return "other"


def classify_benchmark(benchmark_file: str) -> dict:
    """Derive benchmark family and split from a benchmark file path.

    MiniF2F per-problem files live under
    ``lean/benchmarks/minif2f/<split>/<name>.lean`` where <split> is one of
    "test", "valid" (or, for other benchmark suites, "ecf", "formal").
    Anything outside a known suite is reported as benchmark="custom".
    """
    if not benchmark_file:
        return {"benchmark": None, "split": None}

    parts = Path(benchmark_file).parts
    result = {"benchmark": "custom", "split": None}

    try:
        idx = parts.index("minif2f")
    except ValueError:
        idx = None

    if idx is not None and idx + 1 < len(parts):
        result["benchmark"] = "minif2f"
        split = parts[idx + 1].lower()
        if split in ("test", "valid"):
            result["split"] = split

    return result


def load_events(path: Path) -> list[dict]:
    events = []

    with path.open("r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            line = line.strip()

            if not line:
                continue

            try:
                events.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON at {path}:{line_number}: {exc}"
                ) from exc

    return events


def median_or_none(values):
    return statistics.median(values) if values else None


def mean_or_none(values):
    return statistics.mean(values) if values else None


def build_runs(events: list[dict]) -> list[dict]:
    runs = {}

    # First create runs from run_start events.
    for event in events:
        if event.get("event") != "run_start":
            continue

        run_id = event["run_id"]

        runs[run_id] = {
            "run_id": run_id,
            # Classify by the source benchmark file (source_file), not the
            # prepared working copy: theorem_file is normally lean/Main.lean.
            # Runs started from a plain theorem_file (non-benchmark) have no
            # source_file, so fall back to theorem_file.
            "theorem_file": event.get("theorem_file"),
            "benchmark_file": (
                event.get("source_file") or event.get("theorem_file")
            ),
            "theorem_name": event.get("theorem_name"),
            "benchmark_level": event.get("benchmark_level"),
            "configured_runner": event.get("runner"),
            "started_at": event.get("timestamp"),
            "finished_at": None,
            "declared_status": None,
            "checks": [],
        }

    # Attach check events.
    for event in events:
        if event.get("event") != "lean_check":
            continue

        run_id = event.get("run_id")

        # Checks without a run_id are intentionally kept out of
        # run-level metrics.
        if not run_id or run_id not in runs:
            continue

        runs[run_id]["checks"].append(event)

    # Attach run_finish events.
    for event in events:
        if event.get("event") != "run_finish":
            continue

        run_id = event["run_id"]

        if run_id not in runs:
            continue

        runs[run_id]["finished_at"] = event.get("timestamp")
        runs[run_id]["declared_status"] = event.get("status")

    return list(runs.values())


def compute_run_metrics(run: dict) -> dict:
    checks = run["checks"]

    successful_checks = [
        check
        for check in checks
        if check.get("status") == "success"
    ]

    first_success = (
        successful_checks[0]
        if successful_checks
        else None
    )

    check_statuses = Counter(
        check.get("status")
        for check in checks
    )

    runner_counts = Counter(
        check.get("runner")
        for check in checks
    )

    started_at = parse_timestamp(run["started_at"])

    if first_success:
        success_at = parse_timestamp(first_success["timestamp"])
        time_to_success_s = (
            success_at - started_at
        ).total_seconds()
    else:
        time_to_success_s = None

    total_check_time_s = sum(
        check.get("duration_ms", 0) / 1000
        for check in checks
    )

    actual_success = first_success is not None

    # A run is considered successful from the experimental point of view
    # only if Lean actually accepted at least one check.
    #
    # This is intentionally independent from run_finish's declared status.
    measured_success = actual_success

    errors = check_statuses.get("error", 0)
    infrastructure_errors = check_statuses.get("infrastructure_error", 0)
    timeouts = check_statuses.get("timeout", 0)
    cancellations = check_statuses.get("cancelled", 0)

    classification = classify_benchmark(run["benchmark_file"])

    return {
        "run_id": run["run_id"],
        "benchmark": classification["benchmark"],
        "split": classification["split"],
        "category": classify_category(run["theorem_name"]),
        "benchmark_file": run["benchmark_file"],
        "theorem_name": run["theorem_name"],
        "benchmark_level": run["benchmark_level"],
        "configured_runner": run["configured_runner"],
        "declared_status": run["declared_status"],
        "measured_success": measured_success,
        "checks": len(checks),
        "checks_to_success": (
            checks.index(first_success) + 1
            if first_success
            else None
        ),
        "time_to_success_s": time_to_success_s,
        "total_check_time_s": total_check_time_s,
        "lean_errors": errors,
        "timeouts": timeouts,
        "cancellations": cancellations,
        "infrastructure_errors": infrastructure_errors,
        "direct_checks": runner_counts.get("direct", 0),
        "kern_checks": runner_counts.get("kern", 0)
    }


def compute_summary(run_metrics: list[dict]) -> dict:
    total_runs = len(run_metrics)

    successful_runs = [
        run for run in run_metrics
        if run["measured_success"]
    ]

    successful = len(successful_runs)

    checks_to_success = [
        run["checks_to_success"]
        for run in successful_runs
        if run["checks_to_success"] is not None
    ]

    time_to_success = [
        run["time_to_success_s"]
        for run in successful_runs
        if run["time_to_success_s"] is not None
    ]

    all_check_durations = [
        run["total_check_time_s"]
        for run in run_metrics
    ]

    total_checks = sum(
        run["checks"]
        for run in run_metrics
    )

    total_errors = sum(
        run["lean_errors"]
        for run in run_metrics
    )

    total_timeouts = sum(
        run["timeouts"]
        for run in run_metrics
    )

    return {
        "runs": total_runs,
        "successful_runs": successful,
        "failed_runs": total_runs - successful,
        "success_rate": (
            successful / total_runs
            if total_runs
            else None
        ),
        "total_checks": total_checks,
        "mean_checks_to_success": mean_or_none(checks_to_success),
        "median_checks_to_success": median_or_none(checks_to_success),
        "mean_time_to_success_s": mean_or_none(time_to_success),
        "median_time_to_success_s": median_or_none(time_to_success),
        "total_lean_errors": total_errors,
        "total_timeouts": total_timeouts,
        "mean_check_time_s": mean_or_none(all_check_durations),
    }


def compute_grouped_metrics(
    run_metrics: list[dict],
    key: str,
) -> dict:
    groups = defaultdict(list)

    for run in run_metrics:
        value = run.get(key)

        if value is None:
            value = "unknown"

        groups[str(value)].append(run)

    result = {}

    for group, runs in sorted(groups.items()):
        result[group] = compute_summary(runs)

    return result


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return

    fieldnames = list(rows[0].keys())

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Compute experiment metrics from experiments/events.jsonl."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=Path("experiments/events.jsonl"),
        help="Path to the raw JSONL event log.",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("experiments/metrics"),
        help="Directory where derived metrics are written.",
    )

    args = parser.parse_args()

    events = load_events(args.input)
    runs = build_runs(events)

    run_metrics = [
        compute_run_metrics(run)
        for run in runs
    ]

    summary = compute_summary(run_metrics)

    grouped = {
        "benchmark_level": compute_grouped_metrics(
            run_metrics,
            "benchmark_level",
        ),
        "benchmark": compute_grouped_metrics(
            run_metrics,
            "benchmark",
        ),
        "split": compute_grouped_metrics(
            run_metrics,
            "split",
        ),
        "category": compute_grouped_metrics(
            run_metrics,
            "category",
        ),
        "runner": compute_grouped_metrics(
            run_metrics,
            "configured_runner",
        ),
    }

    output = {
        "source": str(args.input),
        "summary": summary,
        "by": grouped,
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)

    write_csv(
        args.output_dir / "runs.csv",
        run_metrics,
    )

    with (
        args.output_dir / "summary.json"
    ).open("w", encoding="utf-8") as f:
        json.dump(
            output,
            f,
            indent=2,
        )
        f.write("\n")

    print()
    print("Experiment metrics")
    print("===================")
    print(f"Runs:             {summary['runs']}")
    print(f"Successful:       {summary['successful_runs']}")
    print(f"Failed:           {summary['failed_runs']}")
    
    if summary["success_rate"] is not None:
        print(
            f"Success rate:     "
            f"{summary['success_rate']:.1%}"
        )

    print(f"Total checks:     {summary['total_checks']}")
    print(f"Lean errors:      {summary['total_lean_errors']}")
    print(f"Timeouts:         {summary['total_timeouts']}")

    if summary["mean_checks_to_success"] is not None:
        print(
            f"Mean checks:      "
            f"{summary['mean_checks_to_success']:.2f}"
        )

    if summary["median_checks_to_success"] is not None:
        print(
            f"Median checks:    "
            f"{summary['median_checks_to_success']:.1f}"
        )

    if summary["mean_time_to_success_s"] is not None:
        print(
            f"Mean time:        "
            f"{summary['mean_time_to_success_s']:.2f}s"
        )

    if summary["median_time_to_success_s"] is not None:
        print(
            f"Median time:      "
            f"{summary['median_time_to_success_s']:.2f}s"
        )

    print()
    print(f"Per-run metrics:   {args.output_dir / 'runs.csv'}")
    print(f"Summary:           {args.output_dir / 'summary.json'}")


if __name__ == "__main__":
    main()