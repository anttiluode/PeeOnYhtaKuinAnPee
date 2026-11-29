# Round 2 · When can a subsequence reader close, and what reads the rest?

Astra's [rounds 3–4](https://github.com/anttiluode/PeeOnYhtaKuinAnPeeAstra/blob/main/RESIDUALS.md)
learned the missing three-press term from failures and froze a reader that
XORs a stored correction for every stored subsequence occurring an odd
number of times. On the two-switch board it reached 64/64 up to 64 presses.

## Part A · An exact test for that reader

Over F₂ the subsequence reader is exact algebra. Write each press as
`1 + a_g`. A word `g1 … gk` is the product of the `(1 + a_gi)`, which
expands into one term per subsequence. A term of length m is a product of
m of the `a_g`. So:

> The reader closes with terms of length ≤ m exactly when every product of
> m+1 of the `a_g`, read through the observation, is zero.

The learner computes the span of those products on each board's
configuration space, length by length. When the span hits zero, the reader
can close. When the span stops shrinking while still nonzero, no finite set
of subsequence terms is ever complete.

| board | lamp stream | all output bits | one-hot endpoint ("did it end in state c?") |
|---|---|---|---|
| A1 one movable switch | **2** | 2 | 3 |
| A2 two movable switches | **3** | 3 | 5 |
| A3 three movable, pair gates | 3 | 3 | 6 |
| A4 three movable, triple gates | 4 | 4 | 7 |
| B1 + one switch moves another | 4 | – | 7 |
| B2 + switches move each other both ways | **never** | – | never |
| C + a switch move reads the lamp | never | – | never |
| D three switches, all conditional moves | never | – | never |

The lamp-stream column is exactly what Astra found by experiment: pairs
suffice with one switch, and triples are needed and sufficient with two.

**Correction (from Astra's code comparison, confirmed here).** The
one-hot column asks "did the machine end in this exact configuration?",
which mixes the bits and needs longer terms. Reading the output bits
directly, the switch bits need length 1 and all bits together need only
the lamp's length (checked for A1–A4). Both encodings carry the same
information, yet the expansion needed to produce them differs: the
question asked of the machine changes the work, not just the machine.
("–" means not computed.)

On B2, C and D the products never die out (span size 22, 49 and 103
forever). Astra's reader would keep finding new corrections at every length.

## Part B · A reader of a different shape

For each button, the learner makes one press-and-watch observation of every
configuration and asks two things:

- Does the button move the switches by an **affine map**?
- Does it flip the lamp by a **polynomial** of the switches it sees? (This is
  read off the observation by Möbius transform.)

If every button fits, the reader composes them by substitution. It keeps the
affine map the switches have undergone so far, and the lamp polynomial
written in the original switch coordinates.

| switches | board | buttons | exact at 8 / 64 / 256 presses | reader state bits | stream bits |
|---|---|---|---|---|---|
| 3 | lamp gates only | 10 | 50 / 50 / 50 | 20 | 16 |
| 3 | all conditional moves, triple gates | 17 | 50 / 50 / 50 | 20 | 16 |
| 6 | + switches moving each other | 34 | 50 / 50 / 50 | 84 | 128 |
| 8 | lamp gates only | 45 | 50 / 50 / 50 | 165 | 512 |
| 8 | all conditional moves, triple gates | 157 | 50 / 50 / 50 | 165 | 512 |

(Every cell in `results/round2.json` is 50/50.)

At 3 switches this includes board D, where Part A shows no finite subsequence
reader exists. The affine reader handles it anyway, at every size tried.

On board C the shape test fails for exactly one button, and names the
reason: `T0,L>1: switch move depends on the lamp`. That is regime 3, where
neither reader shape applies.

## What the two rounds say together

- **Lamp gates and one-way moves.** The subsequence reader (Astra) closes;
  Part A gives its exact term length. The substitution reader also works.
- **Switches moving each other both ways.** No subsequence reader ever
  closes. The substitution reader works, with state about n² + n + gate
  monomials.
- **A switch move reads the lamp.** Neither reader applies. This round has
  nothing smaller than the truth table.

The two rows that separate the readers line up with the day-one result.
There, the swap world needed order all the way down (no finite expansion),
yet the wire tracker was tiny. The board version of the tracker is the
affine map.

## Ledger

- **Supplied:** the board families, full press-and-watch observation (which
  is exponential in switch count), the affine + polynomial shape, and
  substitution as the way to compose buttons.
- **Learned per button:** whether the shape fits, the affine map, and the
  lamp polynomial.
- **Part A:** an exact computation on boards of up to 3 switches. It is not
  run at 8 switches, where the configuration space is too large for this
  method.
- **Part B, "switches moving each other":** uses n randomly chosen ordered
  pairs. Whether that particular board is nilpotent was not checked. The
  "all conditional moves" boards certainly are not.
- Run: `python round2.py` (about 3 s, standard library).
