import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bugseed import CaseError, load_case, observe, run_case, write_tables  # noqa: E402
from bugseed_check import check_case  # noqa: E402
from bugseed_scaffold import create_scaffold  # noqa: E402
from examples.differential.differential import ComparisonError, compare, decode_result  # noqa: E402
from experiments.spark_version_ansi.compare_versions import classify  # noqa: E402


class BugSeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.case_dir = self.root / "case"
        shutil.copytree(ROOT / "examples" / "join_fanout", self.case_dir)
        self.manifest = self.case_dir / "case.json"

    def test_reduces_replaces_and_replays(self):
        out = self.root / "export"
        report = run_case(self.manifest, out)
        self.assertEqual(report["source_rows"], {"orders": 10, "profiles": 6})
        self.assertEqual(report["output_rows"], {"orders": 1, "profiles": 2})
        self.assertEqual(report["final_result"], "selected_failure")
        self.assertEqual(report["replacements"][0], {"group": "amount", "accepted": False})
        self.assertTrue(all(group["accepted"] for group in report["replacements"][1:]))
        with (out / "orders.csv").open(newline="") as handle:
            orders = list(csv.DictReader(handle))
        with (out / "profiles.csv").open(newline="") as handle:
            profiles = list(csv.DictReader(handle))
        self.assertEqual(orders[0]["customer_id"], profiles[0]["customer_id"])
        self.assertEqual(profiles[0]["customer_id"], profiles[1]["customer_id"])
        self.assertTrue(orders[0]["customer_id"].startswith("bugseed_customer_"))
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertIn("Selected failure reproduced", replay.stdout)

    def test_different_failure_does_not_qualify(self):
        with (self.case_dir / "profiles.csv").open("w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["profile_id", "customer_id", "contact"])
        with self.assertRaisesRegex(CaseError, "different_failure"):
            run_case(self.manifest, self.root / "export")
        self.assertFalse((self.root / "export").exists())

    def test_mismatched_signature_does_not_qualify(self):
        case = json.loads(self.manifest.read_text())
        case["failure"]["stderr_regex"] = "BUGSEED:UNRELATED"
        self.manifest.write_text(json.dumps(case))
        with self.assertRaisesRegex(CaseError, "different_failure"):
            run_case(self.manifest, self.root / "export")

    def test_replay_detects_repaired_fixture(self):
        out = self.root / "export"
        run_case(self.manifest, out)
        with (out / "profiles.csv").open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        with (out / "profiles.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerow(rows[0])
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 1)
        self.assertIn("not reproduced", replay.stderr)

    def test_budget_stops_search_but_preserves_verified_case(self):
        case = json.loads(self.manifest.read_text())
        case["max_checks"] = 2
        self.manifest.write_text(json.dumps(case))
        out = self.root / "export"
        report = run_case(self.manifest, out)
        self.assertTrue(report["budget_exhausted"])
        self.assertEqual(report["checks"], 2)
        self.assertEqual(report["source_rows"], report["output_rows"])
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)

    def test_timeout_cannot_be_mistaken_for_selected_failure(self):
        (self.case_dir / "reproduce.py").write_text("import time\ntime.sleep(1)\n")
        case = json.loads(self.manifest.read_text())
        case["timeout_seconds"] = 0.01
        self.manifest.write_text(json.dumps(case))
        with self.assertRaisesRegex(CaseError, "timeout"):
            run_case(self.manifest, self.root / "export")

    def test_review_flags_retained_email_without_copying_its_value(self):
        source = ROOT / "benchmarks" / "cases" / "json_payload"
        shutil.copytree(source, self.case_dir, dirs_exist_ok=True)
        with (self.case_dir / "reproduce.py").open("a", encoding="utf-8") as handle:
            handle.write('\nAPI_KEY = "fictional_test_value"\n')
        out = self.root / "export"
        run_case(self.manifest, out)
        review = json.loads((out / "review.json").read_text())
        notes = next(column for column in review["columns"] if column["column"] == "note")
        self.assertEqual(notes["value_cues"]["email_shape"], 1)
        self.assertEqual(notes["source_matching_cells"], 1)
        self.assertNotIn("owner@example.invalid", (out / "review.md").read_text())
        self.assertTrue(any("credential_word" in item["cues"] for item in review["code_and_manifest_cues"]))
        self.assertNotIn("fictional_test_value", (out / "review.md").read_text())
        review_html = (out / "review.html").read_text(encoding="utf-8")
        self.assertIn("<!doctype html>", review_html)
        self.assertIn('href="messages.csv"', review_html)
        self.assertNotIn("owner@example.invalid", review_html)
        self.assertNotIn("fictional_test_value", review_html)
        self.assertTrue((out / "report.json").is_file())

    def test_csv_quote_form_survives_deletion(self):
        source = ROOT / "benchmarks" / "cases" / "quoted_empty"
        shutil.copytree(source, self.case_dir, dirs_exist_ok=True)
        out = self.root / "export"
        report = run_case(self.manifest, out)
        self.assertEqual(report["output_rows"], {"values": 2})
        raw = (out / "values.csv").read_text(encoding="utf-8")
        self.assertIn('1,""\n', raw)
        self.assertIn('2,\n', raw)
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)

    def test_pinned_requirements_are_copied_for_review(self):
        case = json.loads(self.manifest.read_text())
        case["requirements"] = "requirements.txt"
        self.manifest.write_text(json.dumps(case))
        (self.case_dir / "requirements.txt").write_text("duckdb==1.5.1\n", encoding="utf-8")
        out = self.root / "export"
        run_case(self.manifest, out)
        self.assertEqual((out / "requirements.txt").read_text(encoding="utf-8"), "duckdb==1.5.1\n")
        review = json.loads((out / "review.json").read_text(encoding="utf-8"))
        self.assertIn("requirements.txt", {item["path"] for item in review["files"]})

    def test_unchanged_csv_keeps_crlf_and_multiline_quoting(self):
        source = ROOT / "benchmarks" / "cases" / "quoted_empty"
        shutil.copytree(source, self.case_dir, dirs_exist_ok=True)
        original = b'id,value\r\n1,""\r\n2,\r\n3,"two\r\nlines"\r\n'
        (self.case_dir / "values.csv").write_bytes(original)
        case, tables = load_case(self.manifest)
        self.assertEqual(len(tables["values"].rows), 3)
        out = self.root / "roundtrip"
        out.mkdir()
        write_tables(out, case, tables)
        self.assertEqual((out / "values.csv").read_bytes(), original)

    def test_final_pass_revisits_earlier_table(self):
        (self.case_dir / "a.csv").write_text("id\n1\n2\n", encoding="utf-8")
        (self.case_dir / "b.csv").write_text("id\n1\n2\n", encoding="utf-8")
        (self.case_dir / "reproduce.py").write_text(
            "import csv,sys\n"
            "a=list(csv.DictReader(open(sys.argv[1])))\n"
            "b=list(csv.DictReader(open(sys.argv[2])))\n"
            "if len(b)==1 or (len(b)>=2 and len(a)>=1):\n"
            " print('BUGSEED:CROSS_TABLE',file=sys.stderr);sys.exit(1)\n",
            encoding="utf-8",
        )
        self.manifest.write_text(json.dumps({
            "version": 1, "script": "reproduce.py",
            "command": ["{python}", "{script}", "{input:a}", "{input:b}"],
            "inputs": [{"name": "a", "path": "a.csv", "format": "csv"},
                       {"name": "b", "path": "b.csv", "format": "csv"}],
            "failure": {"exit_code": 1, "stderr_regex": "BUGSEED:CROSS_TABLE"},
        }))
        report = run_case(self.manifest, self.root / "export")
        self.assertEqual(report["output_rows"], {"a": 0, "b": 1})
        self.assertTrue(report["row_minimality_proven"])
        self.assertFalse(report["budget_exhausted"])

    def test_budget_does_not_claim_row_minimality(self):
        case = json.loads(self.manifest.read_text())
        case["max_checks"] = 2
        self.manifest.write_text(json.dumps(case))
        report = run_case(self.manifest, self.root / "export")
        self.assertFalse(report["row_minimality_proven"])

    def test_manifest_rejects_export_file_collision(self):
        case = json.loads(self.manifest.read_text())
        case["script"] = "replay.py"
        (self.case_dir / "replay.py").write_text("pass\n", encoding="utf-8")
        self.manifest.write_text(json.dumps(case))
        with self.assertRaises(CaseError):
            load_case(self.manifest)

    def test_manifest_rejects_duplicate_input_paths(self):
        case = json.loads(self.manifest.read_text())
        case["inputs"][1]["path"] = case["inputs"][0]["path"]
        self.manifest.write_text(json.dumps(case))
        with self.assertRaises(CaseError):
            load_case(self.manifest)

    def test_manifest_rejects_malformed_objects(self):
        for bad in ([], {"version": 1, "script": "reproduce.py", "command": ["{python}", "{script}", "{input:orders}", "{input:profiles}"], "inputs": [None]},):
            self.manifest.write_text(json.dumps(bad))
            with self.assertRaises(CaseError):
                load_case(self.manifest)

    def test_manifest_rejects_unusable_check_budget(self):
        case = json.loads(self.manifest.read_text())
        for budget in (0, 1, 1.5, True):
            case["max_checks"] = budget
            self.manifest.write_text(json.dumps(case))
            with self.assertRaisesRegex(CaseError, "max_checks"):
                load_case(self.manifest)

    def test_jsonl_reduces_replays_and_reviews_nested_values(self):
        (self.case_dir / "records.jsonl").write_text(
            '{"kind":"ordinary","contact":"fictional"}\n'
            '{"kind":"trigger","details":{"value":null,"email":"owner@example.invalid"}}\n'
            '{"kind":"ordinary","contact":"another"}\n', encoding="utf-8")
        (self.case_dir / "reproduce.py").write_text(
            "import json,sys\n"
            "for line in open(sys.argv[1],encoding='utf-8'):\n"
            " row=json.loads(line)\n"
            " if (row.get('details',{}).get('value','missing') is None and "
            "row.get('details',{}).get('email')=='owner@example.invalid'):\n"
            "  print('BUGSEED:JSONL',file=sys.stderr);sys.exit(1)\n",
            encoding="utf-8",
        )
        self.manifest.write_text(json.dumps({
            "version": 1, "script": "reproduce.py",
            "command": ["{python}", "{script}", "{input:records}"],
            "inputs": [{"name": "records", "path": "records.jsonl", "format": "jsonl"}],
            "failure": {"exit_code": 1, "stderr_regex": "BUGSEED:JSONL"},
        }))
        out = self.root / "export"
        report = run_case(self.manifest, out)
        self.assertEqual(report["output_rows"], {"records": 1})
        self.assertTrue(report["row_minimality_proven"])
        self.assertTrue(report["json_key_minimality_proven"])
        reduced = json.loads((out / "records.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(reduced, {"details": {"value": None, "email": "owner@example.invalid"}})
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        review = json.loads((out / "review.json").read_text(encoding="utf-8"))
        nested = next(item for item in review["json_paths"] if item["path"] == '$["details"]["email"]')
        self.assertEqual(nested["source_matching_values"], 1)
        self.assertEqual(nested["value_cues"]["email_shape"], 1)
        self.assertNotIn("owner@example.invalid", (out / "review.md").read_text(encoding="utf-8"))

    def test_jsonl_unchanged_bytes_and_invalid_record(self):
        original = b'{"key":"first"}\r\n{"key":"second"}'
        (self.case_dir / "records.jsonl").write_bytes(original)
        case = json.loads(self.manifest.read_text())
        case["command"].append("{input:records}")
        case["inputs"].append({"name": "records", "path": "records.jsonl", "format": "jsonl"})
        self.manifest.write_text(json.dumps(case))
        parsed, tables = load_case(self.manifest)
        out = self.root / "roundtrip"
        out.mkdir()
        write_tables(out, parsed, tables)
        self.assertEqual((out / "records.jsonl").read_bytes(), original)
        (self.case_dir / "records.jsonl").write_text('{"key":"ok"}\n[]\n', encoding="utf-8")
        with self.assertRaisesRegex(CaseError, "must be an object"):
            load_case(self.manifest)

    def test_jsonl_budget_does_not_claim_key_minimality(self):
        (self.case_dir / "records.jsonl").write_text('{"a":1}\n', encoding="utf-8")
        (self.case_dir / "reproduce.py").write_text(
            "import sys\nprint('BUGSEED:ALWAYS',file=sys.stderr)\nsys.exit(1)\n", encoding="utf-8")
        self.manifest.write_text(json.dumps({
            "version": 1, "script": "reproduce.py",
            "command": ["{python}", "{script}", "{input:records}"],
            "inputs": [{"name": "records", "path": "records.jsonl", "format": "jsonl"}],
            "failure": {"exit_code": 1, "stderr_regex": "BUGSEED:ALWAYS"},
            "max_checks": 2,
        }))
        report = run_case(self.manifest, self.root / "export")
        self.assertFalse(report["json_key_minimality_proven"])

    def test_differential_comparison_preserves_duplicate_null_and_schema_semantics(self):
        schema = [["value", "number"]]
        self.assertEqual(compare((schema, [[1], [1]]), (schema, [[1]])),
                         {"kind": "rows", "only_before": 1, "only_after": 0})
        self.assertEqual(compare((schema, [[0]]), (schema, [[None]]))["kind"], "rows")
        self.assertEqual(compare((schema, [[1], [2]]), (schema, [[2], [1]]))["kind"], "equal")
        self.assertEqual(compare((schema, [[1]]), ([["value", "text"]], [[1]]))["kind"], "schema")
        with self.assertRaises(ComparisonError):
            decode_result('{"schema":[["a","number"]],"rows":[[]]}')
        with self.assertRaises(ComparisonError):
            decode_result('{"schema":[["a","number"]],"rows":[[NaN]]}')

    def test_differential_example_reduces_and_copies_both_versions(self):
        shutil.copytree(ROOT / "examples" / "differential", self.case_dir, dirs_exist_ok=True)
        out = self.root / "export"
        report = run_case(self.manifest, out)
        self.assertEqual(report["output_rows"], {"transactions": 1})
        self.assertTrue(report["row_minimality_proven"])
        self.assertTrue((out / "before.py").is_file() and (out / "after.py").is_file())
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        manifest = json.loads(self.manifest.read_text())
        manifest["files"] = ["before.py", "before.py"]
        self.manifest.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(CaseError, "files must contain"):
            load_case(self.manifest)

    def test_differential_transform_error_is_not_a_selected_difference(self):
        shutil.copytree(ROOT / "examples" / "differential", self.case_dir, dirs_exist_ok=True)
        (self.case_dir / "after.py").write_text("raise RuntimeError('different failure')\n", encoding="utf-8")
        with self.assertRaisesRegex(CaseError, "different_failure"):
            run_case(self.manifest, self.root / "export")

    def test_differential_two_input_join_keeps_duplicate_relationship(self):
        shutil.copytree(ROOT / "examples" / "differential_join", self.case_dir, dirs_exist_ok=True)
        out = self.root / "export"
        report = run_case(self.manifest, out)
        self.assertEqual(report["output_rows"], {"orders": 1, "profiles": 2})
        with (out / "orders.csv").open(newline="", encoding="utf-8") as handle:
            order = list(csv.DictReader(handle))[0]
        with (out / "profiles.csv").open(newline="", encoding="utf-8") as handle:
            profiles = list(csv.DictReader(handle))
        self.assertTrue(all(profile["customer_id"] == order["customer_id"] for profile in profiles))
        self.assertTrue(report["row_minimality_proven"])
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)

    def test_differential_duplicate_output_needs_two_input_rows(self):
        shutil.copytree(ROOT / "examples" / "differential_duplicates", self.case_dir, dirs_exist_ok=True)
        out = self.root / "export"
        report = run_case(self.manifest, out)
        self.assertEqual(report["output_rows"], {"events": 2})
        self.assertTrue(report["row_minimality_proven"])
        with (out / "events.csv").open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["customer_id"] for row in rows], ["A", "A"])
        replay = subprocess.run([sys.executable, str(out / "replay.py")], cwd=out,
                                capture_output=True, text=True, check=False)
        self.assertEqual(replay.returncode, 0, replay.stderr)

    def test_differential_example_runners_stay_identical(self):
        canonical = (ROOT / "examples" / "differential" / "differential.py").read_bytes()
        for folder in ("differential_join", "differential_duplicates"):
            self.assertEqual((ROOT / "examples" / folder / "differential.py").read_bytes(), canonical)

    def test_cross_version_outcome_selects_only_documented_transition(self):
        success = {"status": "ok", "schema": [["value", "int"]], "rows": [[None]]}
        invalid_cast = {"status": "error", "error_class": "CAST_INVALID_INPUT"}
        other_error = {"status": "error", "error_class": "ARITHMETIC_OVERFLOW"}
        self.assertEqual(classify(success, invalid_cast), (
            1, "BUGSEED:VERSION_OUTCOME_DIFFERENCE:success-to-CAST_INVALID_INPUT"))
        self.assertEqual(classify(success, success), (0, None))
        self.assertEqual(classify(success, other_error), (2, "BUGSEED:UNSELECTED_VERSION_DIFFERENCE"))

    def test_custom_candidate_observer_does_not_replace_fresh_final_replay(self):
        calls = []

        def candidate_observer(root, case, tables):
            calls.append({name: len(table.rows) for name, table in tables.items()})
            return observe(root, case, tables)

        report = run_case(self.manifest, self.root / "export", candidate_observer=candidate_observer)
        self.assertEqual(report["candidate_execution"], "custom_observer")
        self.assertEqual(len(calls), report["checks"] - 1)
        self.assertEqual(report["final_result"], "selected_failure")

    def test_differential_scaffold_is_runnable_equal_and_never_overwrites(self):
        starter = self.root / "starter"
        create_scaffold(starter)
        case, tables = load_case(starter / "case.json")
        self.assertEqual(list(tables), ["records"])
        run = subprocess.run([sys.executable, "differential.py", "before.py", "after.py", "records.csv"],
                             cwd=starter, capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["kind"], "equal")
        with self.assertRaisesRegex(FileExistsError, "already exists"):
            create_scaffold(starter)
        with self.assertRaisesRegex(CaseError, "baseline does not match"):
            run_case(starter / "case.json", self.root / "export")

    def test_jsonl_differential_scaffold_is_runnable_and_validated(self):
        starter = self.root / "jsonl-starter"
        create_scaffold(starter, "jsonl")
        case, tables = load_case(starter / "case.json")
        self.assertEqual(case["inputs"][0]["format"], "jsonl")
        self.assertEqual(tables["records"].rows,
                         [{"record_id": "example", "value": "replace-me"}])
        run = subprocess.run([sys.executable, "differential.py", "before.py", "after.py",
                              "records.jsonl"], cwd=starter, capture_output=True,
                             text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["kind"], "equal")
        with self.assertRaisesRegex(ValueError, "unsupported starter format"):
            create_scaffold(self.root / "bad-starter", "parquet")

    def test_ready_examples_check_reduce_review_and_replay(self):
        for example, input_format in (("null", "csv"), ("duplicates", "csv"),
                                      ("filter", "jsonl")):
            with self.subTest(example=example):
                starter = self.root / f"starter-{example}"
                export = self.root / f"export-{example}"
                create_scaffold(starter, input_format, example)
                self.assertTrue(check_case(starter / "case.json")["ready_to_reduce"])
                report = run_case(starter / "case.json", export)
                self.assertEqual(report["final_result"], "selected_failure")
                self.assertTrue((export / "review.md").is_file())
                self.assertTrue((export / "review.html").is_file())
                replay = subprocess.run([sys.executable, str(export / "replay.py")],
                                        cwd=export, capture_output=True, text=True,
                                        check=False)
                self.assertEqual(replay.returncode, 0, replay.stderr)

    def test_check_cli_is_readable_and_json_remains_available(self):
        human = subprocess.run([sys.executable, str(ROOT / "bugseed_check.py"),
                                str(self.manifest)], capture_output=True, text=True,
                               check=False)
        self.assertEqual(human.returncode, 0, human.stderr)
        self.assertIn("BugSeed case: READY", human.stdout)
        machine = subprocess.run([sys.executable, str(ROOT / "bugseed_check.py"),
                                  str(self.manifest), "--json"], capture_output=True,
                                 text=True, check=False)
        self.assertEqual(machine.returncode, 0, machine.stderr)
        self.assertTrue(json.loads(machine.stdout)["ready_to_reduce"])

    def test_reduce_cli_json_output_remains_machine_readable(self):
        export = self.root / "json-cli-export"
        run = subprocess.run([sys.executable, str(ROOT / "bugseed.py"), str(self.manifest),
                              "--out", str(export), "--json"], capture_output=True,
                             text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        payload = json.loads(run.stdout)
        self.assertEqual(payload["final_result"], "selected_failure")
        self.assertNotIn("history", payload)
        self.assertTrue((export / "report.json").is_file())

    def test_export_is_atomic_when_review_generation_fails(self):
        export = self.root / "atomic-export"
        with patch("bugseed.write_review", side_effect=RuntimeError("synthetic review failure")):
            with self.assertRaisesRegex(RuntimeError, "synthetic review failure"):
                run_case(self.manifest, export)
        self.assertFalse(export.exists())
        self.assertEqual(list(self.root.glob(".atomic-export-building-*")), [])

    def test_export_staging_is_removed_on_keyboard_interrupt(self):
        export = self.root / "interrupted-export"
        with patch("bugseed.write_review", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                run_case(self.manifest, export)
        self.assertFalse(export.exists())
        self.assertEqual(list(self.root.glob(".interrupted-export-building-*")), [])

    def test_candidate_process_tree_is_terminated_on_keyboard_interrupt(self):
        case, tables = load_case(self.manifest)
        process = Mock(pid=999999)
        process.communicate.side_effect = KeyboardInterrupt
        with patch("bugseed.subprocess.Popen", return_value=process), \
                patch("bugseed.terminate_process_tree") as terminate:
            with self.assertRaises(KeyboardInterrupt):
                observe(self.case_dir, case, tables)
        terminate.assert_called_once_with(process)

    def test_scaffold_rejects_unexpected_transform_keys_instead_of_hiding_them(self):
        starter = self.root / "shape-starter"
        create_scaffold(starter)
        after = (starter / "after.py").read_text(encoding="utf-8")
        after = after.replace("return rows", "return [dict(row, surprise='value') for row in rows]", 1)
        (starter / "after.py").write_text(after, encoding="utf-8")
        run = subprocess.run([sys.executable, "differential.py", "before.py", "after.py",
                              "records.csv"], cwd=starter, capture_output=True, text=True,
                             check=False)
        self.assertEqual(run.returncode, 2)
        self.assertIn("BUGSEED:DIFFERENTIAL_RUN_ERROR:RuntimeError", run.stderr)

    def test_check_case_reports_ready_and_nonmatching_baselines_without_values(self):
        ready = check_case(self.manifest)
        self.assertTrue(ready["ready_to_reduce"])
        self.assertEqual(ready["baseline_result"], "selected_failure")
        self.assertEqual(ready["input_rows"], {"orders": 10, "profiles": 6})
        self.assertNotIn("history", ready)
        starter = self.root / "starter-check"
        create_scaffold(starter)
        equal = check_case(starter / "case.json")
        self.assertFalse(equal["ready_to_reduce"])
        self.assertEqual(equal["baseline_result"], "pass")

    def test_owner_review_trials_reduce_and_replay(self):
        trials = ROOT / "usability" / "owner_trials"
        expectations = {
            "01_invoice_region_fanout": ({"invoices": 1, "regions": 2},
                                          {"account": True, "invoice": True}),
            "02_nested_json_routing": ({"events": 1}, {}),
            "03_pending_refund": ({"payments": 1, "refunds": 1},
                                   {"payment": True, "refund": True}),
        }
        for name, (rows, replacements) in expectations.items():
            with self.subTest(name=name):
                export = self.root / f"{name}-export"
                report = run_case(trials / name / "case.json", export)
                self.assertEqual(report["output_rows"], rows)
                self.assertEqual(
                    {item["group"]: item["accepted"] for item in report["replacements"]},
                    replacements)
                replay = subprocess.run([sys.executable, str(export / "replay.py")],
                                        cwd=export, capture_output=True, text=True,
                                        check=False)
                self.assertEqual(replay.returncode, 0, replay.stderr)

        nested_export = self.root / "02_nested_json_routing-export"
        nested = json.loads((nested_export / "events.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(nested, {"event_type": "refund",
                                  "metadata": {"route": "legacy"},
                                  "payload": {"schema_version": 3}})


if __name__ == "__main__":
    unittest.main()
