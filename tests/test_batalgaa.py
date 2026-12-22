"""python3 -m unittest discover -s tests -v    (needs AnTT, see scripts/setup.sh; no solver)"""

import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]

import batalgaa
import plain_lrat
from formulas import dimacs, pigeonhole
from small_solver import refutation, satisfiable

DATA = ROOT / "tests/data"
PROOFS = sorted(DATA.glob("*.lrat"))


def formula_of(proof):
    return DATA / (proof.name.split(".")[0] + ".cnf")


def verdicts(questions):
    """What the verified checker answers to many pairs of texts, all evaluated by one run of AnTT."""
    items = " ∷ ".join(f"verify {batalgaa.quote(c)} {batalgaa.quote(p)}" for c, p in questions)
    text = f"""\
from batalgaa.Checker use Verdict
from batalgaa.Main use verify
from std.List use List, [], ◌∷◌

answers : List Verdict
answers = {items} ∷ []
"""
    with tempfile.TemporaryDirectory() as folder:
        module = batalgaa.write_module(Path(folder), "", "", "")
        module.write_text(text, encoding="utf-8")
        run = batalgaa.run_antt("nf", module, "3GiB", "answers")
    if run.returncode:
        raise AssertionError(run.stdout + run.stderr)
    found = re.findall(r"\b(verified|unfinished|bad_formula|bad_proof|bad_step \d+)\b", run.stdout)
    assert len(found) == len(questions), (len(found), len(questions))
    return found


def corrupted(proof, rng):
    """A proof with one change: a line lost, two lines swapped, or a number lost, doubled, negated or replaced."""
    lines = proof.splitlines()
    i = rng.randrange(len(lines))
    way = rng.randrange(6)
    if way == 0:
        del lines[i]
    elif way == 1:
        j = rng.randrange(len(lines))
        lines[i], lines[j] = lines[j], lines[i]
    else:
        tokens = lines[i].split()
        k = rng.randrange(len(tokens))
        if way == 2:
            del tokens[k]
        elif way == 3:
            tokens.insert(k, tokens[k])
        elif way == 4:
            tokens[k] = tokens[k][1:] if tokens[k].startswith("-") else "-" + tokens[k]
        else:
            tokens[k] = str(rng.randint(-12, 60))
        lines[i] = " ".join(tokens)
    return "\n".join(lines) + "\n"


class Library(unittest.TestCase):
    def test_everything_is_proved(self):
        """No hole, no error, no axiom, from source and with no cache."""
        run = subprocess.run(
            [batalgaa.find_antt(), "check", "--no-cache", str(ROOT / "proof/src")], capture_output=True, text=True
        )
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertNotRegex(run.stdout + run.stderr, r"[1-9]\d* with holes|with-axioms|[1-9]\d* rejected")


