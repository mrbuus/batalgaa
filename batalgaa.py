#!/usr/bin/env python3
"""Check an LRAT proof that a DIMACS formula is unsatisfiable, with a checker that is proved correct in AnTT.

This wrapper decides nothing. It copies both files, character by character, into an AnTT module that states
`unsat : UnsatText cnf`, and AnTT's kernel accepts that module or refuses it.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERIFIED, REJECTED, USAGE, UNDECIDED = 0, 1, 2, 3
STEPS = "1000000000000"  # AnTT stops a computation after so many steps; memory is the limit that is meant to count

CERTIFICATE = """\
from Prim.Native.String use String
from batalgaa.Checker use Verdict, verified
from batalgaa.Main use UnsatText, VERIFY, verify, verify_sound
from std.Path use refl, ◌≡◌

-- the text of the formula's file
unfoldable pub cnf : String
cnf = {cnf}

-- the text of the proof's file
unfoldable pub proof : String
proof = {proof}

-- The kernel runs the checker to see that this holds.
pub accepted : verify cnf proof ≡ verified
unfolding VERIFY cnf proof
accepted = refl

-- The formula in that text is unsatisfiable.
pub unsat : UnsatText cnf
unsat = verify_sound cnf proof accepted
"""

QUESTION = """\
from Prim.Native.String use String
from batalgaa.Checker use Verdict
from batalgaa.Main use verify

cnf : String
cnf = {cnf}

proof : String
proof = {proof}

answer : Verdict
answer = verify cnf proof
"""

REASONS = {
    "bad_formula": "the formula is no DIMACS file, or its header does not fit its clauses",
    "bad_proof": "the proof is no LRAT text",
    "unfinished": "the proof ends before it derives the empty clause",
}


def quote(text):
    """An AnTT text literal, whose escapes are those of Rust."""
    escape = lambda m: {"\n": "\\n", '"': '\\"', "\\": "\\\\"}.get(m[0]) or f"\\u{{{ord(m[0]):x}}}"
    return '"' + re.sub(r'[\x00-\x1f"\\\x7f-\U0010ffff]', escape, text) + '"'


def find_antt():
    antt = os.environ.get("ANTT") or HERE / ".toolchain/antt/target/release/antt"
    if not Path(antt).is_file():
        sys.exit(f"error: there is no AnTT at {antt}: run scripts/setup.sh, or set ANTT")
    return str(antt)


def write_module(folder, template, cnf, proof):
    library = HERE / "proof"
    mounts = json.loads((library / "antt-project.json").read_text())["mounts"]
    project = {
        "name": "certificate",
        "src": ".",
        "mounts": {"batalgaa": str(library), **{k: str((library / v).resolve()) for k, v in mounts.items()}},
        "native-extensions": ["nat", "char", "string"],
    }
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "antt-project.json").write_text(json.dumps(project, indent=2) + "\n")
    module = folder / "Lib.antt"
    module.write_text(template.format(cnf=quote(cnf), proof=quote(proof)), encoding="utf-8")
    return module


def run_antt(command, module, memory, *names):
    limits = ["--no-cache", "--step-limit", STEPS, "--memory-limit", memory]
    return subprocess.run([find_antt(), command, *limits, str(module), *names], capture_output=True, text=True)


def check(cnf, proof, memory="4GiB", folder=None, explain=True):
    """The exit status, and a line that says why."""
    with tempfile.TemporaryDirectory(prefix="batalgaa-") as scratch:
        run = run_antt("check", write_module(Path(folder or scratch), CERTIFICATE, cnf, proof), memory)
        if run.returncode == 0:
            return VERIFIED, "s VERIFIED UNSATISFIABLE"
        if run.returncode == 3:
            return UNDECIDED, f"s UNDECIDED: AnTT met a limit (memory for the check: {memory})"
        if run.returncode != 1:
            return UNDECIDED, f"s UNDECIDED: AnTT failed with status {run.returncode}\n{run.stdout}{run.stderr}"
        if not explain:
            return REJECTED, "s NOT VERIFIED"
        run = run_antt("nf", write_module(Path(scratch) / "why", QUESTION, cnf, proof), memory, "answer")
        verdict = (run.stdout.strip().splitlines() or ["unknown"])[-1].replace("batalgaa.Checker.", "")
        if verdict == "verified" or run.returncode:
            return UNDECIDED, f"s UNDECIDED: AnTT refused the certificate, but the checker says: {verdict}"
        step = re.fullmatch(r"bad_step (\d+)", verdict)
        reason = f"the line that adds clause {step[1]} is wrong" if step else REASONS.get(verdict, verdict)
        return REJECTED, f"s NOT VERIFIED: {reason}"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n")[0],
        epilog="exit status: 0 verified, 1 not verified, 2 wrong call, 3 undecided because a limit was met",
    )
    parser.add_argument("formula", help="a DIMACS CNF file")
    parser.add_argument("proof", help="an LRAT proof in text form, as `cadical --lrat --no-binary` writes it")
    parser.add_argument("--memory", default="4GiB", metavar="SIZE", help="what the check may take (default: 4GiB)")
    parser.add_argument("--keep", metavar="DIR", help="write the certificate, an AnTT project, into this folder")
    args = parser.parse_args()
    try:
        cnf, proof = (Path(p).read_bytes().decode("utf-8") for p in (args.formula, args.proof))
    except (OSError, UnicodeDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return USAGE
    status, line = check(cnf, proof, args.memory, args.keep)
    print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
