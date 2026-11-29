"""Round 1 worlds: Astra's switch board, seen as a black box.

A configuration is n address bits plus a lamp (bit n). A button is a
reversible map on configurations. The learner may press buttons and watch
what every configuration turns into (the same information as Astra's full
streams). It is not told how a button is built.

Button families (the names are syntax the learner may read; their meaning
is hidden inside the permutation):
  X{i}        flip address bit i                        (a movable bit)
  F{S}        flip the lamp if every bit in S is on     (lamp gate)
  C{j}>{i}    flip address bit i if bit j is on         (conditional move)
  T{j,L}>{i}  flip address bit i if bit j and the lamp are on
"""

from itertools import combinations


class Board:
    def __init__(self, n, movable, degree, cnots=(), toffolis=(), name=""):
        self.n = n
        self.name = name
        self.size = 1 << (n + 1)
        self.L = 1 << n
        self.buttons = {}
        for i in movable:
            self.buttons[f"X{i}"] = self._perm(lambda c, i=i: c ^ (1 << i))
        for d in range(degree + 1):
            for S in combinations(range(n), d):
                m = sum(1 << j for j in S)
                key = "F{" + ",".join(map(str, S)) + "}"
                self.buttons[key] = self._perm(lambda c, m=m: c ^ self.L if c & m == m else c)
        for j, i in cnots:
            self.buttons[f"C{j}>{i}"] = self._perm(
                lambda c, j=j, i=i: c ^ (1 << i) if c >> j & 1 else c)
        for j, i in toffolis:
            self.buttons[f"T{j},L>{i}"] = self._perm(
                lambda c, j=j, i=i: c ^ (1 << i) if (c >> j & 1) and (c & self.L) else c)

    def _perm(self, f):
        return tuple(f(c) for c in range(self.size))

    def run(self, program):
        p = list(range(self.size))
        for b in program:
            q = self.buttons[b]
            p = [q[x] for x in p]
        return tuple(p)


# ------------------------------------------------------------ group tools

def compose(p, q):
    """p then q."""
    return tuple(q[x] for x in p)


def inverse(p):
    r = [0] * len(p)
    for i, x in enumerate(p):
        r[x] = i
    return tuple(r)


def comm(a, b):
    """[a,b] = a b a^-1 b^-1 in press order."""
    return compose(compose(compose(a, b), inverse(a)), inverse(b))


def closure(gens, ident, cap=200000):
    seen = {ident}
    frontier = [ident]
    gens = list(gens)
    while frontier:
        nxt = []
        for x in frontier:
            for g in gens:
                y = compose(x, g)
                if y not in seen:
                    seen.add(y)
                    nxt.append(y)
                    if len(seen) > cap:
                        return None
        frontier = nxt
    return seen


def normal_closure(elems, G_gens, ident):
    H = closure(elems, ident)
    while True:
        conj = {compose(compose(inverse(g), h), g) for h in H for g in G_gens}
        if conj <= H:
            return H
        H = closure(set(H) | conj, ident)


def lower_central_series(G_gens, ident, max_steps=12):
    """gamma_1 = G, gamma_{k+1} = [gamma_k, G]. Returns sizes; the class is
    the first k with gamma_{k+1} trivial; a repeated nontrivial size means
    the series stalls and the group is not nilpotent."""
    G = closure(G_gens, ident)
    sizes = [len(G)]
    cur = G
    for _ in range(max_steps):
        comms = {comm(x, g) for x in cur for g in G_gens}
        nxt = normal_closure(comms, G_gens, ident)
        sizes.append(len(nxt))
        if len(nxt) == 1:
            return sizes, len(sizes) - 1, G
        if len(nxt) == len(cur):
            return sizes, None, G
        cur = nxt
    return sizes, None, G
