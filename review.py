"""Local export inventory. Heuristics are review cues, not privacy detection."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re


CUES = {
    "email_shape": re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+"),
    "url_shape": re.compile(r"https?://", re.I),
    "ipv4_shape": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "long_compact_value": re.compile(r"\S{24,}"),
}
NAME_CUE = re.compile(r"(?i)(email|contact|phone|address|name|birth|ssn|token|secret|key|password|id)")
CODE_CUES = {
    "credential_word": re.compile(r"(?i)\b(api[_-]?key|access[_-]?token|auth[_-]?token|secret|password|credential|bearer)\b"),
    "email_shape": CUES["email_shape"],
    "url_shape": CUES["url_shape"],
    "absolute_path_shape": re.compile(r"(?:[A-Za-z]:\\|/Users/|/home/)"),
}


def json_leaves(value: object, path: str = "$"):
    """Yield review paths and leaf text without putting values in the report."""
    if isinstance(value, dict):
        if not value:
            yield path, "{}"
        for key, child in value.items():
            yield from json_leaves(child, path + "[" + json.dumps(key, ensure_ascii=False) + "]")
    elif isinstance(value, list):
        if not value:
            yield path, "[]"
        for child in value:
            yield from json_leaves(child, path + "[]")
    else:
        yield path, value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def inventory(case: dict, current: dict, source: dict, output: Path) -> dict:
    files = []
    for path in sorted(output.iterdir()):
        if path.is_file() and path.name not in {"review.json", "review.md"}:
            payload = path.read_bytes()
            files.append({"path": path.name, "bytes": len(payload),
                          "sha256": hashlib.sha256(payload).hexdigest()})
    columns = []
    json_paths = []
    for entry in case["inputs"]:
        name = entry["name"]
        table = current[name]
        original = source[name]
        if table.format == "jsonl":
            by_path: dict[str, list[str]] = {}
            source_by_path: dict[str, set[str]] = {}
            for row in table.rows:
                for path, value in json_leaves(row):
                    by_path.setdefault(path, []).append(value)
            for row in original.rows:
                for path, value in json_leaves(row):
                    source_by_path.setdefault(path, set()).add(value)
            for path, values in sorted(by_path.items()):
                counts = Counter(cue for value in values for cue, pattern in CUES.items()
                                 if pattern.search(value))
                json_paths.append({"file": entry["path"], "path": path,
                                   "values": len(values), "distinct_values": len(set(values)),
                                   "source_matching_values": sum(
                                       value in source_by_path.get(path, set()) for value in values
                                   ),
                                   "path_name_cue": bool(NAME_CUE.search(path)),
                                   "value_cues": dict(sorted(counts.items()))})
            continue
        for column in table.columns:
            values = [row[column] for row in table.rows if row[column] != ""]
            original_values = {row[column] for row in original.rows if row[column] != ""}
            counts = Counter(cue for value in values for cue, pattern in CUES.items()
                             if pattern.search(value))
            columns.append({"file": entry["path"], "column": column,
                            "nonempty_cells": len(values), "distinct_values": len(set(values)),
                            "source_matching_cells": sum(value in original_values for value in values),
                            "column_name_cue": bool(NAME_CUE.search(column)),
                            "value_cues": dict(sorted(counts.items()))})
    code = []
    text_files = [case["script"], "case.json", "replay.py"]
    if case.get("requirements"):
        text_files.append(case["requirements"])
    text_files.extend(filename for filename in case.get("files", [])
                      if Path(filename).suffix.lower() in {".py", ".json", ".sql", ".txt", ".yaml", ".yml", ".toml"})
    for filename in text_files:
        for number, line in enumerate((output / filename).read_text(encoding="utf-8").splitlines(), 1):
            cues = [name for name, pattern in CODE_CUES.items() if pattern.search(line)]
            if cues:
                code.append({"file": filename, "line": number, "cues": cues})
    review = {
        "status": "human_review_required",
        "meaning": "Cues can be false positives or miss sensitive information. Source matches are exact values in the same column, not a privacy score.",
        "files": files, "columns": columns, "json_paths": json_paths,
        "code_and_manifest_cues": code,
        "checklist": [
            "Open every exported CSV/JSONL and inspect all retained values, headers or keys, and record relationships.",
            "Open the reproduction script, every supporting file, case.json, replay.py, README.md, report.json, and this review inventory.",
            "Check filenames, command arguments, regexes, source paths, comments, literals, error text, and inferred business facts.",
            "Confirm permission to share the code and data. Run replay.py again after any manual edit.",
        ],
    }
    return review


def write_review(review: dict, output: Path) -> None:
    (output / "review.json").write_text(json.dumps(review, indent=2) + "\n", encoding="utf-8")
    lines = ["# Local export review", "", "**Human review required before sharing.** This inventory is a navigation aid, not a privacy clearance. It contains file and column names, but no cell values.", "",
             "## Files", "", "| File | Bytes | SHA-256 |", "| --- | ---: | --- |"]
    for item in review["files"]:
        lines.append(f"| `{item['path']}` | {item['bytes']} | `{item['sha256']}` |")
    lines += ["", "## CSV columns", "", "`Source matches` counts nonempty cells whose value still matches an original value in the same column. It is not a count of private data.", "",
              "| File / column | Nonempty | Distinct | Source matches | Cues |", "| --- | ---: | ---: | ---: | --- |"]
    for item in review["columns"]:
        cues = []
        if item["column_name_cue"]:
            cues.append("name")
        cues.extend(f"{name}:{count}" for name, count in item["value_cues"].items())
        lines.append(f"| `{item['file']}` / `{item['column']}` | {item['nonempty_cells']} | {item['distinct_values']} | {item['source_matching_cells']} | {', '.join(cues) or 'none'} |")
    lines += ["", "## JSONL paths", "", "Paths identify fields, including nested fields and arrays. Values and source matches are counts, not a privacy score.", "",
              "| File / path | Values | Distinct | Source matches | Cues |", "| --- | ---: | ---: | ---: | --- |"]
    for item in review["json_paths"]:
        cues = []
        if item["path_name_cue"]:
            cues.append("name")
        cues.extend(f"{name}:{count}" for name, count in item["value_cues"].items())
        lines.append(f"| `{item['file']}` / `{item['path']}` | {item['values']} | {item['distinct_values']} | {item['source_matching_values']} | {', '.join(cues) or 'none'} |")
    lines += ["", "## Code and manifest lines to inspect", "", "These cues do not show the matching text. Open the named file at the listed line.", ""]
    if review["code_and_manifest_cues"]:
        for item in review["code_and_manifest_cues"]:
            lines.append(f"- `{item['file']}:{item['line']}` — {', '.join(item['cues'])}")
    else:
        lines.append("- No simple cue matched. Inspect the files anyway.")
    lines += ["", "## Before sharing", ""]
    lines += [f"- [ ] {item}" for item in review["checklist"]]
    lines += ["", "A successful replay establishes only the selected observable failure in the tested environment.", ""]
    (output / "review.md").write_text("\n".join(lines), encoding="utf-8")
