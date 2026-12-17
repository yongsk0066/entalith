# Install a verifier and exchange evidence

A recipient can check a claim from a different machine with a reviewed source installation, Python, Lean, the question and any required imports. The full [application walkthrough](../application/HANDOFF.md) checks twelve release packets. Start here for a smaller rehearsal.

## Trust and prerequisites

Obtain and review [the source revision](https://github.com/yongsk0066/entalith/tree/v0.9.0), [lock](../../review/inputs.toml), [installation script](../../tools/install.py) and any [asset digests](../application/SHA256SUMS) independently of the sender. Check the Git object ID as well as the name of the release. The release does not provide a second signing authority. Review the [trust assumptions](../../SECURITY.md) before installing or compiling anything.

Install Python 3.11 or later and the [pinned Lean toolchain](../../docs/AUDIT.md#prepare-once) on the recipient. Obtain the selected imports before disconnecting. Keep a private, empty destination and use the recipient's own interpreter, compiler prefix and files. An application source checkout, network connection, Lake build, running service and preexisting proof cache are unnecessary for the small example.

## First offline proof

Run at the approved checkout root. The following example uses the installation script from that checkout. The explicit prefix should be the directory containing `bin/lean`.

```sh
review=19664103c2c47ba33c08c204e8058a4eb453d988a27a0ea88c75c8a4ed023c07
prefix=$(lean --print-prefix)
home=$(mktemp -d)
kit="$home/recipient"
python3 -ISB tools/install.py install "$kit" --review "$review"
python3 -ISB tools/install.py check "$kit" --review "$review"
bin/entalith verify contracts/covered.ent --expect reader17 --bundle "$home/reader.vproof"
python3 -ISB "$kit/bin/entalith" audit "$home/reader.vproof" --expect reader17 \
  --source contracts/covered.ent --lean-prefix "$prefix"
```

Expect `Checked 153 files` and then `ACCEPTED` and `AUDITED`. This local rehearsal uses separate trees on one machine. In a handoff, retain the installer, toolchain, expectations and intended source at the receiving end. Transfer the evidence separately. This minimal installation includes the locked CLI and the two licenses. For repair, the server, studies or integration tests use the full checkout.

### Interrupted or rejected upgrade

Each install targets a new directory. The installer builds a temporary tree, checks its inventory, reserves the destination and replaces the empty reservation in one rename. An interruption can leave an empty destination. An unexpected file, symlink, hard link, changed input or missing launcher permission fails checking. To rehearse a refusal, try these commands. The first two must fail.

```sh
mkdir "$home/interrupted"
python3 -ISB tools/install.py check "$home/interrupted" --review "$review"
python3 -ISB tools/install.py install "$home/interrupted" --review "$review"
python3 -ISB tools/install.py install "$home/recovered" --review "$review"
python3 -ISB "$home/recovered/bin/entalith" audit "$home/reader.vproof" --expect reader17 \
  --lean-prefix "$prefix"
```

Keep the last working installation and the original evidence until the fresh audit succeeds. [Installation tests](../../tests/test_install.py) interrupt the final rename and alter both the selected policy and products. There is no update-in-place operation or automatic recovery of an untrusted directory.

### Source archive and optional native products

For the same approved files, compare the archive bytes with the release. A local native analyzer is useful for repeated interaction. It stays outside the verifier archive. Prepare it only from trusted source with the platform's build tools. Save the returned manifest digest outside its installation.

```sh
python3 -ISB tools/install.py archive "$home/entalith-verifier-0.9.0.tar" --review "$review"
grep '[.]tar$' experiments/application/SHA256SUMS | (cd "$home" && shasum -a 256 -c -)
builder=$(python3 -ISB tools/install.py prepare "$home/native" --review "$review" --lean-prefix "$prefix")
python3 -ISB tools/install.py check-native "$home/native" --review "$review" --inventory "$builder"
```

`check-native` compares every product and the manifest with the saved builder receipt. A matching receipt cannot authenticate a hostile builder. Do not copy native products between machines or use a receipt that arrived only with those products. Recheck or rebuild after moving or updating the compiler. To rebuild the client, follow [VS Code setup](../../docs/EDITOR.md#vs-code). Use the pinned npm lock. Offline packaging requires a populated npm cache. Installing the packaged VSIX requires no npm step.

## Compatibility

| Input or tool | 0.8.0 to 0.9.0 | Recipient action |
| --- | --- | --- |
| Existing plans, observations, Wasm traces and schedules | Same tested judgments and strict policy. New review and input identities. Two invalid-import diagnostics list `address` too | Review the original goal and image. Reissue and audit |
| Earlier observation and codebook projects | Same tested statements, module interpretations, root and scope rules. The changed project host gives new proof and export identities | Keep `subject` on import edges. Supply independent roots, reads and original sources |
| `entalith.proof/1` single claims and `entalith.proof/2` projects | Envelope versions unchanged. Both reviews reject each other's evidence | Keep the original, use its original trusted reviewer and never edit a lock field in a packet |
| New `import address` modules | Requires an `entalith.address/1` question, a project and the reviewed graph dependency | Select the intended graph, build, vertex and status. [Check an address](../../docs/ADDRESS.md) |
| New `--claim` option | The verifier constructs `entalith.change/1` from the selected observation goals. The earlier CLI lacks this mode | Choose `preserve` with both goals, or `conflict`, `different` or `empty` with the current one. [Review the exact conclusion](../../docs/CHANGE.md) |
| Diagnostics and commands | Existing response codes retained. New reasons, advisory reports and client capabilities | Inspect status and binding. Do not parse English error text as an authorization |
| Prepared analyzer and clients | Different review and capabilities | Prepare a new directory, install matching clients and restart. Missing capabilities limit the available commands |
| Host products | Source verifier and data packets intended for both platforms. Native executables and inventories remain local | Authenticate the source, use the platform's own toolchain and compare the new receipt |

[Eight migrations](../../tests/upgrade.py) cover six individual and two project examples. Issue one packet per example under each approved revision. Audit it in its own installation and require refusal in the other. The test fixes all eight original packet hashes. It also compares 102 plan reports and 144 contract reports using [the full validation commands](../../docs/VALIDATION.md). This finite comparison leaves grammar and diagnostic stability open for 1.0.

## Cross-platform rehearsal

The [workflow](../../.github/workflows/exchange.yml) schedules four separate hosted jobs. The two issuers target Linux x86-64 and macOS arm64. Each rebuilds the client before disconnecting. Each [offline phase](offline.sh) checks network denial, rebuilds the source archive and local native products, changes the analyzer and manifest as negative controls, extracts the authenticated archive and issues the twelve release packets plus [four development cases](../handoff/escape/SHA256SUMS). The two new receivers fetch only the other platform's packets, install the verifier from the approved source tree, compare all packet hashes and run independent audits.

The [runner setup](../../.github/scripts/exchange.sh) checks platform and architecture. Tools, Git sources and job artifacts are obtained before network denial. Linux uses a separate network namespace with only loopback and no routes. macOS uses process sandboxing and a failed loopback bind as a control. The launcher gets a temporary home and explicit compiler path. These disposable environments provide no physical hardware attestation or supply-chain signature. See the [run history](https://github.com/yongsk0066/entalith/actions/workflows/exchange.yml) for actual outcomes at a particular commit.

For the sixteen-case rehearsal use `experiments/distribution/exchange.py` with
`--escape` at both ends. Only the twelve original packets belong to the
0.9.0 release. The development cases use the same approved verifier archive
and independent questions from the [escaped byte study](../handoff/escape/README.md).
Keep each inventory in a separate directory when running different sets.
The [cross-version comparison](../../docs/COMPATIBILITY.md#receiver-challenges)
uses the sixteen-case set on both installations.

To repeat the original twelve cases on your own machines, prepare the tools, `review`, `prefix` and `imports` on both sides as in the [handoff](../application/HANDOFF.md#prepare-the-inputs). Run [issuance](../application/HANDOFF.md#reissue-the-packets) at one end, transfer only the twelve data packets and run the audit below with `received` set to that directory. Reverse the roles and use new directories. Record the actual architecture, network restriction and tool versions separately. The Python command alone does not disable network access.

```sh
python3 -ISBu experiments/distribution/exchange.py audit "$received" \
  --review "$review" --lean-prefix "$prefix" --imports "$imports"
```
