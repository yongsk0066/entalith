# Replay the three applications

Start at the root of an [approved 0.8.0 installation](../../docs/AUDIT.md#prepare-once). This walkthrough uses five proof packets and one numeric capture with two data files. The join and literal tasks ship Entalith proofs. The relative address has a separate Lean replay from numbers and no `.ent` or `.vproof`. To check the links from measurements to contracts, inspect the [transfer scripts](connect.py), [literal bridge](registry/link.py) and their Lean imports before running them. These experiments sit outside the [verifier lock](../../review/inputs.toml). Checking how an executable produced the numbers requires the separate build instructions.

## Prepare the inputs

Review the [questions](README.md#what-survived) and the [expected digests](SHA256SUMS) separately from the download. You can fetch the [release files](https://github.com/yongsk0066/entalith/releases/tag/v0.8.0) on another machine. Keep the eight files together. The checksum list in this checkout fixes their identities.

```sh
work=$(mktemp -d)
study=experiments/application
files="$work/files"
mkdir "$files"
url=https://github.com/yongsk0066/entalith/releases/download/v0.8.0
for name in manifest.json AddressMain.json JoinMain.json literals.vproof \
    join-base.vproof join-one.vproof registry-base.vproof registry-one.vproof
do
  curl -fLsS "$url/$name" -o "$files/$name" || break
done
list="$PWD/$study/SHA256SUMS"
(cd "$files" && shasum -a 256 -c "$list")
```

Continue only if all eight checks pass. On systems with `sha256sum` you can use `sha256sum -c "$list"` in the same directory. The files contain data only. A verified digest cannot authenticate an installation, a selection made by someone else or the collection procedure.

Only the combined address and chart replay through `experiments/callers/check.py` requires a [Qristal object store](../README.md#optional-qristal-studies). For that step set `q` to a store holding revision `32a1f7aeb52f8fdc4203a1220038c009104d770a` before disconnecting. You can run every other command without that store, including the join transfer. Use the same shell throughout.

## One surviving reading and one loss per domain

```sh
for app in join registry
do
  for version in base one
  do
    bin/entalith audit "$files/$app-$version.vproof" \
      --expect "$study/$app/$version/goal.json" \
      --source "$study/submissions/$app-ent-$version/proof.ent"
  done
  python3 -ISB "$study/pair.py" "$study/submissions/$app-ent-two/pair.json" \
    --expect "$study/$app/two/goal.json"
done
```

Expect four `AUDITED` results and two `CONFLICT` results. The latter are finite checks of concrete witnesses. The transfer checks below prove that the disagreement rules out every common answer for the corresponding observation on the measured table. An obsolete packet alone cannot prove disagreement. For example, this audit should fail even though the desired bank is unchanged.

```sh
bin/entalith audit "$files/registry-base.vproof" --expect "$study/registry/one/goal.json"
```

## The non-QR crate

```sh
python3 -ISB "$study/connect.py" --registry
bin/entalith audit-project "$files/literals.vproof" --expect goals/literals/roots.json \
  --source contracts/literals/project.json
python3 -ISB "$study/registry/link.py"
```

The first check reconstructs the two successful submitted proofs and both pairs, including the direct route's pair. The [codebook](../../docs/CODEBOOK.md) project additionally certifies the full encodings and four selected questions. The last command relates the three shared questions. A second fresh kernel checks the [17-bit minimum](registry/README.md#how-many-bits-must-an-archive-keep) for a common layout under the two known writers. This extra theorem lives outside the packets. To collect new records and test the execution limits, [build the wrappers](registry/README.md#rebuild-and-compare).

## The address and the interrupted join

```sh
expected=427a5bc6ee7d2478e7d101d2cab9895b24dda4f2b367a0a5322b1dbbbdc73fb1
python3 -ISB experiments/callers/controls.py "$files" "$expected"
python3 -ISB "$study/connect.py" --replay "$files" --expect "$expected"
```

The first check challenges thirteen bindings on temporary copies. The second checks the [suffix and public reading](README.md#follow-the-hit-to-the-returned-bits) against the recorded hit and storage tables. The [manifest](manifest.json) binds the numbers, compiler and caller study sources to the review. It does not cover the separate transfer scripts.

To replay the [address and chart returns](../callers/README.md#trace-the-chart-through-graph-reduction), run the following command with `q` set. This includes the case where a single weight changes which vertices can move. Skipping this step leaves the address and the origin of the hit unchecked.

```sh
python3 -ISB experiments/callers/check.py --qristal "$q" --replay "$files" --expect "$expected"
```

The supplied capture came from macOS arm64. To repeat the experiment with another build, [collect a new capture](../callers/README.md#send-the-numbers-to-a-reviewer) and authorize its manifest independently. The executable identity belongs to that capture. Byte agreement on the measured inputs does not establish correctness of a new compiler or host.

## Reissue the packets

Inspect the fixed direct Lean sources first. Regeneration compiles the direct examples and checks the corresponding Entalith submissions. The release CI also checks the resulting digests.

```sh
python3 -ISB "$study/comparison.py" --emit "$work/issued"
bin/entalith project contracts/literals/project.json --expect goals/literals/roots.json \
  --bundle "$work/issued/literals.vproof"
grep '[.]vproof$' "$list" | (cd "$work/issued" && shasum -a 256 -c -)
```

These are the current packets. For the original trial under a different review, follow [the baseline procedure](README.md#compare-the-two-routes).
