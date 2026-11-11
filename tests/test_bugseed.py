import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bugseed import CaseError, load_case, run_case, write_tables  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
