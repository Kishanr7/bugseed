"""Compare one fixture under pinned Spark 3.5.7 and 4.2.0 interpreters."""

import json
import os
from pathlib import Path
import subprocess
import sys


VERSIONS = (("3.5.7", "BUGSEED_SPARK35_PYTHON"),
            ("4.2.0", "BUGSEED_SPARK42_PYTHON"))


def run_version(version: str, variable: str, fixture: str) -> dict:
    interpreter = os.environ.get(variable)
    if not interpreter or not Path(interpreter).is_file():
        raise RuntimeError(f"{variable} must name a Python executable with PySpark {version}")
    environment = os.environ.copy()
    environment["PYSPARK_PYTHON"] = interpreter
    environment["PYSPARK_DRIVER_PYTHON"] = interpreter
    environment.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    job = Path(__file__).with_name("spark_version_job.py")
    run = subprocess.run([interpreter, str(job), fixture, version], capture_output=True,
                         text=True, timeout=55, check=False, env=environment)
    if run.returncode != 0:
        raise RuntimeError(f"Spark {version} runner exited {run.returncode}")
    json_lines = [line for line in run.stdout.splitlines() if line.startswith("{")]
    try:
        result = json.loads(json_lines[-1])
    except (IndexError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Spark {version} runner emitted no result") from error
    if result.get("pyspark_version") != version or result.get("outcome", {}).get("status") not in {"ok", "error"}:
        raise RuntimeError(f"Spark {version} runner returned an invalid envelope")
    return result


def classify(old_outcome: dict, new_outcome: dict) -> tuple[int, str | None]:
    if old_outcome["status"] == "ok" and new_outcome == {
            "status": "error", "error_class": "CAST_INVALID_INPUT"}:
        return 1, "BUGSEED:VERSION_OUTCOME_DIFFERENCE:success-to-CAST_INVALID_INPUT"
    if old_outcome == new_outcome:
        return 0, None
    return 2, "BUGSEED:UNSELECTED_VERSION_DIFFERENCE"


def main(fixture: str) -> int:
    try:
        old = run_version(*VERSIONS[0], fixture)
        new = run_version(*VERSIONS[1], fixture)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f"BUGSEED:VERSION_RUN_ERROR:{type(error).__name__}", file=sys.stderr)
        return 2
    old_outcome, new_outcome = old["outcome"], new["outcome"]
    summary = {"spark_3_5_7": old, "spark_4_2_0": new}
    print(json.dumps(summary, separators=(",", ":")))
    code, marker = classify(old_outcome, new_outcome)
    if marker:
        print(marker, file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
