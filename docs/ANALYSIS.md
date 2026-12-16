# Inspect an obligation

An author opens the [paused reader](../contracts/paused.ent). The last application has five arguments and needs six. The following command locates the missing premise before checking a proof.

```sh
bin/entalith analyze contracts/paused.ent --expect reader17
```

The command exits with 2. The last slot is `branchB`. It requires `Reader.Right` at the closing parenthesis on line 11, column 52. In the [stale version](../contracts/stale.ent) there is a sixth argument, but it supplies `Reader.RightLater`. Now run [verification](AUDIT.md#inspect-and-repair) to find out which steps pass the kernel.

For interactive use, [prepare an analyzer and connect a client](EDITOR.md). The same installation can serve `bin/entalith analyze`. For a custom installation pass `--prepared` with its path. A prepared directory contains executable products. Use only a [trusted installation](../SECURITY.md#editor-installations).

## How to read an analysis

```sh
bin/entalith analyze contracts/family.ent contracts/neighbor.ent contracts/repeat.ent --json
bin/entalith analyze examples/direct.ent --expect reader17 --json
```

`analyze` uses the [pinned installation](AUDIT.md#prepare-once). If the default directory lacks a manifest or was prepared for a different Lean prefix, the CLI stages the reviewed modules in a temporary directory for this invocation. An explicit `--prepared` requires a matching installation. A malformed manifest or changed product fails the check in either mode. It accepts both [.ent grammars](LANGUAGE.md#plan-grammar). `target` selects the plan reader. A contract starts with `module`. The separate verification commands keep their respective grammars.

Every `entalith.analysis/1` object has `approved: false`. Exit 0 means assembly completed. A blocked or incomplete result uses the first reported issue's code. A successful analysis can precede a failed proof.

For `infer` and `borrow`, [the shared argument roles](../language/Syntax.lean) distinguish a local branch from an external provider or export. The [same elaborator](../language/AffineProof.lean) constructs a local projection witness for standalone analysis and verification. A preview can expose the calculated input and row combinations in `model.certificates`. It grants no approval. An import or a projection group needs the [project verifier](PROJECTS.md) and its selected module order. The editor never resolves an external reference as a local proof.

With `import codebook;` the reader indexes the local table in `certify` and filter in `borrow`. [The project](CODEBOOK.md) supplies the authorized files and independent table. A single buffer cannot determine them. A complete source file with this import gives `incomplete`, code 3, and no approval from standalone analysis.

**Recovery in 0.6.** A valid UTF-8 edit containing a non-ASCII character gets the same source diagnostic with and without a valid independent selection. Surviving names can still be navigated. Invalid UTF-8 fails before analysis. Proof submissions still require ASCII. In an unfinished block such as `schedule` without a name, the next line can already offer `take` and `pause`. The menu is advisory.

| Field | Question it answers |
| --- | --- |
| `binding` | `preview` infers the proposed interpretation from the source. `independent` uses `--expect` and the selected model. A selected Wasm or sampling goal requires `--artifact`. The analyzer performs no kernel check of registered images or proof conditions |
| `index` | Which names were declared? Where does a reference point? Which tokens and completion positions survived recovery? `keywords` maps menu names to choices. Each record's `next` names a menu after that row. The editor worker can transfer token text and column pairs compactly. The host restores the same public spans before use |
| `rules` | What are the resolved signatures? Reviewed rules use the installed table. Data-specialized signatures follow the concrete applications. `templates` give grammar roles when specialization is incomplete |
| `applications` | Which steps assembled? Which one blocked? Each premise has a zero-based index, required type, supplied argument and type, state, location and earlier candidates of the exact type |
| `focus` | For a reviewed contract, which application blocked or finished the proof? `sameResult` compares each rule with this application. Each premise lists matching earlier labels and registered `providers` using equality of Lean expressions |
| `model` | For an elaborated affine contract, which branches and certificate spans correspond to the decoded target? An independent binding requires the model comparison first |
| `events` | Which trace observations feed `execute` or which scheduled events feed `dispatch`? One application can depend on many events |
| `sampling` | For a [sampled decision](SAMPLING.md), see `route`, `budget`, `charges`, the candidate intervals, a summary and the states around each attempted job through the first refusal. A refusal has no `after` state. A preview without a controller has `null` charges. Direct exclusion has no queue |
| `issues` | What went wrong, where, and which declarations depend on that line? Later `advisories` are outside the assembled prefix |

Positions count from one. The end column is exclusive. See the [source limits](LANGUAGE.md#contract-grammar). Recovery can preserve declarations after a damaged line. Only a clean scan and strict parse can enter elaboration. Syntax and model errors can occur before any proof nodes exist.

## Follow one source location

- At [line 19](../contracts/family.ent#L19), `pair` contributes a raw `factor` and a separate `observe` bridge. Both nodes point to the certificate. Their labels and results differ.
- At [line 14](../contracts/repeat.ent#L14), the first and third arguments resolve to the same proof `call` on line 12. Slots 0 and 2 require `Product.OneCall`. Slot 1 requires the frame `Product.Stable`. Type agreement here uses Lean expressions. The displayed names alone cannot establish it.
- The [refuted claim](../contracts/sampling/refuted.ent) assembles. Its final preview shows a witness for `00` that rules out inconsistency. Verification checks the first three applications and rejects `resolve`. The [same events](../contracts/sampling/paused.ent) leave uniqueness open.
- In the [stale schedule](../contracts/sampling/stale.ent#L25), the final submission supplies epoch 17 where 18 is required. Analysis can assemble all four applications and preview the refusal. Verification checks one, rejects `dispatch` and leaves `cover` and `resolve` unchecked. Job previews never certify a prefix of `dispatch`.
- In the [boundary trace](../contracts/neighbor.ent), nine events feed one `execute`. Changing the fourth event in both source and goal to expect zero still assembles. [Verification](AUDIT.md#bind-executable-bytes) observes 3 on line 9 because the preceding trap preserves the store. The whole application fails. There are no separately approved event steps.

[Proof repair](REPAIR.md) uses an independent binding and a separate reassembly of each proposed document. A provider may need more premises or lead to an invalid proof. Display names and recovered tokens alone cannot establish a type match.

The [differential test](../tests/analysis_cases.py) compares assembly with the [strict reports](VALIDATION.md#analysis-and-replay). Editor data never supplies a proof term to the verifier.
