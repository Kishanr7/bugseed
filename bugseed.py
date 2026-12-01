"""BugSeed prototype: minimize CSV and JSONL fixtures while preserving a chosen failure.

This runs the user-supplied reproduction script. Run only cases you trust.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from copy import deepcopy
import csv
import json
from dataclasses import dataclass
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import time

from review import inventory, write_review


class CaseError(Exception):
    pass


@dataclass
class Table:
    name: str
    columns: list[str]
    rows: list[dict[str, str]]
    raw_header: str
    raw_rows: list[str | None]
    format: str = "csv"


def load_case(path: Path) -> tuple[dict, dict[str, Table]]:
    case = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(case, dict) or case.get("version") != 1:
        raise CaseError("case version must be 1")
    root = path.resolve().parent
    reserved = {"case.json", "replay.py", "report.json", "review.md", "review.html", "review.json", "README.md"}
    occupied = set(reserved)
    script = case.get("script")
    if (not isinstance(script, str) or Path(script).name != script or script in occupied
            or not (root / script).is_file()):
        raise CaseError("script must be an existing file beside case.json")
    occupied.add(script)
    requirements = case.get("requirements")
    if requirements is not None and (not isinstance(requirements, str) or Path(requirements).name != requirements
                                     or requirements in occupied or not (root / requirements).is_file()):
        raise CaseError("requirements must be an existing sibling file")
    if requirements is not None:
        occupied.add(requirements)
    files = case.get("files", [])
    if not isinstance(files, list):
        raise CaseError("files must be an array of sibling filenames")
    for filename in files:
        if (not isinstance(filename, str) or Path(filename).name != filename
                or filename in occupied or not (root / filename).is_file()):
            raise CaseError("files must contain unique existing sibling filenames")
        occupied.add(filename)
    command = case.get("command")
    if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
        raise CaseError("command must be a nonempty array of strings")
    if "{script}" not in command or "{python}" not in command:
        raise CaseError("command must contain {python} and {script}")
    inputs = case.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        raise CaseError("inputs must be a nonempty array")
    tables: dict[str, Table] = {}
    for entry in inputs:
        if not isinstance(entry, dict):
            raise CaseError("each input must be an object")
        name, filename = entry.get("name"), entry.get("path")
        if (not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name)
                or name in tables or entry.get("format") not in {"csv", "jsonl"} or not isinstance(filename, str)
                or Path(filename).name != filename or filename in occupied or not (root / filename).is_file()):
            raise CaseError("each input needs a unique name, csv/jsonl format, and existing sibling path")
        occupied.add(filename)
        if "{input:" + name + "}" not in command:
            raise CaseError(f"command omits input {name}")
        raw = (root / filename).read_bytes().decode("utf-8")
        physical_lines = raw.splitlines(keepends=True)
        if entry["format"] == "jsonl":
            rows = []
            for number, line in enumerate(physical_lines, 1):
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as error:
                    raise CaseError(f"invalid JSONL record in {filename}:{number}: {error.msg}") from error
                if not isinstance(record, dict):
                    raise CaseError(f"JSONL record must be an object in {filename}:{number}")
                rows.append(record)
            tables[name] = Table(name, [], rows, "", physical_lines, "jsonl")
            continue
        reader = csv.reader(physical_lines, strict=True)
        try:
            header = next(reader)
        except (StopIteration, csv.Error) as error:
            raise CaseError(f"invalid CSV header in {filename}") from error
        if not header:
            raise CaseError(f"invalid CSV header in {filename}")
        header[0] = header[0].lstrip("\ufeff")
        if not header or len(set(header)) != len(header):
            raise CaseError(f"invalid CSV header in {filename}")
        raw_header = "".join(physical_lines[:reader.line_num])
        rows: list[dict[str, str]] = []
        raw_rows: list[str | None] = []
        previous_line = reader.line_num
        try:
            for values in reader:
                if len(values) != len(header):
                    raise CaseError(f"ragged CSV rows in {filename}")
                rows.append(dict(zip(header, values)))
                raw_rows.append("".join(physical_lines[previous_line:reader.line_num]))
                previous_line = reader.line_num
        except csv.Error as error:
            raise CaseError(f"invalid CSV row in {filename}: {error}") from error
        tables[name] = Table(name, header, rows, raw_header, raw_rows)
    expected_tokens = {"{python}", "{script}"} | {"{input:" + name + "}" for name in tables}
    if any(token.startswith("{") and token not in expected_tokens for token in command):
        raise CaseError("command has an unsupported placeholder")
    failure = case.get("failure", {})
    if (not isinstance(failure, dict) or not isinstance(failure.get("exit_code"), int)
            or isinstance(failure["exit_code"], bool) or failure["exit_code"] == 0):
        raise CaseError("failure.exit_code must be a nonzero integer")
    pattern = failure.get("stderr_regex")
    if not isinstance(pattern, str) or not pattern:
        raise CaseError("failure.stderr_regex is required")
    try:
        re.compile(pattern)
    except re.error as error:
        raise CaseError(f"invalid failure regex: {error}") from error
    timeout = case.get("timeout_seconds", 5)
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0 or timeout > 120:
        raise CaseError("timeout_seconds must be positive and at most 120")
    max_checks = case.get("max_checks", 200)
    if not isinstance(max_checks, int) or isinstance(max_checks, bool) or not 2 <= max_checks <= 10000:
        raise CaseError("max_checks must be an integer from 2 to 10000")
    replacements = case.get("replacements", [])
    if not isinstance(replacements, list):
        raise CaseError("replacements must be an array")
    for group in replacements:
        if (not isinstance(group, dict) or not isinstance(group.get("name"), str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", group["name"])):
            raise CaseError("replacement group needs an alphanumeric name")
        if not isinstance(group.get("columns"), list) or not group["columns"]:
            raise CaseError("replacement group needs columns")
        for ref in group["columns"]:
            if not isinstance(ref, str):
                raise CaseError("replacement columns must be strings")
            try:
                table_name, column = ref.split(".", 1)
            except ValueError as error:
                raise CaseError(f"invalid replacement column {ref}") from error
            if table_name not in tables or column not in tables[table_name].columns:
                raise CaseError(f"unknown replacement column {ref}")
    return case, tables


def clone(tables: dict[str, Table]) -> dict[str, Table]:
    return {name: Table(name, table.columns[:], [row.copy() for row in table.rows],
                        table.raw_header, table.raw_rows[:], table.format)
            for name, table in tables.items()}


def write_tables(root: Path, case: dict, tables: dict[str, Table]) -> None:
    for entry in case["inputs"]:
        table = tables[entry["name"]]
        with (root / entry["path"]).open("w", newline="", encoding="utf-8") as handle:
            if table.format == "jsonl":
                for row, original in zip(table.rows, table.raw_rows, strict=True):
                    handle.write(original if original is not None else json.dumps(row, ensure_ascii=False) + "\n")
                continue
            writer = csv.DictWriter(handle, fieldnames=table.columns)
            handle.write(table.raw_header)
            for row, original in zip(table.rows, table.raw_rows, strict=True):
                if original is None:
                    writer.writerow(row)
                else:
                    handle.write(original)


def terminate_process_tree(process: subprocess.Popen) -> None:
    """Best-effort termination for a case runner and any child transforms."""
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


def remove_work_folder(path: str) -> None:
    """Delete a candidate folder, retrying while killed processes release it.

    On Windows a process tree ended by taskkill can keep files open for a
    moment after the direct child has exited, so an immediate delete fails.
    """
    for _ in range(50):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.1)
    shutil.rmtree(path, ignore_errors=True)


def observe(root: Path, case: dict, tables: dict[str, Table]) -> str:
    directory = tempfile.mkdtemp(prefix="bugseed-check-")
    try:
        return _observe_in(Path(directory), root, case, tables)
    finally:
        remove_work_folder(directory)


def _observe_in(sandbox: Path, root: Path, case: dict, tables: dict[str, Table]) -> str:
    shutil.copy2(root / case["script"], sandbox / case["script"])
    for filename in case.get("files", []):
        shutil.copy2(root / filename, sandbox / filename)
    write_tables(sandbox, case, tables)
    tokens = {"{python}": sys.executable, "{script}": case["script"]}
    tokens.update({"{input:" + entry["name"] + "}": entry["path"] for entry in case["inputs"]})
    command = [tokens.get(part, part) for part in case["command"]]
    try:
        run = subprocess.Popen(
            command, cwd=sandbox, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, start_new_session=os.name != "nt",
            creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0),
        )
    except OSError:
        return "execution_error"
    try:
        stdout, stderr = run.communicate(timeout=case.get("timeout_seconds", 5))
    except subprocess.TimeoutExpired:
        terminate_process_tree(run)
        return "timeout"
    except BaseException:
        terminate_process_tree(run)
        raise
    failure = case["failure"]
    if run.returncode == failure["exit_code"] and re.search(failure["stderr_regex"], stderr):
        return "selected_failure"
    if run.returncode == 0:
        return "pass"
    return "different_failure"


def apply_replacement(tables: dict[str, Table], group: dict) -> dict[str, Table]:
    result = clone(tables)
    columns = [ref.split(".", 1) for ref in group["columns"]]
    values = sorted({row[column] for name, column in columns for row in result[name].rows
                     if row[column] != ""})
    originals = set(values)
    mapping = {}
    for index, value in enumerate(values, 1):
        candidate = f"bugseed_{group['name']}_{index}"
        while candidate in originals:
            candidate = "_" + candidate
        mapping[value] = candidate
    for name, column in columns:
        for index, row in enumerate(result[name].rows):
            changed = mapping.get(row[column], row[column])
            if changed != row[column]:
                row[column] = changed
                result[name].raw_rows[index] = None
    return result


def json_key_paths(value: object, prefix: tuple[str | int, ...] = ()):
    """List deletable object keys, including objects nested inside arrays."""
    if isinstance(value, dict):
        for key, child in value.items():
            path = prefix + (key,)
            yield path
            yield from json_key_paths(child, path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from json_key_paths(child, prefix + (index,))


def without_json_key(tables: dict[str, Table], name: str, row_index: int,
                     path: tuple[str | int, ...]) -> dict[str, Table]:
    candidate = clone(tables)
    row = deepcopy(candidate[name].rows[row_index])
    parent = row
    for part in path[:-1]:
        parent = parent[part]
    del parent[path[-1]]
    candidate[name].rows[row_index] = row
    candidate[name].raw_rows[row_index] = None
    return candidate


def run_case(manifest: Path, output: Path,
             candidate_observer: Callable[[Path, dict, dict[str, Table]], str] | None = None) -> dict:
    """Reduce a case; an internal observer hook may amortize candidate execution.

    The final verification always uses the normal fresh-process observer so an
    optimized candidate runner cannot silently define the exported result.
    """
    case, tables = load_case(manifest)
    root = manifest.resolve().parent
    if output.exists():
        raise CaseError(f"output already exists: {output}")
    checks = 0
    counts = {name: len(table.rows) for name, table in tables.items()}
    source_tables = clone(tables)
    budget = int(case.get("max_checks", 200))
    history = []

    def check(candidate: dict[str, Table], step: str) -> bool:
        nonlocal checks
        if checks >= budget - 1:
            raise CaseError("candidate budget reserved for final replay")
        result = (candidate_observer or observe)(root, case, candidate)
        checks += 1
        history.append({"step": step, "result": result,
                        "rows": {name: len(table.rows) for name, table in candidate.items()}})
        return result == "selected_failure"

    if not check(tables, "baseline"):
        raise CaseError(f"baseline does not match selected failure: {history[-1]['result']}")
    stopped_for_budget = False
    for name in tables:
        granularity = 2
        while tables[name].rows:
            rows = tables[name].rows
            chunk_size = max(1, (len(rows) + granularity - 1) // granularity)
            accepted = False
            for start in range(0, len(rows), chunk_size):
                if checks >= budget - 1:
                    stopped_for_budget = True
                    break
                candidate = clone(tables)
                candidate[name].rows = rows[:start] + rows[start + chunk_size:]
                candidate[name].raw_rows = tables[name].raw_rows[:start] + tables[name].raw_rows[start + chunk_size:]
                if check(candidate, f"remove {name} rows {start}:{start + chunk_size}"):
                    tables = candidate
                    granularity = max(2, granularity - 1)
                    accepted = True
                    break
            if stopped_for_budget:
                break
            if not accepted:
                if granularity >= len(rows):
                    break
                granularity = min(len(rows), granularity * 2)
        if stopped_for_budget:
            break
    replacements = []
    for group in case.get("replacements", []):
        if checks >= budget - 1:
            stopped_for_budget = True
            break
        candidate = apply_replacement(tables, group)
        accepted = check(candidate, "replace " + group["name"])
        replacements.append({"group": group["name"], "accepted": accepted})
        if accepted:
            tables = candidate
    # A later edit can make earlier rows or JSON keys unnecessary. Alternate
    # single-row and single-key passes until neither changes the final fixture.
    row_minimality_proven = False
    json_key_minimality_proven = False if any(
        table.format == "jsonl" for table in tables.values()) else None
    while not stopped_for_budget:
        changed = False
        for name in tables:
            for index in range(len(tables[name].rows)):
                if checks >= budget - 1:
                    stopped_for_budget = True
                    break
                candidate = clone(tables)
                del candidate[name].rows[index]
                del candidate[name].raw_rows[index]
                if check(candidate, f"final remove {name} row {index}"):
                    tables = candidate
                    changed = True
                    break
            if stopped_for_budget or changed:
                break
        if stopped_for_budget:
            break
        if changed:
            continue
        for name, table in tables.items():
            if table.format != "jsonl":
                continue
            for index, row in enumerate(table.rows):
                for path in json_key_paths(row):
                    if checks >= budget - 1:
                        stopped_for_budget = True
                        break
                    candidate = without_json_key(tables, name, index, path)
                    if check(candidate, f"remove {name} JSONL row {index} key"):
                        tables = candidate
                        changed = True
                        break
                if stopped_for_budget or changed:
                    break
            if stopped_for_budget or changed:
                break
        if not changed:
            row_minimality_proven = not stopped_for_budget
            json_key_minimality_proven = not stopped_for_budget if any(
                table.format == "jsonl" for table in tables.values()) else None
            break
    final_result = observe(root, case, tables)
    checks += 1
    if final_result != "selected_failure":
        raise CaseError(f"final fresh replay failed: {final_result}")
    report = {"source_rows": counts,
              "output_rows": {name: len(table.rows) for name, table in tables.items()},
              "checks": checks, "final_result": final_result,
              "budget_exhausted": stopped_for_budget, "replacements": replacements,
              "row_minimality_proven": row_minimality_proven,
              "json_key_minimality_proven": json_key_minimality_proven,
              "candidate_execution": "custom_observer" if candidate_observer else "fresh_process",
              "history": history,
              "human_review_required": True, "review_file": "review.html",
              "review_required": "Inspect every exported fixture, script, and literal before sharing. A reproduced failure does not certify privacy or root cause."}
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}-building-", dir=output.parent))
    try:
        shutil.copy2(root / case["script"], staging / case["script"])
        for filename in case.get("files", []):
            shutil.copy2(root / filename, staging / filename)
        if case.get("requirements"):
            shutil.copy2(root / case["requirements"], staging / case["requirements"])
        write_tables(staging, case, tables)
        (staging / "case.json").write_text(json.dumps(case, indent=2) + "\n", encoding="utf-8")
        shutil.copy2(Path(__file__).with_name("replay.py"), staging / "replay.py")
        (staging / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        dependency_note = (f"Install the pinned dependencies in `{case['requirements']}` in a separate environment before replay.\n"
                           if case.get("requirements") else "Dependencies beyond Python are not bundled by this prototype.\n")
        (staging / "README.md").write_text(
            "# BugSeed reproduction package\n\n"
            "Run `python replay.py` from this folder. It reruns the script and checks the selected failure.\n\n"
            "Open `review.html` (or the plain-text `review.md`), then inspect every file before sharing. The package may still contain private data or code.\n"
            + dependency_note, encoding="utf-8")
        write_review(inventory(case, tables, source_tables, staging), staging)
        staging.rename(output)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="path to case.json")
    parser.add_argument("--out", type=Path, required=True, help="new output folder")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args()
    try:
        report = run_case(args.manifest, args.out.resolve())
    except (CaseError, OSError, ValueError, json.JSONDecodeError) as error:
        parser.exit(2, f"BugSeed: {error}\n")
    summary = {key: value for key, value in report.items() if key != "history"}
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print("BugSeed export created")
        for name, source_count in report["source_rows"].items():
            print(f"  {name}: {source_count} -> {report['output_rows'][name]} rows")
        print(f"Checks: {report['checks']} | Fresh final check: confirmed")
        print(f"Review first: {args.out.resolve() / 'review.html'}")
        print(f"Replay: python \"{args.out.resolve() / 'replay.py'}\"")
        print("Do not share until every exported file has been inspected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
