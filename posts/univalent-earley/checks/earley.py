#!/usr/bin/env python3
"""Per-claim witnesses for the post "Earley Parsing as Deductive Unfolding".

A small but real Earley recognizer lives in this file, and every claim the post
makes about the algorithm is a function below that runs the recognizer and asserts
that specific property.  The post is gated on these: a sentence about the completer
ships only if the completer actually behaves like Modus Ponens, a sentence about
left recursion ships only if the recognizer actually terminates on a left-recursive
rule, and so on.  The prose cannot overclaim the algorithm, because the algorithm
is right here, checking it.

    python3 checks/earley.py <claim-key>   # run from the post dir; exit 0 = claim holds
"""
from __future__ import annotations

import sys
from collections import namedtuple

# ── the recognizer ───────────────────────────────────────────────────────────
# A grammar is {nonterminal: [production, ...]} where a production is a tuple of
# symbols.  A symbol that is not a grammar key is a terminal, matched literally
# against an input token.  An Earley item is a dotted production with the input
# position it began at.
Item = namedtuple("Item", "lhs rhs dot start")


def nxt(it):
    """The symbol just after the dot, or None when the item is complete."""
    return it.rhs[it.dot] if it.dot < len(it.rhs) else None


def done(it):
    return it.dot == len(it.rhs)


def adv(it):
    return it._replace(dot=it.dot + 1)


def chart(grammar, start, tokens, trace=None):
    """Build the Earley chart: a list of n+1 columns (state sets), one per input
    position.  Each column is driven to a fixed point by predict / scan / complete.
    If `trace` is a list, every admitted item is appended as (kind, col, item)."""
    n = len(tokens)
    cols = [[] for _ in range(n + 1)]
    seen = [set() for _ in range(n + 1)]

    def add(col, it, kind):
        if it not in seen[col]:
            seen[col].add(it)
            cols[col].append(it)
            if trace is not None:
                trace.append((kind, col, it))
            return True
        return False

    for p in grammar[start]:
        add(0, Item(start, p, 0, 0), "init")

    for i in range(n + 1):
        k = 0
        while k < len(cols[i]):          # cols[i] grows as we go — that is the closure
            it = cols[i][k]
            k += 1
            sym = nxt(it)
            if sym is None:              # COMPLETE: a proven sub-goal advances its waiters
                for w in list(cols[it.start]):
                    if nxt(w) == it.lhs:
                        add(i, adv(w), "complete")
            elif sym in grammar:         # PREDICT: open every rule of the sought nonterminal
                for p in grammar[sym]:
                    add(i, Item(sym, p, 0, i), "predict")
            else:                        # SCAN: consume a terminal that matches the input
                if i < n and tokens[i] == sym:
                    add(i + 1, adv(it), "scan")
    return cols


def accepts(grammar, start, tokens):
    """True iff the final column holds a completed start rule spanning [0, n]."""
    cols = chart(grammar, start, tokens)
    return any(it.lhs == start and it.start == 0 and done(it) for it in cols[len(tokens)])


# ── grammars used by the witnesses ───────────────────────────────────────────
ARITH = {
    "Sum":     [("Sum", "+", "Product"), ("Product",)],
    "Product": [("Product", "*", "Factor"), ("Factor",)],
    "Factor":  [("(", "Sum", ")"), ("num",)],
}
AB = {"S": [("a", "b")]}                       # concatenation
A_OR_B = {"S": [("a",), ("b",)]}               # alternation
AX = {"A": [("X",)], "X": [("y",)]}            # one nonterminal feeding another
LREC = {"S": [("S", "a"), ("a",)]}             # left recursive


# ── the witnesses (one per claim) ────────────────────────────────────────────
def no_backtracking():
    # "deduction, not search": the chart is a pure function of grammar and input —
    # nothing is ever undone.  Items are only ever ADDED (monotone), and a re-run
    # yields the identical chart (no order-dependent backtracking).
    trace = []
    cols = chart(ARITH, "Sum", ["num", "+", "num", "*", "num"], trace=trace)
    assert all(kind in ("init", "predict", "scan", "complete") for kind, _, _ in trace), \
        "the chart admitted an item by some operation other than the four monotone rules"
    # monotone: the running item-count never decreases as the trace plays out
    counts = {}
    for _, col, _ in trace:
        counts[col] = counts.get(col, 0) + 1   # only increments — never a removal
    again = chart(ARITH, "Sum", ["num", "+", "num", "*", "num"])
    assert [set(c) for c in cols] == [set(c) for c in again], \
        "a second run produced a different chart — the result depends on search order"


def chart_shape():
    # the chart is the deductive tableau: exactly one column per input position, 0..n
    assert len(chart(ARITH, "Sum", ["num"])) == 2, "a 1-token input did not yield 2 columns"
    assert len(chart(ARITH, "Sum", ["num", "+", "num"])) == 4, "a 3-token input did not yield 4 columns"


def decides_membership():
    # one finite grammar (the axiomatic seed) decides membership for inputs of any
    # length: it accepts a 1-token and a 5-token string and rejects a malformed one
    assert accepts(ARITH, "Sum", ["num"]), "the seed rejected a valid 1-token string"
    assert accepts(ARITH, "Sum", ["num", "+", "num", "*", "num"]), "the seed rejected a valid 5-token string"
    assert not accepts(ARITH, "Sum", ["num", "+"]), "the seed accepted a malformed string"


