#!/usr/bin/env python3

import argparse
import json
from collections import Counter
from pathlib import Path


def load_events(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):
            line = line.strip()

            if not line:
                continue

            try:
                yield line_number, json.loads(line)
            except json.JSONDecodeError as exc:
                print(
                    f"ERROR: invalid JSON at line {line_number}: {exc}"
                )


def main():
    parser = argparse.ArgumentParser(
        description="Inspect experiment event log consistency."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=Path("experiments/events.jsonl"),
    )

    args = parser.parse_args()

    starts = {}
    finishes = {}
    checks = {}

    event_counts = Counter()

    errors = []

    for line_number, event in load_events(args.input):
        event_type = event.get("event")
        event_counts[event_type] += 1

        if event_type == "run_start":
            run_id = event.get("run_id")

            if not run_id:
                errors.append(
                    f"line {line_number}: run_start without run_id"
                )
                continue

            if run_id in starts:
                errors.append(
                    f"line {line_number}: duplicate run_start "
                    f"for {run_id}"
                )

            starts[run_id] = event

        elif event_type == "run_finish":
            run_id = event.get("run_id")

            if not run_id:
                errors.append(
                    f"line {line_number}: run_finish without run_id"
                )
                continue

            finishes[run_id] = event

            if run_id not in starts:
                errors.append(
                    f"line {line_number}: run_finish for unknown "
                    f"run_id {run_id}"
                )

        elif event_type == "lean_check":
            run_id = event.get("run_id")

            if run_id is None:
                # This is allowed: checks can happen outside an experiment.
                continue

            checks.setdefault(run_id, []).append(event)

            if run_id not in starts:
                errors.append(
                    f"line {line_number}: lean_check for unknown "
                    f"run_id {run_id}"
                )

    # Runs that never finished.
    for run_id in starts:
        if run_id not in finishes:
            errors.append(
                f"run {run_id}: missing run_finish"
            )

    # Check declared success against actual Lean success.
    for run_id, finish in finishes.items():
        if finish.get("status") != "success":
            continue

        run_checks = checks.get(run_id, [])

        has_success = any(
            check.get("status") == "success"
            for check in run_checks
        )

        if not has_success:
            errors.append(
                f"run {run_id}: declared success but no "
                f"successful Lean check was recorded"
            )

    print("Experiment log inspection")
    print("=========================")
    print(f"Events:       {sum(event_counts.values())}")
    print(f"Runs started: {len(starts)}")
    print(f"Runs finished:{len(finishes)}")
    print(f"Runs checked: {len(checks)}")
    print()

    print("Event counts:")
    for event_type, count in sorted(event_counts.items()):
        print(f"  {event_type}: {count}")

    print()

    if errors:
        print(f"Problems found: {len(errors)}")
        for error in errors:
            print(f"  - {error}")
    else:
        print("No consistency problems found.")


if __name__ == "__main__":
    main()