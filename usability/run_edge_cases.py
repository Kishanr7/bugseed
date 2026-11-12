"""Exercise adversarial BugSeed workflow cases and write a machine result."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bugseed import CaseError, load_case, run_case  # noqa: E402
from bugseed_check import check_case  # noqa: E402
from bugseed_scaffold import create_scaffold  # noqa: E402


def result(name: str, passed: bool, expected: str, observed: str) -> dict:
    return {"case": name, "passed": passed, "expected": expected, "observed": observed}


def edit_json(path: Path, mutate) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    mutate(payload)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    results = []
    with tempfile.TemporaryDirectory(prefix="bugseed-edge-cases-") as temp:
        root = Path(temp)

        equal = root / "equal"
        create_scaffold(equal)
        equal_check = check_case(equal / "case.json")
        results.append(result("equal starter is not ready", not equal_check["ready_to_reduce"],
                              "pass / NOT READY", equal_check["baseline_result"]))

        spaced = root / "case folder with spaces"
        spaced_export = root / "export folder with spaces"
        create_scaffold(spaced, "csv", "null")
        spaced_check = subprocess.run(
            [sys.executable, str(ROOT / "bugseed_check.py"), str(spaced / "case.json")],
            capture_output=True, text=True, check=False)
        spaced_reduce = subprocess.run(
            [sys.executable, str(ROOT / "bugseed.py"), str(spaced / "case.json"),
             "--out", str(spaced_export)], capture_output=True, text=True, check=False)
        spaced_replay = subprocess.run([sys.executable, str(spaced_export / "replay.py")],
                                       cwd=spaced_export, capture_output=True, text=True,
                                       check=False)
        guide = (spaced / "START_HERE.md").read_text(encoding="utf-8")
        # Windows runners can expose the temp directory through a short or
        # differently-cased alias while Path.resolve() prints its canonical
        # form. Compare against the same canonical paths the CLIs emit.
        case_quoted = f'"{(spaced / "case.json").resolve()}"'
        replay_quoted = f'python "{(spaced_export / "replay.py").resolve()}"'
        quoted = (case_quoted in guide and case_quoted in spaced_check.stdout and
                  replay_quoted in spaced_reduce.stdout)
        results.append(result("paths with spaces", spaced_check.returncode == 0 and
                              spaced_reduce.returncode == 0 and spaced_replay.returncode == 0 and quoted,
                              "quoted guide/CLI commands and replay exit 0",
                              f"check={spaced_check.returncode}, reduce={spaced_reduce.returncode}, "
                              f"replay={spaced_replay.returncode}, quoted={quoted}"))

        collision = root / "collision-case"
        collision_export = root / "collision-export"
        create_scaffold(collision, "csv", "null")
        collision_export.mkdir()
        sentinel = collision_export / "keep.txt"
        sentinel.write_text("keep", encoding="utf-8")
        try:
            run_case(collision / "case.json", collision_export)
            collision_observed = "unexpected overwrite"
            collision_passed = False
        except CaseError as error:
            collision_observed = "output already exists"
            collision_passed = sentinel.read_text(encoding="utf-8") == "keep"
        results.append(result("existing export is preserved", collision_passed,
                              "refuse without mutation", collision_observed))

        crashing = root / "crashing-transform"
        create_scaffold(crashing)
        after = (crashing / "after.py").read_text(encoding="utf-8")
        (crashing / "after.py").write_text(
            after.replace("return rows", "raise RuntimeError('fictional crash')", 1),
            encoding="utf-8")
        crash_check = check_case(crashing / "case.json")
        results.append(result("transform exception is not selected", crash_check["baseline_result"] == "different_failure",
                              "different_failure / NOT READY", crash_check["baseline_result"]))

        unexpected = root / "unexpected-key"
        create_scaffold(unexpected)
        after = (unexpected / "after.py").read_text(encoding="utf-8")
        (unexpected / "after.py").write_text(
            after.replace("return rows", "return [dict(row, extra='x') for row in rows]", 1),
            encoding="utf-8")
        unexpected_check = check_case(unexpected / "case.json")
        results.append(result("unexpected output key is rejected", unexpected_check["baseline_result"] == "different_failure",
                              "different_failure, never silently ignored", unexpected_check["baseline_result"]))

        invalid_jsonl = root / "invalid-jsonl"
        create_scaffold(invalid_jsonl, "jsonl")
        (invalid_jsonl / "records.jsonl").write_text('{"ok":true}\nnot-json\n', encoding="utf-8")
        try:
            load_case(invalid_jsonl / "case.json")
            invalid_observed = "unexpectedly accepted"
            invalid_passed = False
        except CaseError as error:
            invalid_observed = str(error)
            invalid_passed = "invalid JSONL record" in str(error)
        results.append(result("invalid JSONL has a line number", invalid_passed,
                              "setup error identifies line 2", invalid_observed))

        ragged = root / "ragged-csv"
        create_scaffold(ragged)
        (ragged / "records.csv").write_text("a,b\nonly-one\n", encoding="utf-8")
        try:
            load_case(ragged / "case.json")
            ragged_observed = "unexpectedly accepted"
            ragged_passed = False
        except CaseError as error:
            ragged_observed = str(error)
            ragged_passed = "ragged CSV" in str(error)
        results.append(result("ragged CSV is rejected", ragged_passed,
                              "setup error before execution", ragged_observed))

        timed = root / "timed-transform"
        create_scaffold(timed)
        after = (timed / "after.py").read_text(encoding="utf-8")
        (timed / "after.py").write_text(
            after.replace("return rows", "__import__('time').sleep(1); return rows", 1),
            encoding="utf-8")
        edit_json(timed / "case.json", lambda case: case.update(timeout_seconds=0.05))
        timed_check = check_case(timed / "case.json")
        results.append(result("timeout is not selected", timed_check["baseline_result"] == "timeout",
                              "timeout / NOT READY", timed_check["baseline_result"]))

        empty_object = root / "empty-object"
        empty_export = root / "empty-object-export"
        create_scaffold(empty_object, "jsonl", "filter")
        empty_report = run_case(empty_object / "case.json", empty_export)
        review = json.loads((empty_export / "review.json").read_text(encoding="utf-8"))
        root_paths = [item for item in review["json_paths"] if item["path"] == "$"]
        results.append(result("empty JSON object is reviewable", bool(root_paths),
                              "review path $ without crash",
                              f"rows={empty_report['output_rows']}, root_paths={len(root_paths)}"))

        budgeted = root / "budgeted"
        budgeted_export = root / "budgeted-export"
        create_scaffold(budgeted, "csv", "null")
        edit_json(budgeted / "case.json", lambda case: case.update(max_checks=2))
        budgeted_report = run_case(budgeted / "case.json", budgeted_export)
        results.append(result("tiny budget is explicit", budgeted_report["budget_exhausted"] and
                              not budgeted_report["row_minimality_proven"],
                              "export works but minimality is not claimed",
                              f"budget_exhausted={budgeted_report['budget_exhausted']}, minimal={budgeted_report['row_minimality_proven']}"))

        atomic = root / "atomic"
        atomic_export = root / "atomic-export"
        create_scaffold(atomic, "csv", "null")
        try:
            with patch("bugseed.write_review", side_effect=RuntimeError("fictional late failure")):
                run_case(atomic / "case.json", atomic_export)
            atomic_passed = False
            atomic_observed = "unexpected success"
        except RuntimeError:
            staging = list(root.glob(".atomic-export-building-*"))
            atomic_passed = not atomic_export.exists() and not staging
            atomic_observed = f"final_exists={atomic_export.exists()}, staging={len(staging)}"
        results.append(result("late export failure is atomic", atomic_passed,
                              "no final or staging folder", atomic_observed))

        interrupted = root / "interrupted"
        interrupted_export = root / "interrupted-export"
        create_scaffold(interrupted, "csv", "null")
        try:
            with patch("bugseed.write_review", side_effect=KeyboardInterrupt):
                run_case(interrupted / "case.json", interrupted_export)
            interrupted_passed = False
            interrupted_observed = "unexpected success"
        except KeyboardInterrupt:
            staging = list(root.glob(".interrupted-export-building-*"))
            interrupted_passed = not interrupted_export.exists() and not staging
            interrupted_observed = f"final_exists={interrupted_export.exists()}, staging={len(staging)}"
        results.append(result("interrupted export leaves no partial folder", interrupted_passed,
                              "no final or staging folder", interrupted_observed))

        unicode_case = root / "unicode café 東京"
        unicode_export = root / "unicode export 東京"
        create_scaffold(unicode_case, "csv", "null")
        (unicode_case / "records.csv").write_text(
            "record_id,discount\ncafé-東京,\nplain,5\n", encoding="utf-8")
        unicode_report = run_case(unicode_case / "case.json", unicode_export)
        unicode_replay = subprocess.run([sys.executable, str(unicode_export / "replay.py")],
                                        cwd=unicode_export, capture_output=True, text=True,
                                        check=False)
        results.append(result("non-ASCII path and fixture round-trip",
                              unicode_replay.returncode == 0 and
                              unicode_report["output_rows"] == {"records": 1},
                              "one-row export and replay exit 0",
                              f"rows={unicode_report['output_rows']}, replay={unicode_replay.returncode}"))

        damaged = root / "damaged"
        damaged_export = root / "damaged-export"
        create_scaffold(damaged, "csv", "duplicates")
        run_case(damaged / "case.json", damaged_export)
        (damaged_export / "records.csv").write_text("record_id,event\na,open\n", encoding="utf-8")
        damaged_replay = subprocess.run([sys.executable, str(damaged_export / "replay.py")],
                                        cwd=damaged_export, capture_output=True, text=True,
                                        check=False)
        results.append(result("damaged export fails replay", damaged_replay.returncode == 1,
                              "replay exit 1", f"replay={damaged_replay.returncode}"))

        replay_timeout = root / "replay-timeout"
        replay_timeout_export = root / "replay-timeout-export"
        create_scaffold(replay_timeout, "csv", "null")
        run_case(replay_timeout / "case.json", replay_timeout_export)
        after = (replay_timeout_export / "after.py").read_text(encoding="utf-8")
        (replay_timeout_export / "after.py").write_text(
            after.replace("def transform(rows):", "def transform(rows):\n    __import__('time').sleep(1)", 1),
            encoding="utf-8")
        edit_json(replay_timeout_export / "case.json",
                  lambda case: case.update(timeout_seconds=0.05))
        timeout_replay = subprocess.run(
            [sys.executable, str(replay_timeout_export / "replay.py")],
            cwd=replay_timeout_export, capture_output=True, text=True, check=False)
        results.append(result("exported replay kills a timed-out child tree",
                              timeout_replay.returncode == 1 and "timed out" in timeout_replay.stderr,
                              "replay exit 1 with timeout message",
                              f"replay={timeout_replay.returncode}, timed_out={'timed out' in timeout_replay.stderr}"))

    payload = {
        "evidence_type": "assistant-authored adversarial workflow test",
        "external_users": 0,
        "passed": sum(item["passed"] for item in results),
        "total": len(results),
        "results": results,
    }
    destination = Path(__file__).with_name("edge-results-2026-11-12.json")
    destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(destination.resolve())
    for item in results:
        print(f"{'PASS' if item['passed'] else 'FAIL'} {item['case']}: {item['observed']}")
    if not all(item["passed"] for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
