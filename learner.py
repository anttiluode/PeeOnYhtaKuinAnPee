"""Learn a normalizer from search alone.

Stage 1  explore      grow words, run the world's own bounded rewrite search
                      from each one, and merge words whose searches collide.
                      Every merge is backed by a rewrite path. Equality is a
                      congruence, so merged states also merge their successors.
Stage 2  minimize     Moore / Myhill-Nerode: states with identical futures
                      (same answers to "is this the identity?" after every
                      continuation) are merged. This repairs merges the
                      bounded search missed.
Stage 3  congruences  every partition of the quotient that is stable under all
                      symbols. Each one is a smaller machine the big one maps
                      onto: a candidate coordinate.
Stage 4  schemas      try to describe each small factor in a language that
                      does not mention the particular wires, so it can run on
                      worlds of any size.
Stage 5  compile      the product of schema-described factors that separates
                      every state is the learned normalizer.

Nothing here knows about permutations.
"""

import heapq
from itertools import permutations


class Counter:
    def __init__(self):
        self.expansions = 0
        self.searches = 0
        self.generated = 0


# ---------------------------------------------------------------- search

def rewrite_search(world, word, cap, stop_at=None, counter=None):
    """Best-first (shortest word first) over the rewrite graph, never longer
    than the start word, at most `cap` expansions. Returns (visited words,
    first hit or None)."""
    start = tuple(word)
    seen = {start}
    order = [start]
    heap = [(len(start), 0, start)]
    tick = 1
    if stop_at is not None and start in stop_at:
        return order, start
    done = 0
    while heap and done < cap:
        _, _, w = heapq.heappop(heap)
        done += 1
        if counter:
            counter.expansions += 1
        for v in world.neighbors(w):
            if counter:
                counter.generated = getattr(counter, "generated", 0) + 1
            if v in seen or len(v) > len(start):
                continue
            seen.add(v)
            order.append(v)
            if stop_at is not None and v in stop_at:
                return order, v
            heapq.heappush(heap, (len(v), tick, v))
            tick += 1
    return order, None


# ---------------------------------------------------------------- stage 1

class UF:
    def __init__(self):
        self.p = []

    def make(self):
        self.p.append(len(self.p))
        return len(self.p) - 1

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return a, False
        if b < a:
            a, b = b, a
        self.p[b] = a
        return a, True


def explore(world, cap=400, max_states=2000, counter=None):
    counter = counter or Counter()
    uf = UF()
    word_class = {}
    rep = {}
    edges = []  # (class, symbol, class)
    merges_by_collision = 0

    def classify(word):
        nonlocal merges_by_collision
        counter.searches += 1
        visited, _ = rewrite_search(world, word, cap, stop_at=word_class, counter=counter)
        hits = {uf.find(word_class[v]) for v in visited if v in word_class}
        if not hits:
            c = uf.make()
            rep[c] = tuple(word)
        else:
            hits = sorted(hits)
            c = hits[0]
            for h in hits[1:]:
                _, changed = uf.union(c, h)
                merges_by_collision += changed
            c = uf.find(c)
            if len(word) < len(rep[c]):
                rep[c] = tuple(word)
        for v in visited:
            if v not in word_class:
                word_class[v] = c
        return c

    root = classify(())
    queue = [root]
    done = set()
    open_world = False
    while queue:
        c = uf.find(queue.pop(0))
        if c in done:
            continue
        done.add(c)
        base = rep[c]
        for s in world.symbols:
            d = classify(base + (s,))
            edges.append((c, s, d))
            if uf.find(d) not in done:
                queue.append(d)
        if len(uf.p) > max_states:
            open_world = True
            break

    # congruence closure: equal states have equal successors
    closure_merges = 0
    changed = True
    while changed and not open_world:
        changed = False
        table = {}
        for c, s, d in edges:
            key = (uf.find(c), s)
            if key in table and uf.find(table[key]) != uf.find(d):
                _, ch = uf.union(table[key], d)
                closure_merges += ch
                changed = True
            else:
                table[key] = d

    roots = sorted({uf.find(c) for c in range(len(uf.p))})
    info = {
        "raw_classes": len(uf.p),
        "states_after_closure": len(roots),
        "merges_by_collision": merges_by_collision,
        "merges_by_closure": closure_merges,
        "searches": counter.searches,
        "expansions": counter.expansions,
        "words_seen": len(word_class),
        "open": open_world,
    }
    if open_world:
        return None, info

    idx = {r: i for i, r in enumerate(roots)}
    n = len(roots)
    delta = [dict() for _ in range(n)]
    for c, s, d in edges:
        delta[idx[uf.find(c)]][s] = idx[uf.find(d)]
    missing = [(i, s) for i in range(n) for s in world.symbols if s not in delta[i]]
    if missing:
        info["open"] = True
        info["missing_edges"] = len(missing)
        return None, info
    reps = [rep[r] for r in roots]
    start = idx[uf.find(root)]
    return {"delta": delta, "reps": reps, "start": start}, info


