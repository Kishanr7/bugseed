"""Local export inventory. Heuristics are review cues, not privacy detection."""

from __future__ import annotations

from collections import Counter
from html import escape
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote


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
        if path.is_file() and path.name not in {"review.json", "review.md", "review.html"}:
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

    def file_link(path: str) -> str:
        return f'<a href="{escape(quote(path), quote=True)}"><code>{escape(path)}</code></a>'

    file_rows = "".join(
        f"<tr><td>{file_link(item['path'])}</td><td>{item['bytes']}</td>"
        f"<td><code>{escape(item['sha256'])}</code></td></tr>"
        for item in review["files"]
    )
    column_rows = "".join(
        "<tr>"
        f"<td>{file_link(item['file'])} / <code>{escape(item['column'])}</code></td>"
        f"<td>{item['nonempty_cells']}</td><td>{item['distinct_values']}</td>"
        f"<td>{item['source_matching_cells']}</td>"
        f"<td>{escape(', '.join((['name'] if item['column_name_cue'] else []) + [f'{name}:{count}' for name, count in item['value_cues'].items()]) or 'none')}</td>"
        "</tr>"
        for item in review["columns"]
    )
    json_rows = "".join(
        "<tr>"
        f"<td>{file_link(item['file'])} / <code>{escape(item['path'])}</code></td>"
        f"<td>{item['values']}</td><td>{item['distinct_values']}</td>"
        f"<td>{item['source_matching_values']}</td>"
        f"<td>{escape(', '.join((['name'] if item['path_name_cue'] else []) + [f'{name}:{count}' for name, count in item['value_cues'].items()]) or 'none')}</td>"
        "</tr>"
        for item in review["json_paths"]
    )
    if review["code_and_manifest_cues"]:
        code_items = "".join(
            f"<li>{file_link(item['file'])}:<strong>{item['line']}</strong> — "
            f"{escape(', '.join(item['cues']))}</li>"
            for item in review["code_and_manifest_cues"]
        )
    else:
        code_items = "<li>No simple cue matched. Inspect the files anyway.</li>"
    checklist = "".join(
        f'<li><label><input type="checkbox"> {escape(item)}</label></li>'
        for item in review["checklist"]
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BugSeed local export review</title>
<style>
:root{{color-scheme:dark;font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;background:#0c1723;color:#edf4f6}}*{{box-sizing:border-box}}body{{margin:0}}main{{max-width:1100px;margin:auto;padding:42px 24px 80px}}h1,h2{{font-family:Georgia,serif}}h1{{font-size:clamp(2.2rem,6vw,4rem);margin:.2em 0}}h2{{margin-top:2.2em}}.eyebrow{{color:#a9e1ce;text-transform:uppercase;letter-spacing:.12em;font-weight:700;font-size:.78rem}}.warning{{border-left:4px solid #f2d690;background:#2d2a21;padding:16px 18px;border-radius:8px}}.table-wrap{{max-width:100%;overflow-x:auto}}table{{width:100%;min-width:680px;border-collapse:collapse}}th,td{{padding:11px 13px;text-align:left;vertical-align:top;border-bottom:1px solid #2d4757}}th{{color:#a9e1ce;background:#142536}}tr:nth-child(even) td{{background:#112230}}a{{color:#a9e1ce}}code{{font-family:Consolas,monospace;font-size:.86em;overflow-wrap:anywhere}}ul.checklist{{list-style:none;padding:0}}.checklist li{{background:#142536;border:1px solid #2d4757;border-radius:10px;margin:9px 0;padding:12px}}input{{margin-right:8px}}.muted{{color:#a9bfca}}@media(max-width:700px){{main{{padding:24px 16px 60px}}.table-wrap::before{{content:'Swipe table horizontally →';display:block;color:#a9bfca;font-size:.78rem;margin:8px 0}}}}
</style></head><body><main>
<div class="eyebrow">Local-only review</div><h1>Export review</h1>
<p class="warning"><strong>Human review required before sharing.</strong> This inventory is a navigation aid, not a privacy clearance. It contains file and field names, but no cell values.</p>
<h2>Files</h2><div class="table-wrap"><table><thead><tr><th>File</th><th>Bytes</th><th>SHA-256</th></tr></thead><tbody>{file_rows}</tbody></table></div>
<h2>CSV columns</h2><p class="muted">Source matches count nonempty cells whose value still matches an original value in the same column. This is not a count of private data.</p><div class="table-wrap"><table><thead><tr><th>File / column</th><th>Nonempty</th><th>Distinct</th><th>Source matches</th><th>Cues</th></tr></thead><tbody>{column_rows}</tbody></table></div>
<h2>JSONL paths</h2><p class="muted">Paths identify fields, including nested fields and arrays. Values and source matches are counts, not a privacy score.</p><div class="table-wrap"><table><thead><tr><th>File / path</th><th>Values</th><th>Distinct</th><th>Source matches</th><th>Cues</th></tr></thead><tbody>{json_rows}</tbody></table></div>
<h2>Code and manifest lines to inspect</h2><p class="muted">These cues do not show the matching text. Open the linked file at the listed line.</p><ul>{code_items}</ul>
<h2>Before sharing</h2><ul class="checklist">{checklist}</ul>
<p class="warning">A successful replay establishes only the selected observable failure in the tested environment.</p>
</main></body></html>"""
    (output / "review.html").write_text(html, encoding="utf-8")
