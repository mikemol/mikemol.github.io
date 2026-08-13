---
name: struct-tools
description: The artifact → owning-tool routing table for this repo. Read BEFORE querying a .dot, .md, or .py file with grep/sed/head/cat/wc — the PreToolUse structural-query hook REFUSES those calls and names the owning tool instead. Use dotstruct.py for Graphviz sources; if no mode answers your question, add the mode rather than routing around the refusal.
---

# struct-tools — ask the owner, not the bytes

⚑ **THIS TABLE IS THE SOURCE, AND THE HOOK READS IT.** `scripts/hook_structural_query.py`
(a symlink to substrate's engine, adopted the way el-openglo adopted it) parses the table
below at every Bash call. Adding a row teaches the hook with no edit to any script. A copy
of this mapping anywhere else would be a second roster that drifts.

## The routing table

| artifact | tool | question it answers | claims |
|---|---|---|---|
| Graphviz source (this repo's largest structured class) | `scripts/dotstruct.py` | node labels with defaults and `\N` resolved; edges with chains expanded; whether a committed render is stale | `.dot` |
| markdown (posts, notes, drafts) | `~/github/substrate/.venv/bin/python ~/github/substrate/scratch/mdstruct.py` | headers, tables, and their CELLS via pandoc's AST | `.md` |
| Python (this repo's own tooling) | `~/github/substrate/.venv/bin/python ~/github/substrate/scratch/pycodemod.py` | module structure — defs, imports, call sites | `.py` |

⚑ **A BORROWED TOOL RUNS IN ITS OWNER'S ENVIRONMENT, NOT THE BORROWER'S — SO THE INTERPRETER IS
PART OF THE ROUTE.** The two substrate rows first named the script path bare, which reads as
`python3 <path>`; both then died with `ModuleNotFoundError` (`panflute`, `libcst`) and, because
this hook BLOCKS, that left `cat scripts/build_posts.py` refused while its owning tool was
unusable. Nothing was missing: both deps are installed in substrate's own `.venv` (mise 3.13 +
`pyproject.toml` + `uv.lock`), and both tools work when invoked through it. This repo's `.venv` is
legacy (`/usr/bin` python 3.12.3, `requirements.txt` = mkdocs/doit) and must NOT grow those deps —
a second copy would drift from the env the tools are actually tested in, and would not fix the
invocation, which was the real defect. The `.dot` row needs no interpreter: `dotstruct.py` is
stdlib-only over `gvpr`.

A new row borrowing another repo's tool copies this shape: name that repo's interpreter.

## Why `.dot` leads the table

The tree holds **39 `.dot`** files against 22 markdown and 2 Python. Before `dotstruct.py`
existed, substrate's hook would have fired on this repo's *markdown* while staying silent
on its *dot* files — the largest structured class in the tree unclaimed. That is the exact
loophole substrate's own docstring names: a gap in the toolkit read as a category of
question that is inherently textual. The toolkit expanded instead of the rule acquiring an
exception.

## What a line-reader gets wrong here, by construction

- **Attribute defaults.** A bare `node [shape=box]` applies to every node declared after it.
  `grep` finds the one line and attributes nothing.
- **The `\N` sentinel.** A node whose label is `\N` is labelled with its own *name*. Grepping
  `label=` reports the literal `\N` as the label.
- **Edge chains.** `a -> b -> c -> d` is one line and three edges. A line count answers a
  different question than the one asked.
- **`graph` vs `digraph`.** Half this corpus is undirected; direction is a property of the
  graph keyword, not of the `--`/`->` glyph alone.
- **The source/render pair.** Every `.dot` sits beside a committed `.png` and `.svg`. "Is the
  published picture still what the source says?" is a question about the *pair*, and no
  textual tool asks it at all.

## Modes

```sh
scripts/dotstruct.py --summary [file...]   # directed?, node/edge counts, clusters
scripts/dotstruct.py --nodes <file>        # node -> LABEL, defaults and \N resolved
scripts/dotstruct.py --edges <file>        # tail -> head, chains expanded
scripts/dotstruct.py --find-label <text>   # which graph/node carries this label
scripts/dotstruct.py --stale [file...]     # renders older than (or missing for) a source
scripts/dotstruct.py --selftest            # 11 arms
```

⚑ **IF NO MODE ANSWERS YOUR QUESTION, THAT IS WORK — add the mode.** It is not grounds for a
textual fallback. An exception admitted for the uncovered case is the loophole that swallows
the rule.

## Adoption notes

- The hook **BLOCKS** here (`STRUCT_HOOK_BLOCK=1`), as el-openglo runs it: a claimed artifact
  queried textually is REFUSED, not merely annotated.

  ⚑ **THIS IS A DELIBERATE DEPARTURE FROM SUBSTRATE'S DEFAULT, BY THE REPO OWNER'S RULING.**
  The engine's docstring argues for advisory-first, on the reasoning that a guard whose first
  act is to break a working session trains people to disable it, so blocking should be earned
  after a false-positive rate is measured. That reasoning is about an UNMEASURED rule meeting a
  live session. It is answered here by the routing table being small and fully covered: three
  rows, and the one that carries this repo's bulk (`.dot`, 39 files) has a reader whose selftest
  exercises the corpus. The owner ruled blocking from the start; the advisory phase is skipped
  rather than forgotten.

  If it does fire wrongly, the fix is a table row or a new mode in the owning tool — never an
  exception list, and never a fallback to the textual call.
- `find` and `ls` are deliberately *not* textual tools: locating a file is not a question about
  its structure.
- The two `../substrate/scratch/*` tools are borrowed generics. If either proves a poor fit for
  this repo's markdown or Python, the fix is a local reader and a changed row — not a deleted row.
