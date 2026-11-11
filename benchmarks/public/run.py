"""Run two issue-derived DuckDB cases with isolated pinned engine installs.

Install duckdb==1.5.1 and duckdb==1.4.4 into the sibling workspace tmp paths
listed in benchmarks/PUBLIC_CASES.md before running this script.
"""

import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bugseed import run_case  # noqa: E402
from benchmarks.run import raw_source_matches  # noqa: E402

ENGINE_ROOT = ROOT.parent / "tmp" / "bugseed-upstream"
CASES = (
    ("duckdb_parquet_json_19366", "1.4.1"),
    ("duckdb_escape_22153", "1.5.1"),
    ("duckdb_sampling_21000", "1.4.4"),
)


def run() -> dict:
    results = []
    old_pythonpath = os.environ.get("PYTHONPATH")
    try:
        with tempfile.TemporaryDirectory(prefix="bugseed-public-") as temp:
            for name, version in CASES:
                directory = ROOT / "benchmarks" / "public" / name
                if name == "duckdb_sampling_21000":
                    subprocess.run([sys.executable, str(directory / "generate.py")],
                                   cwd=directory, check=True, capture_output=True, text=True)
                engine = ENGINE_ROOT / f"duckdb-{version}"
                if not (engine / "duckdb").exists():
                    raise RuntimeError(f"Missing isolated DuckDB install: {engine}")
                os.environ["PYTHONPATH"] = str(engine) + (os.pathsep + old_pythonpath if old_pythonpath else "")
                manifest = directory / "case.json"
                case = json.loads(manifest.read_text(encoding="utf-8"))
                source_matches = raw_source_matches(manifest, case)
                started = time.perf_counter()
                output = Path(temp) / name
                report = run_case(manifest, output)
                replay = subprocess.run([sys.executable, str(output / "replay.py")], cwd=output,
                                        capture_output=True, text=True, check=False)
                input_path = output / case["inputs"][0]["path"]
                payload = input_path.read_text(encoding="utf-8")
                if name == "duckdb_parquet_json_19366":
                    records = [json.loads(line) for line in payload.splitlines()]
                    references = records[0].get("payload", {}).get("references", {}) if len(records) == 1 else {}
                    witness = (len(records) == 1 and isinstance(references, dict) and len(references) == 1
                               and next(iter(references.values())) is None)
                elif name == "duckdb_escape_22153":
                    witness = '"a""b"' in payload
                else:
                    witness = payload.count("Alice,Acme Corp") >= 20480 and 'Bob,"Beth, Bens. Co."' in payload
                control = subprocess.run([sys.executable, str(directory / "control.py"),
                                          str(input_path)], cwd=directory,
                                         capture_output=True, text=True, check=False)
                results.append({"case": name, "source": {
                    "duckdb_parquet_json_19366": "https://github.com/duckdb/duckdb/issues/19366",
                    "duckdb_escape_22153": "https://github.com/duckdb/duckdb/issues/22153",
                    "duckdb_sampling_21000": "https://github.com/duckdb/duckdb/issues/21000",
                }[name], "duckdb_version": version, "raw_source_matches": source_matches,
                    "source_rows": report["source_rows"]["records"],
                    "output_rows": report["output_rows"]["records"],
                    "checks": report["checks"], "budget_exhausted": report["budget_exhausted"],
                    "row_minimality_proven": report["row_minimality_proven"],
                    "json_key_minimality_proven": report["json_key_minimality_proven"],
                    "source_bytes": (directory / case["inputs"][0]["path"]).stat().st_size,
                    "output_bytes": input_path.stat().st_size,
                    "seconds": round(time.perf_counter() - started, 3),
                    "replay_passed": replay.returncode == 0,
                    "witness_passed": witness,
                    "documented_workaround_control_passed": control.returncode == 0})
    finally:
        if old_pythonpath is None:
            os.environ.pop("PYTHONPATH", None)
        else:
            os.environ["PYTHONPATH"] = old_pythonpath
    return {"python": platform.python_version(), "platform": platform.platform(),
            "case_origin": "Author-generated fixtures and wrappers adapted from the linked public upstream issue reports; not original reporter attachments or new bug discoveries.",
            "results": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
