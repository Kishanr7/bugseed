"""Validate a BugSeed manifest and classify its baseline without reducing it."""

import argparse
import json
from pathlib import Path

from bugseed import CaseError, load_case, observe


def check_case(manifest: Path) -> dict:
    case, tables = load_case(manifest)
    result = observe(manifest.resolve().parent, case, tables)
    return {
        "manifest_valid": True,
        "baseline_result": result,
        "ready_to_reduce": result == "selected_failure",
        "input_rows": {name: len(table.rows) for name, table in tables.items()},
        "trusted_code_executed": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="path to case.json")
    args = parser.parse_args()
    try:
        report = check_case(args.manifest)
    except (CaseError, OSError, ValueError, json.JSONDecodeError) as error:
        parser.exit(2, f"BugSeed check: {error}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["ready_to_reduce"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
