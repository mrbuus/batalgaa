"""Formulas for the tests and the benchmark, written as DIMACS text. Everything is fixed by its arguments."""

import random


def dimacs(clauses, variables=None):
    top = max((abs(l) for c in clauses for l in c), default=0)
    lines = [f"p cnf {top if variables is None else variables} {len(clauses)}"]
    lines += [" ".join(map(str, [*c, 0])) for c in clauses]
    return "\n".join(lines) + "\n"


def random_3sat(variables, clauses, seed):
    rng = random.Random(seed)
    return [[v if rng.random() < 0.5 else -v for v in rng.sample(range(1, variables + 1), 3)] for _ in range(clauses)]


def pigeonhole(holes):
    """holes + 1 pigeons, each in a hole, and no two in one: unsatisfiable, and hard for resolution."""

    def at(pigeon, hole):
        return pigeon * holes + hole + 1

    some_hole = [[at(p, h) for h in range(holes)] for p in range(holes + 1)]
    no_two = [[-at(p, h), -at(q, h)] for h in range(holes) for p in range(holes + 1) for q in range(p)]
    return some_hole + no_two


def parity(length, seed):
    """Two chains of exclusive ors over the same variables, in different orders, with different sums."""
    rng = random.Random(seed)
    clauses, fresh = [], length

    def chain(order, total):
        nonlocal fresh
        acc = order[0]
        for v in order[1:]:
            fresh += 1
            c = fresh
            clauses.extend([[-acc, -v, -c], [acc, v, -c], [acc, -v, c], [-acc, v, c]])
            acc = c
        clauses.append([acc if total else -acc])

    first = list(range(1, length + 1))
    second = first[:]
    rng.shuffle(second)
    chain(first, True)
    chain(second, False)
    return clauses


def chain(length):
    """1, 1 -> 2, 2 -> 3, ... and not the last: one long propagation over many variables."""
    return [[1], *([-v, v + 1] for v in range(1, length)), [-length]]
