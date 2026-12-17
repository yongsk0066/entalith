# What paid for itself after an edit?

Reusing reviewer-built Lean imports paid for setup over four edits on
this machine. Reusing the old equations took more CPU time to produce
a candidate than starting over. Packing the rows made one large proof
term cheaper to check, but the extra declarations erased most of that
saving. We kept the source verifier as the reference. None of these
measurements establishes a recurring advantage over direct Lean for a
maintainer.

## Compare repeated decisions

The [design](PREPARATION.md) fixes the four orders, the work and the
acceptance checks. The [record](matched.jsonl) contains 16 local builds
and 96 handoffs on the [measured revision](https://github.com/yongsk0066/entalith/tree/e36d876).
Each tool checked 16 bases and 32 edits across clean and prepared routes.
Every attempt matched its own [reference](README.md) on the required
outcome and evidence, including the reason old evidence failed.
The [scorer](matched.py) checks the cases against the reference and the
current study definition. Timings predate the additional request role
check in [the launcher](../../preparation/request.py). Retest before
extrapolating to a different installation.

Here the base proof already exists. Times in seconds include collection,
a rejected submission, copying the known answer or pair, checking,
handoff, a new check and diagnosis. Each prepared total also includes
two fresh installations of the observation profile. Savings are clean
minus prepared, accumulated in the order join repair, literal loss,
join loss, literal repair. A negative entry means setup had not paid off.

| Tool | Round | Setup | Clean total | Prepared total | After 1 | After 2 | After 3 | After 4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Entalith | 1 | 20.395 | 97.645 | 66.549 | 0.057 | 6.232 | 12.408 | 31.096 |
| Entalith | 2 | 20.059 | 97.588 | 71.859 | −2.404 | 0.137 | 6.678 | 25.729 |
| Entalith | 3 | 23.134 | 112.400 | 76.576 | 7.475 | 12.995 | 18.716 | 35.824 |
| Entalith | 4 | 23.855 | 99.345 | 73.427 | −5.218 | −0.036 | 6.175 | 25.918 |
| Lean | 1 | 19.935 | 82.311 | 69.990 | −6.816 | −4.003 | 0.137 | 12.321 |
| Lean | 2 | 20.383 | 84.543 | 75.063 | −8.755 | −6.923 | −3.124 | 9.479 |
| Lean | 3 | 24.407 | 90.994 | 77.398 | −9.568 | −2.686 | 1.558 | 13.596 |
| Lean | 4 | 21.139 | 88.894 | 71.637 | −6.373 | −2.157 | 1.391 | 17.257 |

If both bases must also be produced, setup paid off by the end of
the first edit in all eight rows. The final savings ranged from
50.465 to 62.153 s for Entalith and 24.418 to 41.359 s for Lean.
The scorer reports each prefix under both assumptions.

### Where the time went

Mean elapsed seconds per handoff across the four rounds, excluding
the installations already charged above.

| Task | Clean Entalith | Prepared Entalith | Clean Lean | Prepared Lean |
| --- | ---: | ---: | ---: | ---: |
| Join base | 20.794 | 8.210 | 16.567 | 8.063 |
| Literal base | 30.529 | 17.388 | 29.076 | 18.039 |
| Join repair | 33.343 | 11.505 | 25.649 | 12.061 |
| Literal loss | 19.959 | 15.105 | 19.011 | 15.075 |
| Join loss | 9.772 | 3.609 | 8.259 | 4.326 |
| Literal repair | 38.670 | 20.023 | 33.767 | 20.594 |

With preparation, Entalith was slower on the literal loss and on
one of four complete edit series. This shared macOS arm64 host had
variable load. Both routes built 31 modules. The direct driver
restored only 25 and could use a narrower installation. It runs
inspected Lean programs, which require a different trust decision
from checking data. Either difference matters at this scale.
Compilation, capture and the independent choice of interpretation
remain outside the proof in both arms. These are prewritten solutions.
A loss used the same explicit pair check on both sides. A separate
[packet audit](../distribution/README.md) covers kernel-checked
conflicts. No row estimates authoring or editor effort.

Across the four edits per round, the prepared Entalith path spent
31.875 s on the issuer and 18.358 s on the recipient on average. The
direct path spent 33.632 s and 18.415 s with the same preparation.
Those figures exclude setup, transfer and gaps outside commands.
Checking the Lean installation and host environment cost 12.339 s
and 12.224 s respectively, already included in those role times.
The gap after rejection and before checking the known answer totaled
0.158 s per four edits on each prepared path. It excludes discovery
and manual editing by design. Compare the [AI intervals](../maintenance/PILOT.md)
separately.

### Repeat after adding the request checks

A [second recording](repeated.jsonl) used the same design on the
[updated launcher](https://github.com/yongsk0066/entalith/tree/c9309bb708aa188dd84a5d1127cd89116f92a8ee).
This includes the role binding and revised project input capture. It
precedes a further [correction to error ordering](MATRIX.md#read-the-results).
All 96 handoffs again matched the reference. Interpret this recording separately from the first. Other work shared the host. A difference between recordings
does not isolate the cost of the extra checks.

Seconds for the same four edits with both installations charged and
both base proofs already available. The last column is prepared
Entalith minus prepared direct Lean for the whole series in that round.
Differences use unrounded values.

| Round | Clean Entalith | Prepared Entalith | Saving | Clean Lean | Prepared Lean | Saving | Difference |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 95.176 | 72.720 | 22.456 | 80.972 | 70.956 | 10.015 | +1.764 |
| 2 | 96.182 | 67.121 | 29.060 | 81.160 | 68.044 | 13.116 | −0.922 |
| 3 | 95.363 | 68.197 | 27.167 | 79.825 | 69.406 | 10.418 | −1.210 |
| 4 | 97.699 | 67.464 | 30.235 | 81.758 | 69.214 | 12.544 | −1.750 |

Preparation recovered its cost on edits 3, 2, 2 and 2 for Entalith
and 4, 3, 4 and 3 for Lean. Savings remained positive thereafter.
If the two bases also needed checking, each route saved time by the
first edit. The final ranges were 48.239–54.998 s and 25.122–31.001 s
respectively.

| Mean seconds per edit, before setup | Clean Entalith | Prepared Entalith | Clean Lean | Prepared Lean |
| --- | ---: | ---: | ---: | ---: |
| Join repair | 28.604 | 10.419 | 23.250 | 11.030 |
| Literal loss | 19.313 | 13.174 | 17.559 | 13.943 |
| Join loss | 10.173 | 3.970 | 8.653 | 4.373 |
| Literal repair | 38.015 | 19.696 | 31.467 | 19.902 |

Across four edits, prepared Entalith averaged 30.112 s for the
issuer, 17.138 s for the reader and 21.616 s for setup. Prepared
Lean averaged 31.885 s, 17.355 s and 20.157 s respectively. Transfer
and gaps added less than 0.010 s per series on average. The larger
setup cost in round one reversed the small lead on the edits. The
literal loss changed order between recordings. Use these figures to
plan repeated checks, without drawing a conclusion about writing
and diagnosing an edit.

### Repeat with the checked launcher

The [third recording](checked.jsonl) used a
[separate checkout](https://github.com/yongsk0066/entalith/tree/f597ca43f3615be996357f5084b49204ca31abaf)
on macOS arm64 with Python 3.15.3 and Lean 4.36.0. Both prepared
routes now check the [launcher inventory](../../review/preparation.sha256).
The new header records its digest. All 16 installations completed.
All 96 handoffs matched the reference, including the reasons for
64 refusals of old evidence. The runs were serial. Desktop work and
record checks shared the machine. Changes in load or order can affect
the results.

With both setups charged, the prepared Entalith route took less time
in all four rounds. Over four edits with existing bases, its mean was
70.955 s against 73.878 s for prepared Lean. The difference ranged
from 0.303 to 5.157 s. Starting each request from source reversed the
ordering in every round, with means of 100.142 s and 84.800 s. The
last column below uses prepared Entalith minus prepared Lean, in
seconds, before rounding.

| Round | Clean Entalith | Prepared Entalith | Saving | Clean Lean | Prepared Lean | Saving | Difference |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 107.496 | 78.087 | 29.409 | 86.178 | 80.400 | 5.778 | −2.313 |
| 2 | 98.877 | 69.575 | 29.302 | 86.474 | 69.878 | 16.596 | −0.303 |
| 3 | 92.749 | 66.097 | 26.652 | 80.273 | 70.015 | 10.259 | −3.918 |
| 4 | 101.445 | 70.061 | 31.384 | 86.273 | 75.218 | 11.055 | −5.157 |

| Mean seconds per edit, before setup | Clean Entalith | Prepared Entalith | Clean Lean | Prepared Lean |
| --- | ---: | ---: | ---: | ---: |
| Join repair | 29.724 | 10.946 | 23.888 | 11.511 |
| Literal loss | 20.916 | 13.985 | 17.902 | 15.407 |
| Join loss | 10.355 | 3.942 | 8.409 | 4.856 |
| Literal repair | 39.147 | 19.853 | 34.601 | 20.908 |

Preparation paid for itself on the second edit in every Entalith
round. For Lean the first savings occurred on edits 4, 3, 4 and 4.
Both routes stayed ahead of their own source runs from then on. If
both base proofs also needed checking, the first edit was enough
in all eight comparisons.

The mean includes 22.230 s to prepare both Entalith installations,
30.628 s for the author and 18.088 s for the reader. The corresponding
Lean times were 21.196 s, 34.048 s and 18.627 s. Transfer and gaps
accounted for less than 0.010 s per series on average. Before assigning
any shared setup cost to a domain, the two join edits together favored
prepared Entalith in three rounds. The literal edits also favored it
in three rounds. The exceptions were different rounds.

The scripts supplied the answers. The first two recordings also had
rounds in which prepared Lean finished sooner. Keep the three series
separate. These measurements do not establish how quickly maintainers
can discover a proof or explain an unfamiliar conflict.

### Repeat or rescore

Use the [reference environment](README.md#repeat-on-the-same-review).
For a repeat inspect both drivers and use a new path. Keep the
preparation pin private to each local role. The recorded timing keys
are identifiers for reproducing the experiment, never trusted inputs.
The `--check` option recomputes the two tables following each
recording link. It applies rounding to the final differences.
The first two records predate the inventory field. For historical
records with an inventory, pass `--inventory` with the digest from
the independently checked revision. The current recording uses the
staged inventory by default.

```sh
study=experiments/handoff
python3 -ISB "$study/matched.py" "$study/matched.jsonl" --check
python3 -ISB "$study/matched.py" "$study/repeated.jsonl" --check
python3 -ISB "$study/matched.py" "$study/checked.jsonl" --check
work=$(mktemp -d)
python3 -ISBu "$study/matched.py" "$work/again.jsonl" --collect
```

## Build a candidate

The [construction trial](strategies.py) starts with decoded models
and measures one call up to a proposed factor or a checked pair of
samples, including unsuccessful searches. It excludes parsing, editing,
writing and kernel replay. The four middle columns successively permit
matching occurrences, testing an old combination at the same positions,
reconstructing used rows by XOR and solving a residual. Affine
substitution is a separate route. Each route that inspects old evidence
checks it first. Every resulting factor is tested against the current
equations and reading. On a loss, an independently checked pair is
required even if construction fails.

Median CPU microseconds per attempt over 12 rotated batches of 24.
The [record](strategies.jsonl) also gives wall time under concurrent
load, selected occurrences and the actual proposed witnesses.

| Edit | Fresh | Match | Recheck | Restore | Residual | Affine |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Join repair | 122.1 | 369.5 | 488.5 | 476.8 | 461.4 | 1153.9 |
| Literal repair | 71.2 | 202.2 | 262.7 | 284.6 | 267.6 | 582.0 |
| Join loss | 78.6 | 313.6 | 335.6 | 320.6 | 379.8 | 843.4 |
| Literal loss | 63.1 | 144.1 | 141.8 | 146.2 | 143.2 | 402.2 |

Both repairs already allowed occurrence matching for every output.
The later strategies stopped early there. Reuse could still explain a
change to a reviewer. This comparison gives no reason to enable more
search for speed. In [twelve separate issue and audit checks](../../tests/test_change.py)
all six routes made standalone proofs for both repairs. None could
answer a preservation question with that packet.

## What the algebra permits

[Factor](Factor.lean) proves that restoring only used equations suffices
and that a residual combination can be added to a partial one. Both
include the affine bit. Given a checked map sending a current input
`x` to `D x + z`, an old factor `M` and the equation map `C`,
`composeFactor` produces a current factor `M C` with the current
witness and indices. The old and new reading offsets are both required.
This operation alone cannot record how an input was obtained.

[History](History.lean) fixes a valid map, its equation matrix and a
current witness. One affine input map can hit a list of prescribed
earlier values exactly when each earlier point is feasible with the
same reading and every affine relation between the current points holds
between their images. Appending a 1 to each input includes translations
in the test. The [study implementation](rebuild.py) checks the
resulting map and all pairs together. In 40,000 [point tests](algebra.json),
30,720 failed individually, 1,152 passed individually but failed jointly,
and 8,128 allowed a common map. Actual history needs evidence from
the caller even where a map exists.

[Check a real substitution](../../docs/CHANGE.md#check-several-inputs-against-one-map)
with `--map-input`. For the literal writer the two eligible current
inputs can each map to either of two earlier inputs. For the join,
start at the one captured input and add four mathematical points.
The [packet tests](../../tests/test_change.py) issue and audit all
four literal choices and two join maps, the identity and a constant.
They also check six separate observation proofs of the input pairs
and flip one bit in each list. Changing a pairing can invalidate the
extra observation while the original preservation proof remains valid.

The [two-bit enumeration](algebra.py) compares 1,048,576 candidate
checks with truth tables, including witnesses. Exactly 4,096 passed.
Of 835,396 ordered pairs of live systems with the same unique answer,
414,268 admitted a global substitution. Among these, 279,720 had
disjoint feasible sets. Composed truth tables count 3,874,816 products
with multiplicity. All gave valid factors. These are finite counts, not
separate kernel invocations.

Holding a nonconstant reader and the answer fixed gives a different
denominator. Each of 19,656 ordered pairs has a fresh solution.

| Old rows selected by the earlier producer | Same positions still work | Fail in place |
| --- | ---: | ---: |
| Exact occurrences survive | 4,824 | 4,176 |
| Only XOR restoration suffices for the individual rows | 1,080 | 6,984 |
| At least one selected row cannot be restored | 1,152 | 1,440 |

The union is 9,000 + 8,064 + 1,152 = 18,216 opportunities (92.67%)
to exploit earlier combinations in this restricted population. This
percentage measures neither time saved nor proof success. The residual
route added no further outputs here. A separate change of right side
and offset [exercises a nonempty residual](../../tests/test_change.py).

## Pack a row

[Packed](Packed.lean) encodes coefficient `i` in bit `i` and the affine
bit at position `n`. Its theorems cover exact decoding below the bound,
printed order, witness, factor, direction and contradiction checks.
[Dimension and shape tests](algebra.py) add 90,112 cases, eleven at
every combination of 1–32 inputs, 1–16 equations and 1–16 outputs.
The external representation still needs shape and bounds checks
before conversion.

[Closed kernel reductions](Rows.lean) measured a valid case and five
single mutations per shape in both orders. Times below are mean
milliseconds for a fresh dependency replay plus term check. The
[record](rows.jsonl) separates both costs. The dependency count grew
from 528 to 2,094. At width 32, checking a valid term fell from
468.642 to 151.249 ms while replay rose from 43.740 to 356.521 ms.

| Input bits | Valid ordinary | Valid packed | Refusal ordinary | Refusal packed |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 45.382 | 372.529 | 44.879 | 363.294 |
| 12 | 69.374 | 375.634 | 54.737 | 367.372 |
| 32 | 512.382 | 507.770 | 235.057 | 437.928 |

The small difference on two valid large terms does not justify the
cost of the refusals and small cases. Keep packing experimental.
The [strict proof check](../../tests/Handoff.lean) covers 27 theorem
roots with 2,360 declarations and only `propext` and `Quot.sound`.

```sh
study=experiments/handoff
python3 -ISBu "$study/algebra.py"
python3 -ISB "$study/strategies.py"
python3 -ISB "$study/rows.py"
python3 -ISBu tests/test_change.py
work=$(mktemp -d)
python3 -ISBu "$study/strategies.py" "$work/candidates.jsonl" --collect
python3 -ISBu "$study/rows.py" "$work/kernels.jsonl" --collect
```
