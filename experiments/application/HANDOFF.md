# Replay the three applications

Start at the root of an [approved 0.9.0 checkout](../../docs/AUDIT.md#prepare-once). A reviewer chooses the claims and toolchain independently. The [verifier package](../distribution/README.md) checks packets. The full checkout also contains the studies that connect claims to recorded calls. Neither path requires an editor or an author cache.

| Release files | Question | What still needs separate checking |
| --- | --- | --- |
| `join-*.vproof` and `registry-*.vproof` | For each application, check two ordinary readings, preservation under one change and a conflict under another | Did the recorded return actually come from the program and does the model describe it? |
| `address.vproof` | Can vertex 3 move in the first recorded graph? | The address capture, full chart and other vertices |
| `literals.vproof` | Can the public bank be recovered from each selected writer? | The measured byte tables and choice of writer |
| `retain.vproof` and `equal.vproof` | How do the two [filter components](registry/README.md) execute? | Composition with all measured values and the unsupported larger executable |
| `manifest.json`, `AddressMain.json` and `JoinMain.json` | Which build and inputs does the supplied capture identify? | Recollection with reviewed instruments |
| Source verifier archive and VSIX | Which executable sources and client were packaged? | Authenticate the checkout and tools before installation |

## Prepare the inputs

Review the [questions](README.md#what-survived) and [expected digests](SHA256SUMS) separately from the download. Fetch the [release files](https://github.com/yongsk0066/entalith/releases/tag/v0.9.0) on a connected machine. Start with a new directory and keep the same shell for the remaining steps.

```sh
work=$(mktemp -d)
study=experiments/application
files="$work/files"
mkdir "$files"
url=https://github.com/yongsk0066/entalith/releases/download/v0.9.0
list="$PWD/$study/SHA256SUMS"
while read -r digest name
do
  curl -fLsS "$url/$name" -o "$files/$name" || break
done < "$list"
(cd "$files" && shasum -a 256 -c "$list")
```

Continue only when all 17 checks pass. On systems with `sha256sum` use `sha256sum -c "$list"` in the same directory. A digest cannot authenticate a download if it comes only from that download.

The address project needs one independently approved file. Obtain it before going offline. The additional Lean study uses the Git object store `q`. Other packets, including the join proofs, need no Qristal checkout.

```sh
q="$work/objects"
pin=32a1f7aeb52f8fdc4203a1220038c009104d770a
git init -q --bare "$q"
git -C "$q" fetch --depth=1 --no-tags https://github.com/yongsk0066/qristal.git "$pin"
imports="$work/imports"
mkdir "$imports"
git -C "$q" --no-replace-objects cat-file blob "$pin:formal/lean4/GraphFace.lean" > "$imports/GraphFace.lean"
```

## Check all twelve packets

Read [the selected inputs](../distribution/exchange.py) and [the lock](../../review/inputs.toml) first. After setup, these steps can run offline. The installer compares the extracted tree with the trusted checkout before executing the verifier and again afterwards. The script reconstructs two small Wasm images from the separately approved study, uses a private home with an empty executable search path and starts a fresh verifier for each audit.

```sh
review=19664103c2c47ba33c08c204e8058a4eb453d988a27a0ea88c75c8a4ed023c07
prefix=$(lean --print-prefix)
tar -xf "$files/entalith-verifier-0.9.0.tar" -C "$work"
python3 -ISBu experiments/distribution/exchange.py audit "$files" --installed "$work/entalith" \
  --review "$review" --lean-prefix "$prefix" --imports "$imports"
```

Expect 12 `AUDITED` results. Approval of a conflict means the selected unique answer is impossible. For a concrete comparison with a plain arithmetic checker, run the following for each application.

```sh
for app in join registry
do
  bin/entalith audit "$files/$app-map.vproof" --claim preserve \
    --previous-expect "$study/$app/base/goal.json" --expect "$study/$app/one/goal.json" \
    --source "contracts/changes/$app-map.json"
  bin/entalith audit "$files/$app-conflict.vproof" --claim conflict \
    --expect "$study/$app/two/goal.json" --source "contracts/changes/$app-conflict.json"
  python3 -ISB "$study/pair.py" "$study/submissions/$app-ent-two/pair.json" \
    --expect "$study/$app/two/goal.json"
done
```

The pair checker reports `CONFLICT` for two concrete samples. The [kernel judgments](../../docs/CHANGE.md) also rule out every common answer for the selected models. A stale packet cannot establish disagreement. This next command must fail even though the desired bank is unchanged.

```sh
bin/entalith audit "$files/registry-base.vproof" --expect "$study/registry/one/goal.json"
```

## The non-QR crate

These extra checks use study sources outside the verifier lock. Inspect them before execution.

```sh
python3 -ISB "$study/connect.py" --registry --transport contracts/changes/registry-map.json
bin/entalith audit-project "$files/literals.vproof" --expect goals/literals/roots.json \
  --source contracts/literals/project.json
python3 -ISB "$study/registry/link.py"
```

Check the submitted proofs, rival pairs and [transfer](connect.py) against the measurements. The [codebook](../../docs/CODEBOOK.md) project certifies the encodings and four selected questions. The [link study](registry/link.py) relates three shared questions. A separate kernel checks a [17-bit minimum](registry/README.md#how-many-bits-must-an-archive-keep) for a common layout under two known writers. To collect new records and test the execution limits, [build the wrappers](registry/README.md#rebuild-and-compare).

## The address and the interrupted join

```sh
expected=f37d7d0c4063ca1665a7cee6bfcd2d12ed1e4409fa1706765dba252dd23724e7
python3 -ISB experiments/callers/controls.py "$files" "$expected"
python3 -ISB "$study/connect.py" --replay "$files" --expect "$expected" \
  --transport contracts/changes/join-map.json
python3 -ISB experiments/address/check.py --capture "$files" --expect "$expected" --qristal "$q"
python3 -ISB experiments/callers/check.py --qristal "$q" --replay "$files" --expect "$expected"
```

The first check challenges thirteen bindings on temporary copies. The second checks the [suffix and public reading](README.md#follow-the-hit-to-the-returned-bits) against the hit and storage tables. Compare [six address questions](../../docs/ADDRESS.md) with the [direct study](../callers/README.md#trace-the-chart-through-graph-reduction), including chart returns and the effect of one heavier edge.

The supplied [manifest](manifest.json) binds a macOS arm64 capture, compiler and caller study sources to the review. It excludes the transfer scripts. To try another build, [collect a new capture](../callers/README.md#send-the-numbers-to-a-reviewer) and authorize its manifest independently. Byte agreement on these inputs cannot establish compiler correctness.

## Reissue the packets

Keep the same approved files and toolchain. Rebuild from source in another private installation. This path uses one session for issuance.

```sh
python3 -ISBu experiments/distribution/exchange.py issue "$work/issued" \
  --review "$review" --lean-prefix "$prefix" --imports "$imports"
grep '[.]vproof$' "$list" | (cd "$work/issued" && shasum -a 256 -c -)
```

These are current packets. For the original trial under a different review follow [the baseline procedure](README.md#compare-the-two-routes). For migration, see the [compatibility table](../distribution/README.md#compatibility).
