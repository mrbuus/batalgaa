# Batalgaa

A checker for proofs of unsatisfiability that is itself proved correct.

A SAT solver answers "satisfiable" with a solution that anybody can test. "Unsatisfiable" is harder to believe: solvers
are large, heavily optimised programs, and now and then one is wrong. So solvers can also write a proof, in the LRAT
format, and a small checker reads it. Then the checker has to be right. Batalgaa ("баталгаа" is Mongolian for
"guarantee") is an LRAT checker written in [AnTT](https://github.com/anthropics/rattle/tree/main/antt), Anthropic's
proof assistant, together with a machine-checked proof that whatever it accepts is unsatisfiable.

```console
$ ./batalgaa.py tests/data/pigeonhole6.cnf tests/data/pigeonhole6.cadical.lrat
s VERIFIED UNSATISFIABLE
$ ./batalgaa.py tests/data/satisfiable.cnf tests/data/satisfiable.forged
s NOT VERIFIED: the line that adds clause 40 is wrong
```

The second pair is a satisfiable formula and a one-line "proof" with no reasons in it. `lrat-check`, the unverified C
checker that comes with drat-trim, prints `c VERIFIED` for it (commit `2e3b2dc`, see
[docs/experience.md](docs/experience.md#a-hole-in-an-unverified-checker)).

## What is proved

The whole statement, from [Spec.antt](proof/src/Spec.antt) and [Main.antt](proof/src/Main.antt):

```agda
clause_true α (l ∷ c) = lit_true α l || clause_true α c         -- [] is false
formula_true α (c ∷ f) = clause_true α c && formula_true α f    -- [] is true

Unsat f = (α : Assignment) → formula_true α f ≡ false

UnsatText cnf = (f : Formula) × (parse (codes cnf) ≡ some f) × Unsat f

verify_sound : (cnf proof : String) → verify cnf proof ≡ verified → UnsatText cnf
```

In words: if `verify` accepts two texts, then the first is a DIMACS file of some formula f, and no assignment of truth
values makes f true. There are no holes and no axioms.

- **The LRAT reader needs no trust.** The theorem holds for any list of steps, so a misread proof cannot hurt.
- **The DIMACS reader matters,** since it says which formula was refuted. It is a definition that you can read
  ([Dimacs.antt](proof/src/Dimacs.antt)), and `parse-print` proves that it takes back exactly what a printer writes:
  `parse (print f) ≡ some f` for every formula f. That it reads other layouts as you would, such as comments and
  clauses over several lines, is tested and not proved.

Both rules of LRAT are supported: RUP with hints, and RAT, which solvers need when they invent new variables.

## How it runs

AnTT reads no files. So the wrapper writes both texts into a small AnTT module, a certificate, and has AnTT check that.

```mermaid
flowchart LR
    F[formula.cnf] --> W[batalgaa.py]
    P[proof.lrat] --> W
    S[SAT solver] -. writes .-> P
    W -->|"certificate: both texts, and<br>accepted : verify cnf proof ≡ verified"| K[AnTT's kernel<br>runs the checker]
    T["verify_sound<br>(proved once)"] --> K
    K -->|accepts| U["unsat : UnsatText cnf"]
    K -->|refuses| N[NOT VERIFIED, and why]
```

A run therefore ends with a theorem about your file and not just a message. `--keep DIR` keeps the certificate.

## Quick start

You need git, a C compiler, [rustup](https://rustup.rs), Python 3.10 or later, and about 9 GiB of memory for the build
of AnTT, which took 21 minutes with 2 jobs.

```sh
scripts/setup.sh                              # fetches and builds AnTT, at a fixed commit
./batalgaa.py formula.cnf proof.lrat          # exit status: 0 verified, 1 not, 2 wrong call, 3 a limit was met
./batalgaa.py --both-kernels formula.cnf proof.lrat
python3 -m unittest discover -s tests -v      # about 3 minutes, no solver needed
scripts/recheck.sh                            # checks every proof again, with an empty cache and AnTT's slow kernel
```

CaDiCaL writes such proofs: `cadical --lrat --no-binary formula.cnf proof.lrat`.

## What you have to trust

1. The definitions above: `Spec.antt`, `parse` and `codes`, and the statement of `verify_sound`.
2. `batalgaa.py`, for copying the two texts into the certificate unchanged and for reporting AnTT's exit status. If you
   keep the certificate you can read it yourself.
3. AnTT: its kernel, its elaborator, its native numbers, characters and strings, and the Rust toolchain. The checks run
   on native code, and could not reach these sizes without it. `--both-kernels` has the result checked again by
   `antt-core`. Its authors report that they verified that kernel's rules, but have not published that proof.

You do not have to trust the solver, the checker's code, the LRAT reader or the proofs in `Sound.antt`.

## Tests

- Proofs by CaDiCaL 3.0.1 and by drat-trim for five formulas, with RAT steps among them, each made into a theorem.
- 400 corrupted proofs. The verdict has to match that of a separate checker in plain Python, down to the line.
- 601 pairs from random small formulas: brute force says which are unsatisfiable, and those have to be accepted with
  their refutation, while forged proofs of the satisfiable ones have to be refused.
- 100 attempts to pass a solver's proof off on a formula that lost a clause and became satisfiable.
- The edges of both formats, the exit status, and that all proofs check from source without a cache.

## Speed

On a shared virtual machine with 4 cores at 2.30 GHz and 16 GiB, one run each, with 4 GiB for the check:

| Formula | Proof | Batalgaa | With both kernels | Plain Python | `lrat-check` (C) |
|---|---|---|---|---|---|
| random 3-SAT, 200 variables | 1.58 MB | 6.27 s, 712 MB | 12.61 s | 0.31 s | 0.06 s |
| pigeonhole, 8 holes | 7.09 MB | 17.11 s, 2321 MB | 39.25 s | 1.38 s | 0.18 s |
| random 3-SAT, 250 variables | 10.16 MB | 28.97 s, 3407 MB | 62.09 s | 2.23 s | 0.24 s |
| random 3-SAT, 255 variables | 20.80 MB | undecided, limit met | undecided, limit met | 4.15 s | 0.51 s |

So on large proofs it is about 100 times slower than unverified C, and 4 GiB is enough for proofs of about 10 MB.

Full table: [docs/benchmarks.md](docs/benchmarks.md), by `scripts/bench.py`. This is a checker for small and medium
proofs whose answer has to be right. For large ones, a verified checker that is compiled, such as `cake_lpr`, is the
right tool.

## Design decisions

- **Sets of literals are two big numbers,** one for the positive and one for the negative literals, with a bit for each
  variable. To resolve a hint takes a few operations on whole numbers, which the kernel does natively, and the proofs
  are about bits instead of lists.
- **The clauses are in a binary tree** by number, so a lookup takes at most 64 steps however many there are.
- **The theorem is about texts,** not about a formula that some unverified program parsed.
- **A strict DIMACS reader.** The header has to fit the clauses. A file that is cut short would otherwise be read as a
  different formula.

## Limitations

- Memory sets the limit, as AnTT frees none while it evaluates. See the table for what 4 GiB can hold.
- Each run starts with about 3 seconds in which AnTT loads and checks the library.
- Only text LRAT. No binary LRAT, no DRAT (drat-trim turns DRAT into LRAT).
- Files that end in `%` and `0`, as SATLIB's do, are refused. Delete those lines first.
- It is proved that what is accepted is right, not that every right proof is accepted.
- A set of literals takes one bit for each variable up to its largest, so formulas with very many variables cost more
  than they would with lists.
- **No Rattle version.** By its README, Rattle's compiler takes 32 GiB to bootstrap, so it could not be built on the
  machine used here. [docs/experience.md](docs/experience.md#rattle) says how far the smaller way got.

## Files

| | |
|---|---|
| `proof/src/Spec.antt` | what "unsatisfiable" means |
| `proof/src/Checker.antt` | the checker |
| `proof/src/Sound.antt` | the proof that it is sound |
| `proof/src/Text.antt`, `Dimacs.antt`, `Lrat.antt` | the readers, with the proof about DIMACS |
| `proof/src/Main.antt` | `verify` and the main theorem |
| `batalgaa.py` | the command line |
| `docs/experience.md` | what it was like to use AnTT, with what went wrong |

## Licence

MIT. AnTT and Rattle are by Anthropic, under Apache 2.0. They are fetched by `scripts/setup.sh`, and none of their code
is in this repository.
