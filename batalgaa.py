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
    escape = {"\n": "\\n", '"': '\\"', "\\": "\\\\"}
    return (
        '"'
        + re.sub(r'[\x00-\x1f"\\\x7f-\U0010ffff]', lambda m: escape.get(m[0]) or f"\\u{{{ord(m[0]):x}}}", text)
        + '"'
    )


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


def run_antt(command, module, memory, *names, cache=None):
    """Runs AnTT with no cache, or with one of its own, which has to be empty."""
    limits = ["--step-limit", STEPS, "--memory-limit", memory] + ([] if cache else ["--no-cache"])
    env = {**os.environ, "ANTT_CACHE_DIR": str(cache)} if cache else None
    return subprocess.run([find_antt(), command, *limits, str(module), *names], capture_output=True, text=True, env=env)


def recheck(cache, memory):
    """None if AnTT's slow kernel, which its authors have verified, accepts everything, or else what it did."""
    core = Path(find_antt()).with_name("antt-core")
    options = ["--allow-native-ext", "nat,char,string", "--step-limit", STEPS, "--memory-limit", memory]
    run = subprocess.run([core, *options, "--show", "certificate.unsat", cache], capture_output=True, text=True)
    lines = run.stdout.splitlines()
    if run.returncode == 0 and lines[-1:] == ["passed"] and lines[-2].endswith("axioms: none"):
        return None
    return "met a limit" if run.returncode == 3 else f"does not (status {run.returncode})"


def check(cnf, proof, memory="4GiB", folder=None, both=False):
    """The exit status, and a line that says why."""
    with tempfile.TemporaryDirectory(prefix="batalgaa-") as scratch:
        # A check of a whole folder leaves what antt-core reads. For one kernel a check of the file is enough.
        cache = Path(scratch) / "cache" if both else None
        module = write_module(Path(folder or scratch, "" if folder else "certificate"), CERTIFICATE, cnf, proof)
        run = run_antt("check", module.parent if both else module, memory, cache=cache)
        if run.returncode == 0:
            if both and (problem := recheck(cache, memory)):
                return UNDECIDED, f"s UNDECIDED: AnTT's first kernel accepts the certificate, but antt-core {problem}"
            return VERIFIED, "s VERIFIED UNSATISFIABLE"
        if run.returncode == 3:
            return UNDECIDED, f"s UNDECIDED: AnTT met a limit (memory for the check: {memory})"
        if run.returncode != 1:
            return UNDECIDED, f"s UNDECIDED: AnTT failed with status {run.returncode}\n{run.stdout}{run.stderr}"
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
    parser.add_argument(
        "--both-kernels", action="store_true", help="have AnTT's slow, verified kernel check it all again"
    )
    parser.add_argument("--keep", metavar="DIR", help="write the certificate, an AnTT project, into this folder")
    args = parser.parse_args()
    try:
        cnf, proof = (Path(p).read_bytes().decode("utf-8") for p in (args.formula, args.proof))
    except (OSError, UnicodeDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return USAGE
    status, line = check(cnf, proof, args.memory, args.keep, args.both_kernels)
    print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
