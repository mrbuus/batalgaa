"""Brute force, and refutations of small formulas as LRAT, both simple enough to be read."""

from itertools import product


def satisfiable(clauses, variables):
    return any(
        all(any((l > 0) == values[abs(l) - 1] for l in c) for c in clauses)
        for values in product((False, True), repeat=variables)
    )


def refutation(clauses, variables):
    """An LRAT proof by a full tree of decisions. The formula has to be unsatisfiable."""
    store = dict(enumerate(clauses, 1))
    lines = []

    def derive(clause, hints):
        number = len(clauses) + len(lines) + 1
        store[number] = clause
        lines.append(" ".join(map(str, [number, *clause, 0, *hints, 0])))
        return number

    def refute(decisions):
        true, hints, progress = set(decisions), [], True
        while progress:
            progress = False
            for number, clause in store.items():
                left = {l for l in clause if -l not in true}
                if not left:
                    return derive([-l for l in decisions], hints + [number])
                if len(left) == 1 and not left & true:
                    true |= left
                    hints.append(number)
                    progress = True
        free = next(v for v in range(1, variables + 1) if v not in true and -v not in true)
        no = refute([*decisions, free])
        yes = refute([*decisions, -free])
        return derive([-l for l in decisions], [no, yes])

    refute([])
    return "\n".join(lines) + "\n"
