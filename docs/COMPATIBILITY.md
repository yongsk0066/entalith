# Development compatibility with 0.9

A recipient can keep the 0.9 verifier for the development examples.
The source verifier archive is unchanged. A development checkout adds
authoring commands, an optional [local preparation](PREPARATION.md)
and editor features. Keep those outside a release installation.
There is **no 1.0 compatibility promise**.

## What is being compared

The [interface inventory](../experiments/handoff/interfaces.json)
names the exact earlier revision, Lean commit, reviewed verifier,
policy, single and project profiles, observation claims, selection
and packet formats, exit codes and editor capabilities. It is a development
test input. Authenticate a revision and review separately. A sender
cannot choose those values.

| Surface | Interpretation in this comparison | What to do on change |
| --- | --- | --- |
| [Contracts](LANGUAGE.md#contract-grammar) and [plans](LANGUAGE.md#plan-grammar) | Use the grammar, limits, imported rules and independent goal decoders of the approved source tree | Reparse the full source. A changed import or default requires a new review |
| [Semantics](SEMANTICS.md) | Retain the selected closed statement, environment, ordered inputs and coverage assumptions. Binary digits start with column zero | Check offsets and equation occurrences even when the answer looks familiar |
| [Policy](AUDIT.md#identify-a-submission) | `strict-constructive`, only `propext` and `Quot.sound` allowed as axioms. No external proof oracle | Changed review, toolchain or policy cannot inherit approval |
| [Single claim](AUDIT.md#hand-off-a-proof) | `entalith.proof/1`. Select a question, judgment and any earlier question separately | A preservation packet is specific to both questions |
| [Project](PROJECTS.md#hand-off-a-project) | `entalith.proof/2`. Select the roots and permitted reads independently | Reconstruct each required proof and any imported facts |
| Diagnostic | For verify and audit, 0 with the expected positive status and `approved: true`, 1 rejected, 2 open, 3 invalid | Keep refusal reason and input bindings. Wording, spans, editor messages and timing fields may change |
| [Editor](EDITOR.md) | Development VSIX 0.9.1 checks advertised capabilities against the installed server | Keep its [digest](../experiments/handoff/editor.sha256) separate from the 0.9.0 extension. An unadvertised operation stays unavailable |
| [Installation](../experiments/distribution/README.md) | Use the approved source inventory, Python 3.11 or later and Lean 4.36.0. Retain the [two licenses](../README.md#license) | Discard incomplete builds. Rebuild native products for the new host. Save the previous trusted tree for rollback |

A successful preview, diagnosis or build may also exit 0. None
of those operations approves a proof. Preserve the original review
for an older packet. The [0.8 migration](AUDIT.md#upgrade-from-08)
reissues evidence under a different review. For 0.9 the selected
verifier, packet bytes and interpretation remain identical.

## Rehearse an upgrade and rollback

Start with a trusted [earlier checkout](https://github.com/yongsk0066/entalith/tree/6e04511a582b9576d052da63bcd96ec3515e001c).
Set `prior` to its directory. Follow the [installation steps](../experiments/application/HANDOFF.md#prepare-the-inputs)
to select `prefix`, `review` and `imports`. The [release inventory](../experiments/application/SHA256SUMS)
covers 17 assets. Compare it with the trusted release commit before
using any downloaded artifact. Use the [original twelve-case audit](../experiments/application/HANDOFF.md#check-all-twelve-packets)
in both checkouts on those files.

From the development checkout, generate the four additional packets
alongside freshly issued copies of the other twelve. Re-run at both
ends with independently approved materials. These commands assume
trusted tools. The [CI launcher](../.github/scripts/exchange.sh)
additionally denies network access during the checks.

```sh
work=$(mktemp -d)
python3 -ISBu experiments/distribution/exchange.py issue "$work/all" --escape \
  --review "$review" --lean-prefix "$prefix" --imports "$imports"
python3 -ISBu experiments/handoff/compatibility.py --prior "$prior" \
  --packets "$work/all" --lean-prefix "$prefix"
python3 -ISBu experiments/handoff/grid.py --prior "$prior" --packets "$work/all" \
  --lean-prefix "$prefix" --imports "$imports"
```

[The migration check](../experiments/handoff/compatibility.py) compares
all 153 installed files including both notices and the review. It
reissues a join and the literal project under both installations,
checks each on the other side, and compares complete replies. It
changes schema, question, policy, Lean identity and review separately
on each format and each installation. All twenty attempts were refused.
For both packet types it removes
the launcher from a temporary replacement, checks that installation
fails, re-audits under the original tree and reinstalls in a new
directory.

### Read permission is part of a project question

The [board controls](../experiments/handoff/compatibility.py) keep
the project bytes, root contracts and allowed module names fixed.
[Exact selection](../goals/board/roots.json) (`entalith.roots/1`)
requires the listed order. [Scoped selection](../goals/board/scoped.json)
(`entalith.roots/2`) reads a separate set (`entalith.reads/1`).
The test first limits that set to the same four names as the exact
selection. The module proofs agree. The two selections and packets
have distinct identities.

Each installation issues one packet. The other installation refuses
to substitute the alternative permission. Reversing the exact order,
adding an unused permission to the set or removing the helper also
fails. Reversing the set's written order preserves its meaning. After
these five refusals, both packets pass independent audit with the
original permissions.

### Change client and server separately

On macOS arm64 the [client comparison](../experiments/editor/README.md#cross-the-090-boundary)
ran in Neovim 0.13.0 and VS Code 1.150.0. The latter used independently
installed 0.9.0 and 0.9.1 extensions. Each editor covered three cases.

| Client | Server | Expected limit |
| --- | --- | --- |
| Development | 0.9.0 | Refresh unavailable. The original proof stays intact |
| 0.9.0 | Development | Use the comparison operation common to both |
| Development | Development test server without attachment delivery | Refuse the attachment. Leave the buffer unchanged |

All six runs saved a regular repair and verified it against the same
question. The complete verification reports agreed. We also saw
interrupted attempts on a busy Mac. The outer VS Code process sometimes
remained alive after a successful extension host exit and release of
the private profile. In one probe the desktop application took about
114 seconds to exit. Separate timeouts occurred even at 180 seconds.
The CLI launcher alone could return while the application was still
running.

The [harness](../experiments/editor/client.py) waits for the server
marker when the test transport is in use (20 seconds), then on macOS
checks profile release (30 seconds) and waits for the VS Code process
(up to 180 seconds). It requires a zero exit status. Repeat interrupted
runs with fresh directories. No incomplete run counts as a pass.

## Receiver challenges

On macOS arm64, the downloaded 0.9 files matched the inventory and
both source installations audited the twelve release packets under
network denial. The [expanded comparison](../experiments/handoff/grid.py)
starts from newly issued packets. Each row ends with a valid receipt
after the negative controls. The question determines the reader, even
when an incoming packet has a different format.

| Challenge per installation | Trials | Required outcome |
| --- | ---: | --- |
| Matching packet and selection | 16 | Audited |
| Other selection, same format | 162 | Rejected for a different goal or roots |
| Other format | 78 | Invalid envelope |
| Supplied source only | 16 | Rejected |
| Policy only | 16 | Rejected |
| Source and policy | 16 | Rejected |
| Current versus change judgment | 11 | Rejected |
| Earlier question for preservation | 2 | Rejected |
| Executable bytes | 2 | Rejected |

Each of 319 trials ran under the prior source installation, the
development source installation and a [separately prepared local
verifier](PREPARATION.md). All three replies agreed in the local run.
The upper three rows cover all 16 × 16 combinations with thirteen
single claims and three projects. The two source installations use the
same reviewed code. Preparation adds a host and local import inventory.
Agreement tests the migration and preparation boundaries. It cannot
detect all shared verifier defects.

The [reporting policy](../SECURITY.md) points to a private channel.
On 2026-12-17 the repository setting was enabled and the public entry
point required authentication. No report was sent. Receipt and
response by maintainers remain untested. Diagnostics, resource limits,
supported platforms, client combinations, release provenance and a
stable compatibility policy still require a release decision.
