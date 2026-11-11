"""Compare row deletion on matching one-table cases using dfshrink 0.1.2.

Run with an isolated Python environment containing dfshrink and Polars.
"""

import csv
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time

import polars as pl
from dfshrink import shrink_rows

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.run import witness_check  # noqa: E402

CASES = ("event_order", "decimal_pair", "json_payload")


def run() -> dict:
    results = []
    with tempfile.TemporaryDirectory(prefix="dfshrink-comparison-") as directory:
        scratch = Path(directory)
        for name in CASES:
            case_dir = ROOT / "benchmarks" / "cases" / name
            case = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
            entry = case["inputs"][0]
            with (case_dir / entry["path"]).open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                columns = reader.fieldnames
                rows = list(reader)
            frame = pl.DataFrame(rows)
            case_output = scratch / name
            case_output.mkdir()
            fixture = case_output / entry["path"]
            calls = 0

            def write(candidate: pl.DataFrame) -> None:
                with fixture.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=columns)
                    writer.writeheader()
                    writer.writerows(candidate.to_dicts())

            def fails(candidate: pl.DataFrame) -> bool:
                nonlocal calls
                calls += 1
                write(candidate)
                result = subprocess.run([sys.executable, str(case_dir / case["script"]), str(fixture)],
                                        cwd=case_output, capture_output=True, text=True,
                                        timeout=case.get("timeout_seconds", 5), check=False)
                return result.returncode == case["failure"]["exit_code"] and bool(re.search(case["failure"]["stderr_regex"], result.stderr))

            started = time.perf_counter()
            repro = shrink_rows(frame, fails, max_evals=case.get("max_checks", 200))
            seconds = round(time.perf_counter() - started, 3)
            if repro is None:
                results.append({"case": name, "status": "no_repro", "calls": calls, "seconds": seconds})
                continue
            write(repro.frame)
            witness_passed, witness_rule = witness_check(name, case_output)
            results.append({"case": name, "status": "selected_failure" if fails(repro.frame) else "not_replayed",
                            "source_rows": len(rows), "output_rows": repro.frame.height,
                            "calls_including_final_replay": calls, "seconds": seconds,
                            "minimality_proven": repro.minimality_proven,
                            "witness_passed": witness_passed, "witness_rule": witness_rule})
    return {"dfshrink_version": "0.1.2", "polars_version": pl.__version__,
            "python": platform.python_version(), "platform": platform.platform(),
            "comparison_scope": "Same one-table CSV rows and subprocess failure oracle; dfshrink receives a Polars frame and does not perform BugSeed's value replacement or export-review workflow. Timing and call counts are not equivalent end-to-end costs.",
            "results": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
