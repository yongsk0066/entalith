# Contributing to Entalith

Use the [issue forms](https://github.com/yongsk0066/entalith/issues/new/choose) for a reproducible problem or a proposal. A small public plan and the expected decision help others reproduce it. Send possible false approvals and sensitive findings through the [private reporting channel](SECURITY.md).

## Where a change belongs

Write public documentation in English. Use a short example before introducing notation. Give each decision or result one home and link to it from summaries.

| Reader's question | Source of truth |
| --- | --- |
| What can I use today? | [README](README.md), [documentation guide](docs/README.md) and [changes](CHANGELOG.md) |
| How do I change a sampled decision? | [Contract walkthrough](docs/SAMPLING.md), [application boundaries](docs/ARCHITECTURE.md#a-decision-across-three-boundaries) and [precision study](experiments/sampling/README.md) |
| How do I change repair or generation? | [Proof edits](docs/REPAIR.md), [preservation and selection](docs/ARCHITECTURE.md#repair-boundary) and [matched tasks](experiments/repair/README.md) |
| How do I add a project case? | [Project language](docs/PROJECTS.md), [impact protocol](experiments/projects/PROTOCOL.md) and [fresh comparison](experiments/projects/matrix.py) |
| How do I reproduce an edit? | [Handoff protocol](experiments/handoff/PROTOCOL.md), [four changes](experiments/handoff/README.md), [receiver controls](docs/COMPATIBILITY.md#receiver-challenges) |
| How do I change the verifier lifetime? | [Session contract](docs/SESSION.md), [compilation boundary](docs/ARCHITECTURE.md#reuse-compilation-within-a-review) and [matched controls](experiments/session/README.md) |
| How do I change the editor integration? | [Setup and protocol](docs/EDITOR.md), [component boundaries](docs/ARCHITECTURE.md#editor-and-verifier) and [editor controls](experiments/editor/README.md) |
| How do I run, repair and audit a contract? | [Contract workflow](docs/AUDIT.md), [plan replay](docs/REPLAY.md), [Core](docs/CORE.md) and [validation](docs/VALIDATION.md) |
| What does an assertion mean? | [Semantics](docs/SEMANTICS.md) and [language](docs/LANGUAGE.md) |
| What did a run establish? | [Current validation](docs/VALIDATION.md), [measurements](docs/MEASUREMENTS.md) and [authoring comparison](experiments/authoring/README.md) |
| Which evidence crosses a component boundary? | [Architecture](docs/ARCHITECTURE.md), its change matrix and the [reuse boundaries](docs/REUSE.md) |
| What did the upstream comparison establish? | [Comparative studies](docs/COMPARISON.md), [source translations](docs/SOURCE.md) and [open experiments](docs/RESEARCH.md) |
| Why did a design choice change? | A [numbered decision](docs/DECISIONS.md), including alternatives and a condition for reopening it |
| What remains to be done? | The [roadmap](docs/ROADMAP.md), ordered by evidence dependencies |
| What must I trust? | [Security and trust](SECURITY.md) |

Keep external research examples optional. Use an explicit revision and an input directory supplied by the reader. A fresh clone must pass documentation checks without a neighboring checkout, private files, network access or generated outputs.

## How to describe a result

Use these words consistently in summaries and reviews.

- **Proposed** describes a design, interface or hypothesis. Label sketches and state what would falsify the proposal.
- **Proved** requires a checked statement, the exact domain and assumptions, the checker version, the permitted axioms and a way to replay it. Name the implementation relation separately.
- **Measured** requires the subject, configuration, method, denominator, failures and limits. Say when a number comes from another project.
- **Open** identifies a missing argument or experiment. Distinguish a tool that was unavailable from a tool that rejected the input.

For changes to a claim, compare old and new preconditions, outputs, failure modes and dependencies. Include a negative control that would catch the suspected error. Show that it failed for the expected reason. Keep earlier measurements available when changing inputs. Add an Unreleased section to the changelog for pending changes. Replace that heading with the version and date when cutting a release.

## Add a contract example

For an existing interpretation, begin with the [independent goal](docs/LANGUAGE.md#write-a-contract). Supply the contract separately. Add a positive control, an edit that must fail and the expected reason to [the case matrix](tests/contract_cases.py). A new assignment, witness or affine model does not require a Lean edit or review lock update. Keep artifacts and reports outside the public tree. Check the example via `bin/entalith explain`, then verify and audit it using a separate temporary directory.

For a [finite execution](docs/LANGUAGE.md#write-an-execution-trace), state the exact image digest, build label, ABI, export and events. Include an altered input and a false expectation that fails even after updating the independent goal. Include a reproducible image generator or public build instructions. Keep generated binaries out of Git. A new universal contract also needs explicit host and poststate proofs. Check [both replay modes](experiments/execution/README.md#editing-a-trace) after changing the execution model.

For [sampling](docs/SAMPLING.md) keep the goal, bytes and candidate choices independent of the producer. Exercise an exact exclusion and a scheduled derivation under the same input. Include a failing event and a loss of precision. Check the [case matrix](tests/sampling_cases.py), [transition oracle](tests/search_oracle.py), [typed comparison](tests/SamplingReplay.lean) and both [client paths](experiments/sampling/clients.py). A new screening rule requires a proof that no feasible world is discarded. A change to the scheduler requires an updated simulation.

## Change a rule or challenge

Keep Core independent of the plan grammar, audit implementation and examples. Put target-independent byte representations in `encoding/`, shared mathematical laws in `library/`, application-specific integration lemmas in `adapters/`, the intended closed propositions and models in `review/`, their proofs in `proofs/` and the shared auditor in `audit/`. Keep the contract frontend in `language/`. New authored cases belong in `contracts/`, with separate reviewer-owned inputs in `goals/` where needed. `examples/` holds the earlier registered plans. Readers should be able to state the goal before they select a proof. Use one plain `import` per line in reviewed modules. The launcher walks those declarations to build only the requested modules. The [module test](tests/Imports.lean) and [replay suite](tests/test_replay.py) compare the launcher's import list with Lean's parser, check which layers may depend on each other and require every implementation module to be in the lock. Revisit both sides before adopting other module forms.

1. Identify the affected roots and write a negative control. Compare definitions and assumptions independently of the new proof. Keep the old challenge available for any comparison that claims to preserve it.
2. Review the [rule registrations](review/challenges.toml), [profile bindings](review/profiles.toml) and affected code. Recompute SHA-256 for each approved change, for example with `shasum -a 256 proofs/Reader.lean`. Update only the corresponding entries in [the lock](review/inputs.toml). A failed digest is a reason to review the diff. Avoid silently regenerating an approval on the verification path.
3. Run `sh tools/check.sh`. For any change to Core, the reviewer, an upstream rule or policy, also run the [full suite](docs/VALIDATION.md#repeat-the-checks). Record the scope and results of each run. Check the affected plans individually with `--json` and inspect their dependencies and axioms.
4. Keep both [grammars](docs/LANGUAGE.md#contract-grammar), example files, control expectations, [verification workflow](.github/workflows/verification.yml) and changelog consistent. Treat any future stable syntax or lock schema change as a migration decision.

## Keep validation reproducible

Keep [current validation](docs/VALIDATION.md) at the stable path. When replacing a milestone record, preserve the preceding results in a versioned sibling with its source revision. Link both from the [documentation guide](docs/README.md). Report batch decisions separately from public example counts, per-process comparisons and direct kernel controls. State the tested revision or lock digest, host, exclusions and whether any public distribution took place. The replay suite prints and checks the decision and kernel counts for the active suite and each measured public plan row against the current validation page. The [contract suite](tests/test_language.py) checks the five execution rows, the tutorial files and the opening diagnostic. Run [the authoring study](experiments/authoring/README.md) and inspect any change to published figures separately. Investigate a change in dependencies or status before updating a row.

After a review change, regenerate the twenty recordings in [the documentation check](.github/scripts/check_docs.py). Rerun [the recovery audit timing](experiments/authoring/README.md#audit-cost-and-limits), [paired clients and warm stdio](experiments/editor/README.md#repeat-the-checks), [matched repairs](experiments/repair/README.md#repeat-the-checks), the [sampling comparison](experiments/sampling/README.md#repeat-the-checks), the [five session records](experiments/session/README.md#repeat-the-checks), the [six project records](experiments/projects/README.md#repeat-the-checks) and [scope comparison](experiments/projects/SCOPE.md), the [caller study](experiments/callers/README.md#repeat-the-checks), [the current application comparison](experiments/application/README.md#compare-the-two-routes) and [the address comparison](docs/ADDRESS.md#compare-with-the-caller). Record fresh packets, counts and timings under the same lock. Check each set of tables with `python3 -ISB experiments/editor/report.py --check`, `python3 -ISB experiments/repair/report.py --check`, `python3 -ISB experiments/sampling/report.py --check`, `python3 -ISB experiments/session/report.py --check --replay` and `python3 -ISB experiments/projects/report.py --check --replay`.

Keep the [study commitments](experiments/application/COMMITMENTS.sha256), the recorded participant attempts and the previous [baseline](experiments/application/baseline.json) fixed. For a fresh study, publish a separate selection, commitments and observations. [Reissue the twelve packets](experiments/application/HANDOFF.md#reissue-the-packets) and collect a new numeric capture before publishing new digests. The capture depends on the [study sources](experiments/callers/receipt.py) as well as the review. Stage the same [capture manifest](experiments/application/manifest.json) that will ship with the numbers. Synchronize [the list](experiments/application/SHA256SUMS) and the expected digest in the walkthrough. Reproduce the results using only the proposed public files.

For the [0.9 maintenance study](experiments/maintenance/PROTOCOL.md), keep the preregistration, task files, agent timings, selected source files and study inventory fixed. Repeat the [machine comparisons](experiments/maintenance/COSTS.md#repeat-the-comparisons) on a new installation. Keep the study review identity distinct from a later reissue. Test both [distribution paths](experiments/distribution/README.md#cross-platform-rehearsal). Rebuild and compare the release archive and VSIX.

Check the historical tasks, the timing tables and the attempt recorder with these commands. Use [the external checks](experiments/application/README.md) for the two inputs kept outside Git.

```sh
python3 -ISB experiments/application/commitments.py
python3 -ISB experiments/application/test_effort.py
python3 -ISB experiments/application/effort.py
python3 -ISB experiments/application/report.py --check
```

For a frontend change, compare analysis with strict elaboration on the [same inputs](docs/VALIDATION.md#analysis-and-replay). For a server or client change, repeat the [delivery model and editor checks](experiments/editor/README.md). Keep both syntax definitions usable offline. For a repair change, repeat the [edit model, finite oracle and two clients](experiments/repair/README.md#repeat-the-checks). Check the actual saved text, the independent goal, every distinct proposal and the two required stops. Keep generated suggestions out of the acceptance path. Recheck any timing or comparison that changed its inputs. Use disposable directories for transcripts and never commit editor profiles, caches or dependency directories.

For development work, keep the [0.9 packet and extension inventory](experiments/application/SHA256SUMS) intact. Review changes to the [prepared launcher](docs/PREPARATION.md), its host code and [inventory](review/preparation.sha256) together. Run `python3 -ISBu tests/test_preparation.py` and compare with [source replay](experiments/handoff/MATRIX.md). For changes to the [outside study](experiments/handoff/REHEARSAL.md), use synthetic records only in public tests. Never commit participant information.

Retain the measured revision and its inventory with each published recording.
After changing the launcher, run the [observation comparison](experiments/handoff/RESULTS.md#repeat-or-rescore)
and the [project comparison](experiments/handoff/BOARD.md#recheck-or-repeat)
in fresh directories. Keep the earlier timings tied to their original
inputs. Use each scorer's `--check` option to verify the published tables.

## Review the public tree

Keep drafts, transcripts, private datasets, raw logs, machine paths and original archives under the ignored `.personal_docs/` directory. Review small synthetic inputs and sanitized aggregate results separately. Never link the public documentation to private material. Ignore rules are a convenience. Check the actual staged files before each commit.

Run these checks from the repository root after staging the intended files.

```sh
git diff --cached --check
git diff --cached --stat
python3 -B .github/scripts/test_check_docs.py
python3 .github/scripts/check_docs.py
```

The checker reads the Git index. Use Python 3.11 or later. It checks inline links, unique simple heading anchors, fenced blocks, pipe table widths, roadmap IDs in the current evidence table and selected publication hazards. It also compares the staged review inputs with their digests and the lock summary in the current validation record. It cannot approve a mathematical argument, detect all sensitive content or test remote links. Use relative inline links to tracked files and simple headings for anchors. Review rendered tables and formulas in the target viewer.

Report which checks you ran and list any skipped cases. Review changes to a verifier, a locked statement or its acceptance policy separately from a proposed proof.

## License of contributions

Unless you explicitly state otherwise, any contribution intentionally submitted for inclusion in Entalith by you, as defined in the Apache-2.0 license, shall be dual licensed under [Apache-2.0](LICENSE-APACHE) and [MIT](LICENSE-MIT), without any additional terms or conditions.
