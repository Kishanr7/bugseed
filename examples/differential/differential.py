"""Run two local transforms on the same fixtures and compare JSON result envelopes.

Each transform receives the same input paths as CLI arguments and prints exactly
one JSON object: {"schema": [["column", "type"], ...], "rows": [[...], ...]}.
The comparison is order-insensitive and duplicate-sensitive. Types and schema
order are explicit. This runner deliberately executes trusted local scripts.
"""

from collections import Counter
import json
from pathlib import Path
import subprocess
import sys


class ComparisonError(Exception):
    pass


def decode_result(text: str) -> tuple[list[list[str]], list[list]]:
    def reject_constant(value: str):
        raise ValueError(f"non-JSON numeric constant: {value}")
    try:
        result = json.loads(text, parse_constant=reject_constant)
    except (json.JSONDecodeError, ValueError) as error:
        raise ComparisonError("transform did not emit one JSON object") from error
    if not isinstance(result, dict) or set(result) != {"schema", "rows"}:
        raise ComparisonError("transform output needs schema and rows only")
    schema, rows = result["schema"], result["rows"]
    if (not isinstance(schema, list) or not all(
        isinstance(column, list) and len(column) == 2 and all(isinstance(part, str) for part in column)
        for column in schema)):
        raise ComparisonError("schema must be ordered [name, type] pairs")
    if len({column[0] for column in schema}) != len(schema):
        raise ComparisonError("schema column names must be unique")
    if (not isinstance(rows, list) or not all(isinstance(row, list) and len(row) == len(schema)
                                               for row in rows)):
        raise ComparisonError("each row must match schema width")
    return schema, rows


def compare(before: tuple[list[list[str]], list[list]],
            after: tuple[list[list[str]], list[list]]) -> dict:
    if before[0] != after[0]:
        return {"kind": "schema", "before_schema": before[0], "after_schema": after[0]}
    def bag(rows: list[list]) -> Counter:
        return Counter(json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                       for row in rows)
    left, right = bag(before[1]), bag(after[1])
    if left == right:
        return {"kind": "equal", "row_count": len(before[1])}
    return {"kind": "rows", "only_before": sum((left - right).values()),
            "only_after": sum((right - left).values())}


def run_transform(script: Path, fixtures: list[str]) -> tuple[list[list[str]], list[list]]:
    run = subprocess.run([sys.executable, str(script), *fixtures], capture_output=True,
                         text=True, timeout=20, check=False)
    if run.returncode != 0:
        raise ComparisonError(f"{script.name} exited {run.returncode}")
    return decode_result(run.stdout)


def main(args: list[str]) -> int:
    if len(args) < 4:
        print("Usage: differential.py before.py after.py input1 [input2 ...]", file=sys.stderr)
        return 2
    before_path, after_path = Path(args[1]), Path(args[2])
    fixtures = args[3:]
    try:
        result = compare(run_transform(before_path, fixtures),
                         run_transform(after_path, fixtures))
    except (ComparisonError, OSError, subprocess.TimeoutExpired, UnicodeError) as error:
        print(f"BUGSEED:DIFFERENTIAL_RUN_ERROR:{type(error).__name__}", file=sys.stderr)
        return 2
    if result["kind"] == "equal":
        print(json.dumps(result))
        return 0
    print(json.dumps(result))
    print("BUGSEED:OUTPUT_DIFFERENCE:" + result["kind"], file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
