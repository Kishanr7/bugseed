"""Standalone replay for a BugSeed export. Requires only Python and case files."""

import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys


def terminate_process_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=False)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if process.poll() is None:
        process.kill()
    process.communicate()


def main() -> int:
    root = Path(__file__).resolve().parent
    case = json.loads((root / "case.json").read_text(encoding="utf-8"))
    tokens = {"{python}": sys.executable, "{script}": case["script"]}
    tokens.update({"{input:" + item["name"] + "}": item["path"] for item in case["inputs"]})
    command = [tokens.get(part, part) for part in case["command"]]
    try:
        run = subprocess.Popen(
            command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, start_new_session=os.name != "nt",
            creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0),
        )
    except OSError as error:
        print(f"Selected failure not reproduced: execution error ({type(error).__name__})",
              file=sys.stderr)
        return 1
    try:
        stdout, stderr = run.communicate(timeout=case.get("timeout_seconds", 5))
    except subprocess.TimeoutExpired:
        terminate_process_tree(run)
        print("Selected failure not reproduced: timed out", file=sys.stderr)
        return 1
    except BaseException:
        terminate_process_tree(run)
        raise
    failure = case["failure"]
    if run.returncode == failure["exit_code"] and re.search(failure["stderr_regex"], stderr):
        print("Selected failure reproduced")
        return 0
    print(f"Selected failure not reproduced (exit {run.returncode})", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
