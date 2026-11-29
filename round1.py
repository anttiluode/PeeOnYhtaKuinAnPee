"""Round 1: how deep must an ordered-interaction reader go?

Astra's reader learned pairwise "first press changes second press" effects.
It was perfect with one movable bit and failed with two, always when both
switch flips came before the two-switch lamp gate.

Here the learner closes each board's machine by observation and measures
its lower central series. The class of that series is the deepest nested
interaction [[a,b],c]... that is not trivial: the order of expansion a
reader needs before it closes. No finite class means no finite expansion.
"""

import json
import os
import random
import time
from itertools import product

from board import (Board, compose, inverse, comm, closure,
                   lower_central_series)

OUT = "results"


def worlds():
    return [
        Board(2, movable=[0], degree=2, name="A1: one movable bit (Astra exp 2a)"),
        Board(2, movable=[0, 1], degree=2, name="A2: two movable bits (Astra exp 2b)"),
        Board(3, movable=[0, 1, 2], degree=2, name="A3: three movable, gates up to pairs"),
        Board(3, movable=[0, 1, 2], degree=3, name="A4: three movable, gates up to triples"),
        Board(2, movable=[0, 1], degree=2, cnots=[(0, 1)],
              name="B1: + one conditional switch move"),
        Board(2, movable=[0, 1], degree=2, cnots=[(0, 1), (1, 0)],
              name="B2: + conditional moves both ways"),
        Board(2, movable=[0, 1], degree=2, cnots=[(0, 1), (1, 0)], toffolis=[(0, 1)],
              name="C: + a switch move that reads the lamp"),
    ]


def describe(p, board, ident):
    if p == ident:
        return "identity"
    for k, v in board.buttons.items():
        if v == p:
            return k
    return "not a single button"


def witnesses(board, depth, ident, limit=6):
    names = list(board.buttons)
    found = []
    for combo in product(names, repeat=depth):
        x = board.buttons[combo[0]]
        for b in combo[1:]:
            x = comm(x, board.buttons[b])
        if x != ident:
            found.append({"nested": combo, "equals": describe(x, board, ident)})
            if len(found) >= limit:
                break
    return found


def commutator_table(board, ident):
    rows = []
    names = list(board.buttons)
    for a in names:
        for b in names:
            c = comm(board.buttons[a], board.buttons[b])
            rows.append((a, b, describe(c, board, ident)))
    return rows


def parse_F(name):
    inner = name[2:-1]
    return frozenset(int(x) for x in inner.split(",") if x)


def F_name(S):
    return "F{" + ",".join(map(str, sorted(S))) + "}"


def fit_rule(table):
    """Wire-free hypotheses for [F_S, X_i], chosen separately for i in S and
    i not in S. Also checks that same-kind presses commute."""
    cands = {
        "identity": lambda S, i: "identity",
        "F_(S minus i)": lambda S, i: F_name(S - {i}),
        "F_(S plus i)": lambda S, i: F_name(S | {i}),
        "F_S": lambda S, i: F_name(S),
        "F_{}": lambda S, i: "F{}",
    }
    fit = {}
    for rel in ("i in S", "i not in S"):
        ok = []
        for cname, f in cands.items():
            good = True
            for a, b, res in table:
                if a.startswith("F") and b.startswith("X"):
                    S, i = parse_F(a), int(b[1:])
                    if (i in S) != (rel == "i in S"):
                        continue
                    if f(S, i) != res:
                        good = False
                        break
            if good:
                ok.append(cname)
        fit[rel] = ok
    same_kind = all(res == "identity" for a, b, res in table
                    if a[0] == b[0] and a[0] in "FX")
    return fit, same_kind


# ------------------------------------------------------------ readers

RULE = {}  # filled from the fit on the 3-bit board before any reading

APPLY = {
    "identity": lambda T, i: None,
    "F_(S minus i)": lambda T, i: T - {i},
    "F_(S plus i)": lambda T, i: T | {i},
    "F_S": lambda T, i: T,
    "F_{}": lambda T, i: frozenset(),
}


def rule_comm(T, i):
    """[F_T, X_i] as the fitted rule says, or None for identity."""
    rel = "i in S" if i in T else "i not in S"
    return APPLY[RULE[rel]](T, i)


