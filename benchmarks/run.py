"""Run held-out synthetic cases and a simple one-row-at-a-time baseline."""

from __future__ import annotations

import json
import csv
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bugseed import CaseError, clone, load_case, observe, run_case  # noqa: E402

CASES = ("event_order", "decimal_pair", "json_payload", "orphan_reference", "quoted_empty")


def witness_check(name: str, output: Path) -> tuple[bool, str]:
    def rows(filename: str) -> list[dict[str, str]]:
        with (output / filename).open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))
    if name == "event_order":
        items = rows("events.csv")
        ok = len(items) == 2 and {item["event_type"] for item in items} == {"created", "updated"} and items[0]["entity_id"] == items[1]["entity_id"]
        return ok, "same entity has update before creation"
    if name == "decimal_pair":
        return {item["amount"] for item in rows("amounts.csv")} == {"0.1", "0.2"}, "original 0.1 and 0.2 pair survives"
    if name == "json_payload":
        items = rows("messages.csv")
        return len(items) == 1 and json.loads(items[0]["payload"])["items"] == [{"value": None}], "nested null survives"
    if name == "orphan_reference":
        items = rows("payments.csv")
        return len(items) == 1 and items[0]["amount"] == "300", "original orphan payment amount survives"
    if name == "quoted_empty":
        raw = (output / "values.csv").read_text(encoding="utf-8")
        return raw.count(',""') == 1 and raw.count(',\n') == 1, "quoted and unquoted empty fields both survive"
    return False, "no witness rule"


def baseline(manifest: Path) -> dict:
    case, tables = load_case(manifest)
    root = manifest.parent
    checks = 1
    started = time.perf_counter()
    if observe(root, case, tables) != "selected_failure":
        return {"status": "baseline_mismatch", "checks": checks,
                "seconds": round(time.perf_counter() - started, 3)}
    for name in tables:
        index = 0
        while index < len(tables[name].rows):
            candidate = clone(tables)
            candidate[name].rows.pop(index)
            candidate[name].raw_rows.pop(index)
            checks += 1
            if observe(root, case, candidate) == "selected_failure":
                tables = candidate
            else:
                index += 1
    checks += 1
    final = observe(root, case, tables)
    return {"status": final, "checks": checks,
            "seconds": round(time.perf_counter() - started, 3),
            "output_rows": {name: len(table.rows) for name, table in tables.items()}}


def raw_source_matches(manifest: Path, case: dict) -> bool:
    tokens = {"{python}": sys.executable, "{script}": case["script"]}
    tokens.update({"{input:" + item["name"] + "}": item["path"] for item in case["inputs"]})
    command = [tokens.get(part, part) for part in case["command"]]
    result = subprocess.run(command, cwd=manifest.parent, capture_output=True, text=True,
                            timeout=case.get("timeout_seconds", 5), check=False)
    return result.returncode == case["failure"]["exit_code"] and bool(re.search(case["failure"]["stderr_regex"], result.stderr))


def run() -> dict:
    results = []
    with tempfile.TemporaryDirectory(prefix="bugseed-benchmark-") as directory:
        for name in CASES:
            manifest = ROOT / "benchmarks" / "cases" / name / "case.json"
            case, tables = load_case(manifest)
            original_rows = {key: len(table.rows) for key, table in tables.items()}
            source_matches = raw_source_matches(manifest, case)
            alternative_witness = None
            if name == "orphan_reference":
                alternate = clone(tables)
                keep = [index for index, row in enumerate(alternate["payments"].rows) if row["payment_ref"] == "p1"]
                alternate["payments"].rows = [alternate["payments"].rows[index] for index in keep]
                alternate["payments"].raw_rows = [alternate["payments"].raw_rows[index] for index in keep]
                alternate["accounts"].rows = []
                alternate["accounts"].raw_rows = []
                alternative_witness = observe(manifest.parent, case, alternate) == "selected_failure"
            comparator = baseline(manifest)
            started = time.perf_counter()
            try:
                output = Path(directory) / name
                report = run_case(manifest, output)
                replay = subprocess.run([sys.executable, str(output / "replay.py")], cwd=output,
                                        capture_output=True, text=True, check=False)
                review = json.loads((output / "review.json").read_text(encoding="utf-8"))
                witness_passed, witness_rule = witness_check(name, output)
                result = {"status": report["final_result"], "checks": report["checks"],
                          "row_minimality_proven": report["row_minimality_proven"],
                          "seconds": round(time.perf_counter() - started, 3),
                          "output_rows": report["output_rows"], "replay_passed": replay.returncode == 0,
                          "witness_passed": witness_passed, "witness_rule": witness_rule,
                          "review_columns": len(review["columns"]),
                          "review_source_matching_cells": sum(col["source_matching_cells"] for col in review["columns"]),
                          "review_code_cues": len(review["code_and_manifest_cues"]),
                          "review_value_cues": {column["column"]: column["value_cues"] for column in review["columns"] if column["value_cues"]},
                          "replacement_decisions": report["replacements"]}
            except CaseError as error:
                result = {"status": "unsupported", "reason": str(error),
                          "seconds": round(time.perf_counter() - started, 3)}
            results.append({"case": name, "original_rows": original_rows,
                            "raw_source_matches": source_matches,
                            "bugseed": result, "one_row_baseline": comparator,
                            "alternative_witness_matches_signature": alternative_witness})
    return {"python": platform.python_version(), "platform": platform.platform(),
            "case_origin": "New fictional cases authored after the first prototype; not independent users or real private bugs. quoted_empty adapts a CSV representation distinction from DuckDB issue 25501 without testing DuckDB itself.",
            "results": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
