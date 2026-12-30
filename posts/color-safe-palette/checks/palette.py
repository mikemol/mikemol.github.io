"""Witnesses for the color-safe-palette post, and the source of its tables.

The post publishes the Okabe-Ito colorblind-safe palette as two tables. Both are
emitted from this module, so no published cell is typed in the prose:

* the 0-255 and hex table comes from PALETTE;
* the percentages are computed from PALETTE;
* the CMYK columns are copied from the authors' figure (CMYK), the only figures
  here that cannot be derived.

    python3 checks/palette.py <claim-key>
    python3 checks/palette.py --emit-table <percent|hex>
"""

from __future__ import annotations

import pathlib
import re
import sys

# The Okabe-Ito palette as published by Masataka Okabe and Kei Ito, 0-255.
PALETTE: dict[str, tuple[int, int, int, str]] = {
    "black": (0, 0, 0, "#000000"),
    "orange": (230, 159, 0, "#E69F00"),
    "sky blue": (86, 180, 233, "#56B4E9"),
    "bluish green": (0, 158, 115, "#009E73"),
    "yellow": (240, 228, 66, "#F0E442"),
    "blue": (0, 114, 178, "#0072B2"),
    "vermilion": (213, 94, 0, "#D55E00"),
    "reddish purple": (204, 121, 167, "#CC79A7"),
}

# C, M, Y, K percentages, copied from the authors' figure.
CMYK: dict[str, tuple[int, int, int, int]] = {
    "black": (0, 0, 0, 100),
    "orange": (0, 50, 100, 0),
    "sky blue": (80, 0, 0, 0),
    "bluish green": (97, 0, 75, 0),
    "yellow": (10, 5, 90, 0),
    "blue": (100, 50, 0, 0),
    "vermilion": (0, 80, 100, 0),
    "reddish purple": (10, 70, 0, 0),
}

FULL = 255
ROOT = pathlib.Path(__file__).resolve().parents[3]


def percentages(name: str) -> tuple[int, int, int]:
    """Compute a colour's RGB percentages from its 0-255 values.

    Returns:
        Each channel as a whole percentage of 255.

    """
    r, g, b, _hex = PALETTE[name]
    return (round(r * 100 / FULL), round(g * 100 / FULL), round(b * 100 / FULL))


def _verdict(problems: list[str], success: str) -> int:
    """Report a check's outcome.

    Returns:
        0 when nothing was wrong, 1 otherwise.

    """
    if problems:
        sys.stderr.write("FAIL " + "; ".join(problems[:5]) + "\n")
        return 1
    sys.stdout.write(f"ok: {success}\n")
    return 0


def check_hex_matches_decimal() -> int:
    """Every hex string is exactly its own 0-255 triple.

    Returns:
        The exit status.

    """
    problems = [
        f"{name}: rgb({r},{g},{b}) is not {value}"
        for name, (r, g, b, value) in PALETTE.items()
        if f"#{r:02X}{g:02X}{b:02X}" != value.upper()
    ]
    return _verdict(problems, "every hex value equals its decimal triple")


def check_okabe_ito_membership() -> int:
    """The eight colours are the published set.

    Returns:
        The exit status.

    """
    published = {
        "#000000",
        "#E69F00",
        "#56B4E9",
        "#009E73",
        "#F0E442",
        "#0072B2",
        "#D55E00",
        "#CC79A7",
    }
    got = {value.upper() for _, _, _, value in PALETTE.values()}
    problems = [f"differs from Okabe-Ito: {sorted(got ^ published)}"]
    return _verdict([] if got == published else problems, "the set is Okabe-Ito's")


def check_channels_in_range() -> int:
    """Every channel is within its scale, and both tables name the same colours.

    Returns:
        The exit status.

    """
    problems = [
        f"{name}: a 0-255 channel is out of range"
        for name, (r, g, b, _hex) in PALETTE.items()
        if not all(0 <= value <= FULL for value in (r, g, b))
    ]
    problems += [
        f"{name}: a CMYK value is outside 0-100"
        for name, values in CMYK.items()
        if not all(0 <= value <= len(range(100)) for value in values)
    ]
    if set(CMYK) != set(PALETTE):
        problems.append("the two tables name different colour sets")
    return _verdict(problems, "every channel in range, same eight colours")


