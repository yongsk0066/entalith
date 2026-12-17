# Can a reviewer discard the editor?

A reader is missing a branch. A checksum witness has the right width but fails one equation. A program returns the wrong byte even though its new digest matches. Can someone identify which evidence failed, correct a witness without changing the goal, and audit the result after shutting down the language server?

[Try the interactive version](../../docs/EDITOR.md) or [check a two-byte record](flag/README.md) in two unregistered programs. Repeat the following tests on a trusted local machine. No adjacent application checkout is needed.

## Repeat the checks

Use the [pinned toolchain](../../docs/AUDIT.md#prepare-once) with `lean` and `leanchecker` available. Start at the repository root with Python 3.11 or later. The first three commands after creating the directory require no editor.

```sh
work=$(mktemp -d)
python3 -ISB experiments/editor/check.py
bin/entalith-lsp prepare --prepared "$work/frontend"
python3 -ISB tests/test_lsp.py --prepared "$work/frontend"
```

The [stdio tests](../../tests/test_lsp.py) start the public server from an unrelated directory with the prepared installation. They check initialization, framing, full replacements, unsaved edits, external input changes, cancellation, replay and shutdown. They also exercise the navigation adapter at every indexed token in the contract and [sampling](../sampling/README.md) cases, the earlier plans and the modules of each [project](../../docs/PROJECTS.md) opened in isolation. With the default native installation, the tests compare the linked analyzer with `lean --run` on the same installed [service](../../language/Service.lean). An installation prepared with `--interpreted` skips that comparison.

With Node.js available, a separate test uses the unregistered record programs through the production server. This test is skipped without Node.js. To include approved Qristal sources, use a new prepared directory and pass [the same `--imports`](../../docs/AUDIT.md#optional-reviewed-imports) to both preparation and the test.

Run [fresh, server-free CLI references](reference.py) once. For Neovim put `nvim` on the search path. For VS Code supply a local desktop with the `code` launcher, Node.js and npm. The test opens an isolated development window. On macOS a `code` command linked to the standard app bundle lets [the runner](client.py) launch and wait on the desktop executable directly. It still uses the CLI for extension installation. Keep it focused or run on a dedicated display. A background window can ignore Undo. Run either client or both.

```sh
python3 experiments/editor/reference.py "$work/cli.json"
python3 experiments/editor/run.py neovim "$work/nvim" \
  --prepared "$work/frontend" --reference "$work/cli.json"
npm ci --prefix editors/vscode --ignore-scripts --no-audit --no-fund
python3 experiments/editor/run.py vscode "$work/code" \
  --prepared "$work/frontend" --reference "$work/cli.json"
```

For repeated paired trials, use the same references and a new directory.

```sh
python3 experiments/editor/measure.py "$work/series" --pairs 5 \
  --prepared "$work/frontend" --reference "$work/cli.json"
```

[The runner](measure.py) starts the two clients concurrently in each pair and waits for both before starting the next pair. It checks the fixed fields for agreement and writes `results.json` in the series directory. Keep raw logs, profiles, packets and reference files local.

[Recompute both published tables](report.py) with `python3 -ISB experiments/editor/report.py --check`. To print tables from your own recordings, also run [the stdio measurement](#warm-server-timings), then use `python3 -ISB experiments/editor/report.py --series "$work/series/results.json" --warm "$work/warm.json"`. Both samples must use the same review. For publication, `--check` also compares their review identifier with the current [lock](../../review/inputs.toml). The [contract suite](../../tests/test_language.py) rebuilds the reader packet and checks its digest against the client recording.

The [CI editor job](../../.github/workflows/verification.yml) runs the model, stdio and real Neovim checks on Ubuntu. It installs the VS Code dependencies and checks the JavaScript syntax. The VS Code host run is separate.

## Change a program or a project

The [change exercise](changes.py) opens the address provider, follows the graph reference and finds a malformed coordinate. It compares a prediction with `entalith-repair --project`, requests fresh replay and locates the first failed import. It also checks the prior observations, an expired preview even after restoring the old bytes, a replacement witness and a conflict. Verification with the editor closed must issue the same proof digest as the editor command.

Start at the checkout root. Use a local trusted `code` and `nvim` on the search path. VS Code runs with a private profile and a locally installed VSIX. This exercise calls the shipped command handlers through the editor APIs. It does not time user interaction with the pickers.

```sh
trial=$(mktemp -d)
bin/entalith-lsp prepare --prepared "$trial/frontend"
python3 -ISB tools/vsix.py "$trial/client.vsix"
python3 -ISBu experiments/editor/changes.py neovim "$trial/nvim" --prepared "$trial/frontend"
python3 -ISBu experiments/editor/changes.py vscode "$trial/code" --prepared "$trial/frontend" \
  --vsix "$trial/client.vsix"
```

The harness withholds the change and project capabilities on a separate run. The clients must refuse these requests and still offer an ordinary repair. For the additional real version mismatch, prepare an isolated [0.8.0](https://github.com/yongsk0066/entalith/tree/v0.8.0) checkout with its own analyzer. Append `--previous "$previous" "$previous_frontend"` when starting each trial in new directories. The current clients require the review protocol and must refuse review from that earlier server.

## Cross the 0.9.0 boundary

The [version comparison](versions.py) crosses each development client
with the 0.9.0 server and the 0.9.0 client with the development server.
A third pairing removes just the attachment capability from a test
server. The development client must refuse refresh on the older server.
An unadvertised attachment must leave the original text intact. Each
pair must still apply a regular repair and produce an identical
verification report for the saved literal example.

Use a trusted [0.9.0 revision](https://github.com/yongsk0066/entalith/tree/6e04511a582b9576d052da63bcd96ec3515e001c)
and two separate installations. Continue from the previous commands.
The VS Code run compares both extension archives with their respective
checksums before activation. The Neovim run copies each Lua adapter
from the selected revision. Run these commands only with inspected
sources and tools.

```sh
prior="$trial/prior"
mkdir "$prior"
git archive 6e04511a582b9576d052da63bcd96ec3515e001c | tar -xf - -C "$prior"
"$prior/bin/entalith-lsp" prepare --prepared "$trial/old-frontend"
python3 -ISB "$prior/tools/vsix.py" "$trial/release.vsix"
python3 -ISBu experiments/editor/versions.py neovim "$trial/skew-nvim" \
  --prepared "$trial/frontend" --prior "$prior" "$trial/old-frontend"
python3 -ISBu experiments/editor/versions.py vscode "$trial/skew-code" \
  --prepared "$trial/frontend" --prior "$prior" "$trial/old-frontend" \
  --vsix "$trial/release.vsix" "$trial/client.vsix"
```

This uses the same verifier review on both sides. A successful fallback
covers these specific operations. Retain [independent packet checks](../../docs/COMPATIBILITY.md)
when changing a verifier.

## How the clients are tested

[Neovim](neovim.lua) runs headlessly. The [VS Code test](vscode.cjs) runs inside an Extension Development Host. [Each client](client.py) uses a copy of its source adapter and disposable files. The tests drive buffers and use actual editor APIs for diagnostics, hover, definitions, symbols and completion. They invoke the same review function as the user commands with explicit selections, bypassing the interactive prompts. The only internal VS Code command is `_workbench.captureSyntaxTokens` for the standalone grammar test. This test hook can change across editor releases.

After editing a document with an approval still pending, both clients check the changed text and diagnostic. Undo must advance the revision and restore the exact original text. The VS Code host also requires an Undo event on the target document. A missing event stops the trial before the delayed result can count toward the measurements.

The launcher in the test copy selects a [controlled runner](held.py) over the production session, analyzer and CLI runner. The test can stop a worker or hold a real completed verification until after invalidation. None of these controls is installed in [the public entry point](../../bin/entalith-lsp). A workspace Lake file would leave a marker if evaluated. The test requires that the marker stay absent. Only the disposable VS Code test profile turns workspace trust prompts off for these fixtures.

[The scenarios](run.py) require exact CLI report equality. Compare JSON types as well as values, including the goal and input identifiers, status, checked or typed steps, dependencies, assumptions, image comparisons and any packet digest. An early image rejection must identify the supplied files. There are 15 distinct reference reports. The final positive control reuses the repaired reader reference, giving 16 comparisons per session. Two of the 16 are independent CLI audits after server shutdown.

| Fixture or action | Required observation |
| --- | --- |
| [Encoder and reader](../../docs/CODEBOOK.md) | Locate the missing project on line 2 of each isolated file. Resolve the table and filter locally. Opening the provider first must leave both external references unresolved |
| [Reader](../../contracts/paused.ent) | `join.branchB` needs `Reader.Right` at 11:52–53. Verification checks five steps before `OPEN`. An incomplete earlier declaration leaves `b` navigable |
| [Repair](../../contracts/covered.ent) | The diagnostic clears before verification. The saved proof checks seven steps. Close and reopen to withdraw the displayed result. A separate process later audits the packet |
| [Wrong exposure](../../contracts/stale.ent) | `Reader.RightLater` at 11:54–55 cannot establish the earlier judgment |
| [Family](../../contracts/family.ent), [repeat](../../contracts/repeat.ent) and [plan](../../examples/direct.ent) | Distinct `factor` and `observe` at line 19. Two `call` references to one proof at slots 0 and 2, with a frame at slot 1. The original plan resolves an earlier step |
| Invalid input | With CRLF, a leading tab and a non-ASCII character outside the basic multilingual plane, highlight 9:16–18 in one-based UTF-16 coordinates and keep a later symbol |
| [Checksum](../../experiments/checksum/seven.ent) | Three typed steps. Verify a bad second witness at 51:11–27, retain the checked first branch and mark the root affected. Change one witness and verify and audit all three steps |
| [Boundary trace](../../contracts/neighbor.ent) | Nine events feed one application. Replace data byte 42 with 43 at the same path and require a fresh hover without the old approval. The old digest fails. Updating only the digest gives `TYPED` and then `REJECTED` at 6:3–24 |
| Audit the trace | Replay the original packet against the original goal with embedded bytes, then supply and compare the restored file. Both commands must say `AUDITED` and distinguish the image origins |
| After the trap | Expect zero in both texts for the fourth event. Verification observes 3 at 9:3–23. The failed application has no checked events |
| Late replies | Hold four successful replies until cancellation, loss of the analysis worker, document close and reopen, or edit and undo. Require no stale reply or new output file. Then accept a fresh request |

Columns count from one with an exclusive end. The syntax tests run before server launch. They distinguish the declaration and uses of `call` from trace keywords and recognize `impossible` and `observes` on [two certificates](../../contracts/gate.ent). The Neovim test also sends an old, empty diagnostic list to the client handler while the reader still has an open obligation. The tests also require a cancelled live verifier to stop, a separate failed verifier to return no approval, and navigation to remain available.

## Why the witness matters

Use [the seven-bit goal](../checksum/seven.json) unchanged. The retained CRC32 mask is `0x9159` and the expected reading is `0x8019`. In [the fixture](../checksum/seven.ent#L51) replace only the second witness. Digits run least significant bit first within each byte.

| Record bytes in hex | Payload witness | Masked CRC32 | Result |
| --- | --- | --- | --- |
| `42 C8 00` | `0001001100000000` | `0x9158` | Correct width, fails the header B equations |
| `42 A3 FF` | `1100010111111111` | `0x8019` | Valid alternative witness |

The [reference generator](reference.py) checks the two readings with Python's `zlib.crc32`. The [checksum study](../checksum/README.md#which-seven-bits-suffice) compares the model to a full enumeration of this record layout. The kernel establishes the bit under the supplied equations. A different record format or a different checksum algorithm would need its own link to the equations.

## What the delivery proof establishes

[The Lean model](Delivery.lean) imports Init and represents a context, a ticket, an optional displayed result and three actions. A context includes document, open lifetime, version, worker generation, request, command and input identity. For arbitrary finite action lists, `noRevival` excludes redisplay of every previously issued ticket after invalidation. `scope` ties approved, audited and type-only outcomes to the matching command. `changed` blocks a mismatched context, `oneShot` blocks a second delivery and `delivers` proves that a matching fresh request can succeed.

[The check](check.py) rebuilds the model with Lean 4.36.0, replays it with `leanchecker --fresh` and checks [the axiom lists](Compare.lean). The first two theorems use `propext` and `Quot.sound`. The other three use `propext`. A separate finite comparison runs the [Python ledger](../../server/lifetime.py) and the Lean transition function on 12 actions to depth four. It compares serial, active context class and displayed outcome at 22,620 nonempty prefixes of 20,736 complete histories.

The model assumes faithful observations and invalidation events. It cannot establish the correctness of file sampling, the CLI, OS process delivery or editor event handling. The finite comparison checks selected contexts and outcomes. [The M8 refinement](../../docs/ROADMAP.md#05--cross-the-application-boundary) covers the separate sampling controller. It says nothing about the scheduling of editor processes.

## Client measurements

Use [the paired procedure](#repeat-the-checks) with a prepared native analyzer. The timed interval for first feedback starts with the request to open the reader in an already running editor and ends with the first matching diagnostic. It includes service startup. The edit interval starts just before replacing the buffer and ends after observing both a fresh hover and cleared diagnostics. Navigation during verification measures a symbol query and a hover together while a verifier is running. Verification intervals include the command request, compilation, replay and delivery. Cancellation starts with the client action on a running process and ends when the client has an error response and the runner has finished cleanup.

Each duration includes the controller polling interval. The times labeled `late_*` also include deliberate delays and are useful only for checking that the scenarios completed. The [audit baseline](../authoring/README.md#audit-cost-and-limits) covers a different workload. Keep the application windows, host scheduling, analysis process and command-line replay costs separate when comparing results.

**Measured** on an Apple M2 Max running macOS 27.3 arm64, Python 3.15.3 and Lean 4.36.0 under the [current review](../../docs/VALIDATION.md#repeat-the-checks). Neovim ran headlessly and VS Code used a private development profile on the desktop. For a check with the release VSIX, see [the change tests](changes.py). The [recording](results.json) covers five successive pairs, ten editor sessions in all. The two clients ran concurrently within each pair. Normal desktop activity continued. No other Entalith suites ran alongside these pairs. The table reports the median and observed range for five sessions of each client.

| Interval | Neovim 0.13.0 (ms) | VS Code 1.150.0 (ms) |
| --- | ---: | ---: |
| First reader diagnostic | 1,045.5 (940.0–1,634.4) | 1,474.3 (1,422.6–1,907.9) |
| Repair to clear diagnostics and fresh hover | 80.2 (78.6–84.6) | 84.9 (79.7–88.8) |
| Symbols and hover during verification | 55.7 (54.5–81.9) | 69.4 (46.3–79.6) |
| Image change to fresh hover | 30.3 (23.1–30.9) | 28.7 (22.9–30.7) |
| Verify repaired reader | 19,045.3 (17,442.1–24,435.6) | 19,138.6 (17,920.7–23,818.6) |
| Verify repaired checksum witness | 13,371.7 (11,842.1–14,408.7) | 13,199.0 (11,988.6–14,238.8) |
| Reject changed return | 17,139.0 (16,278.9–19,811.3) | 17,579.1 (15,678.3–19,847.5) |
| Audit trace against a local image | 17,154.2 (15,068.2–19,042.3) | 17,124.3 (15,409.5–18,822.5) |
| Cancel and finish worker cleanup | 54.7 (47.9–61.3) | 56.9 (47.9–57.8) |

All 160 reports matched their CLI references, including 20 audits after server shutdown. The references were collected on this Mac. The [0.8 measurements](https://github.com/yongsk0066/entalith/tree/v0.8.0/experiments/editor) used an Ubuntu arm64 container, so differences conflate the review and environment. All ten fresh verifications after the delayed responses succeeded. None of the 40 delayed approvals produced a current result or an output packet.

**Interrupted series.** The first attempt under this review completed one pair. In the second, the VS Code server wrote its stop marker but the separate `code --wait` launcher exceeded the 20-second exit limit. The post-close audit for that session did not run. We retained the failure, changed the harness to wait for the bundled desktop process and required a zero exit status. The timeout, product, inputs and checks stayed fixed. We restarted the entire five-pair series with new profiles. Both sets of CLI references were byte-identical across attempts. In the first pair, which completed twice, only the duration fields changed. No times from the interrupted run enter the table.

The [0.5 measurements](https://github.com/yongsk0066/entalith/tree/f145e34cb9d310a9d8851c8b2c4deb80728f8202/experiments/editor) used a different review. Other builds and checks ran concurrently. For an isolated comparison of scheduling and encoding at the same review, see the [32-document study](../session/README.md#foreground-and-background).

Both clients returned symbols and a hover before the ongoing verification finished in every trial. The image change interval ends when a new hover request rechecks the file and returns. Background polling can take longer. The observations come from one machine under variable load. They cannot establish relative editor speed, user effort or a latency guarantee.

## Warm server timings

Use the prepared native environment and the public server. [The measurement client](latency.py) starts five independent processes. It opens one document at a time, warms it with a symbol request, then sends 100 full replacements per size in each process. Each edit alternates between two module names. The client waits for the matching version's diagnostics and a symbol response and checks the new name. It separately times navigation to the second certificate of [the recovery proof](../../contracts/recovery.ent#L37). The [raw samples](warm.json) are in microseconds.

```sh
python3 -ISB experiments/editor/latency.py "$work/warm.json" --prepared "$work/frontend"
```

**Measured** on Apple M2 Max, macOS 27.3, Python 3.15.3 and Lean 4.36.0 under the [current review](../../docs/VALIDATION.md#repeat-the-checks). Normal desktop activity continued during the measurement. Each row has 500 observations, including serialization, stdio, server work and response decoding. The percentiles use the nearest rank across the five runs. No samples timed out.

| Source bytes | Operation | Median (ms) | p95 (ms) | Maximum (ms) |
| ---: | --- | ---: | ---: | ---: |
| 324 | Edit paused reader and request symbols | 1.149 | 1.323 | 1.445 |
| 816 | Edit recovery and request symbols | 1.699 | 1.913 | 3.000 |
| 816 | Symbols only | 0.157 | 0.231 | 0.529 |
| 816 | Hover | 0.115 | 0.170 | 0.409 |
| 816 | Definition | 0.099 | 0.155 | 0.291 |
| 816 | Completion | 0.100 | 0.154 | 0.302 |
| 16,384 | Edit padded recovery and request symbols | 3.536 | 3.808 | 4.307 |
| 16,385 | Reject oversized document and return no symbols | 0.512 | 0.620 | 1.040 |

The two large documents use whitespace padding to vary bytes without adding declarations. For a contract with 256 records at the source limit see the [foreground and background comparison](../session/README.md#foreground-and-background). These times omit preparation, startup, editor scheduling, rendering and kernel verification. They do not measure user effort.
