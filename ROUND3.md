# Round 3 · Is the lamp-reading board a wall?

Round 2 ended with one board no reader shape fit: a switch move that reads
the lamp. Either that board needs a cleverer shape, or no small exact reader
exists for it at all. This round settles it for **every** exact reader.

## Method: folds of the configurations

Day one found folds of a learned machine. The same closure finds folds of a
board's *configurations*: partitions of configurations that every button
respects. A fold means a smaller machine can do part of the reading.

If no fold exists (the board is *primitive*) and the board can make a
3-cycle (three configurations rotated, everything else fixed), Jordan's
theorem says its programs include every even permutation of the
configurations. The learner looks for both: folds by closure, and a 3-cycle
by sampling random programs and raising them to a power.

## Results

| switches | configs | board B (switches move each other) | board C (+ a switch reads the lamp) |
|---|---|---|---|
| 2 | 8 | one fold: forget the lamp | no fold · 3-cycle found · **all** permutations |
| 3 | 16 | one fold | no fold · 3-cycle · all **even** permutations |
| 4 | 32 | one fold | no fold · 3-cycle · all even permutations |
| 5 | 64 | one fold | no fold · 3-cycle · all even permutations |

On board B the fold is exactly what the Round 2 reader used: track the
switches, carry the lamp as a polynomial. On board C nothing can be folded
away, and the program set is everything: about 2^295 programs at 5 switches.

### Consequences for any exact reader on board C

These follow by counting; they don't depend on my reader shapes.

- **Probes.** To tell every program apart from input–output observations, a
  reader must observe N − 2 of the N configurations. Two images can always
  be swapped by an even permutation that agrees on everything else. That is
  the truth table, up to two entries.
- **Normal forms.** A canonical description needs at least log₂(N!/2)
  bits: 43 at 3 switches, 117 at 4, 295 at 5. Board B's normal form needs
  n² + n + (number of lamp monomials) bits: 19, 31 and 46.

### Exhaustive check at 2 switches

| board | programs | minimum probes | one probe fewer is fooled by |
|---|---|---|---|
| B | 384 | **4** | `F{0,1}` (one press) |
| C | 40320 | **7** of 8 | `C0>1 C1>0 T0,L>1 C1>0 C0>1` |

The 4 is Astra's Experiment 5 number for this board, now shown to be the
minimum. The fooling program on C is a conjugated lamp-reading move. It
leaves the chosen six inputs where they were and swaps the remaining two.
This is the same kind of program as Astra's three-press fooler.

### Regime 2's normal form decides equality

At 4, 6 and 8 switches I ran 100 program pairs per size (40 presses each).
Half were made equal by inserting a block followed by its mirror image,
half were shuffles. Equal reader state matched true equality in **100/100**
at every size.

## Where this lands

- **Regimes 1–2.** A fold survives. The learner finds a small normal form,
  so deciding whether two programs are equal is fast.
- **Regime 3.** No fold survives. The programs are all even permutations of
  2ⁿ⁺¹ configurations. Any exact identification needs the truth table.
- **Equivalence in general.** As far as I know, deciding whether two
  general reversible circuits are equivalent is coNP-complete. If that is
  right, the line between "a fold survives" and "nothing folds" on these
  boards is the P-versus-NP frontier at toy scale.

Following a single input through a program stays cheap in every regime:
that is just simulation, n + 1 bits per input. The wall is about knowing
what the **whole** program does.

## Ledger

- **Learned or measured by the code:** transitivity, every fold, the
  3-cycles, the exhaustive probe minima and fooling programs at 2 switches,
  and the normal-form equality check.
- **Used as theorems, not proved here:** Jordan's theorem, the N − 2 probe
  bound, and the counting bound.
- **Cited from memory, not checked in this run:** the coNP-completeness of
  reversible-circuit equivalence.
- **Boards:** board C adds one lamp-reading move (switch 1 flips if switch 0
  and the lamp are on) to board B. I did not search for the smallest such
  addition.
- Run: `python round3.py` (under 1 s, standard library).
