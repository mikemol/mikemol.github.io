"""Read the built pages as a browser would and refuse the rendering defects seen.

uv run python scripts/check_site.py site

Inside each page's article: Markdown that reached the reader as text (a heading
marker or a link), and an in-page link whose id is not on the page.
"""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import override


class Page(HTMLParser):
    """Collect what one built page shows inside its article."""

    def __init__(self) -> None:
        """Start outside the article with nothing seen."""
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.stray: list[str] = []
        self._article = 0
        self._code = 0

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        identity = values.get("id")
        if identity:
            self.ids.add(identity)
        if tag == "article":
            self._article += 1
        elif tag in {"code", "pre"}:
            self._code += 1
        elif tag == "a" and self._article:
            href = values.get("href") or ""
            if href.startswith("#") and len(href) > 1:
                self.links.append(href[1:])

    @override
    def handle_endtag(self, tag: str) -> None:
        if tag == "article":
            self._article -= 1
        elif tag in {"code", "pre"}:
            self._code -= 1

    @override
    def handle_data(self, data: str) -> None:
        if not self._article or self._code:
            return
        text = data.strip()
        if text.startswith("## ") or "](@" in text or "](#" in text:
            self.stray.append(text[:60])


def defects(html: str) -> list[str]:
    """List what is wrong with one page.

    Returns:
        One line per defect; empty when the page is sound.

    """
    page = Page()
    page.feed(html)
    found = [f"Markdown shown as text: {text!r}" for text in page.stray]
    found += [f"link to no id: #{key}" for key in page.links if key not in page.ids]
    return found


def main(argv: list[str]) -> int:
    """Check every page under the built site.

    Returns:
        0 when every page is sound, 1 otherwise, 2 when there is nothing to check.

    """
    root = Path(argv[0]) if argv else Path("site")
    pages = sorted(root.rglob("*.html"))
    if not pages:
        sys.stderr.write(f"check_site: no pages under {root}\n")
        return 2
    bad = 0
    for path in pages:
        for line in defects(path.read_text(encoding="utf-8")):
            sys.stderr.write(f"{path}: {line}\n")
            bad += 1
    sys.stdout.write(f"check_site: {len(pages)} pages, {bad} defects\n")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
