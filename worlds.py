"""Rewrite worlds. A world gives the learner only symbols and local rewrite moves.

The learner never receives what a word *means*. In the swap world it does not
know that words act on wires; it only knows which local edits are allowed.
Ground-truth semantics live in audit.py and are used for scoring only.
"""

from itertools import combinations


class SwapWorld:
    """Words of wire swaps. A symbol is an unordered pair of wire names.

    Supplied primitive moves (all equal-preserving, the same family as
    SmallSymbolicSolver):
      cancel        s s      -> (empty)
      slide right   s t      -> t s'   with s' = s relabeled by t
      slide left    s t      -> t' s   with t' = t relabeled by s
    """

    name = "swap"

    def __init__(self, wires):
        self.wires = tuple(wires)
        self.symbols = tuple(tuple(sorted(p)) for p in combinations(self.wires, 2))

    @staticmethod
    def endpoints(sym):
        return sym

    @staticmethod
    def relabel(s, t):
        """Image of swap s under the relabeling performed by swap t."""
        a, b = t

        def m(x):
            return b if x == a else a if x == b else x

        return tuple(sorted((m(s[0]), m(s[1]))))

    def inverse(self, word):
        return tuple(reversed(word))

    def neighbors(self, word):
        out = []
        for i in range(len(word) - 1):
            s, t = word[i], word[i + 1]
            if s == t:
                out.append(word[:i] + word[i + 2:])
                continue
            r = word[:i] + (t, self.relabel(s, t)) + word[i + 2:]
            l = word[:i] + (self.relabel(t, s), s) + word[i + 2:]
            out.append(r)
            if l != r:
                out.append(l)
        return out


class FreeGroupWorld:
    """Boundary case: two generators and their inverses, only cancellation.

    The word problem here is easy (free reduction), but there is no finite
    quotient to find. A finite-state learner should report that, not pretend.
    """

    name = "free"

    def __init__(self):
        self.symbols = ("a", "A", "b", "B")
        self.inv = {"a": "A", "A": "a", "b": "B", "B": "b"}

    def endpoints(self, sym):
        return None

    def inverse(self, word):
        return tuple(self.inv[s] for s in reversed(word))

    def neighbors(self, word):
        out = []
        for i in range(len(word) - 1):
            if self.inv[word[i]] == word[i + 1]:
                out.append(word[:i] + word[i + 2:])
        return out
