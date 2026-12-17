# Instructions for a participant

Use only your own study directory. Work through one released folder at a time. Use the same installed toolchain, library and manual throughout. Do not read another block's files or solicit proof help. Record any earlier exposure, extra commands, assistance or difficulties. Use the study log for every calculation, collector, checker and proposal request. Keep attempts and diagnostics even after a correction.

## Orientation

Two encodings of the same [clock status question](../../goals/board/Pulse.json) are supplied. Read [the explicit contract](orientation/status.ent), [its direct Lean counterpart](orientation/Study.lean) and the [view theorem](../../library/binary/View.lean). Each proves existence and agreement. The input bits can differ even when the answer is fixed. Only the stated model and reading are in scope.

Read binary text left to right from column **zero**. A Lean natural encodes the first column as its low bit. Thus `10` encodes 1, `01` encodes 2 and `11` encodes 3. The first equation contributes bit zero of `rhs`. Use the same convention for offsets, biases, answers and combinations of equations. A `mix` row chooses which equations to add by exclusive or to obtain a public output row. Each selected right side also contributes to the value, along with the two stages of offsets. Check an actual input as well. See [the structures](../../library/binary/Observation.lean) and [contract syntax](../../docs/LANGUAGE.md).

## One folder

Run commands from your assigned top directory. The coordinator supplies `kit`, the role and condition in `task.json`, a read-only `question`, and an `answer` directory. Each change starts from the same block's **base** even if the other change has already been seen.

```sh
run=kit/experiments/maintenance/attempt.py
d=1/base
cat "$d/task.json" "$d/question/input.json" "$d/question/goal.json"
```

1. Read [the task](TASK.md), the current Rust sources and the collector. The shared materials are under `kit/experiments/application/join` or `kit/experiments/application/registry`. Before running any checks, write `prediction.md` in this folder. Preserve it. As a recipient, make this prediction from the independent question before reading `answer`. Describe the expected effect on the reading and on the use of prior evidence. If uncertain, say what needs testing.
2. Run `python3 -ISB "$run" "$d" observe`. Check both selected and negative inputs and the result over the whole stated domain. Inspect the function and justify the model and the field being read. If you need arithmetic checks on individual values or columns, write `arithmetic.py` in the folder and run `python3 -ISB "$run" "$d" arithmetic`. It runs with the folder as the working directory. Use it only for checking your reasoning. No search for certificates, proof generation or edits by script.
3. On each change the author runs `python3 -ISB "$run" "$d" stale` against the untouched base and records the refusal. This tests the binding. Find the first changed equation or other relevant data premise beyond any epoch change. Explain the impact on the public reading.
4. For a guaranteed answer the author writes `answer/Study.lean` for LG or LX, or `answer/proof.ent` for EX or GE. Use `Study.result` at the selected type for Lean. In every explicit arm write your own model and proof, including witnesses and combinations. Ordinary Lean tactics and library facts are available. Keep the strict constructive policy. No inference command, certificate generator or scripted edit is permitted in LG, LX or EX. GE has the additional option below.
5. Run `python3 -ISB "$run" "$d" proof`. This verifies once and, for Entalith, writes `answer/result.vproof`. Use a fresh submission after failure. For a loss, submit only `answer/pair.json` as specified in the task and run `python3 -ISB "$run" "$d" pair` instead. Check the actual program for the two assignments. Every extra attempt is timed.
6. The author writes `answer/diagnosis.md` last. Include the conclusion, first changed data premise and its consequences, measurements, proof or counterexample, limitations, attempts and assistance. Mention any accepted or discarded suggestion. A failed search is inconclusive.
7. The recipient gets the original question separately. Follow steps 1 and 2 independently. Inspect the supplied source before use, particularly Lean. Run `proof` for the exact supplied evidence or `pair` for the two inputs. The recipient's `proof` action audits the packet with the independent goal and exact source or recompiles and replays the direct theorem. Write `decision.md` in the folder last. Give the answer, diagnostic, checked evidence, program observations, assumptions and any disagreement in your own words.

Begin each diagnosis and decision with a short line to make the reported quantities explicit. Use `unique BITS row N` or `conflict LEFT RIGHT row N`. Substitute the actual public readings for the bit strings. Replace `N` with the first changed equation index or `base` on the original. On the clock example the line would be `unique 1 row base`. Follow it with the explanation.

All positions in the diagnosis and decision use zero-based indices. Include the old and new row or an explicit insertion or deletion. Delimit the observation by its bit width and epoch. If blocked, leave the available work, cause and help received in a written report.

## GE author only

Manually write `model.ent` beside `prediction.md` with the new contract, branches and desired composition. You may use `compose result using agree over branches;` followed by `conclude result;`. Review the differences and the proposed data before selection.

```sh
python3 -ISB "$run" "$d" preview
python3 -ISB "$run" "$d" apply "$proposal"
```

Set `proposal` to the complete ID you chose. For an edit, these commands include the base source and its separately supplied goal. Append `--fresh` to both to ask for a proposal from scratch. Applying writes a new `answer/proof.ent`. A proposal has no approval. Inspect it and run `proof`. For a proposed conflict, inspect the inputs, write the common pair format by hand and run `pair`. Record any manual fallback. See [repair](../../docs/REPAIR.md) and [evidence transfer](../../docs/CHANGE.md).

## What to report

Write in English. The short predictions, diagnoses, decisions and successful proof or pair may be published anonymously. Omit personal details, local paths, system identifiers and internal instructions. Use relative file names if needed. Include observations, arithmetic and conclusions that can be checked from the task files. Report setup and prior experience separately in `ready.md`.

The collector, Rust toolchain, captured input and their connection to the running program are measurement assumptions. The proof checks the selected finite model. Keep this distinction explicit. Give the exact answer and coverage even if another assignment produces the same answer. Stop on a missing prerequisite or a suspected false approval and record the incident. Do not change the question, the supplied checker, the recorded prediction or the conditions of an earlier trial.
