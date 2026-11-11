# Local documentation viewer

The generated `dist/index.html` opens directly in a browser. It presents BugSeed's README, product direction, market assessment, product specification, three benchmark reports, and a fictional export review with readable navigation and tables. It is static HTML/CSS. There is no hosted service, network request, analytics, external script, or GitHub integration.

On Windows, run `python docs_site/open.py` from the BugSeed repository to open the existing pages in your default browser. You can also double-click `docs_site/dist/index.html`.

To rebuild after Markdown or benchmark results change, install the pinned builder dependency in an isolated environment and run `docs_site/build.py` with that interpreter. For example, from the canonical workspace root:

```powershell
python -m venv tmp/bugseed-upstream/docs-venv
tmp/bugseed-upstream/docs-venv/Scripts/python.exe -m pip install -r bugseed/docs_site/requirements.txt
tmp/bugseed-upstream/docs-venv/Scripts/python.exe bugseed/docs_site/build.py
```

The built HTML is committed so viewing it does not require Python packages. The builder reads only local project documents and a generated fictional demo. It does not publish anything.
