# Independent author and recipient

Use the [frozen design](../projects/AUTHORING.md). A new author and a separate recipient work in fresh agent sessions in separate directories. They use the [0.7.0 public sources](https://github.com/yongsk0066/entalith/tree/d1d3dd594c54c5cab27b43c8ef2a2e00cce81e01) and its approved Lean installation. Record any earlier familiarity with the tools and applications. An agent can know examples through training. Directory separation and instructions to avoid undisclosed files are procedural controls. This is a single participant on one host. Human performance remains unmeasured.

## Preparation

1. Record platform, tool versions, installed components and the time to obtain and check the installation. Train only on the [status workflow](../status/README.md), including its changed program. Use the same public manual, library facts and compiler for each route.
2. The author repeats the [selection](SELECTION.md) from the pinned registry and screens the candidates without trying a proof. Record any disagreement before opening the task. The coordinator checks the build, finite domain and observations before scoring. Preserve unsupported operations, even if another representation works.
3. Obtain the [attempt recorder](attempt.py), [direct comparison](direct.py) and [counterexample reader](pair.py) under `experiments/application/`. These study scripts are the only additions to the release installation. The direct comparison uses the existing [kernel driver](../authoring/Compare.lean). Inspect every Lean or Rust file before compiling it. Use the public test input and task instructions for the active round only. Neither the study scripts nor submitted proof files may change the verifier.

## Order and timing

| Application | First route | Changes | Second route | Changes |
| --- | --- | --- | --- | --- |
| Interrupted join | Entalith | one then two | Direct Lean | two then one |
| Registry selection | Direct Lean | two then one | Entalith | one then two |

Each route starts at the base input. Each change starts from that route's base submission. Do not carry files from one route to the other. Report the repeat exposure. Record expected effects before running the tests. Keep the initial implementation and negative input, every failed candidate, compiler or verification diagnostic, changes to the proof and final diagnosis. Include the time spent acquiring inputs, integrating the real program and authoring the evidence separately. Keep earlier answers and machine-generated suggestions out of the primary comparison.

The clock starts when the coordinator releases the current task and notifies the author. Hand off the submission to the recipient through the coordinator. Stop at the first recorded independent reproduction of the correct decision and the relevant premise. Charge queueing, communication, compilation and errors to the arm. Mark any incorrect submission and continue from it within the time limit. Record non-study interruptions separately. Limit the initial round to 120 minutes and each change to 60 minutes. Score timeouts at the cap as failures. Publish paired times and the median by domain. One failure, an unequal scope or help with a proof prevents a savings claim for that comparison.

## Submission

- Keep the independent `goal.json` unchanged. Use ordinary Entalith source with explicit proof evidence or a direct Lean source defining `Study.result`. The direct theorem must pass replay at the exact independently decoded type under the same axiom policy. Use the facts available through `library.binary.View`. No edits to the goal, verifier, library or interpretation are allowed.
- For the primary measurements write the evidence yourself. No generated answers, inference of a certificate with `infer`, proof suggestions, source translation, other agent assistance or private adapters. Ordinary checking, library computation, closed proof tactics under the approved policy and independent evaluation of a supplied input are permitted. Record every question and response. If proof help is required, stop and mark the arm assisted. Report later automation separately.
- Rerun the previous submission on the changed goal. For a successful replacement supply the proof, any Entalith packet and a short explanation of the changed premise. If the claim fails, explain exactly why. A type error or stale packet alone is insufficient. For a conflict supply two compatible inputs producing distinct public results. In `pair.json` the `left` and `right` entries each contain `id` (an integer branch ID) and `bits` (a string in goal column order). Use the original task's input and output conventions. A counterexample can be checked independently of both proof routes.
- Compare the finite interpretation with actual observable results, including the negative control. State which link to the executable remains a measurement or an assumption. Record unsuccessful build or execution attempts separately. Only the ordinary data verifier may issue a packet.
- Supply the recipient with the original question and inputs separately from the author's submission. The recipient reproduces the relevant program observation, checks any counterexample and audits the submitted evidence from a clean process. No access to the author directory, prior verification outputs or expected decisions. The recipient writes a decision and diagnosis before the coordinator compares them with the independent reference.

## Record every command

Use a fresh private directory for each `--log`. The following are command forms. Set `input` to the current question directory and `work` to a private directory holding the candidate. Run from the installed source root. Supply only the commands that apply to the selected route and result.

```sh
study=experiments/application/attempt.py
python3 -ISB "$study" verify "$work/proof.ent" --expect "$input/goal.json" \
  --bundle "$work/result.vproof" --log "$work/verify-1"
python3 -ISB "$study" audit "$work/proof.ent" --expect "$input/goal.json" \
  --bundle "$work/result.vproof" --log "$work/audit-1"
python3 -ISB "$study" direct "$work/Study.lean" --expect "$input/goal.json" --log "$work/direct-1"
python3 -ISB "$study" conflict "$work/pair.json" --expect "$input/goal.json" --log "$work/pair-1"
```

Log any other compiler invocations, observations, predicted effects, integration scripts and changed lines in the round record. Keep raw logs and paths private. Publish sanitized attempt records, failed source where permitted and content digests. Count changes from the base using nonblank, noncomment source lines and record the proof portion separately. Use the larger side of each replaced block. Record the cost of discarded drafts separately from the final edit. Track all extension work outside these primary trials.
