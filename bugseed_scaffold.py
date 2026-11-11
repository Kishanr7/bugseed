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
if not isinstance(result, list) or not all(isinstance(row, dict) for row in result):
    raise ValueError("transform() must return a list of dictionaries")
if any(set(row) != set(columns) for row in result):
    raise ValueError("transform output keys must match the input columns; use a custom wrapper for schema changes")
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
if not isinstance(result, list) or not all(isinstance(row, dict) for row in result):
    raise ValueError("transform() must return a list of dictionaries")
if any(set(row) != set(columns) for row in result):
    raise ValueError("transform output keys must match the input fields; use a custom wrapper for schema changes")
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

This folder is one BugSeed case. You only need to edit the fixture and the two
`transform()` functions. The other files are plumbing.

1. Replace `{fixture}` with a small permitted {format_name} fixture. Keep the filename or update `case.json`.
2. Edit only `transform()` in `before.py` and `after.py` first.
3. Run these commands from any terminal:

   ```text
   bugseed-check "{case_path}"
   bugseed "{case_path}" --out "{export_path}"
   python "{replay_path}"
   ```

`bugseed-check` says READY only when the full fixture has the selected row
difference. If it says NOT READY, run `python differential.py before.py after.py
{fixture}` for the lower-level reason. Exit 0 means equal; exit 1 plus
`BUGSEED:OUTPUT_DIFFERENCE:rows` is the selected difference; exit 2 is a wrapper
problem. For a schema-only change, change `rows` to `schema` in `case.json`.

After reduction, inspect `review.md` and every exported file before sharing.
This executes trusted local code; it is not a sandbox or privacy certification.

The starter is deliberately an equal identity transform. BugSeed must refuse to reduce it until you author a real selected difference. Do not use secrets, production extracts, or code you cannot share.
'''

READY_START = '''# Start here

This is a ready-to-run fictional `{example}` example. It contains no private
data. Use it to learn the workflow before adapting a real permitted case.

Run these three commands:

```text
bugseed-check "{case_path}"
bugseed "{case_path}" --out "{export_path}"
python "{replay_path}"
```

Expected flow: READY → export created → REPLAY PASSED. Then open the exported
`review.md` and inspect every file. To adapt the example, edit only the fixture
and the two `transform()` functions first. Never use secrets, production
extracts, or code you cannot share.
'''


EXAMPLES = {
    "null": {
        "format": "csv",
        "fixture": "record_id,discount\na,10\nb,\nc,5\n",
        "before": '''def transform(rows):
    # Original behavior: missing discounts became the string "0".
    return [dict(row, discount=row["discount"] or "0") for row in rows]
''',
        "after": '''def transform(rows):
    # Refactor behavior: missing discounts remain missing.
    return rows
''',
    },
    "duplicates": {
        "format": "csv",
        "fixture": "record_id,event\na,open\na,open\nb,close\n",
        "before": '''def transform(rows):
    # Original behavior: one output per record identifier.
    return list({row["record_id"]: row for row in rows}.values())
''',
        "after": '''def transform(rows):
    # Refactor behavior: duplicate records pass through.
    return rows
''',
    },
    "filter": {
        "format": "jsonl",
        "fixture": ('{"record_id":"a","active":true}\n'
                    '{"record_id":"b","active":false}\n'
                    '{"record_id":"c","active":true}\n'),
        "before": '''def transform(rows):
    # Original behavior: inactive records are removed.
    return [row for row in rows if row.get("active")]
''',
        "after": '''def transform(rows):
    # Refactor behavior: all records pass through.
    return rows
''',
    },
}


def apply_transform(template: str, body: str) -> str:
    start = template.index("def transform(rows):")
    end = template.index("\n\n\nwith open", start)
    return template[:start] + body.rstrip() + template[end:]


def create_scaffold(output: Path, input_format: str = "csv", example: str | None = None) -> None:
    if example not in {None, *EXAMPLES}:
        raise ValueError(f"unsupported example: {example}")
    if example:
        expected_format = EXAMPLES[example]["format"]
        if input_format != expected_format:
            raise ValueError(f"example {example!r} requires --format {expected_format}")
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
    before = transform
    after = transform
    if example:
        before = apply_transform(transform, EXAMPLES[example]["before"])
        after = apply_transform(transform, EXAMPLES[example]["after"])
    (output / "before.py").write_text(before, encoding="utf-8")
    (output / "after.py").write_text(after, encoding="utf-8")
    (output / "differential.py").write_text(RUNNER, encoding="utf-8")
    fixture_text = (EXAMPLES[example]["fixture"] if example else
                    ("record_id,value\nexample,replace-me\n" if input_format == "csv"
                     else '{"record_id":"example","value":"replace-me"}\n'))
    (output / fixture).write_text(fixture_text, encoding="utf-8")
    case_path = (output / "case.json").resolve()
    export_path = output.resolve().parent / f"{output.name}-export"
    replay_path = export_path / "replay.py"
    guide = (READY_START.format(example=example, case_path=case_path,
                                export_path=export_path, replay_path=replay_path)
             if example else START.format(fixture=fixture, format_name=input_format.upper(),
                                          case_path=case_path, export_path=export_path,
                                          replay_path=replay_path))
    (output / "START_HERE.md").write_text(guide, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new starter folder")
    parser.add_argument("--format", choices=("csv", "jsonl"),
                        help="fixture format (default: csv; inferred for examples)")
    parser.add_argument("--example", choices=tuple(EXAMPLES),
                        help="create a ready fictional case: null, duplicates, or filter")
    args = parser.parse_args()
    input_format = args.format or (EXAMPLES[args.example]["format"] if args.example else "csv")
    try:
        create_scaffold(args.out.resolve(), input_format, args.example)
    except (OSError, ValueError) as error:
        parser.exit(2, f"BugSeed scaffold: {error}\n")
    mode = f"ready fictional {args.example} example" if args.example else "empty authoring template"
    print(f"Created {mode}: {args.out.resolve()}")
    print(f"Read: {args.out.resolve() / 'START_HERE.md'}")
    print(f"Next: bugseed-check \"{args.out.resolve() / 'case.json'}\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
