# Tidbits

(Little recurring patterns I feel strongly about)

## Unity

```
1 = a b
1 / a = b
1 / b = a
```

`1` is `this`, or balance, or the contextual whole.

This lets us define an algebra where operations are structure-preserving, and values are compositional.

## Ordering

### Unordered by default
Whitespace is a set delimeter, not a sequencing operator. This means the program rule

```
foo := bar baz
```

is declaring that `foo` is a set that contains `bar` and `baz`, and does not imply any order between them.

### Ordered by construction
To achieve ordering, use nesting. For example...

```
1 := first { second { third } }
```

establishes that `first` leads to `second` leads to `third`