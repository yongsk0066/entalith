# Review successive edits

You are reviewing the reader at exposure 17. The author supplies one witness, fills in a missing branch and later replaces that proof with direct exclusion. Keep the same goal and compare the three attempts.

```sh
bin/entalith session <<'REQUESTS'
{"source":"contracts/paused.ent","expect":"reader17"}
{"source":"contracts/covered.ent","expect":"reader17"}
{"source":"contracts/exclude.ent","expect":"reader17"}
REQUESTS
```

The first request builds 52 modules and leaves the root `OPEN`. The next two each restore 52 modules and return `ACCEPTED`. The two derivations and input identifiers differ. The command exits with code 2 because one request stayed open. A session can also switch goals. If the next review needs fewer modules, the child sees only those it needs.

**Choose the command by the work you have.** For one file or one bundle, use [verify or audit](AUDIT.md). If you already have several files with one expected goal and image, [verify them together](AUDIT.md#identify-a-submission). For edits arriving one by one, start a session. See the [paired comparison](../experiments/session/README.md#successive-reviews) for preparation, first use and later requests.

## Issue and independently audit

Use a new directory. The first line below runs a type check. The second asks for a proof. Only the second can write a packet.

```sh
work=$(mktemp -d)
bin/entalith session --json > "$work/replies.jsonl" <<REQUESTS
{"mode":"check","source":"contracts/covered.ent","expect":"reader17"}
{"source":"contracts/covered.ent","expect":"reader17","bundle":"$work/reader.vproof"}
REQUESTS
python3 -ISB - "$work/replies.jsonl" <<'PY'
import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    item = json.loads(line)
    build, report = item["build"], item["report"]
    print(item["sequence"], report["status"], report["approved"],
          len(build["compiled"]), len(build["restored"]))
PY
bin/entalith audit "$work/reader.vproof" --source contracts/covered.ent --expect reader17
```

The summary reads `1 TYPED False 52 0` and `2 ACCEPTED True 0 52`. By the time the auditor runs, the compiler products are gone. Expect `AUDITED`. The packet uses the same [format and checks](AUDIT.md#what-a-reviewer-can-inspect) as one-shot verification. The recipient chooses the reviewed checkout, expected goal, source and any local image independently. See the [transfer test](VALIDATION.md#session-controls) for audits on macOS and offline Linux.

## Send a request

Use this local interface only with trusted commands. Whoever supplies the paths directs file reads and can request creation of a new file. Never forward lines from a submission. The contract, independent goal data and image remain subject to the usual checks.

- Start `bin/entalith session --json` from the directory in which to interpret relative paths. Optionally select `--lean-prefix DIR` and [`--imports DIR`](AUDIT.md#optional-reviewed-imports) for the entire session. Use an installed toolchain and a private temporary directory. There is no editor installation argument.
- Send a UTF-8 JSON object per line, at most 16,384 bytes **including** the line ending. Send LF and flush to get a reply without closing stdin. Every value is a nonempty string without NUL. Duplicate and unknown fields fail. An oversized line is drained through its end before reading the next command.
- Read one complete line of JSON before sending the next command. Treat an unexpected end of output, a missing sequence number, an invalid reply or a failed startup as a failed exchange. Do not infer success from a file appearing on disk.

| Field | Interpretation |
| --- | --- |
| `source` | Required path to one saved ASCII contract |
| `expect` | Required reviewed challenge name or path to an independent goal JSON file |
| `mode` | `verify` by default, or `check` for typing only |
| `artifact` | Path to the specific program bytes when required by the goal |
| `bundle` | Optional, only with `verify`. Supply a new filename in an existing directory |

Spelling and line endings in the source matter. Each request captures its inputs again. The command size bound is independent of the [file limits](LANGUAGE.md). To switch to sampling, create the [reference image](SAMPLING.md) and send, for example, `{"source":"contracts/sampling/early.ent","expect":"goals/sampling/reader.json","artifact":"pair.wasm"}`.

## Interpret a reply

Each envelope carries a one-based `sequence`, `report`, `build` and `closed`. Apply the [ordinary verdict checks](AUDIT.md) to `report`. Even a successful `check` has `approved: false`. A completed build lists `driver`, `compiled` and `restored`. These module names describe work, carry no proof authority and never enter the packet. The entry point runs from source. A command failure can leave `build` null.

After an ordinary `OPEN`, `REJECTED` or malformed command, you can submit a correction. If you start without `--imports` and ask for `qristal17`, only that command fails. Expect `INVALID`, no build and `closed: false`. You can still review local goals. Start a new session with `--imports` for the external goal.

On `closed: true` discard the session. Once you select an import directory, missing or changed files in the requested dependency graph are fatal. A failed build, a change to the review, a damaged product or a failed binding check during replay retires the store. Inspect the failure and start a separate clean invocation with trusted inputs. The launcher does not silently retry. On EOF the process discards its products and exits with the first code present in the priority order `3` (invalid), `1` (rejected), `2` (open), `0` (all successful or no requests).

## What survives a request

The [parent](../tools/review_session.py) keeps reviewed source bytes and compiled imports in memory. Each request resolves the import graph again, checks approved external inputs and writes the selected products to a new private directory. Missing modules are compiled there. The parent checks the tree against the expected inventory, makes files and directories read-only and checks them again after the child exits. Requests and other writable data live separately. A different executable path, working directory or persisted manifest cannot supply a cached result.

Every independent request that reaches Lean runs in a fresh process. The [kernel](../audit/Kernel.lean) reconstructs the reachable proof declarations for verification. No earlier verdict, elaborated proof, controller state or editor cache can complete a new proof. A [checked continuation](../experiments/session/README.md#what-can-cross-a-pause) is a research control.

The [trust boundary](../SECURITY.md#review-sessions) includes the local user, private scratch space, Python process, operating system, approved checkout and complete installed Lean distribution for the lifetime of the session. File modes and checks at two instants cannot protect against a hostile process acting as the same user. Stop and re-establish the trusted environment after a toolchain change.
