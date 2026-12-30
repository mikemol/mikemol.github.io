---
title: "Earley Parsing as Deductive Unfolding"
date: 2026-06-26
categories:
  - parsing
  - logic
---
# Earley Parsing as Deductive Unfolding

*Every claim about the algorithm below is checked by [a small Earley recognizer](https://github.com/mikemol/mikemol.github.io/blob/main/posts/univalent-earley/checks/earley.py) kept beside this post — an unverified sentence does not ship.*

## Parsing as Deductive Unfolding

<a id="thesis"></a>parsing a string against a grammar is not a search but a deductive unfolding — the mechanical revelation of whether the string follows from the grammar's rules, and <a id="chart-tableau"></a>the Earley chart is the tableau of that deduction: one column of proven items for each position in the input.

## The Grammar as Axiomatic Seed

<a id="seed"></a>a grammar is the axiomatic seed — a finite set of rules from which an unbounded language of valid strings unfolds; <a id="concat-and"></a>concatenation is logical conjunction, a composite rule that holds only when every one of its parts does, while <a id="alt-or"></a>alternation is logical disjunction, a rule offering a choice that any one of its alternatives satisfies.

## The Three Inference Rules

<a id="predict"></a>prediction opens a sub-goal — to seek a nonterminal is to admit every one of its rules as something that might be proven here; <a id="scan"></a>scanning discharges a terminal against the evidence, consuming an input symbol that matches what a rule awaits; and <a id="complete"></a>completion is Modus Ponens, a fully proven [sub-goal](#predict) advancing every goal that was waiting upon it (grounded above in [predict](#predict)).

## Fixed Point, Acceptance, and Left Recursion

<a id="closure"></a>each column is driven to a fixed point, deducing new items until no rule can add another, and <a id="accept"></a>the string is a [theorem](#thesis) of the grammar exactly when the final column holds a [completed](#complete) start rule spanning the whole input (grounded above in [thesis](#thesis), [complete](#complete)); and so <a id="left-rec"></a>because the deduction is a [fixed point](#closure) and never a [backtracking search](#thesis), even a left-recursive rule terminates (grounded above in [thesis](#thesis), [closure](#closure)).
