# Validation for 0.0.5

Historical baseline at [v0.0.5](https://github.com/yongsk0066/entalith/blob/v0.0.5/docs/VALIDATION.md). Repeat these commands from that tag. Relative links follow the tree being viewed. See [current validation](VALIDATION.md) for later work.

2026-12-14 · Local validation · Apple Silicon · Lean 4.36.0 · Python 3.11.17 and 3.15.3

**Result.** One compiled export, three binary outcomes and a finite publication rule reached their independently selected goals. The full suite matched all 102 expected decisions and diagnostics. Each of the 19 example files produced the same JSON in a separate process as in the batch. The [0.0.1 baseline](VALIDATION-001.md) remains available. The [0.0.5 source release](../CHANGELOG.md#005) contains the runner and local inputs. No prebuilt package is required.

## Repeat the checks

Install the [pinned Lean](REPLAY.md). Run the first command from this repository. The second needs an [explicit Qristal checkout](../experiments/README.md#optional-qristal-studies) named `q` containing commit `32a1f7aeb52f8fdc4203a1220038c009104d770a`.

```sh
work=$(mktemp -d)
sh tools/check.sh --individual --report "$work/local.json"
sh tools/check.sh --qristal "$q" --individual --report "$work/full.json"
```

The [review lock](../review/inputs.toml) has SHA-256 `2778f6ce7e87c8080755d042ed0990758efeab7cfe8c4cda60e216fab0bd7b21`. It covers 58 local inputs, including 53 Lean modules. The [registry](../review/challenges.toml) contains 14 challenges. [The suite](../tests/test_replay.py) compares the locked module set with the tree, cross-checks imports with Lean's parser and enforces the [layer boundaries](ARCHITECTURE.md#repository-layout). The independently supplied lock and installed toolchain remain trusted.

[The runner](../tools/check.sh) builds the library, checks [Core controls](../tests/Core.lean), replays Core with `leanchecker --fresh` and runs the suite. The launcher compiles the remaining reviewed modules on demand. The suite replays the relevant declarations in fresh kernels and checks the CLI in separate processes. The local run checks 16 public examples and the full run checks 19. Both add five `--artifact` invocations using real files, including the text output for a match and a mismatch. We also extracted [Core alone](CORE.md#build-and-check) from the committed tree, built it and repeated its checks. The Core sources are identical to the 0.0.1 baseline. No adjacent application tree or extra Lake package is needed.

The full run used a fresh local clone and Git objects from the public upstream revision. The individual processes ran from outside the checkout with deliberately unrelated Lean paths. The local run used Python 3.11.17 and the full run used 3.15.3. All 97 shared batch reports agreed across the two runs. This is a single-host result. The [CI jobs](../.github/workflows/verification.yml) check the same source on Ubuntu. Independent user reproduction remains open.

## Milestone evidence

| Roadmap | Checked result | Boundary |
| --- | --- | --- |
| S04 | [Decode to normal return](TARGET.md), including realizable initialization and polynomial arithmetic | One 903-byte image, 17 initial pages, at least that much memory and 768 intact bytes at invocation and the modeled instruction set |
| S05 | [Three sound GF(2) checks](SEMANTICS.md#binary-certificates) for arbitrary finite dimensions. [Net flow](QRISTAL.md#what-005-adds) supplies balance | Supplied system and graph. Physical feasibility and the concrete accumulator remain open |
| S06 | [Typed specialization](LANGUAGE.md#reviewed-specializations) with ordered laws and full argument dependencies | Closed declarations and explicit level zero. A new goal still needs a Lean definition |
| S07 | [One state change](COMPARISON.md#one-bounded-computation) with two error policies, and [three translation attempts](SOURCE.md) on the same source assertion | No external result entered strict replay |
| S08 | [Publication safety](SEMANTICS.md#publication-safety) for arbitrary finite traces plus constructive reachability of all 17 invariant states | Exactly two jobs, one possible epoch advance. Progress and an extra job are refuted |

### Same result through different proofs

Each row gives the file, the requested proposition, decision, applied rules, declarations reachable from the statement, total declarations traversed and logical axioms. The total includes the statement. For the open plan it includes the checked prefix and excludes the incomplete join. The suite checks the table against the reports. These counts measure neither runtime nor author effort.

| Plan | Goal | Decision | Rules | Statement | Total | Axioms |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [ambiguous](../examples/ambiguous.ent) | `Affine.Split` | Accepted | 2 | 445 | 536 | propext, Quot.sound |
| [bounded](../examples/bounded.ent) | `Bounded.Valid` | Accepted | 3 | 159 | 368 | propext |
| [bounded_direct](../examples/bounded_direct.ent) | `Bounded.Valid` | Accepted | 1 | 159 | 375 | propext |
| [conflict](../examples/conflict.ent) | `Reader.Ambiguous` | Accepted | 1 | 38 | 94 | None |
| [covered](../examples/covered.ent) | `Reader.GlobalBytes` | Accepted | 7 | 35 | 141 | None |
| [direct](../examples/direct.ent) | `Reader.GlobalBytes` | Accepted | 3 | 35 | 110 | None |
| [graph](../examples/graph.ent) | `Graph.Minimum` | Accepted | 3 | 153 | 1,650 | propext, Quot.sound |
| [hand](../examples/hand.ent) | `Reader.GlobalBytes` | Accepted | 1 | 35 | 46 | None |
| [inconsistent](../examples/inconsistent.ent) | `Affine.Empty` | Accepted | 2 | 442 | 528 | propext, Quot.sound |
| [layout](../examples/layout.ent) | `Layout.Agreement` | Accepted | 4 | 349 | 392 | propext |
| [loose](../examples/loose.ent) | `Reader.BoundsLimit` | Accepted | 6 | 40 | 154 | None |
| [net](../examples/net.ent) | `Graph.Minimum` | Accepted | 4 | 153 | 1,678 | propext, Quot.sound |
| [paused](../examples/paused.ent) | `Reader.GlobalBytes` | Open | 5 | 35 | 107 | None |
| [product](../examples/product.ent) | `Product.Contract` | Accepted | 7 | 2,061 | 2,299 | propext, Quot.sound |
| [protocol](../examples/protocol.ent) | `Publication.Release` | Accepted | 14 | 509 | 846 | propext, Quot.sound |
| [repair](../examples/repair.ent) | `Reader.GlobalBytes` | Accepted | 5 | 35 | 122 | None |
| [sensor](../examples/sensor.ent) | `Sensor.Status` | Accepted | 3 | 114 | 211 | None |
| [unique](../examples/unique.ent) | `Affine.Fixed` | Accepted | 2 | 451 | 540 | propext, Quot.sound |
| [upstream](../examples/upstream.ent) | `Reader.GlobalBytes` | Accepted | 7 | 35 | 159 | None |

The five completed reader routes share exactly the same statement dependency set. The two graph plans share another, as do the two bounded plans. The direct reader proof still has the smallest closure for that goal. A new [authoring study](RESEARCH.md#authoring-and-repair) must compare the work of making a change as well as the final proof.

## Failure controls

| Suite | Cases | Accepted | Rejected | Open | Invalid | Axiom checks | Replay roots | Reachable declarations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Local | 97 | 22 | 41 | 17 | 17 | 126 | 109 | 2,988 |
| With Qristal | 102 | 25 | 42 | 18 | 17 | 144 | 127 | 3,162 |

The full suite adds three upstream successes, a changed graph and a missing net-flow check. Counts include whitespace variants and test-only registrations. The public files alone yield 18 approvals and one open plan. An accepted conflict is a proof that two distinct outputs are possible. The [four exit codes](REPLAY.md#read-a-report) describe the submitted derivation. A rejected derivation does not establish the negation of its goal.

- **Artifact.** Two isolated builds matched the [MIR and Wasm inventory](MEASUREMENTS.md#two-views-of-the-lookup). The command with `--artifact` accepted the rebuilt file and rejected separate low-bit changes at byte offsets 63 and 135. The original image matched even with an empty, unfinished or malformed plan. The first two plans stayed open and the third remained invalid. The original with the arithmetic premise removed left `contract.field` open. A changed image produced a rejection in all four cases. The [Lean controls](../tests/Product.lean) distinguish a malformed program, a different valid table, an invalid prestate, exhaustion and a trap. [Two header changes](TARGET.md#which-changes-matter) alter instantiation even though both files still decode successfully. The unedited instance supports memory growth. [Encoding proofs](../encoding/Octets.lean) check injectivity and indexing separately.
- **Arithmetic.** The [host probe](../experiments/wasm/check.mjs) agreed on 65,536 byte pairs. The wrong polynomial changed 63,232 results. Flipping the first exponent bit changed one, and restoration eliminated that difference. The [initializer study](../proofs/Initializer.lean) separately establishes the mathematical loop bound and checks the modeled writes. Neither fixture supplies a premise of the product theorem.
- **Certificates.** The [Python oracle](../tests/affine_oracle.py) and [Lean checks](../tests/Binary.lean) agreed on the acceptance bit of every one of 26,624 candidates across 512 systems. There were 266 unique, 78 ambiguous and 168 inconsistent systems. Tests also change the branch, column order, witness, factorization and output. Relabeling both inputs together still fails the independent index check. A single tight but unbalanced edge has a lowering shift.
- **Substitution.** Rebinding the input, changing a witness type, changing a law or level and binding a proof directly in a data slot all fail. A record with a valid proof field passes. Replacing that field with a forbidden dependency fails. Even an ignored parameter exposes its retained axiom. Replacing a helper, instruction or transition under its original name breaks its source digest. Schema 1 requires its original launcher.
- **Publication.** Removing closure, permission, either required branch law or coverage leaves an obligation. A static result fails at the publication goal. [Transition controls](../tests/Protocol.lean) refute three weaker guards. The [independent model](../tests/protocol_oracle.py) agrees with all 1,950 transitions and the exact 17 reachable states. An idle trace and a third pending job independently refute stronger goals.
- **Interpretation.** Both bounded routes fail when asked to prove that errors are impossible. A separate direct proof gives a counterexample. As in the reader split, dropping one branch leaves the join open.

### Kernel controls

The last three columns of the [suite table](#failure-controls) come from the [boundary tests](../tests/Kernel.lean). For each named declaration, we cross-checked transitive axiom sets against Lean's `collectAxioms`. We then excluded deliberately adversarial declarations and replayed the remaining roots and their dependencies in a fresh kernel, including the mathematical counterexamples. The kernel rejected a genuine proof of `Reader.Left` submitted at `Reader.GlobalBytes`.

Starting with a closure that passed replay, we changed one entry at a time while keeping the declared type of `Reader.left`.

| Change | Enforcement |
| --- | --- |
| Replace the proof of `Reader.left` with `Reader.right` | Kernel rejected the type mismatch |
| Replace the definition of `Reader.Left` with the body of `Reader.Right` | Kernel rejected the original proof |
| Remove `Reader.Left` | Kernel reported a missing constant |
| Replace `Reader.left` with an axiom of the same type | Raw kernel replay succeeded in isolation. The separate policy rejected the axiom |

The policy also blocked a proof hole, classical choice, unapproved axioms through aliases and opaque definitions, partial and unsafe declarations and native evaluation evidence. The batch environment includes [deliberately bad rules](../tests/Adversarial.lean). Its saved JSON is test output and has no authority to approve a plan.

### A policy change found during review

The [original partial-definition regression](VALIDATION-001.md#a-policy-change-found-during-review) remains covered. In this Lean revision the auditor checks both the opaque logical name and its compiler companion. A permitted ordinary opaque proof still passes.

## Compare with 0.0.1

We ran the original suite from a Git archive of `6a4a547` with the same Qristal checkout. All 47 earlier cases retained their decisions, diagnostics and reported dependencies. Only the review digest changed and 33 reports gained an empty `imports` array. The other 55 cases are new. To repeat this comparison with local history, use the same `work` and `q` as above.

```sh
q=$(cd "$q" && pwd -P)
mkdir "$work/baseline"
git archive 6a4a547 | tar -xf - -C "$work/baseline"
(cd "$work/baseline" && python3 tests/test_replay.py --qristal "$q" --report "$work/old.json")
python3 - "$work/old.json" "$work/full.json" <<'PY'
from pathlib import Path
import json, sys

old, new = (json.loads(Path(name).read_text()) for name in sys.argv[1:])
assert len(old) == 47 and old.keys() <= new.keys()
for name, previous in old.items():
    current = new[name]
    assert current.pop("test_base_review_sha256") != previous.pop("test_base_review_sha256")
    assert current.pop("imports", []) == []
    assert current == previous, name
PY
```

Agreement on this finite suite leaves general soundness, portable bundle replay, compiler correctness and independent user qualification open. See [security and trust](../SECURITY.md) and the [next gate](ROADMAP.md).
