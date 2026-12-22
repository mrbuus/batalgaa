#!/usr/bin/env python3
"""An LRAT checker in plain Python, with nothing proved of it.

The tests hold the verified checker to it, and the benchmark compares the two. It was written from the description of
the format, with sets of literals, and shares no code with the verified one. Its verdicts have the same names.
"""

import sys


class BadFormula(Exception):
    pass


class BadProof(Exception):
    pass


def read_formula(text):
    tokens = []
    for line in text.split("\n"):
        if not line.lstrip(" \t\r").startswith("c"):
            tokens += line.split()
    if tokens[:2] != ["p", "cnf"]:
        raise BadFormula
    try:
        variables, count, *literals = map(int, tokens[2:])
    except ValueError:
        raise BadFormula from None
    clauses, clause = [], []
    for literal in literals:
        if literal:
            clause.append(literal)
        else:
            clauses.append(clause)
            clause = []
    if clause or len(clauses) != count or any(abs(l) > variables for c in clauses for l in c):
        raise BadFormula
    return clauses


def read_proof(text):
    """Yields (number, clause, hints, groups) or a list of numbers to delete."""
    tokens = text.split()
    at = 0

    def numbers():
        nonlocal at
        while at < len(tokens):
            at += 1
            try:
                value = int(tokens[at - 1])
            except ValueError:
                raise BadProof from None
            if tokens[at - 1] == "-0":
                raise BadProof
            if value == 0:
                return
            yield value
        raise BadProof

    while at < len(tokens):
        if not tokens[at].isdigit() or int(tokens[at]) == 0:
            raise BadProof
        number = int(tokens[at])
        at += 1
        if tokens[at : at + 1] == ["d"]:
            at += 1
            deleted = list(numbers())
            if any(k < 0 for k in deleted):
                raise BadProof
            yield deleted
            continue
        clause = list(numbers())
        hints, groups = [], []
        for hint in numbers():
            if hint < 0:
                groups.append((-hint, []))
            else:
                (groups[-1][1] if groups else hints).append(hint)
        yield number, clause, hints, groups


def propagate(store, hints, true):
    """'conflict', 'stuck', or the set of literals that are true in the end."""
    true = set(true)
    for hint in hints:
        if hint not in store:
            return "stuck"
        left = {l for l in store[hint] if -l not in true}
        if not left:
            return "conflict"
        if len(left) > 1:
            return "stuck"
        true |= left
    return true


def rat(store, pivot, true, groups):
    rest = dict(store)
    for number, hints in groups:
        if number not in rest:
            return False
        others = rest.pop(number) - {-pivot}
        if not others & true and propagate(store, hints, true | {-l for l in others}) != "conflict":
            return False
    return all(-pivot not in clause for clause in rest.values())


def check(formula, proof):
    try:
        store = {i: frozenset(c) for i, c in enumerate(read_formula(formula), 1)}
    except BadFormula:
        return "bad_formula"
    try:
        for line in read_proof(proof):
            if isinstance(line, list):
                for number in line:
                    store.pop(number, None)
                continue
            number, clause, hints, groups = line
            end = propagate(store, hints, {-l for l in clause})
            if end == "stuck" or (end != "conflict" and not (clause and rat(store, clause[0], end, groups))):
                return f"bad_step {number}"
            if not clause:
                return "verified"
            store[number] = frozenset(clause)
    except BadProof:
        return "bad_proof"
    return "unfinished"


if __name__ == "__main__":
    verdict = check(*(open(p, encoding="utf-8").read() for p in sys.argv[1:3]))
    print(verdict)
    sys.exit(verdict != "verified")
