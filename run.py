"""Run the whole experiment and write results/receipt.json (+ receipt.js for
the offline page). Ground truth from audit.py is used only to label held-out
cases for scoring; the learner never calls it."""

import json
import math
import os
import random
import sys
import time
from collections import deque

from worlds import SwapWorld, FreeGroupWorld
from learner import (Counter, explore, moore_minimize, all_congruences,
                     factor_automaton, induce_schema, choose_factorization,
                     CompiledNormalizer, rewrite_search)
import audit

OUT = "results"
SEED = 2911


def key(s):
    return "|".join(s)


def depths(aut, symbols):
    d = {aut["start"]: 0}
    q = deque([aut["start"]])
    while q:
        x = q.popleft()
        for s in symbols:
            y = aut["delta"][x][s]
            if y not in d:
                d[y] = d[x] + 1
                q.append(y)
    return [d[i] for i in range(len(aut["delta"]))]


def learn(n):
    wires = [f"w{i}" for i in range(n)]
    world = SwapWorld(wires)
    t0 = time.process_time()
    counter = Counter()
    aut, info = explore(world, cap=400, counter=counter)
    t1 = time.process_time()
    minimal, moore_merged = moore_minimize(aut, world.symbols)
    t2 = time.process_time()
    congs = all_congruences(minimal, world.symbols)
    t3 = time.process_time()
    schemas = [induce_schema(factor_automaton(minimal, c, world.symbols), world) for c in congs]
    chosen = choose_factorization(minimal, congs, schemas)
    t4 = time.process_time()
    trackers = sum(1 for _, s in chosen if s["shape"] == "tracker")
    blocks_hist = {}
    for c, s in zip(congs, schemas):
        k = len(set(c))
        h = blocks_hist.setdefault(k, {"blocks": k, "count": 0, "described": 0})
        h["count"] += 1
        h["described"] += s is not None
    return world, minimal, congs, schemas, chosen, {
        "wires": n,
        "explore": info,
        "moore_merged": moore_merged,
        "quotient_states": len(minimal["delta"]),
        "congruences": len(congs),
        "by_blocks": sorted(blocks_hist.values(), key=lambda h: h["blocks"]),
        "factorization": [{"blocks": len(set(c)), "shape": s["shape"],
                           "start_wire": s.get("start_wire")} for c, s in chosen],
        "factor_state_cost": sum(len(set(c)) for c, _ in chosen),
        "trackers_used": trackers,
        "spare": n - trackers,
        "cpu_s": {"explore": round(t1 - t0, 3), "minimize": round(t2 - t1, 3),
                  "congruences": round(t3 - t2, 3), "schemas_factorize": round(t4 - t3, 3)},
    }


def quotient_record(world, aut, congs, schemas, chosen):
    chosen_ids = [congs.index(c) for c, _ in chosen]
    return {
        "quotient": {
            "wires": list(world.wires),
            "reps": [[list(s) for s in r] for r in aut["reps"]],
            "delta": [{key(s): row[s] for s in world.symbols} for row in aut["delta"]],
            "start": aut["start"],
            "depth": depths(aut, world.symbols),
        },
        "congruences": [{"blocks": list(c), "size": len(set(c)), "schema": s,
                         "chosen": i in chosen_ids}
                        for i, (c, s) in enumerate(zip(congs, schemas))],
    }


def self_check(n, norm):
    """Learner-internal transfer check: explore a bigger world by search
    alone and test whether the compiled reader explains it."""
    world = SwapWorld([f"w{i}" for i in range(n)])
    t0 = time.process_time()
    aut, info = explore(world, cap=4000, max_states=5000)
    t1 = time.process_time()
    wires = list(world.wires)
    sig = [norm.signature(list(r), wires) for r in aut["reps"]]
    distinct = len(set(sig))
    bad_edges = 0
    for i, row in enumerate(aut["delta"]):
        for s, j in row.items():
            if norm.signature(list(aut["reps"][i]) + [s], wires) != sig[j]:
                bad_edges += 1
    return {"wires": n, "states_found_by_search": len(aut["delta"]),
            "distinct_signatures": distinct, "edges": len(aut["delta"]) * len(world.symbols),
            "edges_misread": bad_edges, "explore_expansions": info["expansions"],
            "cpu_s": round(t1 - t0, 2)}


def cap_sweep():
    rows = []
    for n in (4, 5, 6):
        world = SwapWorld([f"w{i}" for i in range(n)])
        for cap in (5, 10, 15, 20, 30, 50, 75, 100, 150, 200, 300, 400):
            aut, info = explore(world, cap=cap, max_states=3000)
            rows.append({"wires": n, "cap": cap, "closed": not info["open"],
                         "classes": info["raw_classes"], "expansions": info["expansions"]})
    return rows


