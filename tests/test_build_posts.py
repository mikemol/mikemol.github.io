"""The guards in scripts/build_posts.py refuse the two pages that once published."""

from __future__ import annotations

import runpy
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_posts.py"
GUARDS = runpy.run_path(str(SCRIPT))
PROJECT = Path("post")


class GuardTests(unittest.TestCase):
    """Each guard raises on the defect it names and passes the repaired page."""

    def test_table_must_end_before_the_next_line(self) -> None:
        """A heading straight after a row is refused; after a blank line it is not."""
        refuse = GUARDS["_refuse_unended_tables"]
        with self.assertRaisesRegex(RuntimeError, "swallows"):
            refuse("| a |\n## Next\n", PROJECT)
        refuse("| a |\n\n## Next\n", PROJECT)

    def test_link_must_have_an_anchor(self) -> None:
        """A link to a missing anchor is refused; to a present one it is not."""
        refuse = GUARDS["_refuse_dangling_anchors"]
        with self.assertRaisesRegex(RuntimeError, "no anchor"):
            refuse("[x](#gone)", PROJECT)
        refuse('<a id="here"></a>[x](#here)', PROJECT)


if __name__ == "__main__":
    unittest.main()
