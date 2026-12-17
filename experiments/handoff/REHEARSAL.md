# Rehearse an outside comparison

**Preparation only.** There has been no recruitment, disclosure of
unseen tasks or collection of human timings. The [proposed protocol](../maintenance/HUMAN.md)
still needs independent review, consent arrangements, a feasibility
decision and public registration. These scripts test the arithmetic
and integrity of a proposed record, without resolving those conditions.

## Before disclosure

Keep the unblinded schedule with the coordinator. Use the [existing
balance checks](../maintenance/human.py) on **actual outcomes**. Randomize
eligible pairs into the positions within experience strata. Do not
encode the outcome in a filename or hand out the schedule. Keep the
credential and withdrawal register separate from the anonymous slot
keys. Never submit participant records to this repository.

```sh
study=experiments/handoff
work=$(mktemp -d)
python3 -ISB experiments/maintenance/human.py
python3 -ISB "$study/study.py" --assignments > "$work/coordinator.json"
python3 -ISB "$study/test_effort.py"
```

The [schedule](study.py) has 20 feasibility positions and two distinct
cohorts of 32. Feasibility crosses five arms and five forms. In each
primary position the two tools each see a repair first once and a loss
first once. One form consists of a base and two independent forks.
There are 54 slots for different programs across phases, domains,
forms and outcomes. A digest alone cannot establish effective
independence. Check difficulty, common shortcuts, assumptions, hardware,
experience, rest periods, practical editor support and the reading of
the caller separately before registering any material.

### Registration and evidence

Use [the synthetic builder](test_effort.py) as a format example.
It deliberately constructs artificial results in memory. No numbers
from that builder count as observations.

1. Freeze the reviewed tools for each arm and role, the rubric,
   instructions, dependency inventory, and the task set by digest.
   Keep actual problems, answer keys, prompts and controls sealed.
   Publish task commitments and tool commitments separately. Also pin
   the canonical registration with [`seal`](effort.py) independently
   of the timing file.
2. Each task key contains phase, domain, form and `B`, `R` or `L`.
   Keep the program, selected question, interpretation, observation
   and endpoint fixed across tools. For every edit register the exact
   stage, normalized reason and code of the old-proof rejection in
   each arm. A compiler failure cannot satisfy this check. If multiple
   valid bases do not admit a common rubric, revise before disclosure.
3. Exercise both instruments on different practice problems. Retain
   attempted commands with original bytes under controlled access.
   Confirm the captured and submitted observations, tool identity,
   actual order, question and program against independent records.
   The scorer checks normalized fields. It cannot authenticate a clock,
   determine whether a program is new or infer a correct explanation.
4. Independently commit the separate diagnosis study, including a valid
   pair fixed while only attribution varies. Counterbalance different
   cases between people. Check [attribution](effort.py) separately.
   Keep errors, declines and time through correction out of the main
   comparison.

## Record an attempt

Use one monotonic clock per trial with disclosure at zero and integer
milliseconds. Store `setup` and `orientation` as separate non-overlapping
durations outside that interval for each block. Allocate any shared cost
once, using the predeclared rule. For
each task bind `selection` to its registration, the assigned tool
digests by role and, for an edit, the actual base source and
predeclared refusal. Each attempt has a sequential ID, role,
operation, interval, hashes for program, interpretation, evidence source,
question, observation, tool and raw record, stage, code, decision and
actual reason. Seal the
entire event together. Do not borrow the input check from a different
invocation. Record the precise meaning of each normalized field in
the registered adapter. A successful pair check covers the supplied
samples only.

- For each edit record a `predictions` entry for each role. Use `guess`
  equal to `R`, `L` or `unknown` and a clock reading `at` before the first
  preview, attempt or check. The reader also commits before transfer.
  Supply an empty object on the base. Use `null` for an absent prediction
  on an incomplete task. Keep any use of the schedule as a `cue` visible.
- Keep failed checks before correction. An old proof accepted on the
  changed question stops the affected route even if a later retry fails.
