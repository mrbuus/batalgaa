#!/usr/bin/env python3
"""Write tests/data: small formulas with proofs by CaDiCaL, and by drat-trim from CaDiCaL's DRAT proofs.

usage: make_fixtures.py CADICAL DRAT-TRIM
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from formulas import dimacs, parity, pigeonhole, random_3sat

DATA = Path(__file__).resolve().parent.parent / "tests/data"
FORMULAS = {
    "pigeonhole4": pigeonhole(4),
    "pigeonhole5": pigeonhole(5),
    "pigeonhole6": pigeonhole(6),
    "parity8": parity(8, 1),
    "random40": random_3sat(40, 210, 2),
}

cadical, drat_trim = sys.argv[1:3]
DATA.mkdir(parents=True, exist_ok=True)
for name, clauses in FORMULAS.items():
    formula = DATA / f"{name}.cnf"
    formula.write_text(dimacs(clauses))
    solve = [cadical, "-q", "--no-binary", "--factor=1"]  # definitions of new variables, which take the RAT rule
    subprocess.run([*solve, "--lrat", formula, DATA / f"{name}.cadical.lrat"], stdout=subprocess.DEVNULL)
    with tempfile.NamedTemporaryFile(suffix=".drat") as drat:
        subprocess.run([*solve, formula, drat.name], stdout=subprocess.DEVNULL)
        trim = [drat_trim, formula, drat.name, "-L", DATA / f"{name}.drat-trim.lrat"]
        subprocess.run(trim, stdout=subprocess.DEVNULL, check=True)
