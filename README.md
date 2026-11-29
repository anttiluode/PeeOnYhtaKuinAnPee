# P on yhtä kuin NP?

*"P equals NP?"* — a small machine that searches until it no longer needs to.

Open **[index.html](index.html)** in a browser (works offline; it reads `results/receipt.js`).

**Full write-up of the day: [WRITEUP.md](WRITEUP.md)** — the normalizer rediscovered from search, interaction depth, when subsequence readers close, and the wall.

## The question

SmallSymbolicSolver learned macros: shortcuts through a search space. The
permutation normalizer still beat it, because the normalizer does not search
at all. Can a learner that is given only the local rewrite moves *rediscover*
the normalizer from its own searches?

The idea behind it: most points of a search space are duplicates. Two states
are the same if every continuation does the same thing from both
(Myhill–Nerode). Algorithms are discoveries that futures collapse; lower
bounds are proofs that they don't.

## What the learner does

The learner sees swap-words like `(w0 w2)(w1 w2)(w0 w3)` and three moves:
cancel `s s`, slide `s t → t s'`, slide `s t → t' s` (primes = relabeled).
It is never told that words act on wires.

1. **Explore.** Grow words one symbol at a time. From each new word run the
   bounded rewrite search. If the search walks into a word already seen, the
   two are equal — merge them. Equal states get equal successors (congruence
   closure).
2. **Minimize.** Moore / Myhill–Nerode on "is this the identity?". Here it
   merged nothing extra: the collision search had already found every merge.
3. **Fold.** List every partition of the machine that every move respects.
   Each one is a smaller machine the big one maps onto — a candidate coordinate.
4. **Describe.** Try to state each fold without naming specific wires, in one
   of two shapes: a *uniform counter* (every symbol acts the same) or a
   *tracker* (states are wire names; a swap acts by one rule on "my wire is
   a / is b / is neither").
5. **Compile.** Choose the cheapest set of describable folds that separates
   every state. Run it on words of any size.

## Results

Trained at 4 wires (270 search expansions, 0.04 s):

| | 4 wires | 5 wires |
|---|---|---|
| states found by search | 24 | 120 |
| folds (congruences) | 28 | 154 |
| describable folds | 1 counter + 4 trackers | 1 counter + 5 trackers |
| chosen factorization | 2 trackers + parity (10 states) | 3 trackers + parity (17 states) |

The learned tracker rule: *a token on a goes to b, on b goes to a, otherwise
stays.* The learner also found that the parity bit replaces the last two
trackers, at both sizes, so the reader tracks all but two tokens.

At 5 wires it met six 6-state folds it could not describe. These are the
cosets of the six index-6 subgroups of S₅ (Frobenius groups of order 20),
the action behind the exotic embedding S₅ → S₆. The fold is real, but there
are no wire names for it, so the learner leaves it behind.

**Self-check at 6 wires.** The learner explored the 6-wire world by search
alone (720 states, 259k expansions). The reader compiled at 4 wires gave 720
distinct signatures and misread 0 of 10,800 edges.

**Held-out pairs.** 320 pairs over 6–24 wires with names never seen. Equal
pairs were made by random rewrites and inserted cancelling pairs. Unequal
pairs have opposite parity or the same parity.

| wires | kind | cases | reader correct | search 96 proved | search 1000 proved |
|---|---|---|---|---|---|
| 6 | equal | 40 | 40 | 4 | 31 |
| 6 | unequal (both kinds) | 40 | 40 | – | – |
| 10 | equal | 40 | 40 | 0 | 14 |
| 10 | unequal | 40 | 40 | – | – |
| 16 | equal | 40 | 40 | 0 | 1 |
| 16 | unequal | 40 | 40 | – | – |
| 24 | equal | 40 | 40 | 0 | 0 |
| 24 | unequal | 40 | 40 | – | – |

Search can only prove equality; it never says "different". At 24 wires the
reader used 179k tracker steps for the 40 equal cases. The 1000-expansion
search built 6.5M candidate words and proved none.

## A phase transition in learning

The machine closes only when the local search can prove each one-step
equality. Below that point nothing collides, every word becomes a new state,
and exploration explodes to its cap:

| wires | smallest cap that closes |
|---|---|
| 4 | 15 |
| 5 | 75 |
| 6 | 400 |

Learning the full quotient by search gets expensive quickly (n! states, plus
longer proofs). That is why the learner learns small and transfers a
*description* rather than a table.

## Ledger

**Learned from search:** the quotient machines, all folds, which folds are
describable, the factorization (n−2 trackers + parity), and the tracker rule
table.

**Supplied or limited:**
- The rewrite moves are supplied.
- The two description shapes are supplied. The learner chooses between them
  and fits the rule, but did not invent the shape language.
- "Track all but two" is extrapolated from 4 and 5 wires by the learner, but
  it is a theorem for every n ≥ 2 (pointed out by Gemini): once n−2 tokens
  are placed, two slots remain, the two ways to fill them differ by one swap,
  and parity picks one.
- This world's word problem is in P and the answer was known in advance. The
  result shows a normalizer can be recovered from search; it says nothing
  about NP-hard worlds.
- The method is finite-state only. In the free group, where reduction is easy
  but no finite machine exists, exploration never closes (1001 states at the
  cap), and the learner reports that.

## Run

Python 3.10+, standard library only.

```
python run.py      # ~5 min; writes results/receipt.json and receipt.js
python audit.py    # independent check with ground-truth permutations
```

`audit.py` is the only code that knows what a swap means. It confirms:
- the learned machines are exactly S₄ and S₅;
- the fold counts match their subgroup counts (30 − 2, 156 − 2);
- every tracker and parity fold reads what it claims;
- every eval label, recomputed.

## Rounds

- [Round 1 · How deep must the interaction rules go?](ROUND1.md) — the board's own machine gives the depth Astra's reader needs, and where no depth exists.
- [Round 2 · When can a subsequence reader close?](ROUND2.md) — exact term length for Astra's reader (2 and 3, matching its experiments); an affine-substitution reader for the boards where no subsequence reader ever closes.
- [Round 3 · Is the lamp-reading board a wall?](ROUND3.md) — it keeps no fold of its configurations and contains a 3-cycle, so it holds all even permutations: any exact reader needs the truth table (N−2 probes; 7 of 8 checked exhaustively, against 4 for the foldable board).

## Next

Use the same loop on the F₂ matrix-multiplication flip graph from
SmallSymbolicSolver's Experiment 3. Folds that every flip respects would be
invariants of the search there. The symmetry group of the multiplication
tensor is the first fold to look for: a canonical hash under it would stop
the walk from revisiting equivalent schemes.
