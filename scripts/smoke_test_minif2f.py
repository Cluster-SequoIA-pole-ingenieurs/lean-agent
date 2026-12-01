#!/usr/bin/env python3
"""Smoke-test that split MiniF2F statements elaborate under local Mathlib.

For each lean/benchmarks/minif2f/<split>/*.lean, copies it to a temp file in
the lean/ project and runs `lake env lean`. With the `sorry` left in place,
passing means the fixed statement's type elaborates in the local environment.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path


def check(proj: Path, text: str, timeout: int) -> tuple[bool, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".lean", dir=str(proj), delete=False) as f:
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proj", type=Path, default=Path("lean"))
    ap.add_argument("--split", default="test", choices=["test", "valid"])
    ap.add_argument("--sample", type=int, help="check first N only")
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()

    files = sorted((args.proj / "benchmarks" / "minif2f" / args.split).glob("*.lean"))
    if args.sample:
        files = files[: args.sample]

    fails = []
    for i, f in enumerate(files, 1):
        ok, err = check(args.proj, f.read_text(encoding="utf-8"), args.timeout)
        print(f"[{'ok' if ok else 'FAIL'}] {f.name}")
        if not ok:
            fails.append((f.name, err))
        print(f"  {i}/{len(files)}")

    print(f"\npass={len(files) - len(fails)} fail={len(fails)}")
    if fails:
        print("\nNeed porting to local Mathlib:")
        for name, err in fails:
            print(f"  {name}: {err.splitlines()[0] if err else ''}")


if __name__ == "__main__":
    main()
