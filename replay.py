"""Standalone replay for a BugSeed export. Requires only Python and case files."""

import json
from pathlib import Path
import re
import subprocess
import sys


def main() -> int:
    root = Path(__file__).resolve().parent
    case = json.loads((root / "case.json").read_text(encoding="utf-8"))
    tokens = {"{python}": sys.executable, "{script}": case["script"]}
    tokens.update({"{input:" + item["name"] + "}": item["path"] for item in case["inputs"]})
    command = [tokens.get(part, part) for part in case["command"]]
    try:
        run = subprocess.run(command, cwd=root, capture_output=True, text=True,
                             timeout=case.get("timeout_seconds", 5), check=False)
    except subprocess.TimeoutExpired:
        print("Selected failure not reproduced: timed out", file=sys.stderr)
        return 1
    failure = case["failure"]
    if run.returncode == failure["exit_code"] and re.search(failure["stderr_regex"], run.stderr):
        print("Selected failure reproduced")
        return 0
    print(f"Selected failure not reproduced (exit {run.returncode})", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
