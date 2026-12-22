#!/usr/bin/env python3
"""Time the verified checker and two unverified ones on the same proofs, and write docs/benchmarks.md.

usage: bench.py [SOLVERS]    where SOLVERS is what setup_solvers.sh made (default: .toolchain/solvers)
"""

import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from formulas import chain, dimacs, parity, pigeonhole, random_3sat

ROOT = Path(__file__).resolve().parent.parent
FORMULAS = {
    "random 3-SAT, 100 variables": random_3sat(100, 480, 1),
    "random 3-SAT, 150 variables": random_3sat(150, 700, 1),
    "random 3-SAT, 200 variables": random_3sat(200, 920, 1),
    "random 3-SAT, 230 variables": random_3sat(230, 1060, 1),
    "random 3-SAT, 250 variables": random_3sat(250, 1125, 2),
    "random 3-SAT, 255 variables": random_3sat(255, 1173, 1),
    "pigeonhole, 7 holes": pigeonhole(7),
    "pigeonhole, 8 holes": pigeonhole(8),
    "parity, 20 variables": parity(20, 1),
    "chain, 1000 variables": chain(1000),
    "chain, 10000 variables": chain(10000),
    "chain, 30000 variables": chain(30000),
}


def measured(command):
    """Status, output, seconds and peak memory in MB of a command with all its children."""
    start = time.monotonic()
    child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output = child.stdout.read()
    _, status, usage = os.wait4(child.pid, 0)
    child.returncode = os.waitstatus_to_exitcode(status)
    return child.returncode, output, time.monotonic() - start, usage.ru_maxrss / 1024


def machine():
    text = Path("/proc/cpuinfo").read_text()
    model = next((l.split(":")[1].strip() for l in text.splitlines() if l.startswith("model name")), "?")
    memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    return f"{model}, {os.cpu_count()} cores, {memory:.0f} GiB, {platform.system()}, Python {platform.python_version()}"


def main():
    solvers = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / ".toolchain/solvers").resolve()
    cadical = solvers / "cadical/build/cadical"
    lrat_check = next(p for p in (solvers / "drat-trim/lrat-check", solvers / "lrat-check") if p.is_file())
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        formula, proof = Path(folder, "f.cnf"), Path(folder, "f.lrat")
        for name, clauses in FORMULAS.items():
            formula.write_text(dimacs(clauses))
            solve = [cadical, "-q", "--lrat", "--no-binary", formula, proof]
            status, _, solving, _ = measured(solve)
            if status != 20:
                sys.exit(f"CaDiCaL gave no proof for {name}")
            lines = sum(" d " not in line for line in proof.open())
            cells = [name, f"{proof.stat().st_size / 1e6:.2f} MB", f"{lines:,}", f"{solving:.2f} s"]
            runs = [
                ([ROOT / "batalgaa.py", "--memory", "4GiB", formula, proof], lambda s, o: s == 0),
                ([ROOT / "batalgaa.py", "--memory", "4GiB", "--both-kernels", formula, proof], lambda s, o: s == 0),
                ([sys.executable, ROOT / "scripts/plain_lrat.py", formula, proof], lambda s, o: s == 0),
                ([lrat_check, formula, proof], lambda s, o: "VERIFIED" in o and "NOT VERIFIED" not in o),
            ]
            for command, accepted in runs:
                status, output, seconds, memory = measured(command)
                if accepted(status, output):
                    cells.append(f"{seconds:.2f} s, {memory:.0f} MB")
                else:
                    cells.append("undecided: limit" if status == 3 else f"failed ({status})")
            rows.append(cells)
            print(" | ".join(cells), flush=True)
    heads = [
        "formula",
        "proof",
        "clauses added",
        "CaDiCaL solves",
        "Batalgaa",
        "Batalgaa, both kernels",
        "plain Python",
        "lrat-check (C)",
    ]
    table = "\n".join("| " + " | ".join(r) + " |" for r in [heads, ["---"] * len(heads), *rows])
    (ROOT / "docs/benchmarks.md").write_text(f"""\
# Benchmarks

Written by `scripts/bench.py`, one run each. Time is wall-clock time, and memory the peak of the largest process.
Every proof is by CaDiCaL 3.0.1 (`--lrat --no-binary`), and every checker reads the same file.
Batalgaa may take 4 GiB: "undecided" means that this was not enough.
Other programs may have been running, so small differences mean nothing.

Machine: {machine()}

{table}
""")


if __name__ == "__main__":
    main()
