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


def inventory(case: dict, current: dict, source: dict, output: Path) -> dict:
    files = []
    for path in sorted(output.iterdir()):
        if path.is_file() and path.name not in {"review.json", "review.md"}:
            payload = path.read_bytes()
            files.append({"path": path.name, "bytes": len(payload),
                          "sha256": hashlib.sha256(payload).hexdigest()})
    columns = []
    for entry in case["inputs"]:
        name = entry["name"]
        table = current[name]
        original = source[name]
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
    for filename in text_files:
        for number, line in enumerate((output / filename).read_text(encoding="utf-8").splitlines(), 1):
            cues = [name for name, pattern in CODE_CUES.items() if pattern.search(line)]
            if cues:
                code.append({"file": filename, "line": number, "cues": cues})
    review = {
        "status": "human_review_required",
        "meaning": "Cues can be false positives or miss sensitive information. Source matches are exact values in the same column, not a privacy score.",
        "files": files, "columns": columns, "code_and_manifest_cues": code,
        "checklist": [
            "Open every exported CSV and inspect all retained cells, headers, and row relationships.",
            "Open the reproduction script, case.json, replay.py, README.md, report.json, and this review inventory.",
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
