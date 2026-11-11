"""Create a private differential-case starter without overwriting files."""

import argparse
import json
from pathlib import Path


CSV_TRANSFORM = '''"""Edit transform() to emit this version's deterministic output rows."""

import csv
import json
import sys


def transform(rows):
    # Replace this identity example with the original/refactored logic.
    return rows


with open(sys.argv[1], newline="", encoding="utf-8") as handle:
    reader = csv.DictReader(handle)
    rows = [dict(row) for row in reader]
    columns = reader.fieldnames or []
result = transform(rows)
print(json.dumps({"schema": [[column, "text"] for column in columns],
                  "rows": [[row.get(column) for column in columns] for row in result]}))
'''

JSONL_TRANSFORM = '''"""Edit transform() to emit this version's deterministic output rows."""

import json
import sys


def transform(rows):
    # Replace this identity example with the original/refactored logic.
    return rows


with open(sys.argv[1], encoding="utf-8") as handle:
    rows = [json.loads(line) for line in handle if line.strip()]
if not all(isinstance(row, dict) for row in rows):
    raise ValueError("JSONL records must be objects")
columns = sorted({key for row in rows for key in row})
result = transform(rows)
print(json.dumps({"schema": [[column, "json"] for column in columns],
                  "rows": [[row.get(column) for column in columns] for row in result]}))
'''

RUNNER = '''"""Compare two trusted local transforms on identical CSV fixtures."""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys


def decode(text):
    def reject(value):
        raise ValueError(value)
    result = json.loads(text, parse_constant=reject)
    if not isinstance(result, dict) or set(result) != {"schema", "rows"}:
        raise ValueError("output needs schema and rows only")
    schema, rows = result["schema"], result["rows"]
    if (not isinstance(schema, list) or not all(isinstance(item, list) and len(item) == 2
                                                and all(isinstance(part, str) for part in item)
                                                for item in schema)):
        raise ValueError("invalid schema")
    if len({item[0] for item in schema}) != len(schema):
        raise ValueError("duplicate columns")
    if not isinstance(rows, list) or not all(isinstance(row, list) and len(row) == len(schema)
                                              for row in rows):
        raise ValueError("invalid rows")
    return schema, rows


def execute(script, fixtures):
    run = subprocess.run([sys.executable, str(script), *fixtures], capture_output=True,
                         text=True, timeout=30, check=False)
    if run.returncode != 0:
        raise RuntimeError("transform failed")
    return decode(run.stdout)


def bag(rows):
    return Counter(json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                   for row in rows)


def main(args):
    try:
        before = execute(Path(args[1]), args[3:])
        after = execute(Path(args[2]), args[3:])
        if before[0] != after[0]:
            kind = "schema"
        elif bag(before[1]) != bag(after[1]):
            kind = "rows"
        else:
            print(json.dumps({"kind": "equal", "row_count": len(before[1])}))
            return 0
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, UnicodeError) as error:
        print(f"BUGSEED:DIFFERENTIAL_RUN_ERROR:{type(error).__name__}", file=sys.stderr)
        return 2
    print(json.dumps({"kind": kind}))
    print("BUGSEED:OUTPUT_DIFFERENCE:" + kind, file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
'''

START = '''# Start here

1. Replace `{fixture}` with a small permitted {format_name} fixture. Keep the filename or update `case.json`.
2. Edit only `transform()` in `before.py` and `after.py` first. Each script must emit exactly one JSON object with ordered `schema` and `rows`.
3. Run `python differential.py before.py after.py {fixture}`.
   - Exit 1 with `BUGSEED:OUTPUT_DIFFERENCE:rows` means the starter oracle is ready.
   - If the intended change is schema-only, change `case.json` from `rows` to `schema`.
   - Exit 0 means the transformations are still equal. Exit 2 is a wrapper/runner problem, not a selected difference.
4. Run `python bugseed.py PATH_TO_THIS_FOLDER/case.json --out PATH_TO_NEW_EXPORT` from a source checkout, or use the installed `bugseed` command.
5. Inspect every exported file and run `python replay.py`. This is trusted local code, not a sandbox or privacy certification.

The starter is deliberately an equal identity transform. BugSeed must refuse to reduce it until you author a real selected difference. Do not use secrets, production extracts, or code you cannot share.
'''


def create_scaffold(output: Path, input_format: str = "csv") -> None:
    if input_format not in {"csv", "jsonl"}:
        raise ValueError(f"unsupported starter format: {input_format}")
    if output.exists():
        raise FileExistsError(f"destination already exists: {output}")
    output.mkdir(parents=True)
    fixture = "records.csv" if input_format == "csv" else "records.jsonl"
    manifest = {
        "version": 1,
        "script": "differential.py",
        "files": ["before.py", "after.py"],
        "command": ["{python}", "{script}", "before.py", "after.py", "{input:records}"],
        "inputs": [{"name": "records", "path": fixture, "format": input_format}],
        "failure": {"exit_code": 1, "stderr_regex": "BUGSEED:OUTPUT_DIFFERENCE:rows"},
        "timeout_seconds": 30,
        "max_checks": 100,
    }
    (output / "case.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    transform = CSV_TRANSFORM if input_format == "csv" else JSONL_TRANSFORM
    (output / "before.py").write_text(transform, encoding="utf-8")
    (output / "after.py").write_text(transform, encoding="utf-8")
    (output / "differential.py").write_text(RUNNER, encoding="utf-8")
    fixture_text = ("record_id,value\nexample,replace-me\n" if input_format == "csv"
                    else '{"record_id":"example","value":"replace-me"}\n')
    (output / fixture).write_text(fixture_text, encoding="utf-8")
    (output / "START_HERE.md").write_text(
        START.format(fixture=fixture, format_name=input_format.upper()), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new starter folder")
    parser.add_argument("--format", choices=("csv", "jsonl"), default="csv",
                        help="fixture format (default: csv)")
    args = parser.parse_args()
    try:
        create_scaffold(args.out.resolve(), args.format)
    except (OSError, ValueError) as error:
        parser.exit(2, f"BugSeed scaffold: {error}\n")
    print(args.out.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
