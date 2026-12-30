# Earley Parsing as Deductive Unfolding

*Every claim about the algorithm below is checked by [a small Earley recognizer](https://github.com/mikemol/mikemol.github.io/blob/main/posts/univalent-earley/checks/earley.py) kept beside this post — an unverified sentence does not ship.*

## Parsing as Deductive Unfolding

Parsing a string against a grammar is not a search but a deductive unfolding — the mechanical revelation of whether the string follows from the grammar's rules [@thesis], and the Earley chart is the tableau of that deduction: one column of proven items for each position in the input [@chart-tableau].

## The Grammar as Axiomatic Seed

A grammar is the axiomatic seed — a finite set of rules from which an unbounded language of valid strings unfolds [@seed]; concatenation is logical conjunction, a composite rule that holds only when every one of its parts does [@concat-and], while alternation is logical disjunction, a rule offering a choice that any one of its alternatives satisfies [@alt-or].

## The Three Inference Rules

Prediction opens a sub-goal — to seek a nonterminal is to admit every one of its rules as something that might be proven here [@predict]; scanning discharges a terminal against the evidence, consuming an input symbol that matches what a rule awaits [@scan]; and completion is Modus Ponens, a fully proven [sub-goal](@predict) advancing every goal that was waiting upon it [@complete] (grounded above in [@predict]).

## Fixed Point, Acceptance, and Left Recursion

Each column is driven to a fixed point, deducing new items until no rule can add another [@closure], and the string is a [theorem](@thesis) of the grammar exactly when the final column holds a [completed](@complete) start rule spanning the whole input [@accept] (grounded above in [@thesis], [@complete]); and so because the deduction is a [fixed point](@closure) and never a [backtracking search](@thesis), even a left-recursive rule terminates [@left-rec] (grounded above in [@thesis], [@closure]).