- Record collection at each end, the recipient's selection before
  transfer, issuer check, transfer of exactly that evidence, independent
  replay and every attempted decision. Use `payload` for the digest of
  the exact delivered bytes, including any packet. The issuer, transfer
  and reader records must match on both `source` and `payload`. For a
  single file these digests may coincide. Never set `approved` on an
  advisory step. A preview that claims approval stops the route. Two judges independently assess
  the outcome, scope and premise. Resolve a disagreement explicitly and
  keep all votes. A decision without a correct explanation cannot end
  the clock.
- Record activity separately for each role. Collection, interpretation,
  manual edits, proposal inspection, revision, checking, waiting,
  delivery, explanation, tooling and library work may overlap commands.
  Use `work` for counts of touched declarations (`declarations`) and
  `accepted`, `edited` and `discarded` proposals, retaining the underlying
  records. Use `evidence_origin` to distinguish `untouched`, `generated`,
  `hand-edited`, `mixed` and `none`. Measure the union of command intervals. Never
  add overlapping totals or relabel an unrecorded gap as thinking time.
- Retain the interval from the first correctly bound rejection to the
  first new proof or pair check, including failed attempts. Keep the
  command union, role activity and unobserved remainder for that interval
  and the whole trial.
- Keep assisted, unsupported, incomplete, abstained, capped and invalid
  results. Retain both observed and capped elapsed time. Use `null` for
  an unavailable assignment and remove withdrawn personal data.
  Do not replace lost positions. Report any scope change separately.

### Keep a partial attempt

Preserve the scheduled array positions. Use `null` for a whole block
that never began, or for an unstarted task inside an observed block.
For example, if the author stops during the base without producing a
file, keep setup, orientation and the incomplete base record. Set its
`exit_source` to `null` and the next two task entries to `null`.
Never invent a prior digest or a zero-duration attempt. A fork that
did start still needs the actual base source and its own trace.

The scorer marks the affected comparison missing, keeps it in the
denominator and gives it no win. A false approval on any recorded
attempt still triggers a stop. Available comparisons in the other
domain and contrasts between observed pilot arms remain visible.
Distinguish an unstarted task from a recorded failure or abstention
in the [synthetic examples](test_effort.py).

## Rehearse analysis

Before collecting data, check the approved registration against an
independently obtained pin. This prints only the commitment and counts.
It does not disclose the assignment or assess the quality of a form.

```sh
python3 -ISB experiments/handoff/study.py --registration "$registration" \
  --pin "$approved_pin"
```

To score a deidentified record locally, add the trials.

```sh
python3 -ISB experiments/handoff/study.py --registration "$registration" \
  --pin "$approved_pin" --trials "$trials" > "$work/analysis.json"
```

Inspect the stop list and missing data first. Stop on a false approval.
Never interpret partial enrollment as a successful experiment. Pilot
contrasts separate editor, language and generation and use no primary
positions. For each primary pair and domain require comparable successful
bases, both edits correct and unassisted in both arms, each edit faster
with EG, and at least 10% lower combined edit time. Follow the [proposed
gain criteria](../maintenance/HUMAN.md#what-would-count-as-a-gain)
in both cohorts and domains. Assess missingness, form and order effects
and prior exposure before interpreting even a passing count.

Cumulative cost starts at setup, orientation and the base at index 0,
then includes the two edits in their actual order. A negative difference favors EG.
Report the first lead, every reversal and the first lead that remains
through the last edit. The analysis reports exact binomial intervals
by tail inversion and paired median differences for comparable trials.
Reports include each role's clock, paired outcomes by first outcome
order and by the form assigned to EG, and the observed subset without
reported cues. Missing positions remain assigned to their original
strata. `possible_wins` shows the range if every missing position
failed or won. The registered win count still credits no missing pair.
Each matched pair uses both forms, so excluding a form altogether
leaves no paired estimate in that domain. Stratification shows the
sensitivity to which tool received which form. Do not replace the
full result with the best subgroup. The script supplies no automatic
adoption or release decision.
