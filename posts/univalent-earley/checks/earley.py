"""Per-claim witnesses for the post "Earley Parsing as Deductive Unfolding".

A small but real Earley recognizer lives in this file, and every claim the post
makes about the algorithm is a function below that runs the recognizer and
asserts that property. The post is gated on these: a sentence about the completer
ships only if the completer behaves like Modus Ponens, a sentence about left
recursion only if the recognizer terminates on a left-recursive rule.

    python3 checks/earley.py <claim-key>   # from the post dir; exit 0 = holds
"""

from __future__ import annotations

import sys
from typing import NamedTuple

# A grammar maps each nonterminal to its productions; a production is a tuple of
# symbols, and a symbol that is not a grammar key is a terminal.
Grammar = dict[str, list[tuple[str, ...]]]


class Item(NamedTuple):
    """A dotted production and the input position it began at."""

    lhs: str
    rhs: tuple[str, ...]
    dot: int
    start: int


Chart = list[list[Item]]
Trace = list[tuple[str, int, Item]]


def nxt(it: Item) -> str | None:
    """Name the symbol just after the dot.

    Returns:
        The symbol, or None when the item is complete.

    """
    return it.rhs[it.dot] if it.dot < len(it.rhs) else None


def adv(it: Item) -> Item:
    """Move the dot one symbol to the right.

    Returns:
        The advanced item.

    """
    return it._replace(dot=it.dot + 1)


class _Columns:
    """The chart under construction: each item admitted once, never removed."""

    def __init__(self, n: int, trace: Trace | None) -> None:
        self.cols: Chart = [[] for _ in range(n + 1)]
        self._seen: list[set[Item]] = [set() for _ in range(n + 1)]
        self._trace = trace

    def add(self, col: int, it: Item, kind: str) -> None:
        if it in self._seen[col]:
            return
        self._seen[col].add(it)
        self.cols[col].append(it)
        if self._trace is not None:
            self._trace.append((kind, col, it))


def _step(grammar: Grammar, out: _Columns, i: int, it: Item, token: str | None) -> None:
    """Apply the one rule that fits an item in column i."""
    sym = nxt(it)
    if sym is None:  # COMPLETE: a proven sub-goal advances its waiters
        for waiting in list(out.cols[it.start]):
            if nxt(waiting) == it.lhs:
                out.add(i, adv(waiting), "complete")
    elif sym in grammar:  # PREDICT: open every rule of the sought nonterminal
        for production in grammar[sym]:
            out.add(i, Item(sym, production, 0, i), "predict")
        # An empty rule can finish before this waiter exists; the completer then
        # never sees it, so advance here (Aycock and Horspool's repair).
        if any(
            c.lhs == sym and c.start == i and nxt(c) is None for c in list(out.cols[i])
        ):
            out.add(i, adv(it), "complete")
    elif token == sym:  # SCAN: consume a terminal that matches the input
        out.add(i + 1, adv(it), "scan")


def chart(
    grammar: Grammar, start: str, tokens: list[str], trace: Trace | None = None
) -> Chart:
    """Build the Earley chart: one column of items per input position.

    Returns:
        n+1 columns, each driven to a fixed point by predict, scan and complete.

    """
    out = _Columns(len(tokens), trace)
    for production in grammar[start]:
        out.add(0, Item(start, production, 0, 0), "init")
    for i, column in enumerate(out.cols):
        token = tokens[i] if i < len(tokens) else None
        k = 0
        while k < len(column):  # the column grows as we go: that is the closure
            _step(grammar, out, i, column[k], token)
            k += 1
    return out.cols


def accepts(grammar: Grammar, start: str, tokens: list[str]) -> bool:
    """Decide membership.

    Returns:
        True when the final column holds a completed start rule spanning [0, n].

    """
    last = chart(grammar, start, tokens)[len(tokens)]
    return any(it.lhs == start and it.start == 0 and nxt(it) is None for it in last)


ARITH: Grammar = {
    "Sum": [("Sum", "+", "Product"), ("Product",)],
    "Product": [("Product", "*", "Factor"), ("Factor",)],
    "Factor": [("(", "Sum", ")"), ("num",)],
}
AB: Grammar = {"S": [("a", "b")]}  # concatenation
A_OR_B: Grammar = {"S": [("a",), ("b",)]}  # alternation
AX: Grammar = {"A": [("X",)], "X": [("y",)]}  # one nonterminal feeding another
LREC: Grammar = {"S": [("S", "a"), ("a",)]}  # left recursive
EMPTY: Grammar = {"S": [("A", "A")], "A": [()]}  # derives only the empty string
SENTENCE = ["num", "+", "num", "*", "num"]


def check(holds: object, message: str) -> None:
    """Fail the claim unless it holds.

    Raises:
        AssertionError: it does not.

    """
    if not holds:
        raise AssertionError(message)


def no_backtracking() -> None:
    """Deduction, not search: nothing is undone and rule order does not matter."""
    trace: Trace = []
    cols = chart(ARITH, "Sum", SENTENCE, trace=trace)
    check(all(it in cols[col] for _, col, it in trace), "an admitted item was removed")
    check(len(trace) == sum(map(len, cols)), "an item was admitted twice")
    reversed_rules = {lhs: rules[::-1] for lhs, rules in ARITH.items()}
    again = chart(reversed_rules, "Sum", SENTENCE)
    check(
        [set(c) for c in cols] == [set(c) for c in again],
        "trying the rules in another order gave another chart",
    )


