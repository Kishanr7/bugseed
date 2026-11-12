"""Structural checks for the generated, fully local document site."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

DIST = Path(__file__).with_name("dist")


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.resources = []
        self.tags = set()

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        fields = dict(attrs)
        if tag == "a" and fields.get("href"):
            self.links.append(fields["href"])
        if tag in {"script", "link", "img", "iframe"}:
            self.resources.append((tag, fields.get("src") or fields.get("href") or ""))


def main() -> None:
    pages = sorted(DIST.glob("*.html"))
    assert len(pages) >= 17, "expected the complete private-v1 document set"
    for page in pages:
        html = page.read_text(encoding="utf-8")
        parser = PageParser()
        parser.feed(html)
        assert html.lower().startswith("<!doctype html>"), page
        assert {"main", "nav", "title"}.issubset(parser.tags), page
        assert "http-equiv=\"refresh\"" not in html, page
        assert html.count("<table>") == html.count('class="table-wrap"'), (page, "unwrapped table")
        for tag, url in parser.resources:
            assert tag != "script", (page, url)
            assert url and not urlsplit(url).scheme and not url.startswith("//"), (page, tag, url)
            assert (DIST / unquote(url)).is_file(), (page, url)
        for url in parser.links:
            if url.startswith(("https:", "http:", "mailto:", "#")):
                continue
            target = unquote(urlsplit(url).path)
            assert (page.parent / target).is_file(), (page, url)
    dashboard = (DIST / "index.html").read_text(encoding="utf-8")
    assert "5 / 5" in dashboard and "2 / 3" in dashboard
    assert "Public cases and reducers" in dashboard
    assert "Who uses this?" in dashboard
    assert "6 / 6" in dashboard and "15 / 15" in dashboard
    assert "Synthetic usability trials" in dashboard and "Edge cases and defects" in dashboard
    assert "Private v1 audit" in dashboard
    assert "Should BugSeed exist?" in dashboard
    print(f"Validated {len(pages)} local HTML pages and their links/resources")


if __name__ == "__main__":
    main()
