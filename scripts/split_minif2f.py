#!/usr/bin/env python3
"""Split google-deepmind/miniF2F into per-problem benchmark files.

Each top-level `theorem` in MiniF2F/Test.lean (and, optionally, Valid.lean) is
extracted into its own file under lean/benchmarks/minif2f/<split>/<name>.lean,
in the single-theorem format the experiment harness expects. The upstream
revision is pinned for reproducibility.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

PINNED_COMMIT = "f0a20e14c1eeccd859d51bb4c2b3ee487889c303"
REPO_URL = "https://github.com/google-deepmind/miniF2F.git"
SOURCE_FILES = {"test": "MiniF2F/Test.lean", "valid": "MiniF2F/Valid.lean"}

_HEADER_RE = re.compile(r"\A/-\nCopyright.*?\n-/", re.DOTALL)
_DECL_RE = re.compile(r"^(theorem)\s+([A-Za-z0-9_]+)")
_ANSWER_RE = re.compile(r"\banswer\(")


def parse_split(text: str) -> list[dict]:
    """Return [{name, body}] for every top-level theorem.

    Comments (line comments, block comments, and docstrings) accumulate in a
    ``lead`` buffer that attaches to the *next* theorem, so a docstring before
    a theorem never bleeds into the preceding theorem's file.
    """
    text = _HEADER_RE.sub("", text)
    problems, cur_name, body, lead, in_comment = [], None, [], [], False
    for raw in text.split("\n"):
        s = raw.lstrip()
        if in_comment:
            lead.append(raw)  # block comment continues; belongs to next theorem
            if "-/" in raw:
                in_comment = False
            continue
        if s.startswith("--"):
            lead.append(raw)
            continue
        if s.startswith("/-"):
            lead.append(raw)
            if raw.find("-/", raw.find("/-") + 2) == -1:
                in_comment = True
            continue
        m = _DECL_RE.match(raw)
        if m:
            if cur_name is not None:
                problems.append({"name": cur_name, "body": _blank_body("\n".join(body))})
            cur_name = m.group(2)
            body = lead + [raw]
            lead = []
        elif cur_name is not None:
            body.append(raw)
        # else: prelude lines (imports / open scoped) before the first theorem
        # are dropped; emit() supplies its own header. Only comments reach `lead`.
    if cur_name is not None:
        problems.append({"name": cur_name, "body": _blank_body("\n".join(body))})
    return problems


def _blank_body(s: str) -> str:
    """Replace a theorem's proof body with a `sorry` placeholder.

    Upstream miniF2F ships a completed proof for a few theorems (e.g.
    mathd_algebra_302, mathd_numbertheory_66); benchmarks must expose only the
    fixed statement, never the solution. We truncate the declaration at its
    first `:=` (after the `theorem` keyword) and re-emit `:= by sorry`.
    """
    i = s.find("theorem")
    if i == -1:
        return s
    j = s.find(":=", i)
    if j == -1:
        return s  # no body separator; leave unchanged
    return s[:j].rstrip() + " := by\n  sorry"


def emit(problem: dict, out_dir: Path, extra_imports: list[str]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    header = [
        "/-",
        f"MiniF2F problem `{problem['name']}` extracted from google-deepmind/miniF2F.",
        f"Pinned commit: {PINNED_COMMIT}. Statement is fixed; only the proof may be edited.",
        "-/",
    ]
    text = "\n\n".join([
        "\n".join(header),
        "\n".join(["import Mathlib", *extra_imports]),
        "open scoped Nat\nopen scoped Real",
        problem["body"].rstrip() + "\n",
    ])
    (out_dir / f"{problem['name']}.lean").write_text(text, encoding="utf-8")


def fetch(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(dest), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(dest), "remote", "add", "origin", REPO_URL], check=True)
    subprocess.run(["git", "-C", str(dest), "fetch", "-q", "--depth", "1", "origin", PINNED_COMMIT], check=True)
    subprocess.run(["git", "-C", str(dest), "checkout", "-q", "-f", "FETCH_HEAD"], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-dir", type=Path, help="existing checkout (fetched if absent)")
    ap.add_argument("--out-dir", type=Path, default=Path("lean/benchmarks/minif2f"))
    ap.add_argument("--splits", nargs="+", default=["test", "valid"], choices=["test", "valid"])
    ap.add_argument("--extra-imports", action="append", default=[])
    args = ap.parse_args()

    root = Path(__file__).resolve().parent.parent
    repo = args.repo_dir or (root / "scripts" / ".cache" / "minif2f")
    if not (repo / "MiniF2F" / "Test.lean").is_file():
        print(f"fetching {PINNED_COMMIT} -> {repo}")
        fetch(repo)

    for split in args.splits:
        src = repo / SOURCE_FILES[split]
        problems = parse_split(src.read_text(encoding="utf-8"))
        n_answer = sum(1 for p in problems if _ANSWER_RE.search(p["body"]))
        for p in problems:
            emit(p, args.out_dir / split, args.extra_imports)
        print(f"{split}: {len(problems)} theorems, {n_answer} use answer(...)")

    (args.out_dir / "README.md").write_text(
        f"# MiniF2F (google-deepmind) per-problem split\n\n"
        f"pinned commit `{PINNED_COMMIT}`\n"
        f"- test/{len(parse_split((repo / SOURCE_FILES['test']).read_text()))} theorems (compatible)\n"
        f"- valid/ uses the `answer()` elaborator (needs formal_conjectures)\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
