"""Round 2: when can a subsequence reader close, and what reads the boards
where it cannot?

Part A. Astra's frozen reader predicts a word by XOR-ing a stored correction
for every stored subsequence that occurs an odd number of times. Over F2
this is exact algebra: writing each press as 1 + a_g, a word g1...gk is the
product of (1 + a_gi), which expands into one term per subsequence. A term
of length m is a product of m of the a_g. So the reader closes with terms of
length at most m exactly when every product of m+1 of the a_g acts as zero
on the board (the powers of the augmentation ideal die out). We compute the
spans S_m of those products directly. If S_m reaches 0, m-1 is the longest
term ever needed; if the span stops shrinking while nonzero, no finite term
set is complete.

Part B. A reader of a different shape: learn, from one observation per
button, whether the button moves switches by an affine map and flips the
lamp by a polynomial of the switches it sees. If every button has that
shape, compose them by substitution: keep the affine map the switches have
undergone and the lamp polynomial in the original coordinates.
"""

import json
import os
import random
import time
from itertools import combinations

from board import Board

OUT = "results"


# ------------------------------------------------------------ part A

def span_add(basis, v):
    """basis: dict pivot -> vector (ints). Returns True if v was new."""
    while v:
        p = v.bit_length() - 1
        if p in basis:
            v ^= basis[p]
        else:
            basis[p] = v
            return True
    return False


def op_from_perm(perm):
    """a_g = P_g + I as a list of column bitmasks."""
    return [(1 << perm[c]) ^ (1 << c) for c in range(len(perm))]


def op_mul(s, a):
    """(s . a)(e_c) = s(a(e_c)): apply a, then s."""
    out = []
    for col in a:
        v = 0
        x = col
        while x:
            low = x & -x
            v ^= s[low.bit_length() - 1]
            x ^= low
        out.append(v)
    return out


def pack(op, N):
    v = 0
    for i, col in enumerate(op):
        v |= col << (i * N)
    return v


def unpack(v, N):
    mask = (1 << N) - 1
    return [(v >> (i * N)) & mask for i in range(N)]


def lamp_view(v, N, n):
    """Astra's stream: for each address, started with the lamp off, does the
    lamp end on? A linear read-out of the operator."""
    cols = unpack(v, N)
    L = 1 << n
    lampmask = 0
    for c in range(N):
        if c & L:
            lampmask |= 1 << c
    out = 0
    for a in range(L):
        out |= (bin(cols[a] & lampmask).count("1") & 1) << a
    return out


def augmentation_chain(perms, n, max_m=40):
    """Returns span dims of products of m augmentations, the longest term
    the full behaviour needs, and the longest term the lamp stream needs."""
    N = len(perms[0])
    gens = [op_from_perm(p) for p in perms]
    basis = {}
    for g in gens:
        span_add(basis, pack(g, N))
    dims = [len(basis)]
    prev = basis
    lamp_last = 1 if any(lamp_view(v, N, n) for v in basis.values()) else 0
    for m in range(2, max_m + 1):
        nxt = {}
        for v in prev.values():
            s = unpack(v, N)
            for g in gens:
                span_add(nxt, pack(op_mul(s, g), N))
        dims.append(len(nxt))
        if any(lamp_view(v, N, n) for v in nxt.values()):
            lamp_last = m
        if not nxt:
            return dims, m - 1, lamp_last
        if len(nxt) == len(prev):
            same = all(not _reduce(prev, v) for v in nxt.values())
            if same:
                return dims, None, None if lamp_last == m else lamp_last
        prev = nxt
    return dims, None, None


def _reduce(basis, v):
    while v:
        p = v.bit_length() - 1
        if p in basis:
            v ^= basis[p]
        else:
            return v
    return 0


# ------------------------------------------------------------ part B

def anf(table, n):
    """Moebius transform: truth table over n bits -> set of monomials."""
    f = list(table)
    for i in range(n):
        for x in range(1 << n):
            if x >> i & 1:
                f[x] ^= f[x ^ (1 << i)]
    return {frozenset(j for j in range(n) if x >> j & 1) for x in range(1 << n) if f[x]}


def learn_button(perm, n):
    """Return (A rows, b, lamp monomials) or a reason the shape fails."""
    L = 1 << n
    mask = L - 1
    for c in range(1 << (n + 1)):
        if (perm[c] & mask) != (perm[c ^ L] & mask):
            return None, "switch move depends on the lamp"
        if ((perm[c] ^ perm[c ^ L]) & L) == 0:
            return None, "lamp is not flipped by a pure condition"
    b = perm[0] & mask
    cols = [(perm[1 << j] & mask) ^ b for j in range(n)]
    for a in range(L):
        y = b
        for j in range(n):
            if a >> j & 1:
                y ^= cols[j]
        if (perm[a] & mask) != y:
            return None, "switch move is not affine"
    flip = [((perm[a] ^ a) >> n) & 1 for a in range(L)]
    return (cols, b, anf(flip, n)), None


