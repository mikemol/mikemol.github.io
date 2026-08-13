#!/usr/bin/env python3
"""Structural questions about this repo's GRAPHVIZ sources, via graphviz's own parser.

⚑ THIS REPO'S LARGEST STRUCTURED ARTIFACT CLASS HAD NO READER.  The tree holds 39
`.dot` files against 22 markdown and 2 Python, and every question asked of them —
which node carries which label, which graph a node appears in, whether a rendered
asset still matches its source — went through `grep`.  substrate's structural-query
hook claims `.md .py .bib .agda .jsonl` and would have fired on this repo's markdown
while staying SILENT on its dot files, which is the loophole its own docstring warns
about: a gap in the toolkit read as a category of question that is inherently
textual.  The toolkit expands instead.

⚑ THE PARSER IS `gvpr`, NOT A REGEX AND NOT A REIMPLEMENTATION.  Graphviz ships the
reader for its own language; `pydot`/`networkx` are absent here and would each be a
second grammar that drifts from what `dot` actually accepts.  `gvpr` resolves what a
line-reader cannot see by construction: attribute DEFAULTS (a bare `node [shape=box]`
applies to every later node), the `\\N` label sentinel meaning "use the node's name",
edge CHAINS (`a -> b -> c` is two edges, not one line), subgraph/cluster membership,
and `graph` vs `digraph`.  A grep for `label=` finds the literal text and misses
every node whose label is inherited.

⚑ --STALE IS THE QUERY THAT PAYS FOR THE MODULE.  Each source sits beside its
rendered `.png`/`.svg`; the render is committed, so a source edited without a
re-render leaves the published asset silently wrong.  That is a question about the
PAIR, and no textual tool asks it at all.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDERED = (".png", ".svg")


def _gvpr(prog, path):
    """Run one gvpr program over one file. ('' , err) on a parse failure."""
    try:
        r = subprocess.run(["gvpr", "-f", "/dev/stdin", path], input=prog,
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        return "", str(e)
    if r.returncode != 0:
        return "", (r.stderr or "").strip()
    return r.stdout, ""


def sources(paths=None):
    """Every .dot this repo tracks, or the ones named."""
    if paths:
        return list(paths)
    r = subprocess.run(["git", "ls-files", "*.dot"], cwd=ROOT,
                       capture_output=True, text=True)
    return [os.path.join(ROOT, p) for p in r.stdout.split()]


def summary(path):
    """(name, directed, nodes, edges, clusters) — the shape, resolved by graphviz."""
    # ⚑ `isCluster` IS NOT A GVPR BUILTIN, and its error message names the wrong
    # token: gvpr reported `syntax error` against the format string on line 2, which
    # read as a quoting bug and cost two wrong fixes before the program was bisected
    # expression by expression. Cluster membership is a SUBGRAPH NAME convention
    # (`cluster*`), so it is counted below rather than asked of the graph.
    #
    # `$G.name` is `%1` for an anonymous `graph {`; that is graphviz's own
    # placeholder, not a parse failure.
    prog = 'BEG_G { printf("%s\\t%d\\t%d\\t%d\\n", $G.name, $G.directed, nNodes($G), nEdges($G)); }'  # noqa: E501
    out, err = _gvpr(prog, path)
    if err:
        return None, err
    f = (out.strip().split("\n")[0] if out.strip() else "").split("\t")
    if len(f) < 4:
        return None, "unparseable"
    clusters = _clusters(path)
    return (f[0], f[1] == "1", int(f[2]), int(f[3]), clusters), ""


def _clusters(path):
    """How many `cluster*` subgraphs the file declares — the graphviz convention."""
    try:
        src = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return 0
    return len(re.findall(r"\bsubgraph\s+(cluster\w*)", src))


def nodes(path):
    """[(name, label)] with DEFAULTS AND `\\N` RESOLVED — the read a grep cannot do."""
    out, err = _gvpr('N { printf("%s\\t%s\\n", $.name, $.label); }', path)
    if err:
        return [], err
    rows = []
    for line in out.splitlines():
        if not line:
            continue
        name, _, label = line.partition("\t")
        rows.append((name, name if label in ("", "\\N") else label))
    return rows, ""


def edges(path):
    """[(tail, head)] — CHAINS EXPANDED, which is why this is not a line count."""
    out, err = _gvpr('E { printf("%s\\t%s\\n", $.tail.name, $.head.name); }', path)
    if err:
        return [], err
    rows = []
    for line in out.splitlines():
        if line:
            t, _, h = line.partition("\t")
            rows.append((t, h))
    return rows, ""


def stale(paths=None):
    """[(src, asset, reason)] — a committed render older than, or missing for, its source.

    ⚑ THE PAIR IS THE UNIT. mtime is the signal a working tree has; a source edited
    without a re-render publishes a picture that no longer shows what the source says.
    """
    out = []
    for src in sources(paths):
        if not os.path.exists(src):
            continue
        stem = os.path.splitext(src)[0]
        for suf in RENDERED:
            asset = stem + suf
            if not os.path.exists(asset):
                out.append((src, asset, "no render"))
            elif os.path.getmtime(asset) < os.path.getmtime(src):
                out.append((src, asset, "render older than source"))
    return out


def _usage():
    print(__doc__.split("\n⚑")[0].strip())
    print("""
  dotstruct.py --summary [file...]   # shape: directed, node/edge counts, clusters
  dotstruct.py --nodes <file>        # node -> LABEL, defaults and \\N resolved
  dotstruct.py --edges <file>        # tail -> head, chains expanded
  dotstruct.py --find-label <text>   # which graph/node carries this label
  dotstruct.py --stale [file...]     # renders older than (or missing for) a source
  dotstruct.py --selftest
