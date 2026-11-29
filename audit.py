"""Independent auditor. Uses the ground-truth meaning of a swap word (it moves
tokens between wires) that the learner never sees. Used only to score and to
check the learner's claims."""

import json
import math
import sys


def arrangement(word, wires):
    """Token currently on each wire, after executing swaps left to right."""
    arr = {w: w for w in wires}
    for a, b in word:
        arr[a], arr[b] = arr[b], arr[a]
    return tuple(arr[w] for w in wires)


def position_of(token, word):
    pos = token
    for a, b in word:
        if pos == a:
            pos = b
        elif pos == b:
            pos = a
    return pos


def equal(u, v):
    wires = sorted({x for s in list(u) + list(v) for x in s})
    return arrangement(u, wires) == arrangement(v, wires)


def check_quotient(q):
    """Learned quotient must be exactly the symmetric group: one state per
    arrangement, and every learned edge must agree with the semantics."""
    wires = q["wires"]
    reps = [tuple(map(tuple, r)) for r in q["reps"]]
    arrs = [arrangement(r, wires) for r in reps]
    problems = []
    if len(set(arrs)) != len(arrs):
        problems.append("two learned states have the same arrangement")
    if len(arrs) != math.factorial(len(wires)):
        problems.append(f"{len(arrs)} states, expected {math.factorial(len(wires))}")
    index = {a: i for i, a in enumerate(arrs)}
    for i, row in enumerate(q["delta"]):
        for key, j in row.items():
            s = tuple(key.split("|"))
            if index.get(arrangement(reps[i] + (s,), wires)) != j:
                problems.append(f"edge {i} --{s}--> {j} disagrees with semantics")
                break
    return problems


def check_trackers(q, congruences):
    """A tracker factor claims: the factor state of a word is the wire where
    the token that started on start_wire now sits."""
    reps = [tuple(map(tuple, r)) for r in q["reps"]]
    problems = []
    for c in congruences:
        s = c.get("schema")
        if not s or s["shape"] != "tracker":
            continue
        for i, r in enumerate(reps):
            if s["naming"][c["blocks"][i]] != position_of(s["start_wire"], r):
                problems.append(f"tracker from {s['start_wire']} misreads state {i}")
                break
    return problems


def check_parity(q, congruences):
    reps = [tuple(map(tuple, r)) for r in q["reps"]]
    problems = []
    for c in congruences:
        s = c.get("schema")
        if not s or s["shape"] != "uniform":
            continue
        start_block = c["blocks"][q["start"]]
        for i, r in enumerate(reps):
            if (c["blocks"][i] == start_block) != (len(r) % 2 == 0):
                problems.append("uniform factor is not word-length parity")
                break
    return problems


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "results/receipt.json"
    with open(path) as f:
        R = json.load(f)
    issues = []
    # S_4 has 30 subgroups and S_5 has 156; congruences of the regular action
    # correspond to subgroups, minus the trivial and the whole group.
    for key, expected in (("quotient_train", 28), ("quotient_5", 154)):
        got = len(R[key]["congruences"])
        if got != expected:
            issues.append(f"{key}: {got} congruences, expected {expected}")
    for key in ("quotient_train", "quotient_5"):
        q = R[key]["quotient"]
        issues += [f"{key}: {p}" for p in check_quotient(q)]
        issues += [f"{key}: {p}" for p in check_trackers(q, R[key]["congruences"])]
        issues += [f"{key}: {p}" for p in check_parity(q, R[key]["congruences"])]
    for row in R["eval"]["cases"]:
        u = [tuple(s) for s in row["u"]]
        v = [tuple(s) for s in row["v"]]
        if equal(u, v) != row["truth"]:
            issues.append(f"eval case {row['id']}: stored truth is wrong")
    if issues:
        print("AUDIT FAILED")
        for i in issues:
            print(" -", i)
        sys.exit(1)
    print("audit passed: quotients are exactly S_4 and S_5 with 28 and 154 folds, every tracker and "
          "parity factor reads what it claims, all eval labels recomputed")