def check_correction() -> int:
    """The corrected figures in the published percentage table are the stated ones.

    Returns:
        The exit status.

    """
    rows = emit_percent_table().splitlines()
    wanted = {
        "reddish purple": "| 80 | 47 | 65 | 10 | 70 | 0 | 0 |",
        "bluish green": "| 0 | 62 | 45 | 97 | 0 | 75 | 0 |",
    }
    problems = [
        f"{name}: the table does not show {cells}"
        for name, cells in wanted.items()
        if not any(f" {name} " in row and row.endswith(cells) for row in rows)
    ]
    return _verdict(problems, "the table shows the corrected figures")


def check_corpus_conforms() -> int:
    """Every palette-family colour in the repo's .dot sources is a palette member.

    This one can fail from an edit to a diagram elsewhere in the repository.

    Returns:
        The exit status.

    """
    members = {value.upper() for _, _, _, value in PALETTE.values()}
    literal = re.compile(r"#[0-9A-Fa-f]{6}")
    seen, problems = 0, []
    for dot in sorted((ROOT / "docs").rglob("*.dot")):
        for found in literal.findall(dot.read_text(encoding="utf-8", errors="replace")):
            colour = found.upper()
            # White and pure greys are background and outline choices.
            if colour == "#FFFFFF" or colour[1:3] == colour[3:5] == colour[5:7]:
                continue
            seen += 1
            if colour not in members:
                problems.append(f"{dot.relative_to(ROOT)}: {found}")
    if seen == 0:
        problems.append("no palette colours in the .dot corpus: nothing was checked")
    return _verdict(problems, f"all {seen} diagram colours are members")


CHECKS = {
    "hex-matches-decimal": check_hex_matches_decimal,
    "okabe-ito-membership": check_okabe_ito_membership,
    "channels-in-range": check_channels_in_range,
    "correction": check_correction,
    "corpus-conforms": check_corpus_conforms,
}


def _swatch(name: str) -> str:
    """Render a colour's name in that colour, from the row it labels.

    Returns:
        The HTML span.

    """
    colour = PALETTE[name][3]
    return f'<span style="color:{colour}; font-weight:bold"> {name} </span>'


def emit_hex_table() -> str:
    """Emit the 0-255 and hex table.

    Returns:
        GitHub-flavoured Markdown.

    """
    rows = [
        "| Color Name | R | G | B | hex(R) | hex(G) | hex(B) | combined |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    rows += [
        f"| {_swatch(name)} | {r} | {g} | {b} | {r:02X} | {g:02X} | {b:02X} | {value} |"
        for name, (r, g, b, value) in PALETTE.items()
    ]
    return "\n".join(rows)


def emit_percent_table() -> str:
    """Emit the percentage and CMYK table.

    Returns:
        GitHub-flavoured Markdown.

    """
    rows = [
        "| Color Name | R | G | B | C | M | Y | K |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, cmyk in CMYK.items():
        cells = " | ".join(str(value) for value in (*percentages(name), *cmyk))
        rows.append(f"| {_swatch(name)} | {cells} |")
    return "\n".join(rows)


EMITTERS = {"hex": emit_hex_table, "percent": emit_percent_table}


def main(argv: list[str]) -> int:
    """Run one check, or emit one table.

    Returns:
        0 on success, 1 when a check fails, 2 for a bad invocation.

    """
    match argv:
        case ["--emit-table", which] if which in EMITTERS:
            sys.stdout.write(EMITTERS[which]() + "\n")
            return 0
        case [key] if key in CHECKS:
            return CHECKS[key]()
        case _:
            sys.stderr.write(
                f"usage: palette.py <{'|'.join(CHECKS)}> | "
                f"--emit-table <{'|'.join(EMITTERS)}>\n"
            )
            return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
