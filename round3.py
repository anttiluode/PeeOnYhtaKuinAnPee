"""Round 3: is the lamp-reading board a wall, or only my reader's limit?

Day one found folds of a learned machine. Here the same closure finds folds
of a board's configurations: a partition of configurations that every
button respects (a block system). If a board keeps a fold, a smaller
machine reads it. Regimes 1-2 keep "forget the lamp".

Jordan's theorem: a group acting primitively (no fold at all) that contains
a 3-cycle contains every even permutation. If the learner finds both, the
board's programs include all even permutations of its configurations, and
then, for ANY exact reader:
  * telling every program apart from probes needs at least N-2 of the N
    inputs: the truth table,
  * any normal form needs at least log2(N!/2) bits.
"""

import json
import math
import os
import random
from collections import deque
from itertools import combinations

from board import Board, compose
from round2 import AffineReader, learn_button

OUT = "results"


def board_c(n):
    pairs = [(j, i) for j in range(n) for i in range(n) if i != j]
    b = Board(n, list(range(n)), 2, cnots=pairs, toffolis=[(0, 1)] if n >= 2 else [],
              name=f"C{n}: + switch 1 flips if switch 0 and lamp")
    return b


def board_b(n):
    pairs = [(j, i) for j in range(n) for i in range(n) if i != j]
    return Board(n, list(range(n)), 2, cnots=pairs, name=f"B{n}: switches move each other")


# ------------------------------------------------------------ folds of configurations

def orbit(gens, start=0):
    seen = {start}
    q = deque([start])
    while q:
        x = q.popleft()
        for g in gens:
            y = g[x]
            if y not in seen:
                seen.add(y)
                q.append(y)
    return seen


def finest_fold(gens, N, a, b):
    """Smallest block system in which a and b share a block."""
    p = list(range(N))

    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    work = [(a, b)]
    while work:
        x, y = work.pop()
        x, y = find(x), find(y)
        if x == y:
            continue
        p[y] = x
        for g in gens:
            work.append((g[x], g[y]))
    blocks = {}
    for x in range(N):
        blocks.setdefault(find(x), []).append(x)
    return sorted(blocks.values(), key=len)


def folds(gens, N):
    found = {}
    for x in range(1, N):
        bl = finest_fold(gens, N, 0, x)
        if len(bl) > 1:
            key = tuple(sorted(tuple(b) for b in bl))
            found[key] = len(bl)
    return found


# ------------------------------------------------------------ 3-cycles

def cycles(p):
    seen = [False] * len(p)
    out = []
    for i in range(len(p)):
        if not seen[i]:
            c = []
            j = i
            while not seen[j]:
                seen[j] = True
                c.append(j)
                j = p[j]
            out.append(c)
    return out


def power(p, k):
    r = tuple(range(len(p)))
    base = p
    while k:
        if k & 1:
            r = compose(r, base)
        base = compose(base, base)
        k >>= 1
    return r


def find_three_cycle(board, rng, tries=4000, length=30):
    names = list(board.buttons)
    for t in range(tries):
        prog = [rng.choice(names) for _ in range(length)]
        p = board.run(prog)
        cs = [len(c) for c in cycles(p) if len(c) > 1]
        if cs.count(3) == 1 and all(c % 3 for c in cs if c != 3):
            m = 1
            for c in cs:
                if c != 3:
                    m = m * c // math.gcd(m, c)
            q = power(p, m)
            if sorted(len(c) for c in cycles(q) if len(c) > 1) == [3]:
                return prog, m, t + 1
    return None, None, tries


def sign(p):
    return (-1) ** sum(len(c) - 1 for c in cycles(p))


# ------------------------------------------------------------ exhaustive checks at 2 switches

def closure_with_words(board):
    ident = tuple(range(board.size))
    words = {ident: ()}
    q = deque([ident])
    while q:
        x = q.popleft()
        for k, g in board.buttons.items():
            y = compose(x, g)
            if y not in words:
                words[y] = words[x] + (k,)
                q.append(y)
    return words