class Proofs(unittest.TestCase):
    def test_solver_proofs_become_theorems(self):
        for proof in PROOFS:
            with self.subTest(proof.name):
                status, line = batalgaa.check(formula_of(proof).read_text(), proof.read_text())
                self.assertEqual((status, line), (0, "s VERIFIED UNSATISFIABLE"))

    def test_rat_is_covered(self):
        rat = re.compile(r"^\d+ (-?[1-9]\d* )*0 ([1-9]\d* )*-", re.M)
        self.assertTrue(any(rat.search(p.read_text()) for p in PROOFS))

    def test_rat_hints(self):
        """Clause 6 follows from nothing, but may be added: with clause 1 it gives (2 3), which 2 and 3 imply."""
        formula = dimacs([[-1, 2], [2, 3, 4], [2, 3, -4], [-2], [-3]])
        end = "7 0 4 5 2 3 0\n"
        cases = {
            "6 1 3 0 -1 2 3 0\n": "verified",
            "6 1 3 0 -1 2 0\n": "bad_step 6",  # a hint is missing
            "6 1 3 0 -1 0\n": "bad_step 6",
            "6 1 3 0 0\n": "bad_step 6",  # clause 1 has the pivot's negation and gets no hints
            "6 1 3 0 -2 2 3 0\n": "bad_step 6",
            "6 3 1 0 -5 2 3 0\n": "bad_step 6",  # another pivot: 3
            "6 1 3 0 -1 2 3 -1 2 3 0\n": "bad_step 6",
        }
        questions = [(formula, line + end) for line in cases]
        self.assertEqual(verdicts(questions), list(cases.values()))
        self.assertEqual([plain_lrat.check(*q) for q in questions], list(cases.values()))

    def test_corrupted_proofs(self):
        """Some changes do no harm. The plain checker says which, and both must give the same verdict, to the line."""
        rng = random.Random(7)
        questions = []
        for proof in PROOFS:
            text, formula = proof.read_text(), formula_of(proof).read_text()
            questions += [(formula, corrupted(text, rng)) for _ in range(40)]
        expected = [plain_lrat.check(*q) for q in questions]
        self.assertEqual(verdicts(questions), expected)
        refused = sum(e != "verified" for e in expected)
        self.assertGreater(refused, len(questions) // 2)
        print(f"\n  {len(questions)} corrupted proofs, {refused} of them refused", file=sys.stderr)

    def test_no_proof_of_a_satisfiable_formula(self):
        """A pigeonhole formula less one clause is satisfiable. The old proof has to fail, in any variation."""
        rng = random.Random(8)
        questions = []
        for name in ("pigeonhole4", "pigeonhole5"):
            clauses = pigeonhole(int(name[-1]))
            for proof in DATA.glob(f"{name}.*.lrat"):
                for _ in range(25):
                    changed = list(clauses)
                    changed[rng.randrange(len(changed))] = [1, -1]  # always true, and keeps the numbers of the others
                    text = proof.read_text()
                    for _ in range(rng.randrange(3)):
                        text = corrupted(text, rng)
                    questions.append((dimacs(changed), text))
        self.assertNotIn("verified", verdicts(questions))


class SmallFormulas(unittest.TestCase):
    def test_against_brute_force(self):
        """The refutation of an unsatisfiable formula is accepted, and for a satisfiable one no forged proof is."""
        rng = random.Random(9)
        questions, expected = [], []
        refutations = []
        while len(questions) < 600:
            variables = rng.randint(1, 4)
            clauses = [
                [rng.choice((v, -v)) for v in rng.sample(range(1, variables + 1), rng.randint(1, min(3, variables)))]
                for _ in range(rng.randint(1, 14))
            ]
            text = dimacs(clauses, variables)
            if not satisfiable(clauses, variables):
                refutations.append(refutation(clauses, variables))
                questions.append((text, refutations[-1]))
                expected.append(True)
            elif refutations:
                forged = [f"{len(clauses) + 1} 0 " + " ".join(map(str, range(1, len(clauses) + 1))) + " 0\n"]
                forged.append(rng.choice(refutations))
                questions += [(text, f) for f in forged]
                expected += [False] * 2
        found = verdicts(questions)
        self.assertEqual([v == "verified" for v in found], expected)
        self.assertEqual(found, [plain_lrat.check(*q) for q in questions])
        print(f"\n  {sum(expected)} unsatisfiable, {len(expected) - sum(expected)} forged", file=sys.stderr)


class Forged(unittest.TestCase):
    def test_an_empty_clause_without_hints(self):
        """`40 0 0` refutes nothing. drat-trim's lrat-check accepts this pair, see docs/experience.md."""
        formula, proof = (DATA / "satisfiable.cnf").read_text(), (DATA / "satisfiable.forged").read_text()
        self.assertTrue(all(set(map(int, c.split()[:-1])) & set(range(1, 41)) for c in formula.splitlines()[1:]))
        self.assertEqual(verdicts([(formula, proof)]), ["bad_step 40"])
        self.assertEqual(batalgaa.check(formula, proof)[0], 1)


class Texts(unittest.TestCase):
    PROOF = "3 0 1 2 0\n"

    def test_readers(self):
        good = [
            "p cnf 1 2\n1 0\n-1 0\n",
            'c a comment\np cnf 1 2\n1 0\nc "another\\" \u03bb\n-1 0',
            "p cnf 1 2\r\n1 0\r\n-1 0\r\n",
            "p   cnf 7\t2\n1 0 -1\n0\n",
        ]
        bad = [
            "",
            "1 0\n-1 0\n",
            "p cnf 1 1\n1 0\n-1 0\n",  # more clauses than the header says
            "p cnf 1 3\n1 0\n-1 0\n",  # fewer
            "p cnf 0 2\n1 0\n-1 0\n",  # a variable too large
            "p cnf 1 2\n1 0\n-1\n",  # the last 0 is missing
            "p cnf 1 2\n1 0\n-1 0\n%\n0\n",  # the end of SATLIB's files
            "p cnf 1 2\n1 0\n- 1 0\n",
            "p cnf 1 2\n1x 0\n-1 0\n",
            "p dnf 1 2\n1 0\n-1 0\n",
        ]
        questions = [(t, self.PROOF) for t in good + bad]
        self.assertEqual(verdicts(questions), ["verified"] * len(good) + ["bad_formula"] * len(bad))
        self.assertEqual([plain_lrat.check(*q) for q in questions], verdicts(questions))

    def test_proof_texts(self):
        formula = "p cnf 1 2\n1 0\n-1 0\n"
        cases = {
            "": "unfinished",
            "3 0 1 2 0": "verified",
            "3 d 1 0\n4 0 1 2 0": "bad_step 4",
            "3 0 1 2": "bad_proof",
            "3 0 1 x 0": "bad_proof",
            "3 0 1 0": "bad_step 3",
            "3 0 9 0": "bad_step 3",
            "0 0 1 2 0": "bad_proof",
        }
        self.assertEqual(verdicts([(formula, p) for p in cases]), list(cases.values()))
        self.assertEqual([plain_lrat.check(formula, p) for p in cases], list(cases.values()))

    def test_empty_clause_in_the_formula(self):
        self.assertEqual(verdicts([("p cnf 0 1\n0\n", "2 0 1 0\n")]), ["verified"])


class CommandLine(unittest.TestCase):
    def run_cli(self, *args):
        run = subprocess.run([sys.executable, ROOT / "batalgaa.py", *map(str, args)], capture_output=True, text=True)
        return run.returncode, run.stdout.strip()

    def test_exit_status(self):
        formula, proof = DATA / "pigeonhole4.cnf", DATA / "pigeonhole4.cadical.lrat"
        self.assertEqual(self.run_cli(formula, proof), (0, "s VERIFIED UNSATISFIABLE"))
        self.assertEqual(self.run_cli(formula, DATA / "parity8.cadical.lrat")[0], 1)
        self.assertEqual(self.run_cli(formula, DATA / "missing")[0], 2)
        self.assertEqual(self.run_cli("--memory", "1MiB", formula, proof)[0], 3)

    def test_both_kernels(self):
        proof = DATA / "pigeonhole6.drat-trim.lrat"
        self.assertEqual(
            self.run_cli("--both-kernels", DATA / "pigeonhole6.cnf", proof), (0, "s VERIFIED UNSATISFIABLE")
        )
        self.assertEqual(self.run_cli("--both-kernels", DATA / "pigeonhole5.cnf", proof)[0], 1)

    def test_certificate_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            proof = DATA / "pigeonhole4.cadical.lrat"
            self.assertEqual(self.run_cli("--keep", folder, DATA / "pigeonhole4.cnf", proof)[0], 0)
            self.assertIn("unsat : UnsatText cnf", (Path(folder) / "Lib.antt").read_text())


if __name__ == "__main__":
    unittest.main()
