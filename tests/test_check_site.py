"""scripts/check_site.py refuses the pages the operator reported, as rendered."""

from __future__ import annotations

import runpy
import unittest
from pathlib import Path

import markdown

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_site.py"
DEFECTS = runpy.run_path(str(SCRIPT))["defects"]
TABLE = "| a | b |\n| --- | --- |\n| 1 | 2 |\n"
# The site's own list (mkdocs.yml markdown_extensions) and the tables mkdocs adds.
EXTENSIONS = ["tables", "toc", "admonition", "pymdownx.highlight"]
EXTENSIONS += ["pymdownx.superfences"]


def found(source: str) -> str:
    """Render Markdown inside an article and report what the check says.

    Returns:
        The defect lines joined.

    """
    body = markdown.markdown(source, extensions=EXTENSIONS)
    return "\n".join(DEFECTS(f"<article>{body}</article>"))


class RenderedDefectTests(unittest.TestCase):
    """Each reported bug is refused and its repair passes."""

    def test_swallowed_heading(self) -> None:
        """A heading with no blank line after a table becomes a row."""
        self.assertIn("swallowed", found(TABLE + "## Next\n"))
        self.assertIn("swallowed", found(TABLE + "### Deeper\n"))
        self.assertEqual(found(TABLE + "\n## Next\n"), "")

    def test_swallowed_paragraph(self) -> None:
        """A paragraph with no blank line after a table becomes a row."""
        self.assertIn("swallowed", found(TABLE + "Closing words.\n"))
        self.assertEqual(found(TABLE + "\nClosing words.\n"), "")

    def test_cells_holding_only_code_are_content(self) -> None:
        """A sound row of code cells passes; an all-code swallowed line does not."""
        self.assertEqual(found(TABLE + "| name | `#E69F00` |\n"), "")
        self.assertIn("swallowed", found(TABLE + "`leftover()`\n"))

    def test_heading_marker_of_any_level_shown_as_text(self) -> None:
        """A marker that reached the reader, outside code."""
        for marker in ("#", "###"):
            page = f"<article><p>{marker} Title</p></article>"
            self.assertIn("heading shown as text", "\n".join(DEFECTS(page)))
        self.assertEqual(found("    ## a comment in code\n"), "")

    def test_claim_link_left_unrewritten(self) -> None:
        """A claim link renders as a link to a file named @key."""
        self.assertIn("unrewritten", found("[sub-goal](@predict)"))

    def test_dangling_anchor(self) -> None:
        """A link to an id the page lacks."""
        self.assertIn("no id", found("[x](#gone)"))


if __name__ == "__main__":
    unittest.main()
