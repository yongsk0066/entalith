# Use one proof in two files

A board exposes two flags. An alarm needs the parity of the pair, inverted. A maintenance indicator needs the second flag, inverted. A heartbeat comes from another device. Which conclusions survive a change in the board?

[Install the pinned tools](AUDIT.md#prepare-once) and run from the checkout root. The example uses local files only. It needs no editor, generated Lean, build script from the author or running service.

```sh
work=$(mktemp -d)
bin/entalith project contracts/board/project.json --expect goals/board/roots.json \
  --bundle "$work/board.vproof"
bin/entalith audit-project "$work/board.vproof" --expect goals/board/roots.json
```

Expect `ACCEPTED` followed by `AUDITED`. The reviewer independently fixes `Alarm.alarm = 1`, `Service.service = 0` and `Pulse.alive = 1` in [the selection](../goals/board/roots.json) and its sibling goal files. `Board` is a local lemma. It cannot authorize or change a root. A successful project verifies every listed module, including the lemma's own conclusion.

## Follow an edge

Here is [the producer](../contracts/board/Board.ent).

```ent
module Board;
import affine;
contract flags = unique bits 11 at 42;

branch pair id 3 inputs 4 {
  equation 1100 = 1;
  equation 0011 = 0;
  project 1111 xor 0;
  project 0011 xor 1;
  observe 10 xor 0;
  observe 01 xor 0;
}

claim reading using infer(pair);
bridge both using observe(reading);
compose display using agree(both);
conclude display;
```

Take the bits from left to right. The first two inputs have different values and the last two agree. Four assignments satisfy those equations. Their total parity is always one. The second projection inverts the parity of the last two, also giving one. The two `observe` rows here display both values.

The [manifest](../contracts/board/project.json) makes `reading` public. This is a proof of `Raw`, the unique projection before either view. [Alarm](../contracts/board/Alarm.ent) has its own `observe 11 xor 1;` row and uses the exported term directly.

```ent
claim flags using borrow(Board, reading, pair);
bridge signal using observe(flags);
compose result using agree(signal);
conclude result;
```

[Service](../contracts/board/Service.ent) uses `observe 01 xor 1;`. Both consumers specify the equations and projection they depend on. Entalith compares the actual closed Lean type including the epoch, branch identifier, input width, rows, constants and projected value. Matching labels or matching displayed bits are insufficient. Each consumer then proves the bridge to its own view and accounts for its branches. [Pulse](../contracts/board/Pulse.ent) uses no board premise.

## Predict an edit

Keep the earlier packet and the same questions. Advance only the provider's epoch. Save the [forecast](../repair/project.py) **before** verifying the new project.

```sh
cp -R contracts/board "$work/forecast"
sed 's/at 42/at 43/' contracts/board/Board.ent > "$work/forecast/Board.ent"
bin/entalith-lsp prepare --prepared "$work/frontend"
bin/entalith-repair --project "$work/forecast/project.json" --expect goals/board/roots.json \
  --previous "$work/board.vproof" --prepared "$work/frontend" --json > "$work/plan.json"
```

The first changed token in `Board` is `42` at line 3. Both `Alarm` and `Service` read `Board.reading`. Only `Pulse` is a candidate for an unchanged proof. The forecast uses parsed records, current imports and independent questions. A change of environment, unavailable dependency or unrecognized edge can force `unknown`, counted as a recheck. Even a candidate must pass replay.

Save the answer from a fresh verification. This example deliberately exits with 1. Compare the two records.

```sh
status=0
bin/entalith project "$work/forecast/project.json" --expect goals/board/roots.json \
  --json > "$work/post.json" || status=$?
test "$status" = 1
bin/entalith-repair --project "$work/forecast/project.json" --expect goals/board/roots.json \
  --previous "$work/board.vproof" --compare "$work/plan.json" "$work/post.json" --json
```

Expect `statement` for the new board, `unproved` for each consumer and `same` for the rechecked heartbeat. `missed` and `excess` are empty here. `first` identifies `Alarm` on line 13 and the definition at `Board` line 14. [The earlier whole-module forecast](../experiments/projects/README.md#predict-before-checking) overestimated work when only a local view changed.

For a complete local observation provider the current [forecast](../repair/exports.py)
compares the consumed projections individually. It checks the derivation
shape, branch, ordered equations, both offsets, input and row combinations
before comparing the full records. It can hold propagation at an unchanged
projection even if a different export or the local view changed.
Imported proofs, unrecognized derivations and failed checks fall back to
conservative propagation. In the [comparison](../experiments/handoff/exports.json),
all 53 affected visits out of 124 were predicted, with zero excess.
A separate two-export case found 12 affected visits out of 24.
The earlier schedules predicted 55 and 15 respectively.
Every module was checked. A more precise work list alone saves no
kernel checks. The `consumption` field follows the edges actually
reported, including chains through a re-export and unmatched lookups.

Both commands from `entalith-repair` return `approved: false`. They compare data supplied by the caller. The comparison checks the earlier selection and source digests, the replay policy and the first failure against the module results. These consistency checks cannot authenticate either report. Independently audit previous evidence before relying on its origin. A separate verification or audit must establish the new answer.

## Break the binding

Change the producer's epoch while keeping both consumer questions fixed. The following check exits with status 1.

```sh
cp -R contracts/board "$work/next"
sed 's/at 42/at 43/' contracts/board/Board.ent > "$work/next/Board.ent"
bin/entalith project "$work/next/project.json" --expect goals/board/roots.json \
  --reuse "$work/board.vproof" --bundle "$work/next.vproof"
```

The first failure is in `Alarm.ent` on line 13. The earlier proof now lives at epoch 43. Its declaration is on line 14 in `Board.ent`. Both consumers fail. The heartbeat still checks and there is no `next.vproof`. Use `--json` for the full edge and source location. `first` identifies the first failure in the approved order. A module's `failure.cause` follows a failed dependency, including a re-export. For an existing proof of a different type, `failure.declaration` points to its definition. A local failure such as a missing conclusion has no imported premise, even when the last line contains `borrow`. [Launcher refusals](AUDIT.md#identify-a-submission) identify the inputs available before checking stopped.

Restore the original epoch and change one projection coefficient instead. This time expect `OPEN` and exit 2.

```sh
sed 's/project 1111/project 1110/' contracts/board/Board.ent > "$work/next/Board.ent"
bin/entalith project "$work/next/project.json" --expect goals/board/roots.json \
  --reuse "$work/board.vproof"
```

The equations no longer determine the first projection row. The feasible inputs `1000` and `1011` give different readings. With the changed projection in the consumer questions too, **no unique alarm value exists**. Yet the second flag is still fixed. The service can use [a direct certificate](../contracts/repaired/Service.ent) for that observation. [Independent proofs](../experiments/projects/Fork.lean) establish both conclusions. Failure to find a proof by itself would only leave the obligation open.

```sh
bin/entalith project contracts/repaired/project.json --expect goals/repaired/roots.json \
  --bundle "$work/service.vproof"
bin/entalith audit-project "$work/service.vproof" --expect goals/repaired/roots.json \
  --source contracts/repaired/project.json
```

This handoff covers **only Service under the revised question**. It cannot be audited as a solution for the three original roots. The [repair comparison](../experiments/projects/README.md#repair-one-consumer) also checks the new service proof while retaining the broken alarm and the independent heartbeat. The whole project still fails.

## Export only the projections

A provider may have no display of its own. [This version of Board](../contracts/group/Board.ent) starts with `contract measurements = projections;`. It proves two facts together. One branch says `inputs 4 at 42` for the flags. Another says `inputs 2 at 6` for the heartbeat. Each ends after its `project` rows. The [manifest](../contracts/group/project.json) exports both claims. The same three independent questions still apply.

```sh
bin/entalith project contracts/group/project.json --expect goals/board/roots.json \
  --bundle "$work/group.vproof"
bin/entalith audit-project "$work/group.vproof" --expect goals/board/roots.json \
  --source contracts/group/project.json
bin/entalith verify contracts/board/Pulse.ent --expect goals/board/Pulse.json
```

The first two commands check and audit all three consumers. The last verifies the heartbeat alone using the original [local calculation](../contracts/board/Pulse.ent). The [group version](../contracts/group/Pulse.ent) borrows that same fact from Board. Its proof now depends on Board even though its goal is unchanged.

A group has one to eight branches. Each needs a distinct epoch and branch ID pair and exactly one `claim` using `infer`. Export every claim. The checker proves their conjunction in claim order, or the claim itself for a single branch. It rejects `observe`, `conclude` or a reviewer root here. A failed module exports nothing, even if its first step checked. Keep independent evidence in separate modules when the conclusions must survive different failures.

## Choose the files

| Who supplies it | Format and interpretation |
| --- | --- |
| Reviewer | [`entalith.roots/1`](../goals/board/roots.json) fixes `profile`, an ordered `modules` list and nonempty `roots` of `module` and `contract`. Each root reads a sibling `Module.json` in the selected schema. |
| Reviewer, alternative | [`entalith.roots/2`](../goals/board/scoped.json) fixes the profile and public roots. A separate sibling [`reads.scope.json`](../goals/board/reads.scope.json) grants permission to read a finite set of modules. |
| Author | [`entalith.project/1`](../contracts/board/project.json) lists the modules in verification order. Each has `name` and `exports`. A module reads one sibling `Module.ent`. |
| Reviewer installation | The [complete lock](../review/inputs.toml), policy and installed Lean revision are independent of both sets of files. |
| Issuer | [`entalith.proof/2`](#hand-off-a-project) binds the selected roots and the full evidence graph. |

Choose one profile per project. It fixes the format of every selected goal. If the formats disagree, the diagnostic names the goal file and the format required by the profile. This page uses [`observation`](LANGUAGE.md#write-a-contract). For a graph of encoder and reader proofs use [`codebook`](CODEBOOK.md). For a certified graph and a question about one vertex use [`address`](ADDRESS.md). Choose a directory for each manifest. File references are derived from the reviewer's names. There are no path fields, search paths, plugins or project-provided commands. Keep the two sets separate when they come from different people. Use regular files for sources, goals and manifests, as well as packets passed to `audit-project` or `--reuse`. The reader refuses a symlink at the final component. The reviewer chooses and protects the parent directories. A capture reads each file once. Use an immutable checkout if simultaneous changes are possible.

- Use ASCII JSON with exactly the fields shown. Duplicate keys and unknown formats fail. Use one to sixteen modules, each named by an ASCII letter followed by letters, digits or underscores, at most 64 characters total. Names that differ only in case cannot designate distinct modules. List each root once. Match the header and the selected contract name exactly.
- With `roots/1` the manifest must match the entire reviewer list in order. Renaming, splitting or reordering helpers requires a new list. With `roots/2` the manifest must use a subset of the permitted names and include every root. Both checks precede any sibling source read.
- In an observation project each module exports zero to eight distinct, explicitly named projection claims. It can export an earlier proof again under its own claim name. Every module must be reachable from a selected root. Each import must point backward. The rule prohibits cycles and forward references.
- Each manifest and each source has a 16,384-byte limit. Each goal has a 65,536-byte limit. The existing [contract limits](LANGUAGE.md#contract-grammar) also apply per module. The packet limit is 8,388,608 bytes. Use a new file for `--bundle`.
- `claim name using infer(branch);` asks for a feasible input and row combinations for **every** projection bit. A fixed pivot order chooses one representation. Contradictory equations or an undetermined row leave this inference open. Explicit certificates and impossibility proofs remain available.
- `claim name using borrow(Module, export, branch);` requires a checked projection from that module for this branch. Use `bridge` and `compose` as usual. Only a project can resolve an import. A standalone [contract](LANGUAGE.md#write-a-contract) can use `infer` on its own branches.

## Allow a helper to move

Each directory of `roots/2` questions has one `reads.scope.json`. Use separate directories for different permissions. A grant permits a read even if the current graph has no use for that name. Narrowing the set changes the selection identity and requires fresh evidence.

The [grouped implementation](../contracts/group/project.json) keeps two proofs in `Board`. The [split version](../contracts/split/project.json) also uses `Clock`. A reviewer who accepts either layout can authorize five names once, leaving the same three questions in [scoped.json](../goals/board/scoped.json). To try both in the work directory above, run

```sh
for layout in group split; do
  bin/entalith project "contracts/$layout/project.json" --expect goals/board/scoped.json \
    --bundle "$work/$layout-scope.vproof"
  bin/entalith audit-project "$work/$layout-scope.vproof" --expect goals/board/scoped.json \
    --source "contracts/$layout/project.json"
done
```

A `roots/2` selection always reads `reads.scope.json` from the reviewer's directory. The file contains `format` set to `entalith.reads/1` and `modules` with one to sixteen explicit names. No wildcards or path fields are allowed. Each permitted name allows the author to request the corresponding sibling source, even if the current layout leaves that permission unused. Protect the directory accordingly. Use `roots/1` to pin the exact list and order.

In the `roots/2` report with `--json`, `roots_sha256` identifies the ordered questions including their goals. `reads_sha256` identifies the sorted permission set. `selection_sha256` commits to both and `project_sha256` identifies the actual ordered manifest and sources. Permuting a grant leaves the permission set intact. Adding or removing even one unused name invalidates a handoff under that selection. Both layouts require a fresh check. In [seven layouts](../experiments/projects/SCOPE.md) we made six changes to the ordered list or two to the set. One layout retained permission for a helper it no longer needed.

## Hand off a project

For an offline review, obtain a trusted installation, the root selection and its questions independently. Receive the packet from the author. If you also have an independent checkout of the project, add `--source contracts/board/project.json`. This checks the exact manifest and source bytes. The independent questions use their canonical JSON identity.

```sh
bin/entalith audit-project "$work/board.vproof" --expect goals/board/roots.json \
  --source contracts/board/project.json --json > "$work/audit.json"
```

The packet contains the original manifest, the ordered source text, canonical selection, profile dependencies, complete review identifier, compiler revision, policy and module reports. Each report includes the checked steps, named imports, exported facts, supplied or inferred witnesses, assumptions, dependency names and source spans. Work counters and hints are outside the evidence. The packet contains no executable module. Its contents can disclose your source and questions.

The auditor reconstructs the goal and every proof from the approved files and embedded sources. It expands imports, starts a new kernel per module and compares the entire canonical packet, including the root list and evidence graph. A missing edge, a different review or any changed byte fails. A digest identifies data. Authenticate the goal and the installation separately. See the [trust boundary](../SECURITY.md).

### When to separate the proofs

If the requested views together distinguish all projected values, [a theorem for any nonempty family](../experiments/projects/README.md#when-do-the-answers-recover-the-shared-fact) explains when proving all their answers is equivalent to proving a shared projection. The alarm and maintenance views satisfy this condition. A maintenance view alone cannot distinguish changes in the first flag.

If two answers can survive different losses, sharing a stronger lemma can hide a useful partial result. In the [checksum example](../experiments/checksum/README.md#recover-two-fields), a damaged record can leave only one of two flags determined. The verifier refuses to issue the pair. A certificate for that one observation can still succeed against its original question for the damaged record.

## Recheck an edit

For repeated edits, start a session. On the [seven-request sequence](../experiments/projects/README.md#what-paid-for-itself) a session beat separate commands in all five pairs. Pass `reuse` when you want a comparison with earlier evidence. This extra input saved time in two of five pairs. The paired median cost rose by 0.099 s. After omitting the first request, which had no prior packet, the paired median saving was 0.036 s. The auditor always starts from scratch.

`--reuse` is an optional proposal from a prior format-2 envelope. For observations it can supply a feasible input and a row combination for each output, subject to [fresh checks](REUSE.md#recheck-a-project). Its claimed change summary is advisory. Codebook and address proofs have no projection recipe. Audit the original separately if its provenance matters. An incompatible inventory is a miss. Malformed envelopes and ill-shaped candidate data can be refused. Omit the option to start without hints.

```sh
bin/entalith session --json > "$work/edits.jsonl" <<REQUESTS
{"project":"contracts/board/project.json","expect":"goals/board/roots.json","bundle":"$work/start.vproof"}
{"project":"contracts/board/project.json","expect":"goals/board/roots.json","reuse":"$work/start.vproof","bundle":"$work/repeat.vproof"}
REQUESTS
cmp "$work/start.vproof" "$work/repeat.vproof"
```

Inspect `build` for compiled and restored imports, `work.recipes` for reused projection calculations, `work.kernel` for replay and term sharing inside this graph, and `report` for the new decision. A [session](SESSION.md) retains compiler products only. Sharing checked terms ends with the graph. A separate `audit-project` always starts fresh. See [the measurements](../experiments/projects/README.md) for costs and exclusions.
