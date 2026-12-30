---
title: "A Color-Safe Palette"
date: 2018-02-11
categories:
  - technique
  - colorblind
---
# A Color-Safe Palette

## Why this page exists

<a id="motivation-screenshot-only"></a>So, while I've been using [this colorblind palette](https://jfly.uni-koeln.de/color/#pallet) by Masataka Okabe and Kei Ito, the palette is presented only as a screenshot; I can't copy/paste values. Worse, it doesn't come with hex values, which are what I'm most likely to need; <a id="motivation-two-tables"></a>So here's that same palette presented as a pair of tables, one with decimal values for channel percentages, and one with decimal (0-255 range), hex and combined-hex values; <a id="motivation-eight-colours"></a>Both tables describe the same eight colours — black, orange, sky blue, bluish green, yellow, blue, vermilion and reddish purple — and each name below is printed in the colour it names.

## Correction

<a id="correction-percentages"></a>Corrected 2026-12-30. The RGB percentages below are now computed from the 0–255 values. Earlier versions of this page copied them from the authors' figure, whose percentages are rounded and, for reddish purple's green, give 60 where its own 0–255 value of 121 is 47. This page also had cyan for bluish green as 95; the figure says 97; <a id="correction-link"></a>the link above now points to the authors' page at its current address.

## Percentages RGB, CMYK

| Color Name | R | G | B | C | M | Y | K |
| --- | --- | --- | --- | --- | --- | --- | --- |
| <span style="color:#000000; font-weight:bold"> black </span> | 0 | 0 | 0 | 0 | 0 | 0 | 100 |
| <span style="color:#E69F00; font-weight:bold"> orange </span> | 90 | 62 | 0 | 0 | 50 | 100 | 0 |
| <span style="color:#56B4E9; font-weight:bold"> sky blue </span> | 34 | 71 | 91 | 80 | 0 | 0 | 0 |
| <span style="color:#009E73; font-weight:bold"> bluish green </span> | 0 | 62 | 45 | 97 | 0 | 75 | 0 |
| <span style="color:#F0E442; font-weight:bold"> yellow </span> | 94 | 89 | 26 | 10 | 5 | 90 | 0 |
| <span style="color:#0072B2; font-weight:bold"> blue </span> | 0 | 45 | 70 | 100 | 50 | 0 | 0 |
| <span style="color:#D55E00; font-weight:bold"> vermilion </span> | 84 | 37 | 0 | 0 | 80 | 100 | 0 |
| <span style="color:#CC79A7; font-weight:bold"> reddish purple </span> | 80 | 47 | 65 | 10 | 70 | 0 | 0 |

## 0-255 Range, Hex and Combined-hex

| Color Name | R | G | B | hex(R) | hex(G) | hex(B) | combined |
| --- | --- | --- | --- | --- | --- | --- | --- |
| <span style="color:#000000; font-weight:bold"> black </span> | 0 | 0 | 0 | 00 | 00 | 00 | #000000 |
| <span style="color:#E69F00; font-weight:bold"> orange </span> | 230 | 159 | 0 | E6 | 9F | 00 | #E69F00 |
| <span style="color:#56B4E9; font-weight:bold"> sky blue </span> | 86 | 180 | 233 | 56 | B4 | E9 | #56B4E9 |
| <span style="color:#009E73; font-weight:bold"> bluish green </span> | 0 | 158 | 115 | 00 | 9E | 73 | #009E73 |
| <span style="color:#F0E442; font-weight:bold"> yellow </span> | 240 | 228 | 66 | F0 | E4 | 42 | #F0E442 |
| <span style="color:#0072B2; font-weight:bold"> blue </span> | 0 | 114 | 178 | 00 | 72 | B2 | #0072B2 |
| <span style="color:#D55E00; font-weight:bold"> vermilion </span> | 213 | 94 | 0 | D5 | 5E | 00 | #D55E00 |
| <span style="color:#CC79A7; font-weight:bold"> reddish purple </span> | 204 | 121 | 167 | CC | 79 | A7 | #CC79A7 |

<a id="hex-is-the-decimal"></a>Each combined-hex value is exactly its own decimal triple written in base sixteen, so the two halves of this table cannot disagree: if a digit were mistyped the value would no longer equal the channels beside it; <a id="channels-are-bounded"></a>Every channel is within its range — 0 to 255 in the decimal table, 0 to 100 in the percentage table; <a id="corpus-uses-this-palette"></a>This blog's own Graphviz diagrams draw from this palette, and every palette-family colour literal across those sources is checked against the table on this page — a claim about the repository rather than a restatement of the table, and the one that found thirteen mis-transcribed literals when it was first run.
