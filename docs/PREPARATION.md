# Prepare a reviewer-local verifier

This development experiment saves compiled Lean imports across commands.
Every recipient chooses a review, an installation they control and a
question. Every invocation reads the complete selected input and checks a
new proof in a fresh kernel. The normal [source verifier](REPLAY.md)
remains available. This command has no dependency on the
[editor analyzer](EDITOR.md#prepare-the-analyzer).

**When is setup worthwhile?** In the [seven-request project comparison](../experiments/handoff/BOARD.md)
a single cold audit took 3.657–7.404 s longer with setup and
2.737–5.318 s longer in the [repeat](../experiments/handoff/BOARD.md#repeat-with-the-checked-launcher).
Preparing both roles saved time by the second request in each of
the six rounds in both recordings. This break-even point is specific
to the workload and machine. See the
[four observation edits](../experiments/handoff/RESULTS.md#repeat-with-the-checked-launcher)
for a different mix.

## Establish trust first

Use an inspected checkout, Python 3.11 or later and the pinned Lean
installation. Only run code and load products that you trust. Verify the
revision and its source inventory by an independent channel. The
[preparation inventory](../review/preparation.sha256) lists the additional
launcher and two host modules along with the [ordinary review](../review/inputs.toml).
The launcher checks the exact four lines before preparing or loading
imports and again before returning a successful result. A changed
host module, review or list requires investigation even on a first
build with no saved pin. The check detects drift. A matching list in
an untrusted checkout cannot authenticate the code already running.

From the repository root after approval, use a new directory under a
private, owner-controlled parent. The following example selects the
published 0.9 review and a single observation profile. Substitute your
independently accepted digest. Save the pin produced by your own
preparation separately from its build directory.

```sh
shasum -a 256 -c review/preparation.sha256
work=$(mktemp -d)
review=19664103c2c47ba33c08c204e8058a4eb453d988a27a0ea88c75c8a4ed023c07
bin/entalith-prepared prepare --profiles observation --review "$review" \
  --build "$work/imports" > "$work/receipt.json"
pin=$(python3 -ISB -c 'import json,sys; print(json.load(sys.stdin)["pin"])' < "$work/receipt.json")
```

A successful setup reports `PREPARED` and `approved: false`. Treat a
missing pin, interrupted setup, moved directory or changed environment as
requiring new preparation. Keep the previous trusted installation intact
while checking a replacement. The pin depends on the local installation
and cannot be supplied by a sender.

## Issue and receive

Use the same profile sequence on every call. This example checks the
current answer for the public join repair. On independent receipt run
the previous setup on the receiving installation, obtain the expected
question separately and transfer only the evidence and any source
selected for comparison.

```sh
goal=experiments/application/join/one/goal.json
source=experiments/application/submissions/join-ent-one/proof.ent
bin/entalith-prepared verify "$source" --expect "$goal" \
  --profiles observation --review "$review" --build "$work/imports" \
  --pin "$pin" --bundle "$work/join.vproof"
bin/entalith-prepared audit "$work/join.vproof" --expect "$goal" \
  --profiles observation --review "$review" --build "$work/imports" \
  --pin "$pin" --source "$source"
bin/entalith audit "$work/join.vproof" --expect "$goal" --source "$source" --json
```

Check both the return code and the report. Verification requires
`ACCEPTED` and audit requires `AUDITED`, each with `approved: true`.
A rejection (1), open proof (2) or invalid request (3) cannot grant
approval. Optional `--timing` writes instrumentation to standard error.
Discard any partial output after an interrupted command.

| Preparation profile | Operations | Independent selection |
| --- | --- | --- |
| `observation` | `verify`, `audit` | Exact observation question |
| `change` | `verify`, `audit` with `--claim` | [Change judgment](CHANGE.md), with `--previous-expect` exactly for preservation |
| `wasm` | `verify`, `audit` | Wasm question, ABI and `--artifact` image |
| `sampling` | `verify`, `audit` | Sampling question including credits and `--artifact` image |
| `project` | `project`, `audit-project` | [Observation roots and read scope](PROJECTS.md) |
| `address` | `project`, `audit-project` | [Address roots](ADDRESS.md) and approved `--imports` |
| `codebook` | `project`, `audit-project` | [Codebook roots](CODEBOOK.md) |

Omitting `--profiles` selects `observation,change`. Select a comma-separated
sequence without duplicates. Supply explicit `.json` question files here.
Use the source verifier for named challenges. Wasm and sampling share
a driver. The installation checks the selected library separately even
if the driver imports both. Supply `--artifact` when issuing a proof about
an image. Audit can use an embedded image and reports that origin.
Pass the file explicitly to check independently obtained bytes.

Project verification may propose calculations
from `--reuse`. Project audit reconstructs the proof inline. Changing
profiles, their order or approved imports requires a new setup. For
other targets use the source verifier.

## What the pin covers

[Preparation](../preparation/store.py) derives the import graph from the
approved review, including the order of imports and exact driver sources.
The pin binds that graph, compiler and driver options, review, policy,
platform, host scripts, interpreter and the locally produced module bytes.
Each invocation fingerprints the Lean executable, loadable entries under
its library tree and shared libraries under its library directory. The
reviewer still trusts the OS, filesystem, loader, system libraries,
interpreter, checkout and compiler. Hashing an installation records what
was chosen. It does not establish its provenance.

[Acquisition](../preparation/request.py) captures regular files,
permissions, file identities and raw bytes, including the independent
project selection and optional prior evidence. Single claims select the
question first and capture the image, packet and source in the same order
as the source verifier. Refusals identify the completed stages. For
example, a missing plan retains the question digest, and an occupied
output path also retains the supplied file digests. The prepared host
requires regular input files and refuses a symbolic link at the last
path component, including on a single claim. Project discovery uses the
reviewed reader to authorize each module name before opening the source. On success the host checks that the frozen
selection and submission still match discovery. It binds the command,
claim, role of each input, question and review. The driver reads fresh
copies of the selected products and runs once. The launcher rechecks
the installation and inputs before returning a verdict or writing a
packet to a new file. This detects ordinary concurrent edits and
substitutions. It assumes a trusted host throughout and supplies no
filesystem transaction or protection against a malicious process with
the same privileges. Do not place a build or output directory under
sender control.

For controlled failures and source comparisons see the
[installation tests](../tests/test_preparation.py) and
[matched handoff design](../experiments/handoff/PREPARATION.md).
