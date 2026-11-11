"""Re-run the fictional differential feasibility experiment."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bugseed import run_case  # noqa: E402
from experiments.differential_null.reproduce import outputs  # noqa: E402


def run() -> dict:
    manifest = Path(__file__).with_name("case.json")
    with tempfile.TemporaryDirectory(prefix="bugseed-diff-spike-") as directory:
        out = Path(directory) / "export"
        report = run_case(manifest, out)
        with (out / "transactions.csv").open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        before, after = outputs(out / "transactions.csv")
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        witness = rows == [{"store_id": "C", "amount": ""}] and before == [("C", 0)] and after == [("C", None)]
        if not witness or replay.returncode != 0:
            raise RuntimeError("differential witness or replay failed")
        return {"origin": "fictional author-written SQLite before/after case, not PySpark or an independent user",
                "source_rows": report["source_rows"]["transactions"],
                "output_rows": report["output_rows"]["transactions"],
                "checks": report["checks"],
                "row_minimality_proven": report["row_minimality_proven"],
                "original_output": before, "refactored_output": after,
                "replay_passed": True,
                "limitations": ["The author supplied both transformations and the selected failure marker.",
                                "No Spark execution, generic comparator, setup-time measurement, or external pilot."]}


if __name__ == "__main__":
    result = run()
    Path(__file__).with_name("result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
