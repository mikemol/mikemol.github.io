"""Read the built pages as a browser would and refuse the rendering defects seen.

uv run python scripts/check_site.py site

Inside each page's article: a line swallowed into a table as a row, a heading
marker shown as text, a claim link left as `@key`, and an in-page link whose id
is not on the page.

Not caught: a section heading missing altogether, a link to an id on another
page, and a swallowed line in a one-column table or containing a pipe (it then
fills more than one cell). build_posts refuses both table cases at source for
the generated posts.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import override

HEADING_MARKER = re.compile(r"#{1,6} ")


class Page(HTMLParser):
    """Collect what one built page shows inside its article."""

    def __init__(self) -> None:
        """Start outside the article with nothing seen."""
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.found: list[str] = []
        self._cells: list[str] = []
        self._cell = False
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
        elif tag == "tr":
            self._cells = []
        elif tag == "td":
            self._cells.append("")
            self._cell = True
        elif tag == "a" and self._article:
            href = values.get("href") or ""
            if href.startswith("#") and len(href) > 1:
                self.links.append(href[1:])
            elif href.startswith("@"):
                self.found.append(f"claim link left unrewritten: {href}")

    @override
    def handle_endtag(self, tag: str) -> None:
        if tag == "article":
            self._article -= 1
        elif tag in {"code", "pre"}:
            self._code -= 1
        elif tag == "td":
            self._cell = False
        elif tag == "tr":
            self._end_row()

    @override
    def handle_data(self, data: str) -> None:
        text = data.strip()
        if not self._article or not text:
            return
        # Code is content: a cell holding only code is not an empty cell.
        if self._cell:
            self._cells[-1] += text
        if not self._code and HEADING_MARKER.match(text):
            self.found.append(f"heading shown as text: {text[:60]!r}")

    def _end_row(self) -> None:
        # A line swallowed by a table fills the first cell and leaves the rest empty.
        cells = self._cells
        self._cells = []
        if self._article and len(cells) > 1 and cells[0] and not any(cells[1:]):
            self.found.append(f"line swallowed into a table: {cells[0][:60]!r}")


def defects(html: str) -> list[str]:
    """List what is wrong with one page.

    Returns:
        One line per defect; empty when the page is sound.

    """
    page = Page()
    page.feed(html)
    dangling = [f"link to no id: #{key}" for key in page.links if key not in page.ids]
    return page.found + dangling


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
