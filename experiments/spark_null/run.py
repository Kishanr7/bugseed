"""Re-run the local Spark differential proof with a configured Java 17 runtime."""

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


def run() -> dict:
    import pyspark
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    if not os.environ.get("JAVA_HOME"):
        raise RuntimeError("Set JAVA_HOME to a Java 17+ installation before running")
    source = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="bugseed-spark-proof-") as directory:
        output = Path(directory) / "export"
        started = time.perf_counter()
        report = run_case(source / "case.json", output)
        reduction_seconds = round(time.perf_counter() - started, 3)
        with (output / "transactions.csv").open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        replay = subprocess.run([sys.executable, "replay.py"], cwd=output,
                                capture_output=True, text=True, check=False)
        control = subprocess.run([sys.executable, str(source / "control.py")], cwd=source,
                                 capture_output=True, text=True, check=False)
        if (rows != [{"store_id": "C", "amount": ""}] or replay.returncode != 0
                or control.returncode != 0 or not report["row_minimality_proven"]):
            raise RuntimeError("Spark witness, replay or repaired control failed")
        return {"origin": "fictional author-written local PySpark before/after case",
                "pyspark_version": pyspark.__version__,
                "python_version": sys.version.split()[0],
                "java_home": "local Java runtime; path omitted from report",
                "source_rows": report["source_rows"],
                "output_rows": report["output_rows"],
                "checks": report["checks"],
                "reduction_seconds_one_local_run": reduction_seconds,
                "row_minimality_proven": report["row_minimality_proven"],
                "standalone_replay_passed": True,
                "null_and_repaired_controls_passed": True,
                "limits": ["One Windows local[1] run with separate Spark startup per candidate.",
                           "No external user, authoring-time measure, migration version comparison or scale claim."]}


if __name__ == "__main__":
    result = run()
    Path(__file__).with_name("result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
