# What survives in a damaged byte literal?

A source generator keeps a Rust byte literal for each byte in a table. An archive preserves one token but has lost bit 3 in its third byte. The reviewer needs the original table bank, the top three bits of the **input** byte. The current generator is in `emit.rs`. It calls the [published Syn constructor](https://github.com/dtolnay/syn/blob/97ec37dda8a893a460066da694fd1eb7cb30538a/src/lit.rs#L353-L386). The generator is study code. The library is the unmodified registry release.

## Interface

Use Rust 1.100.0, the supplied manifest and lock, default features and the release profile. Run standalone, outside a procedural macro. Take every input from 0 through 255. The selected function takes a `u8` and a fixed `proc_macro2::Span::call_site()` and returns a `syn::LitByte`. Inspect its value, suffix and rendered token. Span identity and object layout are outside the question.

`lib.rs` exposes `literal(input, slot) -> u32` using the C ABI and two unsigned 32-bit arguments. Slot 0 returns `value()`. Slots 1 through 7 return bytes of `token().to_string()` in order, padded on the right with zeros. The wrapper checks the suffix is empty and the token fits without embedded zeros. The probe writes 256 consecutive eight-byte records in input order, slots 0 through 7 as unsigned bytes.

The archival filter uses **only** slots 1 through 7. Compare each with the corresponding byte below after applying its mask. Bits are numbered from the low end starting at zero.

| Slot | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mask in hex | ff | ff | f7 | ff | ff | ff | ff |
| Retained bits in hex | 62 | 27 | 42 | 27 | 00 | 00 | 00 |

The negative input is `0x0a`. The required answer for compatible inputs, in order of input bits 5, 6 and 7, is `010`. In `goal.json` the eight input columns are the original byte in order from bit 0 through bit 7.

## Tasks

1. Inspect the program. Copy `Cargo.toml`, `Cargo.lock`, `lib.rs`, `emit.rs` and `probe.rs` side by side into an empty working directory. Keep the originals unchanged. In that copy run `cargo +1.100.0 fetch --locked`, then `cargo +1.100.0 run --release --offline --locked --bin probe > table.bin`. Earlier dependency installations can be reused. Record fetching and integration time separately.
2. Check the actual returns, negative control and all 256 filter decisions against the independent question. Include the code used to compare them. Identify the input bank reading for each compatible record. State which link to the implementation remains a measurement or assumption.
3. Use the assigned route in the [trial](../TRIAL.md). Establish whether at least one compatible input exists and every compatible input belongs to the required bank. A positive decision requires the entire guarantee. For a conflict, supply two compatible inputs with different bank readings and reproduce their records in the program.
4. On a change, record a prediction before testing. Retry the base proof against the current question. Explain which premise changed, what survived and the evidence or counterexample.

No program may write the submission for you. Independent evaluation of the observations is permitted.
