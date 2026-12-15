# Can a proof edit keep the guarantee?

A reader needs a proof for a second region. A checksum witness has the right width but fails an equation. In both cases an editor can offer a change. What should it do if the program itself now returns a different byte?

[Try the repairs](../../docs/REPAIR.md) or read the [task protocol](PROTOCOL.md). We fixed the inputs, reference edits, stop conditions and measure in [the protocol commit](https://github.com/yongsk0066/entalith/commit/deee88d) before implementing the service. [Task construction](tasks.py) is separate from the planner. All arms use the same release and strict constructive policy.

## Matched tasks

**Measured.** Each client executed nine tasks under three conditions. The manual arm scripts a reference edit using ordinary editor operations. The other arms call the production preview and apply functions with explicit selections. If neither a reviewed rule nor an enabled producer supplies the requested edit, the script uses the same manual reference where possible. Each script includes two expected stops.

The [recording](results.json) stores the common observations once. The [comparison](report.py) requires exact agreement between the two records apart from client, platform and version metadata. For each assisted edit, `changes` records a zero-based start line, an exclusive end line and replacement text. The comparison reconstructs the edited source, checks its digest and preserved context and recounts the changes without running an editor. Counts below are **per client**. They exclude one extra exercise of an unselected alternative.

| Arm | Proposals | Incorrect | Stale refusals | Assisted tasks | Direct lines · reader | Direct lines · affine | Assisted lines | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Manual | 0 | 0 | 0 | 0 | 11 | 6 | 0 | 2 |
| Editor | 10 | 0 | 1 | 4 | 0 | 6 | 11 | 2 |
| Editor with generation | 13 | 0 | 1 | 7 | 0 | 0 | 17 | 2 |

- **Work.** Direct lines count prescribed proof changes entered without a suggestion. The four reader cases require 2, 6, 1 and 2 lines. Checksum, factor and family require 1, 1 and 4. Count the larger number of nonblank old and new lines in each changed region. Preserved context separates regions. Undo discards a further two prepared lines in the manual reference. Each assisted task still needs a human decision in the interactive workflow. The scripts make four or seven successful selections, plus one rejected selection, in the two assisted arms.
- **Offers.** Preview the two reader routes five times per assisted arm, counting the retry after Undo. Explicit generation adds three certificate proposals. Count repeated offers. The script checks each proposed source digest against an audited edit from the same starting text, independent goal and image. It separately selects the unused exclusion route for the exposure task. The public study stops on a failed audit, an unexpected change or an unexamined proposal.
- **Outcomes.** The [runner](run.py) closes the editor and server before invoking the ordinary CLI. Of 27 final files per client, 21 verify and audit, including three manual fallbacks in the editor arm. Six remain rejected. No repair created a packet. The separate verification commands use the actual saved files. The extra alternative also verifies and audits.
- **Hosts.** Neovim 0.13.0 ran on macOS arm64 with Python 3.15.3. VS Code 1.150.0 ran in an Ubuntu 24.04 arm64 container with Python 3.12.3 and a dedicated Xvfb display. Both used the [locked sources and Lean 4.36.0](../../docs/VALIDATION.md#repeat-the-checks) on an Apple M2 Max. The clients were driven through their extension APIs. The [separate timing study](../editor/README.md#client-measurements) covers other operations.

These counts test what the interface can supply on these fixtures. The manual reference already knows a solution. The comparison excludes setup, diagnosis time, reading the diff, deciding whether a rule is appropriate, maintaining the generator and learning the syntax. It cannot establish a human productivity gain. See [the remaining authoring study](../../docs/RESEARCH.md#authoring-and-repair).

## Where the guarantee comes from

The two reader routes use the same [reviewed conclusion](../../review/challenges.toml). The proposed direct route keeps the observed witness and its realization using `lift`. It discharges five steps. Coverage keeps the split and checks seven. The exposure repair changes just the leaf rule if only that one use depends on it.

For [header B](../checksum/seven.ent#L50), the invalid payload `C8 00` yields `0x9158` with CRC32 mask `0x9159`. The manual payload `A3 FF` and generated payload `C9 00` each yield `0x8019`. The runner also checks the payload with Python's `zlib.crc32` and checks that the edit preserves every other line. [The checksum study](../checksum/README.md) covers the link between that implementation and the finite model.

Two tasks deliberately stop in every arm.

1. The [telemetry model](../../goals/telemetry.json) forces 1. The source and goal now ask for 0. The original second certificate still reports 1. The reader rejects that mismatch. Direct enumeration independently shows that every feasible observation is 1. No proof can recover 0 under these equations.
2. In [the boundary program](../../contracts/neighbor.ent#L6) a data byte changes from 42 to 43. With the new digest, the original return requirement fails at the first call. Change the expected result in separate source and goal files and the new claim verifies and audits. Reusing its packet under the original return requirement is rejected. The [record](results.json) retains both goal digests.

## Independent finite controls

[The repair tests](../../tests/test_repair.py) start with branch declarations and an empty certificate family. They compare optional generation to an [enumerator](../../tests/observation_oracle.py) using printed bits. The producer has no access to the enumeration. Every offered result goes through the contract verifier.

| Input family | True | False | Offered | Verified |
| --- | ---: | ---: | ---: | ---: |
| All one-bit equations, maps, biases and proposed answers | 44 | 84 | 44 | 44 |
| All pairs of one-bit equations with identity projection, observation biases and both answers | 24 | 104 | 24 | 24 |
| Seeded families of one to four branches with two observed bits | 32 | 0 | 32 | 32 |

No false goal got a proposal in these 288 cases. The last family is constructed to have a fixed public answer. It tests varied dimensions. It cannot estimate the frequency of a successful repair in practice. Separate tests inject seven incorrect or malformed producer replies, preserve noncanonical valid evidence and exercise a contradiction, repeated arguments, a changed program image and an oversized edit.

## What is proved

[The model](Repair.lean) separates protected and evidence bytes. Each edit skips a gap, consumes an exact expected sequence of evidence bytes and inserts evidence bytes. For every successful finite script `preserves` proves equality of the ordered protected sequences. `stale` rejects changed input or context. `retired` excludes an old offer after the serial advances and remains monotone. `original` transfers a **freshly proved** predicate on the edited protected sequence, goal and policy back to the captured ones. It cannot establish that predicate on its own.

[Replay](check.py) uses Lean 4.36.0 and `leanchecker --fresh`. `preserves` and `original` depend on `propext` and `Quot.sound`. The other two theorems use no axioms. [The comparison](Compare.lean) uses eight short files and one or two changes with varied gaps and old bytes. The [Python editor](../../repair/surface.py) and Lean model agreed on 4,608 scripts, including 212 changes and 4,396 refusals. The comparison omits coincident start positions and counts an unchanged output as a refusal. Python checks coincident starts and size limits separately.

The model assumes correct classification, faithful observations and an advanced serial after invalidation. It does not verify the parser, Python implementation, filesystem or editor. The [client controls](guards.py) delay a real resolved edit past goal replacement and restoration, replacement and restoration of a disposable review lock, or cancellation. A separate test stops the worker before resolution. Both clients refuse all four, accept a fresh selection, undo it in one operation and preserve CRLF without a final newline in another file.

## Repeat the checks

Start at the repository root. Follow the [editor study prerequisites](../editor/README.md#repeat-the-checks). Use fresh output directories. The second pair of editor commands needs a VS Code desktop with a focused test window. No upstream repository is needed.

```sh
work=$(mktemp -d)
bin/entalith-lsp prepare --prepared "$work/frontend"
python3 -ISB experiments/repair/check.py
python3 -ISB tests/test_repair.py --prepared "$work/frontend"
python3 -ISB tests/test_lsp.py --prepared "$work/frontend"
python3 -ISB experiments/repair/report.py --check
python3 experiments/repair/guards.py neovim "$work/guards" --prepared "$work/frontend"
python3 experiments/repair/run.py neovim "$work/nvim" --prepared "$work/frontend"
python3 -ISB experiments/repair/report.py --compare "$work/nvim/results.json"
npm ci --prefix editors/vscode --ignore-scripts --no-audit --no-fund
python3 experiments/repair/guards.py vscode "$work/code-guards" --prepared "$work/frontend"
python3 experiments/repair/run.py vscode "$work/code" --prepared "$work/frontend"
python3 -ISB experiments/repair/report.py --clients "$work/nvim/results.json" "$work/code/results.json"
```

The [CI repair job](../../.github/workflows/verification.yml) repeats the model, oracle, CLI and real Neovim checks. The stdio checks run in the editor job. VS Code host tests run separately. For development, `--edits-only` omits replay and writes only an intermediate record. Keep work directories, installed modules, editor profiles, packets and raw logs local.
