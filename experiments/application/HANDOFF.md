# Replay the three applications

Start at the root of an [approved 0.8.0 installation](../../docs/AUDIT.md#prepare-once). This walkthrough uses five proof packets and one numeric capture with two data files. The proofs cover different steps. An ordinary packet certifies the submitted contract. The additional Lean checks connect it to recorded bytes. Checking how an executable produced those bytes needs the separate build instructions.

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

For the chart checks, also prepare a [Qristal object store](../README.md#optional-qristal-studies) named by `q` holding revision `32a1f7aeb52f8fdc4203a1220038c009104d770a`. That step and downloads can be completed before disconnecting. The other checks below need only the approved Entalith sources, installed toolchain and these files.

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

The first check reconstructs the two successful submitted proofs and both pairs, including the direct route's pair. The [codebook](../../docs/CODEBOOK.md) project additionally certifies the full encodings and four selected questions. The last check relates the three shared questions. To collect new records and test the execution limits, [build the wrappers](registry/README.md#rebuild-and-compare).

## The address and the interrupted join

```sh
expected=720f3ffc28ca9fcebcf81624ac4590ae8417bd2263a392c0d6f984aee05ee484
python3 -ISB experiments/callers/check.py --qristal "$q" --replay "$files" --expect "$expected"
python3 -ISB experiments/callers/controls.py "$files" "$expected"
python3 -ISB "$study/connect.py" --replay "$files" --expect "$expected"
```

The first command checks the [address and chart returns](../callers/README.md#trace-the-chart-through-graph-reduction), including the case where a single weight changes which vertices can move. The second challenges thirteen bindings on temporary copies. The last command checks the [suffix and public reading](README.md#follow-the-hit-to-the-returned-bits) against the recorded hit and storage tables.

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
