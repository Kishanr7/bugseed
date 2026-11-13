"""Generate a self-contained local HTML view of BugSeed's Markdown documents."""

from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
import sys
import tempfile

try:
    import markdown
except ImportError as error:
    raise SystemExit("Install the pinned dependency from docs_site/requirements.txt") from error

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bugseed import run_case  # noqa: E402

DEST = Path(__file__).with_name("dist")
PAGES = {
    ROOT / "README.md": ("overview.html", "Overview"),
    ROOT / "CONTRIBUTING.md": ("contributing.html", "Contributing safely"),
    ROOT / "SECURITY.md": ("security.html", "Security policy"),
    ROOT / "docs" / "PRODUCT_DIRECTION.md": ("direction.html", "Where to invest"),
    ROOT / "docs" / "MARKET_ASSESSMENT.md": ("market.html", "Who uses this?"),
    ROOT / "docs" / "PRODUCT_SPEC.md": ("product.html", "Product specification"),
    ROOT / "docs" / "V1_STATUS.md": ("status.html", "Private v1 status"),
    ROOT / "docs" / "COMPLETION_AUDIT.md": ("audit.html", "Private v1 audit"),
    ROOT / "docs" / "VIABILITY_SCORECARD.md": ("viability.html", "Should BugSeed exist?"),
    ROOT / "docs" / "PILOT_GUIDE.md": ("pilot.html", "Private pilot guide"),
    ROOT / "usability" / "SYNTHETIC_TRIALS.md": ("usability.html", "Synthetic usability trials"),
    ROOT / "usability" / "EDGE_CASES.md": ("edges.html", "Edge cases and defects"),
    ROOT / "usability" / "owner_trials" / "README.md": ("owner-trials.html", "Owner review trials"),
    ROOT / "benchmarks" / "BENCHMARK_2026-11-10.md": ("synthetic.html", "First benchmark"),
    ROOT / "benchmarks" / "PUBLIC_CASES.md": ("public.html", "Public cases and reducers"),
    ROOT / "benchmarks" / "DIFFERENTIAL_2026-11-11.md": ("differential.html", "Differential benchmark"),
}

CSS = """
:root{color-scheme:dark;--bg:#0c1723;--panel:#142536;--panel2:#1c3244;--line:#2d4757;--text:#edf4f6;--muted:#a9bfca;--mint:#a9e1ce;--gold:#f2d690;--red:#f1aca9;font:16px/1.65 system-ui,-apple-system,Segoe UI,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text)}a{color:var(--mint)}a:hover{color:#fff}.shell{display:grid;grid-template-columns:264px minmax(0,1fr);min-height:100vh}.side{position:sticky;top:0;height:100vh;padding:30px 20px;border-right:1px solid var(--line);background:#10202e}.mark{font-size:1.35rem;font-weight:750;letter-spacing:-.02em;color:#fff}.side small{color:var(--muted);display:block;margin:2px 0 28px}.side nav a{display:block;padding:9px 12px;margin:3px 0;border-radius:9px;color:var(--muted);text-decoration:none}.side nav a:hover,.side nav a.active{color:var(--text);background:var(--panel2)}.privacy{margin-top:30px;padding:12px;border:1px solid #376251;border-radius:10px;color:var(--mint);font-size:.83rem}.main{min-width:0;padding:38px clamp(24px,5vw,80px) 90px}.top{display:flex;align-items:center;justify-content:space-between;gap:20px;color:var(--muted);font-size:.85rem;max-width:1060px}.content{max-width:1060px;min-width:0}.eyebrow{letter-spacing:.13em;text-transform:uppercase;color:var(--mint);font-weight:700;font-size:.75rem}.hero{max-width:900px;margin:65px 0 45px}.hero h1{font-family:Georgia,serif;font-size:clamp(2.5rem,5vw,4.6rem);line-height:1.08;letter-spacing:-.035em;margin:14px 0 20px}.hero p{font-size:1.2rem;color:var(--muted);max-width:730px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:34px 0}.card{background:var(--panel);border:1px solid var(--line);border-radius:15px;padding:22px}.card strong{display:block;font-size:2.2rem;line-height:1.1;color:var(--mint)}.card span{display:block;color:var(--muted);margin-top:9px}.card h3{margin:0 0 8px}.card p{color:var(--muted);margin:0 0 12px}.card a{text-decoration:none;font-weight:700}.section{margin-top:58px}.section h2{font-family:Georgia,serif;font-size:2rem;margin:0 0 20px}.pill{display:inline-block;padding:4px 10px;border-radius:999px;border:1px solid var(--line);color:var(--muted);font-size:.8rem}.pill.warn{color:var(--gold);border-color:#75633f}.table-wrap{max-width:100%;overflow-x:auto}.content table{border-collapse:collapse;width:100%;min-width:620px;margin:20px 0 28px;font-size:.91rem}.content th,.content td{text-align:left;border-bottom:1px solid var(--line);padding:11px 13px;vertical-align:top}.content th{color:var(--mint);font-weight:650;background:var(--panel)}.content tr:nth-child(even) td{background:#112230}.linkbar{display:flex;flex-wrap:wrap;gap:8px;margin:25px 0}.linkbar a{padding:6px 10px;border:1px solid var(--line);border-radius:999px;background:var(--panel);text-decoration:none;font-size:.86rem}.doc{max-width:920px;min-width:0}.doc h1{font-family:Georgia,serif;font-size:clamp(2.2rem,4vw,3.5rem);line-height:1.15;margin:38px 0 25px}.doc h2{font-family:Georgia,serif;font-size:1.9rem;line-height:1.2;margin:55px 0 16px}.doc h3{font-size:1.2rem;margin:32px 0 12px}.doc p,.doc li{color:#d9e5ea}.doc blockquote{border-left:3px solid var(--mint);margin:20px 0;padding:2px 20px;background:var(--panel)}.doc pre{overflow:auto;padding:18px;background:#08121d;border:1px solid var(--line);border-radius:10px}.doc code{font-family:Consolas,ui-monospace,monospace;font-size:.87em}.doc :not(pre)>code{background:var(--panel2);padding:2px 5px;border-radius:4px}.doc li{margin:6px 0}.doc hr{border:0;border-top:1px solid var(--line);margin:40px 0}.doc img{max-width:100%}.note{border-left:4px solid var(--gold);background:#2d2a21;padding:15px 20px;color:#f8e7bd;border-radius:8px}.footer{max-width:920px;border-top:1px solid var(--line);margin-top:70px;padding-top:22px;color:var(--muted);font-size:.85rem}
@media(max-width:900px){.shell{display:block}.side{position:static;height:auto;padding:18px 22px}.side small,.privacy{display:none}.side nav{display:flex;overflow:auto;gap:4px;scrollbar-width:thin}.side nav a{white-space:nowrap}.main{padding:24px 20px 70px}.hero{margin:35px 0}.grid{grid-template-columns:1fr}.table-wrap::before{content:"Swipe table horizontally →";display:block;color:var(--muted);font-size:.75rem;margin:8px 0 -8px}.content table{font-size:.84rem}.linkbar{gap:6px}.linkbar a{font-size:.8rem}}
"""


