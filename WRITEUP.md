# Searching for ways to avoid searching

*Write-up of one Sunday, 29 November 2026: four rounds in this repo, run
alongside Astra's [PeeOnYhtaKuinAnPeeAstra](https://github.com/anttiluode/PeeOnYhtaKuinAnPeeAstra).*

## The idea

SmallSymbolicSolver learned shortcuts (macros) through a search space, but
a plain permutation normalizer still beat it, because the normalizer does
not search at all. That led to a sharper question. Can a machine discover
the thing that makes search unnecessary?

The working picture: most points of a search space are duplicates. Two
states are the same if every continuation does the same thing from both
(Myhill–Nerode). An algorithm is a discovery that these futures collapse
into something small. A lower bound is a proof that they don't.

In this repo the collapse takes one concrete form, a **fold**: a partition
that every move respects, so a smaller machine can stand in for the big one.

## 1 · Rediscovering a normalizer from search

[README](README.md) · [index.html](index.html)

The learner gets swap-words and three local rewrite moves. It is never told
that words move tokens between wires.

1. **Explore.** It merges words whose bounded rewrite searches collide. At 4
   wires this closes into a 24-state machine after 270 expansions.
2. **Fold.** It finds all 28 folds of that machine (the subgroups of S₄).
3. **Describe.** Only some folds can be described without naming wires: a
   parity counter, and one tracker per wire ("a token on a goes to b, on b
   to a, otherwise stays").
4. **Factorize.** It chooses n − 2 trackers plus parity. This is exactly
   sufficient for every n, because the parity bit settles the last two
   tokens.
5. **Transfer.** Compiled at 4 wires, the reader decides **320/320**
   held-out pairs on 6–24 wires with unseen names. Bounded search proves 0
   of the 24-wire equalities and can never say "different".

Two side findings:

- **Learning has a phase transition.** The machine closes only above a
  search cap of 15, 75 and 400 expansions at 4, 5 and 6 wires; below that,
  exploration explodes. That is why the learner trains small and transfers a
  description rather than a table.
- **Some folds have no wire-free description.** At 5 wires it finds six
  6-block folds, the S₅ → S₆ exotic action, and leaves them behind.

## 2 · How deep must interaction rules go?

[ROUND1.md](ROUND1.md)

Astra's reader learned "the first press changes the second" rules. It was
perfect with one movable switch and failed with two. On those switch
boards, the learner closes each board's machine by observation and measures
its lower central series.

| board | interaction depth |
|---|---|
| one movable switch | 2 |
| two movable switches | 3: `[[X0, F{0,1}], X1] = F{}`, exactly Astra's A, B, Q |
| three movable, triple gates | 4 |
| switches flip each other both ways | never |

The image: each switch flip takes a **derivative** of every lamp gate that
reads it. x₀x₁ becomes x₁ after one flip, becomes 1 after the second, and
then stops changing. A gate with k conditions needs depth k + 1.

The learner fitted the rule `[F_S, X_i] = F_{S∖i}` on 3 switches and
applied it recursively. The resulting reader is exact (200/200 in every
cell) up to 8 switches and 64 presses. A pairwise-only version fails exactly
when two flips precede a gate, at every size.

## 3 · When can a subsequence reader close?

[ROUND2.md](ROUND2.md)

Astra's frozen reader keeps a correction for each stored subsequence and
XORs it in whenever that subsequence occurs an odd number of times. Over F₂
this is exact algebra. Write each press as `1 + a_g`; multiplying a word out
gives one term per subsequence. So the reader closes with terms of length
≤ m exactly when every product of m + 1 of the `a_g` reads as zero. The
learner computes those spans directly.

- **Lamp stream:** term length 2 with one switch and 3 with two, which is
  what Astra found by experiment.
- **Boards where switches move each other both ways:** the spans never die
  out, so no finite subsequence reader exists.
- **Encoding matters (Astra's correction, confirmed here).** Reading the
  output bits directly needs length 3 on the two-switch board. Asking "did
  it end in exactly this state?" needs 5. The information is the same; the
  work to produce the answer is not.

For the boards where subsequence readers can never close, a reader of a
different shape works. One observation per button tells the learner whether
the button moves the switches by an **affine map** and flips the lamp by a
**polynomial**. If every button fits, the reader composes buttons by
substitution. It was exact at 8, 64 and 256 presses up to 8 switches, with
165 bits of state against a 512-bit stream.

## 4 · The wall

[ROUND3.md](ROUND3.md)

One board fit neither shape: a switch move that reads the lamp. The learner
reused the fold machinery, this time on the board's configurations rather
than on a learned machine.

- **Board B (switches move each other):** keeps exactly one fold,
  *forget the lamp*. That is the fold the affine reader uses.
- **Board C (adds the lamp-reading move):** no fold at all, and the learner
  finds a 3-cycle. By Jordan's theorem the board then contains every even
  permutation of its configurations, about 2²⁹⁵ programs at 5 switches.

For **any** exact reader on board C, it follows that:

- telling programs apart needs N − 2 of the N configurations as probes;
- any normal form needs at least log₂(N!/2) bits.

| two-switch board | identify, given the family | test membership | identify, any reversible map |
|---|---|---|---|
| minimum probes | **4** (exhaustive here; Astra Exp 5) | **6** (Astra Exp 6) | **7** of 8 (exhaustive here) |

With one probe fewer, single programs fool each reader. On B it is one
press of the two-switch gate. On C it is a five-press conjugated
lamp-reading move. Where a fold survives, equal reader states decide program
equality (100/100 at 4, 6 and 8 switches).

## The map

| regime | what survives | reader that closes | equality of programs |
|---|---|---|---|
| lamp gates, one-way switch moves | nilpotent; derivatives run out | Astra's subsequence reader (exact length known), or substitution | fast |
| switches move each other; the day-one swap world | a fold, but no finite expansion | tracker / affine substitution | fast (normal form) |
| a switch reads the lamp | nothing folds | none smaller than the truth table | needs the whole table |

Following a single input through a program is cheap everywhere; it is just
simulation. What changes between regimes is the cost of knowing what the
**whole** program does.

The general version of the third row is equivalence of reversible circuits.
As far as I know, that problem is coNP-complete, which would make "does a
fold survive?" a toy-scale view of the P-versus-NP edge.

## Ledger

- **Learned or measured:**
  - the swap-world machine and its folds, the tracker rule and the
    n − 2 + parity factorization;
  - the interaction depths and the fitted commutator rule;
  - the exact subsequence term lengths;
  - per-button affine and polynomial shapes;
  - the board folds and 3-cycles;
  - exhaustive probe minima and fooling programs at 2 switches.
- **Supplied:**
  - the rewrite moves and the board families;
  - full press-and-watch observation, which is exponential in the number of
    switches;
  - the reader shapes (counter, tracker, five commutator templates, affine +
    polynomial) and composition by substitution.
- **Classical, not new:**
  - Todd–Coxeter-style closure, Moore minimization, congruence lattices
    (Hartmanis–Stearns), commutator collection, Jordan's theorem.
  - What this day adds is chaining them into a learner, and measuring on
    concrete boards where each reader shape starts and stops working.
- **Not shown:**
  - anything about P vs NP itself, which is asymptotic and worst-case;
  - the coNP-completeness above is cited from memory.
- **Run everything** (standard library, about 6 minutes in total):
  `python run.py`, `python audit.py`, `python round1.py`, `python round2.py`,
  `python round3.py`.
