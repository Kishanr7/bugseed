"""Run isolated fictional first-use and repeat-use BugSeed workflows.

These trials exercise product paths; they are not people and cannot establish
independent authoring, demand, adoption, or intent to return.
"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bugseed import run_case  # noqa: E402
from bugseed_check import check_case  # noqa: E402
from bugseed_scaffold import EXAMPLES, create_scaffold  # noqa: E402


TRIALS = (
    ("S01", "null", "filter"),
    ("S02", "duplicates", "null"),
    ("S03", "filter", "duplicates"),
)


def exercise(root: Path, trial_id: str, phase: str, example: str) -> dict:
    case_dir = root / f"{trial_id}-{phase}-{example}"
    export_dir = root / f"{trial_id}-{phase}-{example}-export"
    input_format = EXAMPLES[example]["format"]
    started = time.perf_counter()
    create_scaffold(case_dir, input_format, example)
    baseline = check_case(case_dir / "case.json")
    report = run_case(case_dir / "case.json", export_dir)
    replay = subprocess.run(
        [sys.executable, str(export_dir / "replay.py")],
        cwd=export_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "trial_id": trial_id,
        "phase": phase,
        "example": example,
        "format": input_format,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "baseline_ready": baseline["ready_to_reduce"],
        "source_rows": report["source_rows"],
        "output_rows": report["output_rows"],
        "checks": report["checks"],
        "fresh_replay": replay.returncode == 0,
        "review_created": (export_dir / "review.md").is_file(),
    }


def main() -> None:
    results = []
    with tempfile.TemporaryDirectory(prefix="bugseed-synthetic-usability-") as temp:
        root = Path(temp)
        for trial_id, first_case, repeat_case in TRIALS:
            results.append(exercise(root, trial_id, "first_use", first_case))
            results.append(exercise(root, trial_id, "repeat_use", repeat_case))
    payload = {
        "evidence_type": "assistant-authored synthetic workflow simulation",
        "independent_people": 0,
        "external_users": 0,
        "claim_boundary": (
            "Isolated workflows test usability mechanics only; they do not satisfy the human pilot gate."
        ),
        "results": results,
    }
    destination = Path(__file__).with_name("synthetic-results-2026-11-12.json")
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(destination.resolve())
    for result in results:
        print(
            f"{result['trial_id']} {result['phase']} {result['example']}: "
            f"ready={result['baseline_ready']} replay={result['fresh_replay']} "
            f"{result['elapsed_seconds']:.3f}s"
        )


if __name__ == "__main__":
    main()