def navigation(active: str) -> str:
    items = [("index.html", "Dashboard"), *(item for item in PAGES.values()),
             ("review.html", "Sample export review")]
    return "".join(f'<a href="{escape(url)}" class="{"active" if url == active else ""}">{escape(label)}</a>'
                   for url, label in items)


def frame(active: str, title: str, body: str) -> str:
    return ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>{escape(title)} · BugSeed</title><link rel=\"stylesheet\" href=\"style.css\">"
            "</head><body><div class=\"shell\"><aside class=\"side\"><div class=\"mark\">BugSeed</div>"
            "<small>Local project workspace</small><nav aria-label=\"Documents\">"
            f"{navigation(active)}</nav><div class=\"privacy\">Private local files<br>No hosting or account connection</div>"
            "</aside><main class=\"main\"><div class=\"top\"><span>Project evidence and design</span>"
            "<span>12 November 2026 · local copy</span></div>"
            f"<div class=\"content\">{body}</div><div class=\"footer\">Generated from local Markdown and JSON. Rebuild after source changes.</div>"
            "</main></div></body></html>")


def remap_links(html: str, source: Path) -> str:
    def replace(match: re.Match) -> str:
        url = match.group(1)
        if url.startswith(("http:", "https:", "#", "mailto:")):
            return match.group(0)
        target = (source.parent / url.split("#", 1)[0]).resolve()
        fragment = "#" + url.split("#", 1)[1] if "#" in url else ""
        if target in PAGES:
            return 'href="' + PAGES[target][0] + fragment + '"'
        if target.is_relative_to(ROOT):
            return 'href="../../' + target.relative_to(ROOT).as_posix() + fragment + '"'
        return match.group(0)
    return re.sub(r'href="([^"]+)"', replace, html)


def wrap_tables(html: str) -> str:
    """Keep generated Markdown tables inside the responsive scroll boundary."""
    return re.sub(r"(<table>.*?</table>)", r'<div class="table-wrap">\1</div>',
                  html, flags=re.DOTALL)