def make_cases(rng):
    cases = []
    cid = 0
    for n in (6, 10, 16, 24):
        names = [f"q{rng.randrange(100, 999)}x{i}" for i in range(n)]
        world = SwapWorld(names)
        syms = world.symbols
        for kind, count in (("equal", 40), ("opposite_parity", 20), ("same_parity", 20)):
            made = 0
            while made < count:
                L = rng.randint(2 * n, 3 * n)
                u = [rng.choice(syms) for _ in range(L)]
                v = tuple(u)
                for _ in range(3 * L):
                    if rng.random() < 0.25:
                        i = rng.randrange(len(v) + 1)
                        s = rng.choice(syms)
                        v = v[:i] + (s, s) + v[i:]
                    else:
                        nb = world.neighbors(v)
                        if nb:
                            v = rng.choice(nb)
                v = list(v)
                if kind == "opposite_parity":
                    v.insert(rng.randrange(len(v) + 1), rng.choice(syms))
                elif kind == "same_parity":
                    i = rng.randrange(len(v))
                    v[i] = rng.choice([s for s in syms if s != v[i]])
                truth = audit.equal(u, v)
                if (kind == "equal") != truth:
                    continue
                cases.append({"id": cid, "wires": n, "kind": kind, "u": u, "v": v, "truth": truth})
                cid += 1
                made += 1
    return cases


def evaluate(cases, norm, caps=(96, 1000)):
    rows = []
    summary = {}
    for c in cases:
        u = [tuple(s) for s in c["u"]]
        v = [tuple(s) for s in c["v"]]
        names = sorted({x for s in u + v for x in s})
        world = SwapWorld(names)
        row = {k: c[k] for k in ("id", "wires", "kind", "truth")}
        row["u"], row["v"] = c["u"], c["v"]
        row["len"] = len(u) + len(v)
        for cap in caps:
            cnt = Counter()
            _, hit = rewrite_search(world, tuple(u) + world.inverse(tuple(v)), cap,
                                    stop_at={()}, counter=cnt)
            row[f"search{cap}"] = "equal" if hit is not None else "unknown"
            row[f"search{cap}_work"] = cnt.generated  # candidate words built
        norm.steps = 0
        row["normalizer"] = "equal" if norm.equal(u, v) else "different"
        row["normalizer_work"] = norm.steps
        rows.append(row)
        g = summary.setdefault((c["wires"], c["kind"]), {"wires": c["wires"], "kind": c["kind"], "cases": 0,
                                                       "normalizer_correct": 0, "normalizer_work": 0,
                                                       **{f"search{cap}_proved": 0 for cap in caps},
                                                       **{f"search{cap}_work": 0 for cap in caps}})
        g["cases"] += 1
        g["normalizer_correct"] += (row["normalizer"] == "equal") == c["truth"]
        g["normalizer_work"] += row["normalizer_work"]
        for cap in caps:
            g[f"search{cap}_proved"] += row[f"search{cap}"] == "equal"
            g[f"search{cap}_work"] += row[f"search{cap}_work"]
    return rows, list(summary.values())


def main():
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(SEED)
    R = {"seed": SEED}

    print("learning at 4 wires ...")
    w4, a4, c4, s4, ch4, sum4 = learn(4)
    print(json.dumps(sum4, indent=1))
    R["train"] = sum4
    R["quotient_train"] = quotient_record(w4, a4, c4, s4, ch4)

    print("repeating at 5 wires ...")
    w5, a5, c5, s5, ch5, sum5 = learn(5)
    print(json.dumps(sum5, indent=1))
    R["train5"] = sum5
    R["quotient_5"] = quotient_record(w5, a5, c5, s5, ch5)

    spare = sum4["spare"]
    R["spare_stable"] = sum4["spare"] == sum5["spare"]
    norm = CompiledNormalizer([s for _, s in ch4], spare=spare)
    R["compiled"] = {"rule": norm.rule, "spare": spare,
                     "uniform_orders": [u["order"] for u in norm.uniform],
                     "from": "factorization learned at 4 wires"}

    print("self-check at 6 wires ...")
    R["self_check"] = self_check(6, norm)
    print(R["self_check"])

    print("cap sweep ...")
    R["cap_sweep"] = cap_sweep()

    print("held-out evaluation ...")
    cases = make_cases(rng)
    rows, summary = evaluate(cases, norm)
    R["eval"] = {"cases": rows, "summary": summary}
    for g in summary:
        print(g)

    print("free group boundary ...")
    fw = FreeGroupWorld()
    aut, info = explore(fw, cap=400, max_states=1000)
    R["free_group"] = info
    print(info)

    with open(os.path.join(OUT, "receipt.json"), "w") as f:
        json.dump(R, f)
    with open(os.path.join(OUT, "receipt.js"), "w") as f:
        f.write("window.RECEIPT = ")
        json.dump(R, f)
        f.write(";\n")
    print("wrote results/receipt.json and results/receipt.js")


if __name__ == "__main__":
    sys.setrecursionlimit(10000)
    main()