# ---------------------------------------------------------------- stage 2

def moore_minimize(aut, symbols):
    delta, start = aut["delta"], aut["start"]
    n = len(delta)
    block = [1 if q == start else 0 for q in range(n)]  # output: "is identity"
    while True:
        sig = [(block[q],) + tuple(block[delta[q][s]] for s in symbols) for q in range(n)]
        names = {}
        new = [names.setdefault(x, len(names)) for x in sig]
        if len(names) == len(set(block)):
            break
        block = new
    # rebuild on blocks, keep shortest representative
    k = len(set(block))
    reps = [None] * k
    for q in range(n):
        b = block[q]
        if reps[b] is None or len(aut["reps"][q]) < len(reps[b]):
            reps[b] = aut["reps"][q]
    d2 = [dict() for _ in range(k)]
    for q in range(n):
        for s in symbols:
            d2[block[q]][s] = block[delta[q][s]]
    return {"delta": d2, "reps": reps, "start": block[start]}, n - k


# ---------------------------------------------------------------- stage 3

def canonical(labels):
    names = {}
    return tuple(names.setdefault(x, len(names)) for x in labels)


def congruence_from(delta, symbols, pairs, base=None):
    n = len(delta)
    p = list(range(n)) if base is None else _parent_from(base)

    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    work = list(pairs)
    while work:
        a, b = work.pop()
        a, b = find(a), find(b)
        if a == b:
            continue
        p[b] = a
        # Invariant (as in Hopcroft-Karp equivalence checking): all members of
        # a class already have equivalent successors, so pushing the two
        # representatives' successor pairs is enough.
        for s in symbols:
            work.append((delta[a][s], delta[b][s]))
    return canonical([find(q) for q in range(n)])


def _parent_from(part):
    first = {}
    p = []
    for q, b in enumerate(part):
        p.append(first.setdefault(b, q))
    return p


def all_congruences(aut, symbols, max_blocks=None):
    """Principal congruences from every pair, then closed under joins."""
    delta = aut["delta"]
    n = len(delta)
    found = {}
    for a in range(n):
        for b in range(a + 1, n):
            c = congruence_from(delta, symbols, [(a, b)])
            found.setdefault(c, None)
    frontier = list(found)
    seen = set(found)
    while frontier:
        nxt = []
        lst = list(seen)
        for x in frontier:
            for y in lst:
                pairs = [(q, r) for q, r in _pairs_of(y)]
                j = congruence_from(delta, symbols, pairs, base=x)
                if j not in seen:
                    seen.add(j)
                    nxt.append(j)
        frontier = nxt
    out = [c for c in seen if 1 < len(set(c)) < n]
    if max_blocks:
        out = [c for c in out if len(set(c)) <= max_blocks]
    out.sort(key=lambda c: (len(set(c)), c))
    return out


def _pairs_of(part):
    first = {}
    pairs = []
    for q, b in enumerate(part):
        if b in first:
            pairs.append((first[b], q))
        else:
            first[b] = q
    return pairs


def factor_automaton(aut, part, symbols):
    k = len(set(part))
    d = [dict() for _ in range(k)]
    for q, b in enumerate(part):
        for s in symbols:
            d[b][s] = part[aut["delta"][q][s]]
    return {"delta": d, "start": part[aut["start"]]}


# ---------------------------------------------------------------- stage 4

REL = ("first", "second", "other")
OUT = ("first", "second", "self")


