"""Measure the same-version Spark case with one resettable worker."""

import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bugseed import run_case  # noqa: E402
from experiments.spark_null.persistent_oracle import PersistentSparkNullOracle  # noqa: E402


def reset_control(observer: PersistentSparkNullOracle, directory: Path) -> bool:
    trigger = directory / "trigger.csv"
    repaired = directory / "repaired.csv"
    trigger.write_text("store_id,amount\nC,\n", encoding="utf-8")
    repaired.write_text("store_id,amount\nC,4\n", encoding="utf-8")
    sequence = [observer.evaluate_path(trigger), observer.evaluate_path(repaired),
                observer.evaluate_path(trigger)]
    return sequence == ["selected_failure", "pass", "selected_failure"]


def run() -> dict:
    import pyspark
    if pyspark.__version__ != "4.2.0" or not os.environ.get("JAVA_HOME"):
        raise RuntimeError("Run with PySpark 4.2.0 and Java 17+")
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    source = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="bugseed-spark-null-persistent-") as directory:
        temp = Path(directory)
        export = temp / "export"
        started = time.perf_counter()
        with PersistentSparkNullOracle(source) as observer:
            control_passed = reset_control(observer, temp)
            report = run_case(source / "case.json", export, candidate_observer=observer)
        elapsed = round(time.perf_counter() - started, 3)
        if (not control_passed or report["output_rows"] != {"transactions": 1}
                or not report["row_minimality_proven"]
                or report["candidate_execution"] != "custom_observer"):
            raise RuntimeError("Persistent Spark null reduction or reset control failed")
    return {
        "origin": "assistant-authored optimization experiment on the Spark null fixture",
        "pyspark_version": "4.2.0",
        "checks": report["checks"],
        "output_rows": report["output_rows"],
        "seconds_including_reset_control_and_fresh_final_replay": elapsed,
        "fresh_process_baseline_seconds": 51.302,
        "null_repaired_null_reset_control_passed": control_passed,
        "row_minimality_proven": report["row_minimality_proven"],
        "fresh_final_replay_passed": True,
        "limits": [
            "One local observation per strategy; not a statistically controlled performance benchmark.",
            "The A-B-A control checks result reuse for this adapter, not all Spark session state.",
            "The normal exported replay remains the authoritative fresh-process check."
        ]
    }


if __name__ == "__main__":
    result = run()
    Path(__file__).with_name("persistent-result.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