def min_probe_set(perms, N):
    for size in range(1, N + 1):
        for probes in combinations(range(N), size):
            seen = set()
            ok = True
            for p in perms:
                key = tuple(p[x] for x in probes)
                if key in seen:
                    ok = False
                    break
                seen.add(key)
            if ok:
                return size, probes
    return None


def shortest_fool(words, probes, N):
    ident = tuple(range(N))
    best = None
    for p, w in words.items():
        if p != ident and all(p[x] == x for x in probes):
            if best is None or len(w) < len(best[1]):
                best = (p, w)
    return best


# ------------------------------------------------------------ regime 2 normal form

def equivalence_check(n, rng, pairs=100):
    board = board_b(n)
    learned = {k: learn_button(v, n)[0] for k, v in board.buttons.items()}
    names = list(board.buttons)
    agree = equal_cases = 0
    for t in range(pairs):
        u = [rng.choice(names) for _ in range(40)]
        if t % 2:
            v = u[:]
            rng.shuffle(v)
        else:
            w = [rng.choice(names) for _ in range(10)]
            i = rng.randrange(len(u) + 1)
            v = u[:i] + w + w[::-1] + u[i:]
        r1, r2 = AffineReader(n, learned), AffineReader(n, learned)
        s1, s2 = r1.run(u), r2.run(v)
        says = (s1[0], s1[1], frozenset(s1[2])) == (s2[0], s2[1], frozenset(s2[2]))
        truth = board.run(u) == board.run(v)
        agree += says == truth
        equal_cases += truth
    return {"switches": n, "pairs": pairs, "truly_equal": equal_cases, "normal_form_agrees": agree}


def main():
    rng = random.Random(29112026)
    os.makedirs(OUT, exist_ok=True)
    R = {"boards": [], "exhaustive_2_switches": {}, "regime2_equivalence": []}

    for n in (2, 3, 4, 5):
        for board in (board_b(n), board_c(n)):
            N = board.size
            gens = list(board.buttons.values())
            transitive = len(orbit(gens)) == N
            fs = folds(gens, N) if transitive else {}
            row = {"board": board.name, "switches": n, "configs": N,
                   "transitive": transitive, "folds": sorted(set(fs.values()))}
            if transitive and not fs:
                prog, m, tries = find_three_cycle(board, rng)
                row["primitive"] = True
                row["three_cycle"] = {"word_length": len(prog), "power": m, "samples": tries} if prog else None
                if prog:
                    odd = any(sign(g) < 0 for g in gens)
                    order = math.factorial(N) // (1 if odd else 2)
                    row["contains"] = "all permutations" if odd else "all even permutations"
                    row["log2_programs"] = round(math.log2(order), 1)
                    row["min_probes_any_reader"] = N - 1 if odd else N - 2
            else:
                row["primitive"] = False
            if board.name.startswith("B"):
                row["normal_form_bits"] = n * n + n + sum(math.comb(n, d) for d in range(3))
            R["boards"].append(row)
            print(row)

    print("exhaustive check, 2 switches ...")
    for board in (board_b(2), board_c(2)):
        words = closure_with_words(board)
        perms = list(words)
        size, probes = min_probe_set(perms, board.size)
        fool = shortest_fool(words, probes[:-1], board.size)
        R["exhaustive_2_switches"][board.name] = {
            "programs": len(perms), "min_probes": size, "a_minimal_set": probes,
            "drop_one_probe_fooled_by": list(fool[1]) if fool else None}
        print(board.name, len(perms), "programs; min probes", size, probes,
              "; with one fewer probe, fooled by", fool[1] if fool else None)

    print("regime 2 normal form decides equivalence ...")
    for n in (4, 6, 8):
        r = equivalence_check(n, rng)
        R["regime2_equivalence"].append(r)
        print(r)

    with open(os.path.join(OUT, "round3.json"), "w") as f:
        json.dump(R, f, indent=1)
    print("wrote results/round3.json")


if __name__ == "__main__":
    main()
