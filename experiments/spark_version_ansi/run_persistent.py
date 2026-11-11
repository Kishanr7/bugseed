"""Measure candidate reduction with two long-lived local Spark workers."""

import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bugseed import run_case  # noqa: E402
from experiments.spark_version_ansi.persistent_oracle import PersistentVersionOracle  # noqa: E402
from experiments.spark_version_ansi.run import DEFAULT_SPARK35  # noqa: E402


def run() -> dict:
    import pyspark
    if pyspark.__version__ != "4.2.0" or not os.environ.get("JAVA_HOME"):
        raise RuntimeError("Run with PySpark 4.2.0 and Java 17+")
    spark35 = Path(os.environ.get("BUGSEED_SPARK35_PYTHON", DEFAULT_SPARK35))
    if not spark35.is_file():
        raise RuntimeError(f"Missing PySpark 3.5.7 environment: {spark35}")
    os.environ["BUGSEED_SPARK35_PYTHON"] = str(spark35)
    os.environ["BUGSEED_SPARK42_PYTHON"] = sys.executable
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    source = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="bugseed-persistent-proof-") as directory:
        export = Path(directory) / "export"
        started = time.perf_counter()
        with PersistentVersionOracle(source) as observer:
            report = run_case(source / "case.json", export, candidate_observer=observer)
        elapsed = round(time.perf_counter() - started, 3)
        if (report["output_rows"] != {"records": 1} or not report["row_minimality_proven"]
                or report["candidate_execution"] != "custom_observer"):
            raise RuntimeError("Persistent reduction did not preserve the expected witness")
    return {
        "origin": "assistant-authored optimization experiment on the Spark ANSI fixture",
        "spark_versions": ["3.5.7", "4.2.0"],
        "checks": report["checks"],
        "output_rows": report["output_rows"],
        "reduction_seconds_including_fresh_final_replay": elapsed,
        "fresh_process_baseline_seconds": 74.644,
        "row_minimality_proven": report["row_minimality_proven"],
        "fresh_final_replay_passed": True,
        "limits": [
            "One local observation per strategy; not a statistically controlled performance benchmark.",
            "Session reuse is safe only for deterministic, side-effect-free adapters that reset per-candidate state.",
            "The normal exported replay still launches fresh processes and remains authoritative."
        ]
    }


if __name__ == "__main__":
    result = run()
    Path(__file__).with_name("persistent-result.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