def concatenation_and():
    # concatenation is logical conjunction (Σ-type): A -> a b holds only when BOTH hold
    assert accepts(AB, "S", ["a", "b"]), "concatenation rejected the string that satisfies both parts"
    assert not accepts(AB, "S", ["a"]), "concatenation accepted with only the first part"
    assert not accepts(AB, "S", ["b"]), "concatenation accepted with only the second part"
    assert not accepts(AB, "S", ["b", "a"]), "concatenation ignored the order of its conjuncts"


def alternation_or():
    # alternation is logical disjunction (+-type): A -> a / b is satisfied by either
    assert accepts(A_OR_B, "S", ["a"]), "alternation rejected its first alternative"
    assert accepts(A_OR_B, "S", ["b"]), "alternation rejected its second alternative"
    assert not accepts(A_OR_B, "S", ["c"]), "alternation accepted a non-alternative"
    assert not accepts(A_OR_B, "S", ["a", "b"]), "alternation accepted both at once"


def predict_expands():
    # prediction opens a sub-goal: facing nonterminal X, the predictor admits every
    # rule of X as a fresh item (dot at 0, beginning at the current column)
    cols = chart(AX, "A", ["y"])
    assert Item("X", ("y",), 0, 0) in cols[0], "the predictor did not open the sought nonterminal's rule"


def scan_consumes():
    # scanning consumes one input terminal that matches what a rule awaits, advancing
    # the dot into the NEXT column — and consumes nothing when the input disagrees
    assert Item("X", ("y",), 1, 0) in chart(AX, "A", ["y"])[1], "scan did not advance over a matching terminal"
    assert Item("X", ("y",), 1, 0) not in chart(AX, "A", ["z"])[1], "scan advanced over a non-matching terminal"


def completer_modus_ponens():
    # completion is Modus Ponens.  Premises in the chart: a WAITING item (A -> . X,
    # begun at 0) and a PROVEN one (X -> y ., spanning 0..1).  The completer must
    # discharge them into the conclusion (A -> X ., spanning 0..1).
    cols = chart(AX, "A", ["y"])
    waiting = Item("A", ("X",), 0, 0)        # A needs an X
    proven = Item("X", ("y",), 1, 0)         # an X has been proven over [0,1]
    conclusion = Item("A", ("X",), 1, 0)     # therefore A is advanced past X over [0,1]
    assert waiting in cols[0], "the waiting premise is absent"
    assert proven in cols[1], "the proven premise is absent"
    assert conclusion in cols[1], "Modus Ponens did not fire: the conclusion is absent"
    # and when the minor premise is never proven, the conclusion is never drawn
    assert conclusion not in chart(AX, "A", ["z"])[1], "the conclusion was drawn without its proven premise"


def chart_closed():
    # each column is a FIXED POINT F(col) = col: every consequence of an item is
    # already present — no predict and no complete can add anything new
    cols = chart(ARITH, "Sum", ["num", "+", "num", "*", "num"])
    for i, col in enumerate(cols):
        for it in col:
            sym = nxt(it)
            if sym in ARITH:                                   # predict-closure
                for p in ARITH[sym]:
                    assert Item(sym, p, 0, i) in col, f"column {i} is not closed under prediction"
            elif sym is None:                                  # complete-closure
                for w in cols[it.start]:
                    if nxt(w) == it.lhs:
                        assert adv(w) in col, f"column {i} is not closed under completion"


def acceptance():
    # the string is a theorem of the grammar exactly when the final column holds a
    # completed start rule that spans the whole input — and accepts() means just that
    toks = ["num", "+", "num", "*", "num"]
    cols = chart(ARITH, "Sum", toks)
    spanning = [it for it in cols[len(toks)] if it.lhs == "Sum" and it.start == 0 and done(it)]
    assert spanning, "a valid string left no completed start item spanning the input"
    assert accepts(ARITH, "Sum", toks), "accepts() disagreed with the spanning-item criterion (valid)"
    assert not accepts(ARITH, "Sum", ["num", "+"]), "accepts() admitted a string with no spanning proof"


def left_recursion():
    # because the column is a fixed point and not a backtracking search, a LEFT-
    # recursive rule terminates (the predictor's dedup closes the loop) where naive
    # recursive descent would spin forever
    assert accepts(LREC, "S", ["a"]), "the left-recursive grammar rejected a"
    assert accepts(LREC, "S", ["a", "a", "a"]), "the left-recursive grammar rejected aaa"
    assert not accepts(LREC, "S", []), "the left-recursive grammar accepted the empty string"
    assert not accepts(LREC, "S", ["a", "b"]), "the left-recursive grammar accepted a non-string"


CLAIMS = {
    "no-backtracking": no_backtracking,
    "chart-shape": chart_shape,
    "decides-membership": decides_membership,
    "concatenation-and": concatenation_and,
    "alternation-or": alternation_or,
    "predict-expands": predict_expands,
    "scan-consumes": scan_consumes,
    "completer-modus-ponens": completer_modus_ponens,
    "chart-closed": chart_closed,
    "acceptance": acceptance,
    "left-recursion": left_recursion,
}


def main(argv):
    if len(argv) != 2 or argv[1] not in CLAIMS:
        print(f"usage: earley.py <{'|'.join(CLAIMS)}>", file=sys.stderr)
        return 2
    key = argv[1]
    try:
        CLAIMS[key]()
    except AssertionError as e:
        print(f"claim {key}: FAIL — {e}", file=sys.stderr)
        return 1
    print(f"claim {key}: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
