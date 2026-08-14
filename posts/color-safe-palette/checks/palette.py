#!/usr/bin/env python3
"""Witnesses for the color-safe-palette post.

⚑ THE POST'S CONTENT *IS* ITS CLAIM SET, WHICH IS WHY THIS POST WAS PILOTED FIRST.
It publishes the Okabe-Ito colorblind-safe palette as two tables — percentages and
0-255/hex — and every assertion in it is mechanically falsifiable: a hex string
either equals its own decimal triple or it does not, and the eight colours either
are the published Okabe-Ito set or they are not. A transcription slip in any digit
turns a check red, which is exactly the failure the original post existed to prevent
(its stated motivation was that the upstream palette is only available as a
screenshot with no copyable hex values).

⚑ THE PALETTE TABLE LIVES HERE, NOT IN THE PROSE, AND THAT IS THE POINT. Under
paperkit the published tables are projected from the claim-DAG; if this module and
the post disagreed there would be two rosters. This is the single authority, and the
warrants cite it.

⚑ THE THIRD CHECK REACHES OUTSIDE THE POST. The repo's own Graphviz sources use this
palette (200+ colour literals across docs/assets/**/*.dot), so `corpus-conforms`
asserts that every palette-looking colour in the tree is actually a palette member.
That one can fail from a future edit to an unrelated .dot file, which is what makes
it a claim about the repo rather than a restatement of the table.
"""
import pathlib
import re
import sys

# The Okabe-Ito colorblind-safe palette, as published by Masataka Okabe and Kei Ito.
# name: (R, G, B, hex) in the 0-255 range.
PALETTE = {
    "black":          (0, 0, 0, "#000000"),
    "orange":         (230, 159, 0, "#E69F00"),
    "sky blue":       (86, 180, 233, "#56B4E9"),
    "bluish green":   (0, 158, 115, "#009E73"),
    "yellow":         (240, 228, 66, "#F0E442"),
    "blue":           (0, 114, 178, "#0072B2"),
    "vermilion":      (213, 94, 0, "#D55E00"),
    "reddish purple": (204, 121, 167, "#CC79A7"),
}

# The percentage table the post also publishes: name: (R%, G%, B%, C, M, Y, K).
PERCENTAGES = {
    "black":          (0, 0, 0, 0, 0, 0, 100),
    "orange":         (90, 60, 0, 0, 50, 100, 0),
    "sky blue":       (35, 70, 90, 80, 0, 0, 0),
    "bluish green":   (0, 60, 50, 95, 0, 75, 0),
    "yellow":         (95, 90, 25, 10, 5, 90, 0),
    "blue":           (0, 45, 70, 100, 50, 0, 0),
    "vermilion":      (80, 40, 0, 0, 80, 100, 0),
    "reddish purple": (80, 60, 70, 10, 70, 0, 0),
}

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _fail(msg):
    print(f"FAIL {msg}", file=sys.stderr)
    return 1


def check_hex_matches_decimal():
    """Every hex string is exactly its own 0-255 triple, rendered."""
    for name, (r, g, b, hexval) in PALETTE.items():
        want = "#%02X%02X%02X" % (r, g, b)
        if want != hexval.upper():
            return _fail(f"{name}: rgb({r},{g},{b}) renders {want}, table says {hexval}")
    print(f"ok: all {len(PALETTE)} hex values equal their decimal triples")
    return 0


def check_okabe_ito_membership():
    """The eight colours are the published Okabe-Ito set — no additions, no omissions."""
    published = {
        "#000000", "#E69F00", "#56B4E9", "#009E73",
        "#F0E442", "#0072B2", "#D55E00", "#CC79A7",
    }
    got = {h.upper() for _, _, _, h in PALETTE.values()}
    if got != published:
        return _fail(f"palette differs from Okabe-Ito: "
                     f"extra={sorted(got - published)} missing={sorted(published - got)}")
    if len(PALETTE) != 8:
        return _fail(f"expected 8 colours, found {len(PALETTE)}")
    print("ok: the 8 colours are exactly the Okabe-Ito set")
    return 0


def check_channels_are_in_range():
    """Every channel is within its own scale — 0-255 for RGB, 0-100 for CMYK percentages."""
    for name, (r, g, b, _h) in PALETTE.items():
        for chan, val in zip("RGB", (r, g, b)):
            if not 0 <= val <= 255:
                return _fail(f"{name}: {chan}={val} outside 0-255")
    for name, vals in PERCENTAGES.items():
        if name not in PALETTE:
            return _fail(f"percentage table has {name!r}, absent from the hex table")
        for val in vals:
            if not 0 <= val <= 100:
                return _fail(f"{name}: percentage {val} outside 0-100")
    if set(PERCENTAGES) != set(PALETTE):
        return _fail("the two tables name different colour sets")
    print("ok: every channel in range, and both tables name the same 8 colours")
    return 0


