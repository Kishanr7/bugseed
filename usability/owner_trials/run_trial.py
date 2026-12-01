"""Run one fictional owner-review trial without PowerShell continuation syntax."""

from __future__ import annotations

import argparse
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys
import venv
import webbrowser


TRIALS = {
    1: "01_invoice_region_fanout",
    2: "02_nested_json_routing",
    3: "03_pending_refund",
}


def run(label: str, command: list[str], cwd: Path) -> None:
    print(f"\n=== {label} ===", flush=True)
    completed = subprocess.run(command, cwd=cwd, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"{label} failed with exit code {completed.returncode}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a BugSeed owner trial and open its formatted review.")
    parser.add_argument("trial", type=int, choices=TRIALS, help="trial number: 1, 2, or 3")
    parser.add_argument("--test-root", type=Path,
                        help="working directory (default: .trial-runs in the repository)")
    parser.add_argument("--no-open", action="store_true",
                        help="do not open review.html; useful for automated checks")
    args = parser.parse_args()

    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or newer is required")

    repo = Path(__file__).resolve().parents[2]
    test_root = (args.test_root.resolve() if args.test_root else
                 repo / ".trial-runs")
    environment = test_root / "venv"
    python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        print(f"Creating isolated Python environment: {environment}", flush=True)
        test_root.mkdir(parents=True, exist_ok=True)
        venv.EnvBuilder(with_pip=True).create(environment)

    case = Path(__file__).resolve().parent / TRIALS[args.trial] / "case.json"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    export = test_root / f"trial-{args.trial:02d}-{stamp}"

    try:
        run("1/3 Check the full fixture",
            [str(python), str(repo / "bugseed_check.py"), str(case)], test_root)
        run("2/3 Reduce and export",
            [str(python), str(repo / "bugseed.py"), str(case), "--out", str(export)],
            test_root)
        run("3/3 Replay the exported witness",
            [str(python), str(export / "replay.py")], export)
    except (OSError, RuntimeError) as error:
        print(f"\nTRIAL STOPPED: {error}", file=sys.stderr)
        print("These cases pass on an unmodified checkout with Python 3.11+; "
              "check those first rather than editing the case.",
              file=sys.stderr)
        return 1

    review = export / "review.html"
    print("\nTRIAL PASSED", flush=True)
    print(f"Export: {export}", flush=True)
    print(f"Review: {review}", flush=True)
    print("Review the reduced files before opening ANSWER_KEY.md.", flush=True)
    if not args.no_open:
        if os.name == "nt":
            os.startfile(review)  # type: ignore[attr-defined]
        else:
            webbrowser.open(review.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