def read(board, program, depth_limit=None):
    """Collect every switch flip to the end. A lamp gate pressed after shifts
    is conjugated through them with the learned commutator rule,
    F_T -> F_T * [F_T, X_i]. depth_limit=1 is a pairwise reader: it applies
    the rule once to the pressed gate and never to what that produced."""
    s = set()
    P = set()
    for b in program:
        if b.startswith("X"):
            s ^= {int(b[1:])}
            continue
        terms = {parse_F(b): 0}  # monomial -> how many rule uses made it

        def toggle(d, k, g):
            if k in d:
                del d[k]
            else:
                d[k] = g

        for i in sorted(s):
            new = {}
            for T, gen in terms.items():
                toggle(new, T, gen)
                r = rule_comm(T, i)
                if r is not None and (depth_limit is None or gen < depth_limit):
                    toggle(new, r, gen + 1)
            terms = new
        for T in terms:
            P ^= {T}
    n, L = board.n, board.L
    out = []
    for c in range(board.size):
        a = c & (L - 1)
        lamp = (c >> n) & 1
        for T in P:
            if all(a >> j & 1 for j in T):
                lamp ^= 1
        out.append((a ^ sum(1 << j for j in s)) | (lamp << n))
    return tuple(out)


def needs_nesting(program):
    """True if some lamp gate had two or more of its own bits flipped
    (an odd number of times) before it was pressed."""
    s = set()
    for b in program:
        if b.startswith("X"):
            s ^= {int(b[1:])}
        elif len(parse_F(b) & s) >= 2:
            return True
    return False


def evaluate_readers(rng):
    rows = []
    for n in (2, 3, 4, 6, 8):
        for degree in (2, 3):
            if degree > n:
                continue
            board = Board(n, movable=list(range(n)), degree=degree)
            names = list(board.buttons)
            for length in (8, 64):
                full = pair = 0
                pair_err_nested = pair_err = 0
                t_full = t_truth = 0.0
                cases = 200
                for _ in range(cases):
                    prog = [rng.choice(names) for _ in range(length)]
                    t0 = time.perf_counter()
                    truth = board.run(prog)
                    t1 = time.perf_counter()
                    got = read(board, prog)
                    t2 = time.perf_counter()
                    t_truth += t1 - t0
                    t_full += t2 - t1
                    full += got == truth
                    ok = read(board, prog, depth_limit=1) == truth
                    pair += ok
                    if not ok:
                        pair_err += 1
                        pair_err_nested += needs_nesting(prog)
                rows.append({"addr_bits": n, "degree": degree, "presses": length,
                             "cases": cases, "collected_reader": full,
                             "pairwise_reader": pair, "pairwise_errors": pair_err,
                             "errors_with_two_flips_before_gate": pair_err_nested,
                             "reader_state_bits": n + sum(1 for _ in names if _.startswith("F")),
                             "stream_bits": board.size})
                print(rows[-1])
    return rows


def main():
    rng = random.Random(1129)
    os.makedirs(OUT, exist_ok=True)
    R = {"worlds": []}
    for board in worlds():
        ident = tuple(range(board.size))
        t0 = time.process_time()
        sizes, cls, G = lower_central_series(list(board.buttons.values()), ident)
        t1 = time.process_time()
        w = {"name": board.name, "buttons": list(board.buttons), "configs": board.size,
             "machine_states": len(G), "series": sizes, "class": cls,
             "cpu_s": round(t1 - t0, 3)}
        if cls:
            w["deepest_interactions"] = witnesses(board, cls, ident)
            if cls >= 2:
                w["one_level_shallower"] = witnesses(board, cls + 1, ident, limit=1)
        else:
            w["deepest_interactions"] = witnesses(board, 4, ident, limit=4)
        if not any(k[0] in "CT" for k in board.buttons):
            fit, same = fit_rule(commutator_table(board, ident))
            w["rule_fit"] = fit
            w["same_kind_commute"] = same
        R["worlds"].append(w)
        print(json.dumps({k: w[k] for k in ("name", "machine_states", "series", "class")}))
        for x in w["deepest_interactions"][:3]:
            print("   ", " , ".join(x["nested"]), "->", x["equals"])
        if "rule_fit" in w:
            print("    rule:", w["rule_fit"], "same-kind commute:", w["same_kind_commute"])
    a4 = next(w for w in R["worlds"] if w["name"].startswith("A4"))
    for rel, names in a4["rule_fit"].items():
        if len(names) != 1:
            raise SystemExit(f"rule for {rel} not unique: {names}")
        RULE[rel] = names[0]
    R["rule_used_by_reader"] = dict(RULE)
    print("readers, using rule fitted on A4:", RULE)
    R["readers"] = evaluate_readers(rng)
    with open(os.path.join(OUT, "round1.json"), "w") as f:
        json.dump(R, f, indent=1)
    print("wrote results/round1.json")


if __name__ == "__main__":
    main()
