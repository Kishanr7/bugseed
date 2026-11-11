"""Open the prebuilt private project documentation in the default browser."""

from pathlib import Path
import webbrowser

page = Path(__file__).with_name("dist") / "index.html"
if not page.is_file():
    raise SystemExit("Missing docs_site/dist/index.html. Build the docs first.")
webbrowser.open(page.resolve().as_uri())
print(page.resolve().as_uri())
