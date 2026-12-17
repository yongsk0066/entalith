# Verify and audit a contract

A proof reviewer chooses three things independently of the submitted file. Use an approved Entalith checkout and [input lock](../review/inputs.toml), a trusted Lean installation and an expected goal. A producer can send a `.vproof` bundle with all candidate data. A reviewer never needs to run the producer.

## Prepare once

Install Python 3.11 or later and [elan](https://github.com/leanprover/elan/releases). Use an independently obtained checkout of the revision under review. From its root, run the following while installation is permitted.

```sh
elan run --install "$(cat lean-toolchain)" lean --version
```

The driver uses an installed Lean 4.36.0 with revision `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`. It looks under the selected elan home or accepts `--lean-prefix` with the installation directory containing `bin/lean`. A matching revision string alone cannot authenticate binaries. You can run the source CLI as `bin/entalith` or `python3 -ISB bin/entalith`. No Lake build, network access, Git checkout of an application or solver installation is required for local goals after setup.

To install a smaller CLI, check a downloaded verifier, recover from an interruption or exchange packets across platforms, follow the [installation rehearsal](../experiments/distribution/README.md). The [release walkthrough](../experiments/application/HANDOFF.md) supplies twelve examples.

## Identify a submission

`goal_sha256` names the canonical JSON value of the independently selected goal. A registered goal uses `{"challenge":"reader17","format":"entalith.reviewed/1"}`, for example. The [decoder](../tools/goals.py) retains immutable canonical bytes and, for an external observation goal, the original bytes for [a second decoder](REUSE.md#where-meaning-lives). A formatting change to the goal file preserves this identifier. Errors after selection also carry it. Errors before a successful selection cannot name a decoded goal.

`inputs_sha256` identifies [the complete replay inputs](../tools/evidence.py). It covers the goal digest, exact decoded request (source including line endings, model, registry entry, image and type-only flag), review lock digest, Lean revision and policy. The review pins the approved import hashes. The launcher checks the sources it stages. Lean returns the decoded request even on failure and the launcher compares every field before associating the result with a submission. A launcher error can precede a replay identity.

After selecting the goal and reading all submitted files, a launcher refusal includes `source_sha256` for one supplied source, `sources_sha256` in argument order for a batch, `artifact_sha256` for a supplied image and `bundle_sha256` for an audit input. The digests identify the bytes received, even if a packet is malformed or the image fails comparison. Such a refusal has no `inputs_sha256`, `matched_image` or checked prefix. A file read failure can occur before this capture is complete.

A launcher refusal reports the policy, Lean revision and `review_sha256` once it has a valid review. A [project](PROJECTS.md) adds `selection_sha256` after reading the independent roots. An external source capture adds `manifest_sha256` after reading the manifest and `sources_sha256` after reading all module bytes. `project_sha256` binds a decoded project to its exact manifest and sources. An incoming audit packet or proposal can add `bundle_sha256` or `reuse_sha256` as soon as its bytes are available. The launcher never reopens a file to reconstruct a digest. Treat the reason string as an explanation for people. Match the status, identifiers, command and approval field in automation.

An audit reconstructs the same proof inputs as verification. The command, bundle identity and any additional local comparisons are separate. A digest is an identifier. Approval requires fresh replay. Version 1 bundles still require an exact review match. Use the original approved installation to audit older packets, or verify the source again under this review and issue a new bundle.

For successive edits, [start a review session](SESSION.md). Each line selects its own source, mode, independent goal and optional image. A session can issue a packet, and a new process always performs `audit`. The build inventory and command sequence stay outside the canonical receipt.

For [projects](PROJECTS.md#hand-off-a-project), select a goal per public root independently. `selection_sha256` binds the profile, ordered root and contract names, canonical questions and permission to read modules. With `roots/1` that permission fixes the full module order. A [`roots/2` selection](PROJECTS.md#allow-a-helper-to-move) binds a finite permission set and separately reports `roots_sha256` and `reads_sha256`. `project_sha256` binds the precise manifest and ordered source texts. Compare these separately from the complete review, module-level derivations, source spans and `bundle_sha256`. Only `audit-project` accepts project evidence. Neither command treats the other format as a fallback.

### Compare the development checkout with 0.9

[Cross the two installations](COMPATIBILITY.md) before replacing a working one.
The verifier package and packet formats still match 0.9. The experimental
[preparation route](PREPARATION.md) and the editor require separate review.

### Upgrade from 0.8

Keep the [previous review](VALIDATION-080.md) for old evidence. The [compatibility table](../experiments/distribution/README.md#compatibility) and [eight migrations](../tests/upgrade.py) describe which inputs to retain, which fields changed and where each review must refuse an old packet. Formats 1 and 2 retain their separate roles. To obtain a new decision, approve the new definitions and policy, check the intended source and goal and issue a new packet. Prepare an analyzer in a new directory.

Choose a separate [preservation or refutation](CHANGE.md) explicitly. The ordinary question does not change when a recipient omits `--claim`. Only `preserve` accepts `--previous-expect`. It requires both independent questions. [Relative addresses](ADDRESS.md) use the project entry point and a reviewed graph import. For an address import, `modules[].edges[].subject` names the local focus.

### Upgrade from 0.7

The [0.7 review](VALIDATION-070.md) remains necessary for 0.7 packets. For a fresh decision, approve this checkout and its lock, keep the intended goal and source, run `verify` or `project` and audit the newly issued packet. Prepare a new analysis installation for the matching client. The [two-way check](VALIDATION-080.md#reproduce-seven-migrations) covers both evidence formats.

Tools that read project reports must use `modules[].edges[].subject` in 0.8. This field names the local branch for observations or the local filter for a codebook. In 0.7 its name was `branch`. The project envelope still uses format 2. Leave old packets intact and audit them with their original installation.

An ordered `entalith.roots/1` selection retains its meaning. To let a helper move, choose [a separate read scope](PROJECTS.md#allow-a-helper-to-move) explicitly. Distribute the independent questions and `reads.scope.json` to the recipient. Reordering this set alone preserves the selection. Changing permissions requires another review.

### Upgrade from 0.6

Keep the approved 0.6 installation for its packets. Version 0.7 has a [new review](VALIDATION-070.md#compare-with-06), a separate observation entry point and a new project format. It retains the meaning of the earlier single-file goals, policies and `entalith.proof/1` packets. Review each independent goal again, run `verify` with the intended source and any image, then `audit` the new packet. Prepare a new analyzer directory for the matching clients. [Reproduce six migrations](VALIDATION-070.md#reproduce-six-migrations) to see which fields change.

Choose a [root list](PROJECTS.md#choose-the-files) before combining files. Approve each question and the module order. Issue a new `entalith.proof/2` packet with `project` and check it with `audit-project`. A format-1 packet cannot stand in for an exported lemma. A previous project can suggest a calculation through `--reuse`. It cannot attest to the new decision.

### Upgrade from 0.5

The packet format, proof language, policy and interpretation of existing goals are unchanged. Version 0.6 adds an optional session command and revises the [reviewed inputs](VALIDATION-060.md#repeat-the-checks). Use the matching CLI and clients. Prepare a fresh analyzer, in a new directory if you specified its location.

Audit an old packet with the trusted installation that produced it. To migrate, review the goal again, provide the exact source and any intended image, and issue a new packet with `verify` or [a session](SESSION.md#issue-and-independently-audit). Then run `audit` under the same new review. [Compare the migrations](VALIDATION-060.md#compare-with-05). Never substitute a new lock digest in an old receipt.

### Upgrade from 0.4

The existing plan and contract sources still use their original entry points. [Sampling](SAMPLING.md) adds a new profile and an independent goal format. Internal submissions now carry one typed subject. The public packet format remains `entalith.proof/1`. The [review lock](VALIDATION-050.md#repeat-the-checks) and installation identity changed. Prepare a fresh analyzer and use the matching client code.

Audit a 0.4.0 packet with its original trusted checkout. For a new approval, supply the same source, independently selected goal and any required executable to `verify` under 0.5.0. Write a new packet and use `audit` on it. [Compare five migrations](VALIDATION-050.md#compare-with-04), including the one changed proof dependency. Changing a digest in the old packet cannot perform this migration.

### Upgrade from 0.3

The contract and goal formats, policy and proof rules are unchanged. Version 0.4 adds advisory repair and changes the [review lock](VALIDATION-040.md#repeat-the-checks). Prepare a fresh analyzer if using [editor commands](EDITOR.md) or the [repair CLI](REPAIR.md). Verification and audit do not need it.

Keep a trusted 0.3.0 checkout to audit earlier packets under their original review. To migrate, inspect the source and independently supply the same goal and any required image. Run `verify` with 0.4 and a new output path. Check the new packet with `audit`. We compared [five old and reissued packets](VALIDATION-040.md#compare-with-03). Never edit an old packet to change its review identifier.

### Upgrade from 0.2

Use the same source grammars and goal files. [0.3](VALIDATION-030.md#compare-with-02) corrects one generated case identifier and records the complete replay identity. The review lock changed. We tried three 0.2 packets for recovery, product and session under 0.3. All three were rejected for the review mismatch before proof replay. Keep an approved copy of the original release to check earlier results. To migrate, independently select the goal and any required image, verify the source with 0.3 and write a new packet. Do not rewrite a saved digest.

[Editor setup](EDITOR.md) is optional. `check`, `verify`, `explain` and `audit` never use the prepared analysis installation. An editor audit always compares the saved source as well as the packet.

## Inspect and repair

```sh
bin/entalith check contracts/recovery.ent --expect goals/recovery.json
bin/entalith explain contracts/paused.ent --expect reader17
```

The first command checks declarations, goals, rule signatures, connections and policy. It skips proving the candidate witnesses and assembled terms. The second command verifies the available steps and exits with 2 at the missing branch. See the [repair](../README.md#try-a-repair).

| Command | Successful status | Meaning |
| --- | --- | --- |
| `check` | `TYPED` | The graph and judgment types passed. `approved` is false |
| `verify` | `ACCEPTED` | The kernel checked the entire proof at the requested type under the approved policy |
| `explain` | `ACCEPTED` | The same verification with the derivation and diagnostic context shown |
| `audit` | `AUDITED` | A fresh verification succeeded and the entire canonical bundle matched |

**Exit 0 from `check` only means that typing succeeded.** For an automated approval, require exit 0 from `verify` or `audit`, `approved` equal to `true` and the expected status and goal. `explain` makes the same proof decision as `verify`. Exit 1 (`REJECTED`) indicates a failed premise, disagreement, review violation or invalidated approval. This alone cannot prove the negation of the goal. Exit 2 (`OPEN`) means evidence is still missing. Exit 3 (`INVALID`) indicates malformed input, a limit or a tool failure. A purported success that replays as open is rejected as a bundle.

**If the parser reports `INVALID`**, check which question you selected. An ordinary observation takes `.ent` proof text without `--claim`. A message such as `Expecting value` on that text can mean that you selected a [change claim](CHANGE.md). Conversely, an unexpected double quote near the start of JSON can mean that the verifier expected proof text.

| Intended question | Evidence format | Selection in addition to `--expect` |
| --- | --- | --- |
| Disagree with an answer, show two readings or rule out all inputs | `entalith.obstruction/1` JSON | `--claim different`, `--claim conflict` or `--claim empty`, respectively |
| Use the previous theorem to prove the current answer | `entalith.transport/1` JSON | `--claim preserve --previous-expect OLD_GOAL` |

Select the question independently. Neither the file extension nor an error message tells you which claim to approve.

`check`, `verify` and `explain` accept up to 32 inputs with one expectation. A batch stages modules once and replays each proof in its own kernel. The process returns the first applicable code in the order 3, 1, 2, 0. With `--json`, a single result is an object and multiple results form an ordered array. Driver failures can stop the whole invocation. `--bundle` is restricted to `verify` with one input.

## Hand off a proof

The author uses a new output path. An open, refused or typed-only result cannot issue a bundle. An existing path or missing output directory is reported before compilation. A final exclusive file creation prevents overwriting an existing file.

```sh
work=$(mktemp -d)
bin/entalith verify contracts/recovery.ent --expect goals/recovery.json --bundle "$work/recovery.vproof"
```

Transfer only the candidate data appropriate for the reviewer. **The bundle includes the full source, comments, witnesses and any supplied image.** Do not share private observations. The reviewer uses their own `--expect` file. The following example uses the same temporary directory to simulate the handoff.

```sh
bin/entalith audit "$work/recovery.vproof" --expect goals/recovery.json --source contracts/recovery.ent --json
```

`--source` requires byte-for-byte equality, including comments and line endings. Omit it to audit the source saved in the bundle. The independent goal is always mandatory. Comments and label choices may change without changing the proposition. A new valid source can produce a new valid bundle. The format supplies replay, with no author signature or protection against replacement by a different valid proof of the same goal.

## Bind executable bytes

```sh
bin/entalith verify contracts/product.ent --expect product
```

This checks the [registered image and modeled calls](TARGET.md). To associate a file with the result, set `image` to a locally supplied `product.wasm`, for example from the [reproduction steps](../experiments/README.md). Use a fresh output path.

```sh
bin/entalith verify contracts/product.ent --expect product --artifact "$image" --bundle "$work/product.vproof"
bin/entalith audit "$work/product.vproof" --expect product --source contracts/product.ent --artifact "$image"
```

For a registered image the file limit is 16,384 bytes. A fresh kernel compares the exact byte encoding with `Product.image` before inspecting the proof plan. A separate kernel checks the derivation. A trailing zero changes the encoding. No submitted executable is run. An audit without `--artifact` checks any embedded bytes and identifies their origin as embedded. Supplying `--artifact` requires a bundled image with exactly those bytes. To make a claim about a local file, require approval, a successful comparison and `matched_image` equal to `Product.image`. Neither comparison establishes table integrity in live memory.

The [two-call goals](TARGET.md#two-calls) use the same comparison with `Product.image` for `repeat` and `Accumulator.image` for `accumulate`. The original `product` goal covers one call.

### User-selected files

For `import wasm` the reviewer fixes the SHA-256 in a separate `entalith.wasm/1` [goal](../goals/session.json). Supply the file to `check`, `verify` or `explain`. The reviewer can supply it again to `audit` or use the embedded bytes. Use a new output directory.

```sh
work=$(mktemp -d)
python3 experiments/wasm/images.py accumulate "$work/accumulate.wasm"
bin/entalith verify contracts/session.ent --expect goals/session.json \
  --artifact "$work/accumulate.wasm" --bundle "$work/session.vproof"
bin/entalith audit "$work/session.vproof" --expect goals/session.json \
  --source contracts/session.ent --artifact "$work/accumulate.wasm" --json
```

The [driver](../tools/goals.py) requires 1–1,024 bytes and checks the digest. The [term builder](../language/InvocationTerms.lean) places the complete marked integer, export, build label and ordered events in the proposition. The kernel checks a derivation about these data. The driver cross-checks the returned model and integer against the independent goal and supplied bytes. Require `approved` and `matched_image` equal to `goal SHA-256` with the expected `artifact_sha256`. For a trace, the text report places the digest next to the build label. Only an approved trace has `matched_image`. A failed trace can still report the digest of the input. A rejection diagnosis reuses the grammar productions and evaluator to report the failing section or actual observation. It runs after the verdict and cannot approve evidence. `check` skips execution evidence and cannot establish that the module decodes or that any event succeeds.

The goal scopes the claim to this [finite execution](TARGET.md#evaluation-and-traps) from a new instance. A label change requires a new goal and proof. The label cannot authenticate a compiler, deployment or runtime. The [checkpoint experiment](../experiments/execution/README.md#editing-a-trace) checks prefix reuse separately. Every public audit still checks the full trace.

For `import sampling` the [reviewer input](LANGUAGE.md#prove-a-decision-from-sampled-data) fixes the executable, exposure, observations, candidate table, reservation limit and requested answer. Apply the same digest and file checks. The [sampling term builder](../language/SamplingTerms.lean) includes the image, scene and answer in the external type. The limit also identifies the submitted goal and enters the scheduled evidence. Direct exclusion has no reservation ledger. Inspect `sampling.route`, `sampling.budget` and `sampling.charges` on the report. Scheduled charges include cancellations and a live reservation. Direct exclusion has `null` charges. Audit reconstructs and compares these fields.

An invalid ticket fails `dispatch`. At `resolve` a live ticket leaves the proof `OPEN`. After settlement of all tickets, the [endpoint rules](SEMANTICS.md#coverage-at-a-pause) distinguish a request that could still go either way (`OPEN`) from one already refuted (`REJECTED`). A first witness rules out [inconsistency](../contracts/sampling/refuted.ent) even when the unique result is still open. Both failure statuses prevent packaging. A refusal at another step can simply reflect a malformed derivation.

## Optional reviewed imports

For a goal relying on Qristal, install only the [pinned sources](../review/inputs.toml) from an independently obtained Git repository. The [research setup](../experiments/README.md#optional-qristal-studies) sets `q`. Extract the files before going offline.

```sh
imports=$(mktemp -d)
pin=32a1f7aeb52f8fdc4203a1220038c009104d770a
for name in GraphFace Recovery; do
  git -C "$q" --no-replace-objects cat-file blob "$pin:formal/lean4/$name.lean" > "$imports/$name.lean"
done
bin/entalith verify contracts/upstream.ent --expect qristal17 --imports "$imports" --bundle "$work/upstream.vproof"
bin/entalith audit "$work/upstream.vproof" --expect qristal17 --imports "$imports"
```

Only required files with the approved hashes can be staged. The contract driver performs no Git operations. The [older launcher](REPLAY.md#inspect-other-challenges) retrieves the same blobs using `--qristal`.

## What a reviewer can inspect

The [evidence driver](../tools/evidence.py) emits `entalith.proof/1`. Its canonical representation is compact, sorted ASCII JSON followed by a single LF. The maximum size is 2,097,152 bytes. The [goal format](LANGUAGE.md#write-a-contract) is `entalith.observation/1` for a new binary model. For a user-selected image the goal uses `entalith.wasm/1` for a trace or `entalith.sampling/1` for a decision. An explicit `--claim` selects `entalith.change/1` over observation questions. For a named import the bundle records `entalith.reviewed/1` and the challenge name.

| Bundle field | Verification |
| --- | --- |
| `goal` | Compare the complete goal description with the reviewer's separate selection. JSON key order and whitespace in the supplied goal file have no significance |
| `source` and `image_hex` | Read the bounded source and optional lowercase hex image as data. Compare any separately supplied files |
| `assumptions` | Bind the review digest, Lean revision, policy, scope and actual axiom list |
| `report` | Reconstruct the judgments, arguments, ordered references, hashes, statement dependencies and proof dependencies, then compare the whole bundle byte for byte |

`derivation` describes assembled steps. Only `checked` records proof terms that passed the kernel. `typed` is the corresponding list for a type-only run. `model` shows resolved masks, branch ids, widths and witness data for an authored observation. For a trace it shows the normalized events and the exact marked image in hexadecimal. For sampling it includes the selected scene and marked bytes. The `sampling` field adds a [job preview](ANALYSIS.md#how-to-read-an-analysis). Read the checked prefix before interpreting it. `imports` lists specialized reviewed arguments. `span` gives a one-based line and half-open column interval. `affected` lists the implicated input, dependent labels and the requested contract. When a rule's side condition points inside a data block, dependency tracking starts at that rule. An earlier checked step can still be valid even if it names the same block. See the [witness example](CODEBOOK.md#ask-a-question). `hint` names a potential repair. In an open branch family, `advisories` can flag problems after the first gap. These messages are diagnostic only. No hint can discharge an obligation.

`statement` lists declarations reachable from the requested type. `dependencies` also includes the actual rule terms and side conditions of assembled steps. Two goals with different data can have identical declaration lists. A label such as `Unique 00 at 17 across 2 branches` omits the equations. Compare the full expected model and the checked root. The `goal_sha256` field identifies the canonical goal description, including all branches and offsets. The independently trusted lock and replay provide the decision.

The driver rejects duplicate keys, unknown bundle formats and mismatched reports. It ignores any stored success while reconstructing a fresh request. Recheck with the matching source revision whenever the lock changes. See [the trust boundary](../SECURITY.md) for assumptions about host code, installation, resource exhaustion and capabilities outside this version.