def chart_shape() -> None:
    """Exactly one column per input position, 0..n."""
    check(
        len(chart(ARITH, "Sum", ["num"])) == len(["num"]) + 1, "1 token: not 2 columns"
    )
    check(len(chart(ARITH, "Sum", SENTENCE)) == len(SENTENCE) + 1, "columns != n+1")


def decides_membership() -> None:
    """One finite grammar decides inputs of different lengths."""
    check(accepts(ARITH, "Sum", ["num"]), "rejected a valid 1-token string")
    check(accepts(ARITH, "Sum", SENTENCE), "rejected a valid 5-token string")
    check(not accepts(ARITH, "Sum", ["num", "+"]), "accepted a malformed string")


def concatenation_and() -> None:
    """A -> a b holds only when both parts do, in order."""
    check(accepts(AB, "S", ["a", "b"]), "rejected the string with both parts")
    check(not accepts(AB, "S", ["a"]), "accepted with only the first part")
    check(not accepts(AB, "S", ["b"]), "accepted with only the second part")
    check(not accepts(AB, "S", ["b", "a"]), "ignored the order of the parts")


def alternation_or() -> None:
    """A -> a / b is satisfied by either."""
    check(accepts(A_OR_B, "S", ["a"]), "rejected its first alternative")
    check(accepts(A_OR_B, "S", ["b"]), "rejected its second alternative")
    check(not accepts(A_OR_B, "S", ["c"]), "accepted a non-alternative")
    check(not accepts(A_OR_B, "S", ["a", "b"]), "accepted both at once")


def predict_expands() -> None:
    """Facing a nonterminal, the predictor admits each of its rules."""
    cols = chart(AX, "A", ["y"])
    check(Item("X", ("y",), 0, 0) in cols[0], "the sought rule was not opened")


def scan_consumes() -> None:
    """Scanning advances over a matching terminal, into the next column only."""
    moved = Item("X", ("y",), 1, 0)
    check(moved in chart(AX, "A", ["y"])[1], "did not advance over a match")
    check(moved not in chart(AX, "A", ["z"])[1], "advanced over a mismatch")


def completer_modus_ponens() -> None:
    """Completion discharges a waiting item with a proven one."""
    cols = chart(AX, "A", ["y"])
    conclusion = Item("A", ("X",), 1, 0)
    check(Item("A", ("X",), 0, 0) in cols[0], "the waiting premise is absent")
    check(Item("X", ("y",), 1, 0) in cols[1], "the proven premise is absent")
    check(conclusion in cols[1], "Modus Ponens did not fire")
    check(
        conclusion not in chart(AX, "A", ["z"])[1],
        "the conclusion was drawn without its premise",
    )


def chart_closed() -> None:
    """Each column is a fixed point: no rule can add anything, empty rules too."""
    for grammar, start, tokens in ((ARITH, "Sum", SENTENCE), (EMPTY, "S", [])):
        cols = chart(grammar, start, tokens)
        for i, col in enumerate(cols):
            for it in col:
                sym = nxt(it)
                if sym is None:
                    waiting = [w for w in cols[it.start] if nxt(w) == it.lhs]
                    check(all(adv(w) in col for w in waiting), f"column {i} not closed")
                elif sym in grammar:
                    opened = [Item(sym, p, 0, i) for p in grammar[sym]]
                    check(all(o in col for o in opened), f"column {i} not closed")
    check(accepts(EMPTY, "S", []), "rejected the empty string it derives")


def acceptance() -> None:
    """A theorem exactly when a completed start item spans the input."""
    last = chart(ARITH, "Sum", SENTENCE)[len(SENTENCE)]
    spanning = [i for i in last if i.lhs == "Sum" and i.start == 0 and nxt(i) is None]
    check(spanning, "a valid string left no spanning proof")
    check(accepts(ARITH, "Sum", SENTENCE), "accepts() disagreed (valid)")
    check(not accepts(ARITH, "Sum", ["num", "+"]), "accepted with no spanning proof")


def left_recursion() -> None:
    """A left-recursive rule terminates."""
    check(accepts(LREC, "S", ["a"]), "rejected a")
    check(accepts(LREC, "S", ["a", "a", "a"]), "rejected aaa")
    check(not accepts(LREC, "S", []), "accepted the empty string")
    check(not accepts(LREC, "S", ["a", "b"]), "accepted a non-string")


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


def main(argv: list[str]) -> int:
    """Run one claim's witness.

    Returns:
        0 when it holds, 1 when it does not, 2 for a bad invocation.

    """
    if len(argv) != len(["earley.py", "key"]) or argv[1] not in CLAIMS:
        sys.stderr.write(f"usage: earley.py <{'|'.join(CLAIMS)}>\n")
        return 2
    key = argv[1]
    try:
        CLAIMS[key]()
    except AssertionError as error:
        sys.stderr.write(f"claim {key}: FAIL: {error}\n")
        return 1
    sys.stdout.write(f"claim {key}: OK\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
