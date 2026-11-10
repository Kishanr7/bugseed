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
from bugseed import CaseError, run_case  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