def doc_page(source: Path, filename: str, label: str) -> None:
    raw = source.read_text(encoding="utf-8")
    rendered = markdown.markdown(raw, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    rendered = remap_links(rendered, source)
    rendered = wrap_tables(rendered)
    (DEST / filename).write_text(frame(filename, label, f'<article class="doc">{rendered}</article>'), encoding="utf-8")


def dashboard() -> str:
    synthetic = json.loads((ROOT / "benchmarks" / "results-2026-11-10.json").read_text(encoding="utf-8"))["results"]
    public = json.loads((ROOT / "benchmarks" / "public-results-2026-11-11.json").read_text(encoding="utf-8"))["results"]
    passed = sum(item["bugseed"]["status"] == "selected_failure" and item["bugseed"].get("witness_passed") for item in synthetic)
    reduced = sum(item["output_rows"] < item["source_rows"] for item in public)
    usability = json.loads((ROOT / "usability" / "synthetic-results-2026-11-12.json").read_text(encoding="utf-8"))["results"]
    synthetic_paths = sum(item["baseline_ready"] and item["fresh_replay"] and item["review_created"] for item in usability)
    edges = json.loads((ROOT / "usability" / "edge-results-2026-11-12.json").read_text(encoding="utf-8"))
    rows = "".join(f'<tr><td>{escape(item["case"].replace("_", " "))}</td><td>{sum(item["original_rows"].values())} → {sum(item["bugseed"].get("output_rows", {}).values())}</td><td>{item["bugseed"].get("checks", "—")}</td><td>{"Witness preserved" if item["bugseed"].get("witness_passed") else "Review"}</td></tr>' for item in synthetic)
    return f'''<div class="hero"><div class="eyebrow">Local research dashboard</div><h1>Turn a data bug into a case someone else can run.</h1><p>Browse the prototype, its measured results, and the remaining limitations. These pages are generated from the private local repository.</p></div>
    <div class="grid"><div class="card"><strong>{synthetic_paths} / {len(usability)}</strong><span>synthetic first/repeat workflows passed; not people</span></div><div class="card"><strong>{edges['passed']} / {edges['total']}</strong><span>adversarial workflow cases passed after fixes</span></div><div class="card"><strong>0</strong><span>external user pilots completed</span></div><div class="card"><strong>{passed} / {len(synthetic)}</strong><span>fictional reducer cases preserved their intended witness</span></div><div class="card"><strong>{reduced} / {len(public)}</strong><span>public-issue-derived cases materially reduced</span></div></div>
    <div class="section"><h2>Start here</h2><div class="grid"><div class="card"><h3>Should BugSeed exist?</h3><p>Advantages, disadvantages, competitive reality and explicit kill criteria.</p><a href="viability.html">Read viability scorecard →</a></div><div class="card"><h3>Run the owner trials</h3><p>One-click launchers for three fictional bugs, with a separate answer key.</p><a href="owner-trials.html">Start testing →</a></div><div class="card"><h3>What broke?</h3><p>Adversarial cases, twelve defects found, fixes and remaining boundaries.</p><a href="edges.html">Read defect report →</a></div></div><div class="linkbar"><a href="audit.html">Private v1 audit</a><a href="status.html">Private v1 status</a><a href="usability.html">Synthetic usability</a><a href="market.html">Market assessment</a><a href="direction.html">Investment decision</a><a href="differential.html">Differential evidence</a><a href="product.html">Product specification</a><a href="pilot.html">Pilot guide</a><a href="public.html">Public cases</a><a href="review.html">Sample export</a></div></div>
    <div class="section"><h2>Fictional-case results</h2><div class="table-wrap"><table><thead><tr><th>Case</th><th>Rows</th><th>Checks</th><th>Outcome</th></tr></thead><tbody>{rows}</tbody></table></div><a href="synthetic.html">Methods and limitations →</a></div>
    <div class="section"><h2>Research boundary</h2><p class="note">The tool has not been tested on private user data or with independent users. A matching failure signature does not establish root cause or safe disclosure. The repository and this browser view remain local.</p></div>'''


def build() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "style.css").write_text(CSS, encoding="utf-8")
    for source, (filename, label) in PAGES.items():
        doc_page(source, filename, label)
    with tempfile.TemporaryDirectory(prefix="bugseed-doc-review-") as temp:
        output = Path(temp) / "export"
        run_case(ROOT / "examples" / "join_fanout" / "case.json", output)
        raw = (output / "review.md").read_text(encoding="utf-8")
    rendered = markdown.markdown(raw, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    rendered = wrap_tables(rendered)
    (DEST / "review.html").write_text(frame("review.html", "Sample export review", '<article class="doc"><p class="note">Fictional demo output. A real export needs direct inspection of every file.</p>' + rendered + "</article>"), encoding="utf-8")
    (DEST / "index.html").write_text(frame("index.html", "Dashboard", dashboard()), encoding="utf-8")
    print((DEST / "index.html").resolve())


if __name__ == "__main__":
    build()