def check_corpus_conforms():
    """Every palette-family colour literal in the repo's .dot sources is a palette member.

    ⚑ THIS IS THE CHECK THAT CAN FAIL FROM WORK ELSEWHERE. It reads the Graphviz
    corpus, not this module's own constants, so an off-palette colour added to any
    diagram turns it red.
    """
    members = {h.upper() for _, _, _, h in PALETTE.values()}
    literals = re.compile(r'#[0-9A-Fa-f]{6}')
    seen, offenders = 0, []
    for dot in sorted((ROOT / "docs").rglob("*.dot")):
        for lit in literals.findall(dot.read_text(encoding="utf-8", errors="replace")):
            up = lit.upper()
            # Only judge colours that are trying to be this palette: white and pure
            # greys are ordinary background/outline choices, not palette members.
            if up in ("#FFFFFF",) or up[1:3] == up[3:5] == up[5:7]:
                continue
            seen += 1
            if up not in members:
                offenders.append(f"{dot.relative_to(ROOT)}: {lit}")
    if offenders:
        return _fail(f"{len(offenders)} off-palette colour(s): " + "; ".join(offenders[:5]))
    if seen == 0:
        return _fail("no palette colours found in the .dot corpus — the check "
                     "would pass vacuously, so it fails instead")
    print(f"ok: all {seen} palette-family literals across the .dot corpus are members")
    return 0


CHECKS = {
    "hex-matches-decimal": check_hex_matches_decimal,
    "okabe-ito-membership": check_okabe_ito_membership,
    "channels-in-range": check_channels_are_in_range,
    "corpus-conforms": check_corpus_conforms,
}


# ⚑ THE TABLE IS A PROJECTION AND NEVER A SOURCE. The published tables are EMITTED
# from the dicts above rather than hand-written and checked afterwards, which is a
# stronger guarantee than any check: a transcription slip stops being a defect that
# a witness catches and becomes a state that cannot be represented.
#
# This post is the case that proves it. `#35B4E9` sat in five committed diagrams and
# was not a random typo — 35 is sky blue's R *percentage*, from the OTHER table on
# this very page, transcribed into the hex column where 56 belonged. Emitted, that
# is unrepresentable: the hex column can only come from PALETTE, which holds no 35.
#
# The shape is substrate's (catalog/reuse-index.md, 963 rows generated from
# typechecked Agda cores), filed to summit as corroboration-table-as-projection-
# substrate. What that filing states it CANNOT show is whether the inversion
# survives being attached to a claim-DAG — which is what this post tests.
#
# GFM is emitted deliberately: `| --- |` separators, because paperkit rewrites them
# to `| — |` inside a claim field and destroys the table
# (friction-claim-table-separator-becomes-emdash). The tables are therefore composed
# into the document by the build seam, NOT smuggled through a claim as raw text.
def _swatch(name):
    """The name cell: the colour's own name, rendered IN that colour.

    ⚑ THE SWATCH IS GENERATED FROM THE SAME ROW IT LABELS. The published post wrote
    this span by hand in both tables, which is a third place a hex could be
    mistyped — and the worst one, because a wrong swatch colour is invisible to a
    reader who cannot see the difference, which is precisely this post's audience.
    Emitted from PALETTE, the swatch cannot disagree with the value beside it.
    """
    return f'<span style="color:{PALETTE[name][3]}; font-weight:bold"> {name} </span>'


def emit_hex_table():
    """The 0-255 + hex table, as GFM. Columns match the published post exactly."""
    rows = ["| Color Name | R | G | B | hex(R) | hex(G) | hex(B) | combined |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, (r, g, b, hexval) in PALETTE.items():
        rows.append(f"| {_swatch(name)} | {r} | {g} | {b} | "
                    f"{r:02X} | {g:02X} | {b:02X} | {hexval} |")
    return "\n".join(rows)


def emit_percent_table():
    """The percentage/CMYK table, as GFM.

    The swatch comes from PALETTE even though the numbers come from PERCENTAGES:
    the two tables describe the same eight colours, and `channels-in-range` is the
    witness that asserts their name sets agree.
    """
    rows = ["| Color Name | R | G | B | C | M | Y | K |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, vals in PERCENTAGES.items():
        rows.append("| " + _swatch(name) + " | "
                    + " | ".join(str(v) for v in vals) + " |")
    return "\n".join(rows)


EMITTERS = {"hex": emit_hex_table, "percent": emit_percent_table}


def main(argv):
    if argv and argv[0] == "--emit-table":
        which = argv[1] if len(argv) > 1 else ""
        if which not in EMITTERS:
            print("usage: palette.py --emit-table <" + "|".join(EMITTERS) + ">",
                  file=sys.stderr)
            return 2
        print(EMITTERS[which]())
        return 0
    if not argv or argv[0] not in CHECKS:
        print("usage: palette.py <" + "|".join(CHECKS) + ">"
              " | --emit-table <" + "|".join(EMITTERS) + ">", file=sys.stderr)
        return 2
    return CHECKS[argv[0]]()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
