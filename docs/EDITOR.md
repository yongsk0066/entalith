# Edit a contract

Open a [paused proof](../contracts/paused.ent). At the end of line 11, hover over the closing parenthesis. The missing slot is `join.branchB` and its required type is `Reader.Right`. You can inspect the surrounding proof even while a separate process checks the five earlier steps.

The [VS Code](#vs-code) and [Neovim](#neovim) clients are experimental. Both use the language service from a trusted source checkout. No editor is required to [verify and audit](AUDIT.md) evidence.

For a [project](PROJECTS.md), start with one file. Open [Board](../contracts/board/Board.ent) and hover over `reading` to see the local projection calculated by `infer`. Changing `project 1111` to `project 1110` leaves its first row undetermined. The editor can locate the local branch in a `borrow` but does not open other files to resolve exports or select roots. Select [Analyze Project Changes](#inspect-a-project-change) for a saved graph, or use `bin/entalith project` with independent roots for a transferable result.

## Prepare the analyzer

Use a local installation on Linux or macOS with Python 3.11 or later. Install the [pinned Lean](AUDIT.md#prepare-once) and run these commands from the Entalith root. Use a trusted path for `python3` and keep the checkout and analyzer outside any untrusted project.

```sh
bin/entalith-lsp prepare
work=$(mktemp -d)
cp contracts/paused.ent "$work/reader.ent"
printf '%s\n' "$work/reader.ent" "$work/reader.vproof"
```

The first command builds the fixed analysis environment under `~/.cache/entalith/<review-sha256>`. By default, it links the analyzer directly to the shared runtime in the pinned Lean installation. Keep that installation in place. The command stages the complete analyzer in a temporary directory on the same volume. Run it once per review.

Preparation refuses to overwrite an existing directory, including one left by an interrupted older installer. To recover, use `bin/entalith-lsp prepare --prepared "$work/frontend"` with a new absolute directory and select it in the client. Use `--interpreted` during preparation if native linking is unavailable. Both modes require Lean. A damaged or outdated installation needs a new preparation and a client restart.

The default installation provides 13 registered challenges and three standalone data-driven profiles (`affine`, `wasm` and `sampling`). To include all 16 challenges, first [install the reviewed upstream sources](AUDIT.md#optional-reviewed-imports). Use `bin/entalith-lsp prepare --imports "$imports" --prepared "$work/full"` and set **both** the imports and prepared paths in the client. Use the same installed Lean prefix for preparation and serving.

Both editors highlight [codebook](CODEBOOK.md) tables, filters and [address](ADDRESS.md) records offline. In [Seam](../contracts/address/Seam.ent), follow `trace` in `certify` to its graph or try a noncanonical negative zero by writing `n0`. The server offers local definitions and completions for the table in `certify` and the filter in `borrow`. It leaves the provider and export unresolved even when their names coincide with a local declaration. An individual module does not supply the public questions or the authorized sibling files. Use [project verification](PROJECTS.md) and `audit-project` for those results. The server cannot issue a project decision from the open buffer.

### VS Code

Build the development extension from this checkout and compare it with the [0.9.1 build digest](../experiments/handoff/editor.sha256). For the [0.9.0 release](https://github.com/yongsk0066/entalith/releases/tag/v0.9.0), authenticate the release and check its extension against the [original digest list](../experiments/application/SHA256SUMS). The older extension lacks the refresh picker. The archive includes the client dependencies and their licenses. The server still requires the trusted checkout, Python and Lean. The narrow verifier archive alone cannot serve editor requests.

To try an isolated profile, the following commands build with Node.js and npm. If the pinned dependencies are already cached, append `--offline` to the build command. To use the downloaded archive instead, set `vsix` to its absolute path and skip the build.

```sh
vsix="$work/entalith-0.9.1.vsix"
python3 -ISB tools/vsix.py "$vsix"
(cd "$work" && shasum -a 256 -c "$OLDPWD/experiments/handoff/editor.sha256")
code --user-data-dir "$work/profile" --extensions-dir "$work/extensions" --install-extension "$vsix"
code --user-data-dir "$work/profile" --extensions-dir "$work/extensions" --new-window "$work/reader.ent"
```

In the new window set the **user** setting `entalith.serverRoot` to the absolute path of the checkout root and reload the window. To develop the extension from source, start an [Extension Development Host](https://code.visualstudio.com/api/working-with-extensions/testing-extension) from this checkout.

```sh
npm ci --prefix editors/vscode --ignore-scripts --no-audit --no-fund
code --new-window --extensionDevelopmentPath="$PWD/editors/vscode" "$work/reader.ent"
```

Use a trusted window for the example. In [Restricted Mode](https://code.visualstudio.com/api/extension-guides/workspace-trust) the grammar remains available while the service stays off. To use only highlighting, set `entalith.enableServer` to `false` and reload. The development host can use the surrounding checkout. Optional user settings are `entalith.prepared`, `entalith.imports` and `entalith.leanPrefix`. Enter absolute paths and reload. The [client](../editors/vscode/extension.cjs) ignores workspace choices of installation paths.

Use the Problems panel, hover, Go to Definition, Outline and Trigger Suggest. Select the Entalith commands from the Command Palette.

### Neovim

Put the following lines in your trusted Lua configuration before opening a file. Substitute the absolute path to the checkout. The first line alone loads file type detection and syntax at startup with normal plugins enabled.

```lua
vim.opt.runtimepath:prepend('/absolute/path/to/entalith/editors/neovim')
require('entalith').setup({})
```

The [client](../editors/neovim/lua/entalith.lua) accepts optional absolute paths named `prepared`, `imports` and `lean_prefix` in the setup table. Start `nvim "$work/reader.ent"`. Use `K` for hover, `:lua vim.lsp.buf.definition()`, `:lua vim.lsp.buf.document_symbol()` and insert-mode `Ctrl-X Ctrl-O` for completion. Use `:lua vim.diagnostic.open_float()` on an error. The commands below are local to the buffer. Use `:bdelete` to close the document. A hidden, loaded buffer can still own a request.

## Repair and hand off

Analysis follows unsaved text. Save before running a review. The clients ask for an **independent** challenge or absolute goal JSON path, an optional local Wasm file and, where applicable, a bundle path. Use absolute paths for every file. Cancel the prompt to abandon the selection.

| VS Code | Neovim | Meaning of a successful result |
| --- | --- | --- |
| Entalith: Preview Proof Repairs | `:EntalithRepair` | Compare advisory diffs under one goal. A confirmed choice changes only the buffer |
| Entalith: Analyze Project Changes | `:EntalithImpact` | Predict work for saved modules and optionally trace the first actual failure in a fresh CLI run |
| Entalith: Check Types | `:EntalithCheck` | `TYPED` checks the shape. A witness can still be false |
| Entalith: Verify Contract | `:EntalithVerify` | `ACCEPTED` verifies the selected claim and can create a new `.vproof` |
| Entalith: Audit Proof Bundle | `:EntalithAudit` | `AUDITED` replays an existing packet and compares the saved source |
| Entalith: Cancel Review | `:EntalithCancel` | Withdraw the pending request for this document |

1. Verify the copy with `reader17`. Leave the image and output fields empty. The command reports `OPEN`. The diagnostic locates the missing argument at line 11, column 52. Hovering now distinguishes five kernel-checked steps from the blocked join.
2. Run the repair command with the same `reader17`. Leave the program field empty. Choose **Reviewed rules only**. Compare [coverage and exclusion](REPAIR.md#see-both-routes). VS Code shows both changes in **Entalith Repairs**. Scroll the output, click the desired entry in the picker and confirm the diff. Keep the original file tab active. In Neovim scroll the preview, press the route number to confirm, or press `q` to close. Select `join`. The new claim and its use arrive together. They still need proof checking.
3. Save and verify under `reader17`. Use the new bundle path printed during setup. Check for `ACCEPTED`. Close the editor and run the command below in the original shell. An independent reviewer can do this with a separate installation and their own choice of source and goal.

```sh
bin/entalith audit "$work/reader.vproof" --expect reader17 --source "$work/reader.ent"
```

You can undo the entire change in one operation. Request a new preview after any revision. To try a [bad checksum witness](REPAIR.md#fix-a-certificate), select the absolute goal path and enable affine generation explicitly. A refusal leaves the evidence for the author to supply.

Reopen the reader and change the new line to `claim branchB using later;` as in the [wrong exposure example](../contracts/stale.ent). The supplied type `Reader.RightLater` cannot close the slot. No previous approval carries over.

For a [finite trace](LANGUAGE.md#write-an-execution-trace) supply the independent goal and the image to check or verify. Auditing with no image checks embedded bytes. Supplying a local file also compares its exact contents. For a reviewed challenge with a built-in image, see [how to bind a file](AUDIT.md#bind-executable-bytes). No image is executed by the language server. For an end-to-end exercise, [test a ready flag](../experiments/editor/flag/README.md) against two different programs while keeping the required observations fixed.

## Refresh an earlier contract

Open a working copy of the [earlier proof](../experiments/application/submissions/registry-ent-base/proof.ent).
Select **Preview Proof Repairs** in VS Code or **EntalithRepair** in Neovim.
Give the [current question](../experiments/application/registry/one/goal.json),
leave the image empty and choose to update observations on this earlier proof.
Give the [previous question](../experiments/application/registry/base/goal.json).
Use absolute paths. Inspect the differences and apply the chosen edit to the
buffer. Save it separately before verification. For the [loss](../experiments/application/registry/two/goal.json)
start again with the earlier proof. Choosing the conflict opens a new JSON
buffer. Save that buffer to a new file, then [verify and challenge the explanation](REPAIR.md#keep-the-contract-and-revise-the-facts).

Both clients require `experimental.entalith.refresh` equal to 1 for the
new input mode. The request carries `refresh: true`, `generate: true`,
`previousExpect` and `expect` alongside the saved document identity.
An attachment requires `experimental.entalith.attachment` equal to 1.
Resolve its ID with `attachment` in place of `proposal`. The server
accepts no output path and consumes the offer once. The [version comparison](../experiments/editor/README.md#cross-the-090-boundary) checks the fallback with earlier clients and servers.

## Compare two saved observations

Open a copy of [the changed record](../contracts/changes/registry-repair.ent). Select **Preview Proof Repairs**, give the [new independent question](../experiments/application/registry/one/goal.json) and leave the image empty. Choose comparison with evidence transfer and supply the [prior source](../experiments/application/submissions/registry-ent-base/proof.ent) and [its own goal](../experiments/application/registry/base/goal.json). Use absolute paths.

Inspect the broken equation, retained row combinations and proposed witness. Apply only after checking the diff. If either saved input changes, request a new preview. To see where repair stops, repeat with [the loss](../contracts/changes/registry-loss.ent) and [loss question](../experiments/application/registry/two/goal.json). The candidate pair gives different readings. Look for `bit 0 used prior rows [4]`. The [trace](../experiments/maintenance/DIAGNOSIS.md) identifies an earlier equation that distinguishes those inputs. Use [the offline refutation](CHANGE.md) to prove the disagreement.

## Inspect a project change

Follow [Predict an edit](PROJECTS.md#predict-an-edit) through creation of `board.vproof` and the `forecast` directory. Open `forecast/Alarm.ent`. Save all modules. Run **Analyze Project Changes** or `:EntalithImpact`. Supply the absolute paths to `goals/board/roots.json`, `forecast/project.json` and `board.vproof`, in that order. Choose the prediction alone or include fresh replay.

The forecast identifies the changed token in `Board`, its readers and the independent `Pulse`. Replay exposes the epoch mismatch at `Alarm` line 13. The result is a historical explanation. It leaves the local missing-project diagnostic intact, creates no proof or edit and authorizes no other module. A [separate issuance and audit](PROJECTS.md#hand-off-a-project) remain necessary. Reopen or save any out-of-sync module and repeat the request after edits.

## Inspect a schedule

[Extract the sampler](SAMPLING.md#verify-and-hand-off). Open [early.ent](../contracts/sampling/early.ent) and hover over `cancel` at line 17. Ticket 3 is live before the event. The candidate group remains pending afterwards. At line 21, `narrow` keeps candidate 2 and excludes its rival. Follow `jobs` in the `dispatch` claim to the schedule, then `frame` there to the candidate table.

Select [reader.json](../goals/sampling/reader.json) and the extracted `pair.wasm` when verifying. A new hover on the claim should show approval. For [stale.ent](../contracts/sampling/stale.ent), select [wide.json](../goals/sampling/wide.json) and the same program. The last witness uses the earlier epoch. The diagnostic points to 17 at line 25, columns 16–18 with an exclusive end. Only calibration passed. A hover preview can explain the refusal before checking a proof.

Compare [paused.ent](../contracts/sampling/paused.ent) with [refuted.ent](../contracts/sampling/refuted.ent) under [its own goal](../goals/sampling/refuted.json). The schedule is identical. Both contract hovers show three reservations out of six. Candidate 1 already refutes the second request, even though candidate 3 can still prevent a unique answer. Both diagnostics point to the pause on line 18.

The [client experiment](../experiments/sampling/README.md#editor-and-offline-checks) exercises these routes. Use [the separate draft command](SAMPLING.md#ask-for-a-draft) for a generated schedule. The repair commands offer no schedule edits.

## Reading a result

[Analysis](ANALYSIS.md) uses the proposed interpretation. The analysis process cannot approve evidence. A broken declaration can leave later names navigable. Advisory errors after a gap do not increase the checked prefix. The retained [plan grammar](REPLAY.md) supports navigation and analysis. Use its own launcher to replay plans.

The server runs one verification at a time. A second document can queue a verification. You can navigate while it runs. A result notification is a **historical snapshot**. Request a new hover to check whether the result is still available. Changing a document, reopening it, replacing an input, changing policy or losing a worker can retire a result even if an undo restores the original bytes. A cancelled request may have completed just before cancellation. Audit any existing packet independently.

Use local regular files. The server compares the exact synchronized text to disk, including line endings. A client that normalizes a BOM, newline or line endings can require a new save. Review external files as stable inputs. The [delivery checks](ARCHITECTURE.md#editor-and-verifier) sample file metadata on a 200 ms interval and reread content before delivery and on a new hover. Detection can take longer under load. A notification or an open tooltip can still show a past result. These checks cannot establish an atomic snapshot across independent writers. Stop the client before updating an installation. For confidential inputs review the [trust boundary](../SECURITY.md#editor-installations) before using a client.

**Save recovery.** If the text in a save notification disagrees with the synchronized buffer, the server withdraws the old result and blocks review. Send a newer full replacement or reopen the file. Save matching bytes before verifying. A repeated save notification alone cannot repair the disagreement.

Try opening the [paused reader](../contracts/paused.ent) in a second buffer during verification of the [complete reader](../contracts/covered.ent). You can inspect a repair in the second buffer. Cancelling its preview lets an outstanding analysis reply drain before the next query. A worker failure still retires results from its generation. The [two-client check](../experiments/session/README.md#two-open-buffers) exercises both buffers, undo, cancellation and a fresh audit.

Every editor verification still pays the cost of a clean CLI build. A [repair preview](../repair/service.py) for a registered program can run an additional CLI type check in parallel. This can use two builds at once. The preview cannot approve a proof. To share compilation across a sequence of saved edits, use the separate [CLI session](SESSION.md).

## Connect another client

Use `bin/entalith-lsp serve` over standard input and output from the trusted checkout. Pass the same `--prepared`, `--imports` and `--lean-prefix` paths as needed. The [session](../server/session.py) implements a subset of [LSP 3.17](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/). The language ID is `entalith`. Use UTF-16 positions, full replacements with increasing versions and document open and close notifications. The server publishes diagnostics and answers hover, definition, document symbol and completion requests. See the [VS Code client guide](https://code.visualstudio.com/api/language-extensions/language-server-extension-guide) and [Neovim LSP reference](https://neovim.io/doc/user/lsp.html).

For explicit review use `workspace/executeCommand` with `entalith.check`, `entalith.verify` or `entalith.audit`. Send one object in `arguments` with the open local file `uri`, current integer `version` and `expect`. Optional fields are `artifact` and `bundle`. Check takes no bundle, verify can write a new packet and audit requires an existing one. The response contains the exact CLI `report` plus the request, command and document identity. Its `inputs` field identifies the local capture including file metadata. The portable [proof identity](AUDIT.md#identify-a-submission) is in the report. Keep these separate. Use `$/cancelRequest` to cancel.

The shipped clients require `experimental.entalith.review` equal to 1 and the requested command in the advertised list. A client without this match keeps ordinary navigation and can use the separate CLI. With `experimental.entalith.changes` equal to 1, the repair picker offers [comparison with an earlier observation](REPAIR.md#compare-two-observation-goals). Select the current independent goal first, omit the image, then supply the previous saved source and its own goal. Review the prior consumers, first changed equation, surviving evidence and any candidate refutation. Both old files join the set of watched inputs.

With `experimental.entalith.impact` equal to 1, send `entalith.impact` with `uri`, `version`, absolute `project`, `expect` and `previous` paths and a Boolean `replay`. The open file must belong to the adjacent manifest. Independent roots authorize sibling reads. The [snapshot](../server/impact.py) binds saved inputs and versions of visible modules in this session. With replay requested, a private copy of the selected project and questions goes to a new verifier. The prior packet stays with the predictor. The report contains `approved: false`, `forecast` and a `comparison` or null. Without these capabilities, use [the CLI](PROJECTS.md#predict-an-edit).

For a [repair](REPAIR.md) use `entalith.repair` with `uri`, `version`, `expect` and optional `artifact` and Boolean `generate`. A comparison also requires absolute `previous` and `previousExpect` paths. The optional `retain` choice is `witness` or `evidence`. The response carries a local `offer`, watched paths and an `entalith.repair/1` report. Show the proposal details and diff before asking for confirmation. Send `entalith.resolveRepair` with only `uri`, `version`, `offer` and the selected `proposal` ID. A successful resolution consumes the offer and returns the proposed text. Both responses carry `approved: false`. Compare lifetime, revision, selection, file states and both text digests before changing the active buffer. Never forward an arbitrary replacement, bundle path or changed goal as part of resolution. Treat the local capture and watched paths as private.

The service allows 32 open documents, 64 concurrent requests, one active verifier and one analysis preview shared by repair and impact per server. A [serial analysis queue](ARCHITECTURE.md#editor-and-verifier) coalesces replacements and gives interactive queries bounded priority. Frames are limited to 4 MiB. The [source limits](LANGUAGE.md#contract-grammar) are smaller. Incremental synchronization, semantic tokens, unattended edits, remote workspaces and a package marketplace are outside this release. See the [two-client checks](../experiments/editor/README.md) for tested versions and limitations.