""")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        _usage()
        return 0
    mode, rest = argv[0], argv[1:]

    if mode == "--summary":
        for p in sources(rest):
            s, err = summary(p)
            rel = os.path.relpath(p, ROOT)
            if err:
                print(f"{rel}\tUNPARSEABLE: {err}")
            else:
                name, directed, n, e, clust = s
                kind = "digraph" if directed else "graph"
                print(f"{rel}\t{kind}\tnodes={n}\tedges={e}"
                      f"{'\tcluster' if clust else ''}")
        return 0

    if mode == "--nodes":
        if not rest:
            _usage()
            return 2
        rows, err = nodes(rest[0])
        if err:
            print(f"UNPARSEABLE: {err}", file=sys.stderr)
            return 1
        for name, label in rows:
            print(f"{name}\t{label}")
        return 0

    if mode == "--edges":
        if not rest:
            _usage()
            return 2
        rows, err = edges(rest[0])
        if err:
            print(f"UNPARSEABLE: {err}", file=sys.stderr)
            return 1
        for t, h in rows:
            print(f"{t}\t{h}")
        return 0

    if mode == "--find-label":
        if not rest:
            _usage()
            return 2
        needle, hits = rest[0].lower(), 0
        for p in sources():
            rows, err = nodes(p)
            if err:
                continue
            for name, label in rows:
                if needle in label.lower():
                    print(f"{os.path.relpath(p, ROOT)}\t{name}\t{label}")
                    hits += 1
        if not hits:
            print(f"dotstruct: no node label contains {rest[0]!r} "
                  f"— an empty result is an ANSWER, not a failed search.")
        return 0

    if mode == "--stale":
        rows = stale(rest or None)
        for src, asset, why in rows:
            print(f"{os.path.relpath(src, ROOT)}\t{os.path.relpath(asset, ROOT)}\t{why}")
        print(f"dotstruct: {len(rows)} stale or missing render(s)", file=sys.stderr)
        return 0

    if mode == "--selftest":
        return 0 if _selftest() else 1

    _usage()
    return 2


def _selftest():
    cases = []

    def check(label, got, want):
        cases.append((label, got == want, got, want))

    srcs = sources()
    check("the repo's dot sources are discoverable", len(srcs) > 0, True)
    if not srcs:
        print("  FAIL no .dot sources found")
        return False

    flow = os.path.join(ROOT, "docs/assets/blog-asset-generation/script-flow/"
                              "script-flow.dot")
    if os.path.exists(flow):
        s, err = summary(flow)
        check("script-flow parses", err, "")
        check("script-flow is a digraph", s[1] if s else None, True)
        # ⚑ THE CHAIN CASE. `a -> b -> c -> ...` is ONE line and many edges; a
        # line count answers a different question than the one being asked.
        e, _ = edges(flow)
        first_line_edges = [x for x in e if x[0] in ("begin", "find_dot_files")]
        check("an edge CHAIN expands past its line count",
              len(e) > len(open(flow).read().splitlines()) // 4, True)
        check("the chain's head edge is present",
              ("begin", "find_dot_files") in e, True)
        del first_line_edges
        # ⚑ THE `\N` CASE. A node whose label is the sentinel resolves to its NAME;
        # grepping `label=` finds the literal `\N` and reports it as the label.
        n, _ = nodes(flow)
        labels = dict(n)
        check("a declared label is read", labels.get("begin"), "BEGIN")
        check("no label is left as the raw \\N sentinel",
              any(v == "\\N" for v in labels.values()), False)

    # ⚑ UNDIRECTED IS NOT AN EDGE CASE HERE — half this corpus is `graph {`.
    und = os.path.join(ROOT, "docs/assets/graphviz-dot-basics/"
                             "complicated-undirected-graph-circo/"
                             "complicated-undirected-graph-circo.dot")
    if os.path.exists(und):
        s, err = summary(und)
        check("an undirected graph parses", err, "")
        check("it is reported undirected", s[1] if s else None, False)

    # every tracked source must parse; an UNPARSEABLE file is a finding, not noise
    bad = [os.path.relpath(p, ROOT) for p in srcs if summary(p)[1]]
    check("every tracked .dot parses", bad, [])

    check("stale() returns pairs, not paths",
          all(len(r) == 3 for r in stale()), True)

    ok = sum(1 for _n, g, _a, _b in cases if g)
    for n, g, got, want in cases:
        if not g:
            print(f"  FAIL {n}: got {got!r} want {want!r}")
    print(f"dotstruct selftest: {ok}/{len(cases)}")
    return ok == len(cases)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
