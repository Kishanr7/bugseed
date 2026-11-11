"""Benchmark the two fictional generic differential examples locally."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bugseed import run_case  # noqa: E402

CASES = {
    "null_aggregate": (ROOT / "examples" / "differential" / "case.json",
                       ["transactions.csv"], [["C", 0]], [["C", None]]),
    "join_fanout": (ROOT / "examples" / "differential_join" / "case.json",
                    ["orders.csv", "profiles.csv"], [["A", 10]], [["A", 20]]),
    "duplicate_rows": (ROOT / "examples" / "differential_duplicates" / "case.json",
                       ["events.csv"], [["A"]], [["A"], ["A"]]),
}


def transform(output: Path, name: str, inputs: list[str]) -> dict:
    run = subprocess.run([sys.executable, name, *inputs], cwd=output,
                         capture_output=True, text=True, check=False)
    if run.returncode != 0:
        raise RuntimeError(f"{name} failed in exported fixture")
    return json.loads(run.stdout)


def run() -> dict:
    results = []
    with tempfile.TemporaryDirectory(prefix="bugseed-differential-") as directory:
        for name, (manifest, inputs, expected_before, expected_after) in CASES.items():
            output = Path(directory) / name
            started = time.perf_counter()
            report = run_case(manifest, output)
            elapsed = round(time.perf_counter() - started, 3)
            replay = subprocess.run([sys.executable, "replay.py"], cwd=output,
                                    capture_output=True, text=True, check=False)
            before = transform(output, "before.py", inputs)
            after = transform(output, "after.py", inputs)
            if (replay.returncode != 0 or before["rows"] != expected_before
                    or after["rows"] != expected_after or not report["row_minimality_proven"]):
                raise RuntimeError(f"witness failed for {name}")
            results.append({"case": name, "source_rows": report["source_rows"],
                            "output_rows": report["output_rows"], "checks": report["checks"],
                            "seconds_one_local_run": elapsed,
                            "before_rows": before["rows"], "after_rows": after["rows"],
                            "standalone_replay_passed": True,
                            "row_minimality_proven": report["row_minimality_proven"]})
    return {"origin": "fictional author-written Python/SQLite transformations with generic differential runner",
            "scope": "three local examples; no PySpark, independent user, authoring-time measurement or speed claim",
            "results": results}


if __name__ == "__main__":
    result = run()
    path = Path(__file__).with_name("differential-results-2026-11-11.json")
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
