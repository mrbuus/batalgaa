# Working with AnTT: notes

AnTT and Rattle were published on 17 December 2026. These are notes from the first days with them, on commit
`3237c14`, on a shared virtual machine with 4 cores and 15 GB. The project is one checker of about 1,300 lines, so this
is one experience and not a review of the whole system.

## Getting it to run

- `cargo build --release -p antt -p antt-core` with 2 jobs took 20 min 51 s (25 min 33 s of CPU time). The README says
  about 15 minutes and 9 GiB.
- `rustup` picks the pinned nightly by itself, but only if Cargo is started in AnTT's folder.
- Parts of `lib/` are symbolic links into `third_party/`. The README warns about this: copy with `cp -rL`.

## What worked well

- **Messages and holes.** `?name` prints the goal, the context, what the goal computes to and why it stops there, for
  example "`fresh b` computes no further: `fresh` matches on `b`". That sentence usually was the next step of the proof.
- **Automation for arithmetic.** `omega`, `grind` and `grind_qf` did nearly all arithmetic on numbers and digits. `grind`
  proved n / 2^k ≡ 1 from the bounds on n by itself.
- **Most lemmas passed at the first or second try.** The round trip of the DIMACS reader is 38 declarations with the
  printer, and took two runs.
- **The kernel is fast enough to be a program.** It checks an LRAT proof of 7 MB in about 20 seconds. That is what makes a
  certificate by computation possible: `accepted : verify cnf proof ≡ verified` is proved by `refl`.
- **Rechecking is one command.** `antt check` from nothing takes about 3 seconds for this project with the 56 modules
  that it uses, and `antt-core` less than one.

## What was hard

- **Definitions are shut.** Nothing unfolds by itself. A proof about `f` needs `unfolding f`, and a certificate that is
  computed needs every function on the way. This project collects them in groups such as `VERIFY`. If one is missing, the
  computation just stops there.
- **`pub` is not enough to unfold from another module.** It has to be `unfoldable pub`, and then each private name in the
  body is an error too. The message names them and says what to do.
- **`omega` sees only its context.** Facts from `where` and `let` have to be handed over, as in `omega (lo, d)`.
- **A `where` helper cannot call the function that it belongs to.** The recursive call has to be passed in as an argument.
- **Parsing.** `rw f grind_qf (x)` is not read as `rw f (grind_qf (x))`.
- **`from M use *` is only for child modules.** So imports are long lists.
- **Memory is never given back during an evaluation.** The first LRAT reader went over the text character by character
  and needed 1.2 GB for a proof of 1.6 MB. Reading slices of 32 bytes halved that. Reading the text still costs more
  than checking the proof.
- **A run that meets the memory limit tries twice.** AnTT elaborates again before it gives up, which took two minutes in
  one case. The status is 3, and the message says that nothing was found wrong, which is the right thing to say.

No bug in AnTT was found. That says little: this project uses a small part of it, and did not look for unsoundness.

## The final check

`scripts/recheck.sh` empties the cache, checks everything from source, and then has the slow kernel, `antt-core`, check
the resulting terms and print the statement. The library's line and the end of the output, with the long
names shortened to their last part:

```
$ scripts/recheck.sh
library `batalgaa`: 8 module(s), 167 declaration(s) admitted, 0 not, with 56 module(s) of its dependencies (56 elaborated)
verify_sound : (cnf : String) → (proof : String) → ◌≡◌ {0} Verdict (verify cnf proof) verified → UnsatText cnf
-- it rests on 2203 other items; items that took an answer from native code: 531; axioms: none
passed
```

"Items that took an answer from native code" are those whose check used AnTT's built-in arithmetic and strings. Those
have to be trusted, as the README says. The same command with `batalgaa.Dimacs.parse-print` rechecks the round trip.

## A hole in an unverified checker

The tests compare Batalgaa with other checkers. `lrat-check`, the C program that comes with drat-trim, accepted a
corrupted proof that Batalgaa refused. The reason was not in Batalgaa. With commit `2e3b2dc` of drat-trim:

```console
$ .toolchain/solvers/drat-trim/lrat-check tests/data/satisfiable.cnf tests/data/satisfiable.forged
c parsed a formula with 40 variables and 39 clauses
c VERIFIED
```

The formula is (x1 ∨ x2) ∧ (x2 ∨ x3) ∧ … ∧ (x39 ∨ x40). Setting every variable to true satisfies it. The proof is the
line `40 0 0`: the empty clause, for no reason. In `checkClause` the hints of a clause may run out without a conflict.
The line that would refuse this, `if (res == SUCCESS) return FAILED; // No RAT and no conflict is FAILED`, is commented
out, and for the empty clause the test after it passes. On a formula with only 2 variables and 2 clauses the same program
stopped with `realloc(): invalid next size`, a damaged heap.

`lrat-check` never claimed to be verified, and proofs that solvers really write do not look like this. But it is the case
for this project in one example: a checker of 500 lines, by experts, well known, and still wrong in a corner. The
theorem `verify_sound` says that Batalgaa has no such corner.

## Rattle

There is no Rattle version of the checker, because Rattle's compiler could not be used here. Its README asks for 32 GiB
of memory and 4 to 6 hours on 12 cores to bootstrap it, and this machine has less than half of that memory. So the
language was read about and not used, and these notes say nothing on how it is to program or to prove in it.

There is a smaller way, `reference/stage0/stage0.sh --unproved`, which compiles source with nothing but AnTT. It was
tried with Rattle's `core` library and a `main` that returns 42, with one job:

| Step | Result |
|---|---|
| Check of the backend's proof | passed, in about 2 minutes, with 1.2 GB |
| Parsing of `core` and `main` | passed, 61 batches |
| Names of `core` and `main` | passed, in about 8 minutes; the highest use of memory was 3.7 GB |
| Lowering to MIR | 412 of 543 batches in 18 minutes, then stopped |
| Machine code | not reached |

The run was stopped because the time set aside for it was over, and not because anything failed. No Rattle program has
been run here. A program that needs `std` is out of reach on this machine: the documentation says that resolving its
names takes 17 GB. And what comes out is unproved, as the option's name says, so it would not have been a verified
checker in any case.
