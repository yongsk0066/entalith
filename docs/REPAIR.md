# Repair a proof under one goal

The [reader](../contracts/paused.ent) establishes that one reading is feasible. Its last step uses a split into two regions. At line 11, column 52, evidence for region B is missing. The reviewer still wants `Reader.GlobalBytes` at exposure 17. You can finish the split or prove that no feasible reading has a different public byte.

For [sampled decisions](SAMPLING.md), [repair a rejected list of survivors](#repair-one-narrowing-step) under the original schedule. Use [the optional producer](SAMPLING.md#ask-for-a-draft) for a new source or to resume a pause. Both paths require ordinary verification.

If the program or question changed, [compare two observation goals](#compare-two-observation-goals) or [forecast the affected project modules](PROJECTS.md#predict-an-edit). The proposed edit never selects a different question for a reviewer.

## See both routes

Use a trusted checkout with [the pinned toolchain](AUDIT.md#prepare-once) and Python 3.11 or later. Start at the repository root. If you already [prepared the default analyzer](EDITOR.md#prepare-the-analyzer), omit the preparation command and the `--prepared` arguments below.

```sh
work=$(mktemp -d)
bin/entalith-lsp prepare --prepared "$work/frontend"
cp contracts/paused.ent "$work/reader.ent"
bin/entalith-repair "$work/reader.ent" --expect reader17 --prepared "$work/frontend"
```

**Coverage.** Keep the existing witness, realization, cover, split and left summary. The [rule table](../review/challenges.toml) supplies `right`. An earlier summary from [another exposure](../contracts/stale.ent) would have the wrong type.

```text
claim branchB using right;
compose answer using join(seen, real, all, parts, a, branchB);
```

**Direct exclusion.** Keep the witness and realization. Derive feasibility and exclude a rival. The new route no longer uses `all`, `parts` or `a`. Review their removal in the diff. [The grammar](LANGUAGE.md#contract-grammar) requires one connected derivation. Both changes retain the comment about the interruption.

```text
compose seen1 using lift(seen, real);
claim absent using noRival;
compose answer using exclude(seen1, absent);
```

To compare these changes in an editor, use [Preview Proof Repairs or EntalithRepair](EDITOR.md#repair-and-hand-off). The IDE shows the source goal on hover. Selecting an independent goal binds the repair request. Confirm one diff, inspect the resulting buffer, save and verify.

## Select and verify the edited file

Here is a reproducible CLI selection of the coverage route. Inspect the saved preview. The selection command expects the full 64-character proposal ID. To choose direct exclusion, replace `"join"` with `"exclude"` in the selection expression. Keep the same input paths and options. Use a new file for each output.

```sh
bin/entalith-repair "$work/reader.ent" --expect reader17 --prepared "$work/frontend" \
  --json > "$work/preview.json"
python3 -m json.tool "$work/preview.json"
choice=$(python3 -c '
import json, sys
options = json.load(open(sys.argv[1]))["proposals"]
print(next(p["id"] for p in options if p["route"] == "join"))
' "$work/preview.json")
bin/entalith-repair "$work/reader.ent" --expect reader17 --prepared "$work/frontend" \
  --choose "$choice" --out "$work/fixed.ent"
bin/entalith verify "$work/fixed.ent" --expect reader17 --bundle "$work/fixed.vproof"
bin/entalith audit "$work/fixed.vproof" --expect reader17 --source "$work/fixed.ent"
```

Check for `ACCEPTED` and `AUDITED`. Coverage checks seven steps. Exclusion checks five. Both have the same `goal_sha256`. Their sources, derivations and packet digests differ. A reviewer can discard the analyzer, editor and producer and [repeat the audit offline](AUDIT.md#hand-off-a-proof).

The repair CLI always reports `approved: false`. Exit 0 means it found a preview, wrote the chosen copy or wrote explicitly requested counterexample data. Exit 2 means no complete edit was offered. Exit 3 indicates an invalid request, stale selection or setup error. No repair command creates a proof packet or overwrites an existing file.

## Keep the contract and revise the facts

Prepare the analyzer as [above](#see-both-routes). Keep the saved [join proof](../experiments/application/submissions/join-ent-base/proof.ent)
and select both questions yourself. A collector can propose measured rows.
Check their origin and interpretation separately. An answer copied from the
collector would defeat this comparison.

```sh
app=experiments/application
old="$app/join/base/goal.json"
prior="$app/submissions/join-ent-base/proof.ent"
new="$app/join/one/goal.json"
bin/entalith-repair "$prior" --prepared "$work/frontend" --refresh \
  --previous-expect "$old" --expect "$new" --review --out "$work/revised.ent"
bin/entalith verify "$work/revised.ent" --expect "$new" --bundle "$work/revised.vproof"
bin/entalith audit "$work/revised.vproof" --source "$work/revised.ent" --expect "$new"
```

Inspect the diff, then enter the route number. Enter alone cancels. Each
output must be new. The [staging step](../repair/refresh.py) uses the Lean
reader's token ranges to revise the epoch and equation occurrences.
When the new question has fewer equations, refresh removes surplus
records with their indentation and line endings. Adjacent comments
and blank lines stay in place.
A width adjustment to a mix is temporary. Recheck every digit and the
witness before offering an edit. The server binds the choice to the
original saved bytes and both question files. Only verification decides
the claim. To inspect without writing, omit `--review` and `--out` and
add `--json`. The report includes an [obligation graph](../repair/graph.py)
for the staged model. Its source digest can differ from the saved file
digest. The ordered premises and matches come from Lean assembly.

Refresh requires a complete earlier source with explicit evidence. It
preserves branch identities and order, input widths, projection, reading
and required answer. Review changes to those choices independently. For
an already edited model or a different goal use the [two-source comparison](#compare-two-observation-goals).

If the result is still unknown, offer **both** a new `.ent` path with
`--out` and a new `.json` path with `--counterexample` in the same
`--review` command. The selection writes just the chosen file. A
counterexample proposal names its judgment. Check the inputs and select
the intended judgment independently before verifying. Request a
[preservation derivation](CHANGE.md) separately. To constrain one
such derivation at several inputs, [select their images together](CHANGE.md#check-several-inputs-against-one-map).

For a loss, keep the same earlier proof and ask a second question.

```sh
loss="$app/join/two/goal.json"
bin/entalith-repair "$prior" --prepared "$work/frontend" --refresh \
  --previous-expect "$old" --expect "$loss" --review --counterexample "$work/conflict.json"
bin/entalith verify "$work/conflict.json" --claim conflict --expect "$loss" --bundle "$work/conflict.vproof"
bin/entalith-explain "$work/conflict.vproof" --previous "$prior" --previous-expect "$old" \
  --expect "$loss" --check 2 6 cause --check 2 2 required
```

The [explanation command](../bin/entalith-explain) checks each source or
audits each packet against its own question in a clean verifier workspace.
It captures both questions and both submissions together, then checks
their bytes, file identities and access again before returning. A
replacement during replay leaves the explanation `UNRESOLVED`.
The explanation remains advisory. Indices start at zero.
Here the old combination for bit 2 used rows 2 and 6. Each is required by every
factor of that bit. Only row 6 separates these two inputs. Repeat with
`--check 2 7 cause`. Both inputs still verify, but the explanation fails.

| Role | What the selected row must do |
| --- | --- |
| `first` | Occupy the first differing equation position in this branch |
| `used` | Have coefficient 1 in the earlier proof of this bit |
| `separating` | Take different values on the two current inputs |
| `cause` | Be both used and separating |
| `required` | Be used by every valid earlier factor of this bit |

Use a same-branch conflict on common input columns with the same linear
reading and an earlier observation certificate used by the final agreement.
The [diagnosis](../repair/diagnosis.py) supplies a bypass or a pair after
[deleting just that occurrence](../experiments/handoff/Deletion.lean).
An unused occurrence already has a bypass in the previous combination.
An explanation returns 0 on agreement, 1 on misattribution and 3 if
unresolved. It always reports `approved: false`. Approval belongs to the
independent proof checks.

## Compare two observation goals

A reviewer selects both questions independently. Here a writer reverses the stored bits of a [Rust literal](../experiments/application/registry/README.md). Keep only the declaration from the published revision. Use the same `work` directory as above.

```sh
app=experiments/application
prior="$app/submissions/registry-ent-base/proof.ent"
new="$app/registry/one/goal.json"
sed '/^certificate /,$d' "$app/submissions/registry-ent-one/proof.ent" > "$work/changed.ent"
printf '%s\n' 'compose result using agree over branches;' 'conclude result;' >> "$work/changed.ent"
bin/entalith-repair "$work/changed.ent" --prepared "$work/frontend" --expect "$new" \
  --previous "$prior" --previous-expect "$app/registry/base/goal.json" --generate \
  --json > "$work/change.json"
python3 -m json.tool "$work/change.json"
```

The two input sets overlap. The first reordered equation is row 0. The previous witness fails **current row 3**, the constraint that now fixes bit 3. The three combinations used only equations that survived. Inspect the diff and the proposal to transfer those three rows and replace the witness with `01000010`. Row numbers start at zero. Digits start at the least significant bit. To try the witness alone, add `--retain witness`. To start over, omit both previous paths. Without `--generate` a comparison reports impact and available components without assembling an edit.

```sh
choice=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["proposals"][0]["id"])' "$work/change.json")
bin/entalith-repair "$work/changed.ent" --prepared "$work/frontend" --expect "$new" \
  --previous "$prior" --previous-expect "$app/registry/base/goal.json" --generate \
  --choose "$choice" --out "$work/after.ent"
bin/entalith verify "$work/after.ent" --expect "$new" --bundle "$work/after.vproof"
bin/entalith audit "$work/after.vproof" --expect "$new" --source "$work/after.ent"
```

The [comparison](../repair/change.py) matches branch IDs and assumes equal-width columns have corresponding positions. It checks both interpreted models against their goals before comparing. The `impact` object separates the changed question, the written proof route and the need for a fresh decision. It records changes by position and the consumers of each branch. On shared columns, row reduction compares feasible sets by inclusion in both directions. A combined system checks whether they meet and whether the two public readings agree on that intersection. A width change leaves the correspondence unknown. Neither equal readings nor an unchanged route imply that the goal or proof is unchanged.

For each equal pair of coefficients and right-hand side, match its occurrences in order. A changed count disables that class. A combination using an unmatched equation must be rebuilt. Recheck each translated row against the current coefficients and affine constants. Check the witness independently. Never replace a written `gives` obligation with `observes`. Generate missing evidence only on request and check the assembled result again. Old inputs supply data, never a decision. [Rebuild the prior theorem or check a refutation](CHANGE.md) to send a separate proof. [Inference in projects](PROJECTS.md) has a separate canonical form.

For this two-source mode, first finish declarations with the new epoch and sizes. For a new branch family you can start with `compose result using agree over branches;` and `conclude result;`. The service neither edits the reviewer’s JSON nor migrates malformed headers.

## Repair one narrowing step

The reader has already measured candidate 1. Its last job should discard candidate 3. Try recording both 2 and 3 at line 21. Use the directory and analyzer from above.

```sh
python3 -ISB experiments/sampling/fixtures.py "$work/pair.wasm"
goal=goals/sampling/reader.json
sed 's/keep 2;/keep 2 3;/' contracts/sampling/early.ent > "$work/screen.ent"
bin/entalith-repair "$work/screen.ent" --prepared "$work/frontend" \
  --expect "$goal" --artifact "$work/pair.wasm" --json > "$work/screen.json"
python3 -m json.tool "$work/screen.json"
```

The [screen](SAMPLING.md#change-the-evidence-or-the-question) keeps exactly `[2]`. The proposal changes only the list between `keep` and `;`. Ticket 4, owner 9, the six-credit limit, the measured result and every proof step stay fixed. After inspecting the diff, select this edit and verify the new file.

```sh
choice=$(python3 -c '
import json, sys
p, = json.load(open(sys.argv[1]))["proposals"]
print(p["id"])
' "$work/screen.json")
bin/entalith-repair "$work/screen.ent" --prepared "$work/frontend" \
  --expect "$goal" --artifact "$work/pair.wasm" \
  --choose "$choice" --out "$work/retained.ent"
bin/entalith verify "$work/retained.ent" --expect "$goal" \
  --artifact "$work/pair.wasm" --bundle "$work/retained.vproof"
bin/entalith audit "$work/retained.vproof" --expect "$goal" \
  --source "$work/retained.ent" --artifact "$work/pair.wasm"
```

[Two generic theorems](../library/search/Retention.lean) give the unique successful list after a retention error and show that finishing that reservation preserves the issued count and search invariant. They concern one transition. The [analyzer](../language/SamplingReport.lean) checks the program and runs the entire edited schedule against the original question. The [editor service](../repair/sampling.py) checks the text boundary, earlier events and the new transition. A wrong owner, a failing later event or a rival that would leave the decision open blocks the suggestion. The [loose screen](../contracts/sampling/loose.ent) illustrates why removing a rival to force the answer would be unsound.

## Fix a certificate

This [seven-bit checksum](../experiments/checksum/README.md#which-seven-bits-suffice) constrains a flag even though many payloads are possible. The following edit gives the second branch an invalid witness of the right length. Use the directory and prepared analyzer from above.

```sh
sed 's/witness 1001001100000000;/witness 0001001100000000;/' \
  experiments/checksum/seven.ent > "$work/bad.ent"
goal=experiments/checksum/seven.json
bin/entalith-repair "$work/bad.ent" --expect "$goal" --prepared "$work/frontend" --generate
```

The producer finds `1001001100000000`. The mask and required reading stay fixed. The [manual reference](../experiments/editor/README.md#why-the-witness-matters) uses another valid payload. Omit `--generate` to see what evidence is missing without requesting candidates. To apply the generated edit, repeat the selection procedure with `--generate` on both requests, route `certificate` and the same checksum goal. Verify the copy against that goal.

[Binary row reduction](../repair/producer.py) supplies candidate digits. A [separate calculation](../repair/affine.py) checks widths, equations, observation, row combinations and contradictions. It keeps valid witnesses and factors. For `gives` it respects the stated projection as well as the required observation. For `agree over branches` it can add missing certificates to the existing family. Changing an answer, branch, equation, epoch or interpretation is outside this operation. [Kernel replay](SEMANTICS.md#public-observations) remains necessary.

For an explicit `agree` with a correct prefix, the same command can append missing premises. It introduces certificates and their `factor` or `contradiction` claims together. For example, if [the recovery proof](../contracts/recovery.ent) stops at `agree(left)` and omits the eastern certificate and its steps, inspect the proposed eastern claim and the added argument. Restore a referenced but undeclared certificate first. The service cannot infer the intended declaration from a dangling name or reorder an incorrect prefix.

A feasible witness can expose a conflict. If `boardA` in [the telemetry example](../contracts/family.ent#L19) declares `gives 01`, the witness `1000` satisfies the equations but projects to `11`. The preview reports the branch, position and both values. It keeps the declared value unchanged. If a feasible input yields a different public answer, check the observation and goal. A failed search alone establishes neither a counterexample nor impossibility. Try [a missing byte in two formats](../experiments/repair/README.md#a-missing-byte-in-two-formats) to see when one fewer parity bit makes the answer ambiguous.

## When to stop

- A missing declaration can prevent strict elaboration. Repair the reported syntax or model mismatch first. A wrong declaration is never permission to edit the goal.
- Reviewed contracts use the first blocked application or the completed root. A suggestion can reuse earlier proofs and introduce evidence from a rule whose premises already have earlier proofs. It does not search arbitrarily deep chains or replace the entire proof with a closed theorem. An unexplained gap, an overlong edit or an unconnected result is withheld. The [older plan grammar](REPLAY.md) remains inspectable.
- For a registered program rule with an image, supply `--artifact`. The ordinary type checker must compare the candidate's image with the reviewed constant. Unregistered execution traces receive no automatic edits. If a changed image returns 43 where the [claim](../contracts/neighbor.ent) expects 42, changing only the digest still fails. Correct the program or agree on a separate requirement. [The controlled experiment](../experiments/repair/README.md) tests both claims.
- A proposal ID covers the local input capture, selected goal, policy, generation option, route and exact proposed text. The CLI recomputes the preview before writing an exclusive copy. A selection can be repeated for another new copy while those inputs match. File identities and timestamps are local. Compare `proposed_sha256` and the goal, review and policy across machines, then request a fresh local ID. Editor offers additionally expire on use, supersession, invalidation or a document revision, including Undo. Reopen or request another preview when refused.
- Keep local files stable. A client or formatter can change line endings or save automatically. Inspect the saved bytes before handing off a proof. [File checks](../SECURITY.md#editor-installations) cannot exclude every concurrent change. Proposal IDs are local editing aids. Portable assurance comes from the proof under independently supplied inputs.

See the [matched tasks and boundaries](../experiments/repair/README.md) for what has been tested.
