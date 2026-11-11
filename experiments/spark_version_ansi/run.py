"""Run and record the documented Spark 3.5-to-4.x ANSI-default proof."""

import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bugseed import run_case  # noqa: E402

DEFAULT_SPARK35 = ROOT.parent / "tmp" / "bugseed-upstream" / "pyspark-3.5.7-venv" / "Scripts" / "python.exe"


def run() -> dict:
    import pyspark
    spark35 = Path(os.environ.get("BUGSEED_SPARK35_PYTHON", DEFAULT_SPARK35))
    if pyspark.__version__ != "4.2.0":
        raise RuntimeError("Run with the existing PySpark 4.2.0 Python environment")
    if not spark35.is_file():
        raise RuntimeError(f"Missing isolated Spark 3.5.7 environment: {spark35}")
    if not os.environ.get("JAVA_HOME"):
        raise RuntimeError("Set JAVA_HOME to Java 17+ before running")
    environment = os.environ.copy()
    environment["BUGSEED_SPARK35_PYTHON"] = str(spark35)
    environment["BUGSEED_SPARK42_PYTHON"] = sys.executable
    environment.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    os.environ.update({key: environment[key] for key in (
        "BUGSEED_SPARK35_PYTHON", "BUGSEED_SPARK42_PYTHON", "SPARK_LOCAL_IP")})
    source = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="bugseed-spark-version-proof-") as directory:
        export = Path(directory) / "export"
        started = time.perf_counter()
        report = run_case(source / "case.json", export)
        reduction_seconds = round(time.perf_counter() - started, 3)
        with (export / "records.csv").open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        replay = subprocess.run([sys.executable, "replay.py"], cwd=export, capture_output=True,
                                text=True, timeout=120, check=False, env=environment)
        control = subprocess.run([sys.executable, str(source / "control.py"),
                                  str(export / "compare_versions.py"), str(export / "records.csv")],
                                 capture_output=True, text=True, timeout=240, check=False,
                                 env=environment)
        if (rows != [{"record_id": "malformed", "raw_value": "not-an-integer"}]
                or replay.returncode != 0 or control.returncode != 0
                or not report["row_minimality_proven"]):
            raise RuntimeError("Cross-version reduction, replay, or control failed")
        return {
            "origin": "assistant-authored fixture for an officially documented Spark default change",
            "spark_versions": ["3.5.7", "4.2.0"],
            "python_version": sys.version.split()[0],
            "source_rows": report["source_rows"],
            "output_rows": report["output_rows"],
            "checks": report["checks"],
            "reduction_seconds_one_local_run": reduction_seconds,
            "row_minimality_proven": report["row_minimality_proven"],
            "standalone_replay_passed": True,
            "malformed_and_repaired_controls_passed": True,
            "selected_outcome": "Spark 3.5.7 success/NULL versus Spark 4.2.0 CAST_INVALID_INPUT",
            "limits": [
                "The fixture is authored for this experiment, not supplied by an independent user.",
                "Each candidate starts both local Spark versions; this is a feasibility result, not a speed claim.",
                "Only the documented ANSI-default cast behavior is selected; other version differences are rejected."
            ]
        }


if __name__ == "__main__":
    result = run()
    Path(__file__).with_name("result.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
