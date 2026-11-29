# Round 1 · How deep must the interaction rules go?

Astra's [Experiment 2](https://github.com/anttiluode/PeeOnYhtaKuinAnPeeAstra/blob/dca0612366237415dca381ef6b297e6fa6daeb1e/ORDER.md)
taught a reader pairwise "the first press changes the second" effects. It
was perfect with one movable switch. With two movable switches it failed,
and every failure had both flips before the two-switch lamp gate.

This round asks the board itself how deep such rules must go. The answer is
a number the learned machine already contains.

## Method

- **Closing the machine.** The learner presses buttons on a black-box board
  and watches what every configuration turns into: the same information as
  Astra's full streams. It closes the machine of all reachable behaviours.
- **Measuring depth.** It computes the lower central series: commutators
  [a,b], then [[a,b],c], and so on, until they vanish. The step at which they
  vanish (the *class*) is the deepest nested interaction that still changes
  anything. A reader that expands interactions to that depth is complete. If
  the series stalls at a nontrivial group, no finite depth exists.
- **Fitting the rule.** It fits one rule for [lamp gate, switch flip] in a
  language that names no particular switch.
- **Compiling the reader.** It compiles a reader that pushes every switch
  flip to the end of the program, using the fitted rule recursively.

## The board's answers

| world | machine states | series sizes | interaction depth |
|---|---|---|---|
| A1 one movable switch (Astra 2a) | 32 | 32 → 4 → 1 | **2** (pairwise suffices) |
| A2 two movable switches (Astra 2b) | 64 | 64 → 8 → 2 → 1 | **3** |
| A3 three movable, gates on pairs | 1024 | 1024 → 16 → 2 → 1 | 3 |
| A4 three movable, gates on triples | 2048 | 2048 → 128 → 16 → 2 → 1 | 4 |
| B1 + one switch that flips another | 128 | 128 → 16 → 4 → 2 → 1 | 4 |
| B2 + switches flipping each other both ways | 384 | 384 → 96 → 96 → … | **never closes** |
| C + a switch move that reads the lamp | 40320 | 40320 → 20160 → 20160 → … | **never closes** (all of S₈) |

The deepest nontrivial interaction in A2, found by enumeration, is
`[[X0, F{0,1}], X1] = F{}`. Read it as: flip a switch, press the two-switch
gate, flip the other switch. The leftover is an unconditional lamp flip.
That is exactly Astra's failing pattern: A, B, Q lights the lamp, and no
single or pair of presses explains it.

**Fitted rule** (unique within the hypotheses, identical on A2, A3, A4):
`[F_S, X_i] = F_(S without i)` if i is in S, otherwise nothing. Same-kind
presses always commute.

## The image

A switch flip takes a **derivative** of every lamp gate that reads that
switch. `x0·x1` becomes `x1` after one flip. It becomes `1` after the
second. Then nothing changes any more.

A gate with k conditions survives k derivatives, so the interaction depth is
(conditions + 1). Astra's pairwise reader stopped after one derivative.

## Reader built from the rule

The reader fits the rule on the 3-switch board, then runs it recursively on
boards up to 8 switches (512-bit streams). There are 200 random programs per
cell. A program counts as correct only if every configuration's outcome
matches.

| switches | gate degree | presses | collected reader | pairwise reader | pairwise errors with 2+ flips before the gate |
|---|---|---|---|---|---|
| 2 | 2 | 8 | 200 | 182 | 18 / 18 |
| 3 | 3 | 64 | 200 | 35 | 165 / 165 |
| 4 | 3 | 64 | 200 | 10 | 190 / 190 |
| 6 | 2 | 64 | 200 | 100 | 100 / 100 |
| 8 | 2 | 8 | 200 | 195 | 5 / 5 |
| 8 | 3 | 64 | 200 | 46 | 154 / 154 |

(Full grid in `results/round1.json`; every cell has the collected reader at
200/200 and every pairwise error with two or more flips before its gate.)

The reader's state is the switch flips plus one bit per gate monomial: 45
bits at 8 switches with pair gates, against a 512-bit stream.

## Where the expansion runs out

- **B1** (one switch flips another, one way). The board is still nilpotent.
  Interactions just go one level deeper.
- **B2** (switches flip each other both ways). The commutators never vanish:
  no finite pairwise, three-way or k-way rule set is complete. But the
  machine has only 384 states. A small description should still exist: an
  affine map on the switches plus a lamp polynomial, which affine maps carry
  to polynomials of the same degree. That is the same situation as the swap
  world: not nilpotent, yet a cheap reader exists. It needs a different shape
  of reader, a tracker of the switch map rather than an expansion.
- **C** (a switch move reads the lamp). The machine is all 40320 permutations
  of the 8 configurations. Nothing smaller than the configurations
  themselves describes it.

So there are three regimes:

1. **Expansion readers close.** Astra's line. Depth = gate conditions + 1.
2. **Expansion never closes, a small tracker exists.** The swap world and B2.
3. **Neither.** The truth table is the smallest description.

## Ledger

- **Supplied:** the board families, the press-and-watch observation (full
  behaviour, exponential in switch count, as Gemini noted), and five
  candidate rule shapes.
- **Learned:** the machine, its interaction depth, the deepest interaction
  witnesses, and the unique rule.
- The collected reader is a recursive use of that rule. It is a known
  normal-form construction (commutator collection), not new mathematics.
  What is new here is getting the depth and the rule from the board instead
  of from errors.
- Run: `python round1.py` (about 30 s, standard library).
