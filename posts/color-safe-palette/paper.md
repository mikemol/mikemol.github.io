# A Color-Safe Palette

## Why this page exists

So, while I've been using [this colorblind palette](https://jfly.uni-koeln.de/color/#pallet) by Masataka Okabe and Kei Ito, the palette is presented only as a screenshot; I can't copy/paste values. Worse, it doesn't come with hex values, which are what I'm most likely to need [@motivation-screenshot-only]; So here's that same palette presented as a pair of tables, one with decimal values for channel percentages, and one with decimal (0-255 range), hex and combined-hex values [@motivation-two-tables]; Both tables describe the same eight colours — black, orange, sky blue, bluish green, yellow, blue, vermilion and reddish purple — and each name below is printed in the colour it names [@motivation-eight-colours].

## Correction

Corrected 2026-12-30. The RGB percentages below are now computed from the 0–255 values. Earlier versions of this page copied them from the authors' figure, whose percentages are rounded and, for reddish purple's green, give 60 where its own 0–255 value of 121 is 47. This page also had cyan for bluish green as 95; the figure says 97 [@correction-percentages]; the link above now points to the authors' page at its current address [@correction-link].

## Percentages RGB, CMYK

<!-- structural section: connective prose, no required claim atom -->

## 0-255 Range, Hex and Combined-hex

Each combined-hex value is exactly its own decimal triple written in base sixteen, so the two halves of this table cannot disagree: if a digit were mistyped the value would no longer equal the channels beside it [@hex-is-the-decimal]; Every channel is within its range — 0 to 255 in the decimal table, 0 to 100 in the percentage table [@channels-are-bounded]; This blog's own Graphviz diagrams draw from this palette, and every palette-family colour literal across those sources is checked against the table on this page — a claim about the repository rather than a restatement of the table, and the one that found thirteen mis-transcribed literals when it was first run [@corpus-uses-this-palette].