def induce_schema(factor, world):
    """Two hypothesis shapes, both blind to which wires exist:

    uniform   every symbol acts on the factor the same way (a counter).
    tracker   factor states can be named by distinct wires so that a symbol's
              effect on a state depends only on how the state's wire relates
              to the symbol's two endpoints.
    Returns a schema dict or None.
    """
    delta = factor["delta"]
    k = len(delta)
    syms = world.symbols
    acts = {tuple(delta[q][s] for q in range(k)) for s in syms}
    if len(acts) == 1:
        perm = next(iter(acts))
        order = 1
        x = list(range(k))
        while True:
            x = [perm[i] for i in x]
            if x == list(range(k)):
                break
            order += 1
        return {"shape": "uniform", "states": k, "order": order}

    wires = getattr(world, "wires", None)
    if not wires or k > len(wires) or k > 7:
        return None
    for names in permutations(wires, k):
        state_of = {w: q for q, w in enumerate(names)}
        rule = {}
        ok = True
        for q in range(k):
            w = names[q]
            for s in syms:
                a, b = world.endpoints(s)
                rel = "first" if w == a else "second" if w == b else "other"
                tgt = delta[q][s]
                tw = names[tgt]
                out = "first" if tw == a else "second" if tw == b else "self" if tgt == q else None
                if out is None:
                    ok = False
                    break
                if rule.setdefault(rel, out) != out:
                    ok = False
                    break
                if out in ("first", "second") and (a if out == "first" else b) not in state_of:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return {"shape": "tracker", "states": k, "rule": rule,
                    "start_wire": names[factor["start"]], "naming": list(names)}
    return None


# ---------------------------------------------------------------- stage 5

def separates(parts, n):
    sig = list(zip(*parts)) if parts else [()] * n
    return len(set(sig)) == n


def choose_factorization(aut, congruences, schemas):
    """Smallest set of schema-described factors whose joint state separates
    every quotient state. Cost = total factor states (how much a reader must
    hold), not their product."""
    n = len(aut["delta"])
    usable = [(c, s) for c, s in zip(congruences, schemas) if s is not None]
    usable.sort(key=lambda cs: len(set(cs[0])))
    best = None
    # greedy by separated pairs per state, then prune redundant factors
    chosen = []
    while not separates([c for c, _ in chosen], n):
        cur = list(zip(*[c for c, _ in chosen])) if chosen else [()] * n

        def gain(cs):
            c = cs[0]
            new = [x + (c[i],) for i, x in enumerate(cur)]
            return (len(set(new)) - len(set(cur))) / len(set(c))

        cand = max((cs for cs in usable if cs not in chosen), key=gain, default=None)
        if cand is None or gain(cand) <= 0:
            return None
        chosen.append(cand)
    pruned = list(chosen)
    for cs in sorted(chosen, key=lambda cs: -len(set(cs[0]))):
        trial = [x for x in pruned if x is not cs]
        if separates([c for c, _ in trial], n):
            pruned = trial
    best = pruned
    return best


class CompiledNormalizer:
    """Runs the learned schemas on words over any wire names.

    For a tracker schema the learner found that one factor is 'a wire label
    that moves by rule'. The compiled reader keeps one such label per wire
    occurring in the input and applies the learned rule table."""

    def __init__(self, schemas, spare=0):
        """spare: how many wires the learned factorization left untracked
        (the uniform counters covered them). Measured at training size."""
        self.trackers = [s for s in schemas if s["shape"] == "tracker"]
        self.uniform = [s for s in schemas if s["shape"] == "uniform"]
        if not self.trackers:
            raise ValueError("no tracker schema to compile")
        self.rule = self.trackers[0]["rule"]
        for t in self.trackers[1:]:
            if t["rule"] != self.rule:
                raise ValueError("tracker schemas disagree")
        self.spare = spare if self.uniform else 0
        self.steps = 0

    def step(self, pos, sym):
        a, b = sym
        rel = "first" if pos == a else "second" if pos == b else "other"
        out = self.rule[rel]
        self.steps += 1
        return a if out == "first" else b if out == "second" else pos

    def signature(self, word, wires):
        sig = []
        tracked = wires[: max(len(wires) - self.spare, 0)]
        for w in tracked:
            pos = w
            for s in word:
                pos = self.step(pos, s)
            sig.append(pos)
        counters = []
        for u in self.uniform:
            self.steps += len(word)
            counters.append(len(word) % u["order"])
        return tuple(sig), tuple(counters)

    def equal(self, u, v):
        wires = sorted({x for s in u + v for x in s})
        return self.signature(u, wires) == self.signature(v, wires)
