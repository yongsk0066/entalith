# Did a failed write leave a ready flag?

A two-byte record starts at address 65,535. Its first byte tells the reader whether the second is ready. Only one page is allocated. The flag fits, but the payload is just past the end of memory.

The [contract](clear.ent) asks for a clear flag after a trap. After growing memory and retrying, the flag must be set and the value must be 42. The [independent goal](payload.json) specifies the eight events, the export, the ABI, the build label and the expected program digest.

| Order of stores | Flag after trap | After growing one page and retrying | Result for `clear.ent` |
| --- | --- | --- | --- |
| Flag then payload | 1 | Flag 1, payload 42 | `REJECTED` at 9:3–23 |
| Payload then flag | 0 | Flag 1, payload 42 | `ACCEPTED` |

The [producer](prepare.mjs) uses only the Node standard library. It has no Entalith imports or registered application rules. Start from the Entalith root. Supply a new directory. Add `--assemble` to the producer command to regenerate both binaries with Binaryen `wasm-as` 134 and compare every byte with the embedded instructions.

```sh
work=$(mktemp -d)
p="$work/flag"
node experiments/editor/flag/prepare.mjs "$p"
diff -u "$p/marker.wat" "$p/payload.wat"
```

The last command should find a difference and exit 1. Each function has two stores and a final payload load. One store sets the flag at its first argument to 1. The other stores the low byte of its second argument at offset 1. The images are 73 bytes each. Their two store instructions occur in opposite orders. The producer also tests 256 byte arguments in a host engine, starting with a fresh instance for each. A trap preserves earlier stores.

## Inspect the failure

Open `clear.ent` from the temporary directory in a [prepared editor](../../../docs/EDITOR.md). Select `marker.json` and `marker.wasm` from that same directory. Both paths must be absolute. The source assembles. Type checking succeeds. Verification rejects the fourth event. The corresponding terminal commands are below. The last one should exit 1.

```sh
bin/entalith check "$p/clear.ent" --expect "$p/marker.json" --artifact "$p/marker.wasm"
bin/entalith verify "$p/clear.ent" --expect "$p/marker.json" --artifact "$p/marker.wasm"
```

```text
9:3-23  byte 65535 differs from memory, expected 0, observed 1
affected  retry, evidence, flag
```

An independent reviewer can also check **positive evidence of the failure**. The separate `seen` claim expects 1 after the trap. The program digest is unchanged. This packet establishes the observed behavior. It cannot certify the requested clear flag.

```sh
bin/entalith verify "$p/seen.ent" --expect "$p/seen.json" \
  --artifact "$p/marker.wasm" --bundle "$p/seen.vproof"
bin/entalith audit "$p/seen.vproof" --expect "$p/seen.json" \
  --source "$p/seen.ent" --artifact "$p/marker.wasm"
```

## Keep the observations fixed

Return to `clear.ent` and select `payload.json` and `payload.wasm`. The proof source stays byte-identical. Only the image digest changes in the independently selected goal. This is a new claim about a new program, with the same required observations.

```sh
bin/entalith verify "$p/clear.ent" --expect "$p/payload.json" \
  --artifact "$p/payload.wasm" --bundle "$p/clear.vproof"
bin/entalith audit "$p/clear.vproof" --expect "$p/payload.json" \
  --source "$p/clear.ent" --artifact "$p/payload.wasm"
```

**Proved.** With Lean 4.36.0 and [the release review](../../../docs/VALIDATION.md#repeat-the-checks), the kernel checked the successful retry and the preceding trap in each accepted packet. The two derivations each use one `execute` step, `propext` and `Quot.sound`. Both use payload 42 and assume successful growth. The two claims differ in the program and fourth observation.

**Measured.** Node 26.15.0 and Bun 1.4.3 each agreed with the table on 256 inputs per image. To repeat the second engine run, use `bun experiments/editor/flag/prepare.mjs "$work/bun"`. The [stdio control](../../../tests/test_lsp.py) also compares verdicts on the unchanged source and withdraws the successful result when a local image is replaced.

The proof covers these ordered events from a fresh instance. Concurrent readers, atomicity, arbitrary addresses, repeated writes to an already marked record and a failing allocation would require additional specifications and evidence.