def mono_mul(p, q):
    """Product of two monomial sets over F2 with x^2 = x."""
    out = set()
    for s in p:
        for t in q:
            out ^= {s | t}
    return out


class AffineReader:
    def __init__(self, n, learned):
        self.n = n
        self.learned = learned
        self.ops = 0

    def run(self, program):
        n = self.n
        # current switch j = linear form rows[j] (bitmask over original) + const[j]
        rows = [1 << j for j in range(n)]
        const = [0] * n
        P = set()
        for name in program:
            cols, b, mon = self.learned[name]
            # lamp flip evaluated at current switches, rewritten in originals
            for S in mon:
                term = {frozenset()}
                for j in S:
                    lin = {frozenset([k]) for k in range(n) if rows[j] >> k & 1}
                    if const[j]:
                        lin ^= {frozenset()}
                    term = mono_mul(term, lin)
                    self.ops += 1
                P ^= term
            # new switch i = sum_j cols[j]_i * current j + b_i
            new_rows = [0] * n
            new_const = [(b >> i) & 1 for i in range(n)]
            for j in range(n):
                cj = cols[j]
                for i in range(n):
                    if cj >> i & 1:
                        new_rows[i] ^= rows[j]
                        new_const[i] ^= const[j]
            rows, const = new_rows, new_const
            self.ops += n
        return rows, const, P

    def predict(self, program, size):
        rows, const, P = self.run(program)
        n = self.n
        out = []
        for c in range(size):
            a = c & ((1 << n) - 1)
            lamp = (c >> n) & 1
            for T in P:
                if all(a >> j & 1 for j in T):
                    lamp ^= 1
            y = 0
            for i in range(n):
                bit = bin(rows[i] & a).count("1") & 1
                y |= (bit ^ const[i]) << i
            out.append(y | (lamp << n))
        return tuple(out)


def boards_for_part_b(n, rng):
    pairs = [(j, i) for j in range(n) for i in range(n) if i != j]
    rng.shuffle(pairs)
    return [
        ("lamp gates only (Astra's family)", Board(n, list(range(n)), 2)),
        ("+ switches moving each other", Board(n, list(range(n)), 2, cnots=pairs[: max(2, n)])),
        ("+ all conditional moves, triple gates", Board(n, list(range(n)), min(3, n), cnots=pairs)),
    ]


def main():
    rng = random.Random(2911)
    os.makedirs(OUT, exist_ok=True)
    R = {"part_a": [], "part_b": []}

    from round1 import worlds
    print("part A: longest subsequence term a reader can ever need")
    extra = Board(3, [0, 1, 2], 3, cnots=[(j, i) for j in range(3) for i in range(3) if i != j],
                  name="D: three switches, all conditional moves, triple gates")
    for board in worlds() + [extra]:
        t0 = time.process_time()
        dims, m, lamp_m = augmentation_chain(list(board.buttons.values()), board.n)
        row = {"name": board.name, "span_dims": dims, "longest_term_full": m,
               "longest_term_lamp_stream": lamp_m,
               "cpu_s": round(time.process_time() - t0, 3)}
        R["part_a"].append(row)
        print(f"  {board.name:48s} full {m}  lamp stream {lamp_m}  dims {dims[:9]}")

    print("part B: affine-substitution reader")
    for n in (3, 4, 6, 8):
        for label, board in boards_for_part_b(n, rng):
            learned, fails = {}, {}
            for name, perm in board.buttons.items():
                shape, why = learn_button(perm, n)
                if shape is None:
                    fails[name] = why
                else:
                    learned[name] = shape
            row = {"switches": n, "board": label, "buttons": len(board.buttons),
                   "shape_fits": not fails, "stream_bits": board.size,
                   "reader_state_bits": n * n + n + sum(1 for d in range(min(3, n) + 1)
                                                        for _ in combinations(range(n), d))}
            if fails:
                row["failures"] = dict(list(fails.items())[:3])
            else:
                reader = AffineReader(n, learned)
                names = list(board.buttons)
                for length in (8, 64, 256):
                    ok = 0
                    for _ in range(50):
                        prog = [rng.choice(names) for _ in range(length)]
                        ok += reader.predict(prog, board.size) == board.run(prog)
                    row[f"exact_{length}"] = f"{ok}/50"
            R["part_b"].append(row)
            print("  ", row)

    # regime 3: the lamp-reading switch move
    from round1 import worlds as w1
    c = [b for b in w1() if b.name.startswith("C")][0]
    why = {k: learn_button(v, c.n)[1] for k, v in c.buttons.items() if learn_button(v, c.n)[1]}
    R["part_b_lamp_reading"] = why
    print("  lamp-reading board:", why)

    with open(os.path.join(OUT, "round2.json"), "w") as f:
        json.dump(R, f, indent=1)
    print("wrote results/round2.json")


if __name__ == "__main__":
    main()
