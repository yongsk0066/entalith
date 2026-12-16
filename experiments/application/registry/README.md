# Which input bank did the literal come from?

A generator writes a byte literal into an archive. A damaged copy retains `b'B'` except for bit 3 of the letter. The code deals in **original inputs**. After a caller change it is possible to get the very same token and lose the guarantee about its origin.

## Why this crate

The [frozen procedure](../SELECTION.md) ranked 18,219 entries from the 2026-12-16 crates.io dump. [Syn 3.0.10](https://docs.rs/syn/3.0.10/syn/) ranked first with 3,530,430,916 lifetime downloads. The [screening record](../screening.json) lists the first 20 positions. Ranks 2 to 20 were outside the stopping rule. Both the author and the coordinator selected the first entry and the same constructor. The author had general familiarity with Syn.

The search considered the three free functions at the root, then 65 earlier struct listings with 38 inherent methods. A text parser takes a string. A generic display argument can format a number but supplies no documented byte interface. [`LitByte::new`](https://github.com/dtolnay/syn/blob/97ec37dda8a893a460066da694fd1eb7cb30538a/src/lit.rs#L353-L387) explicitly accepts a `u8` and returns a literal. The method has a public signature on a documented type, without its own prose description. This interpretation of the criterion matters for replication. The locked offline build succeeded. Local rustdoc reported ten unresolved links.

The [registry package](https://static.crates.io/crates/syn/syn-3.0.10.crate) has SHA-256 `4ae9ccbea3a7b0b09443036490c8f34a8b1b760fd345e5c0dae0aac718faea79`. The [checker](../screen.py) compares the annotated tag object, recorded Git revision, package lock and all 56 packaged source files with [the tagged tree](https://github.com/dtolnay/syn/tree/97ec37dda8a893a460066da694fd1eb7cb30538a/src). The package includes MIT and Apache-2.0 license files. The experiment provides the calling code and measurements. Cargo obtains the dependencies separately using the [consumer lock](Cargo.lock).

```sh
work=$(mktemp -d)
git init -q --bare "$work/syn.git"
git -C "$work/syn.git" fetch --no-tags --depth=1 https://github.com/dtolnay/syn.git refs/tags/3.0.10
curl -fsSL https://static.crates.io/crates/syn/syn-3.0.10.crate -o "$work/syn.crate"
python3 -ISB experiments/application/screen.py --package "$work/syn.crate" --repo "$work/syn.git"
```

## The three questions

The [task](TASK.md) specifies the standalone context, slot ABI, negative input and masked observation. Each [table row](returns.tsv) contains a byte value followed by seven token bytes with zero padding. The archive can read **only** the token bits selected by the mask. The result is the top three bits of the original input, shown in increasing bit order.

| Caller | Inputs matching the archive in hex | Possible banks | Token for control `0a` |
| --- | --- | --- | --- |
| [Unchanged](base/emit.rs) | `42`, `4a` | `010` | `b'\n'` |
| [Reverse the input bits](one/emit.rs) | `42`, `52` | `010` | `b'P'` |
| [Fold ASCII case](two/emit.rs) | `42`, `4a`, `62`, `6a` | `010`, `110` | `b'\n'` |

Reversal moves the free bit from position 3 to 4. The selected bank still survives. The [replacement certificate](../submissions/registry-ent-one/proof.ent) changes the witness and three equation selections. Uppercasing destroys original bit 5 for these letters. `0x4a` and `0x6a` both return the entire eight-byte record for `J`. The independent [second pair](../submissions/registry-lean-two/pair.json) demonstrates the same loss with `B`. Even an undamaged token could not distinguish these pairs. The newline fails the filter in all three runs.

## Rebuild and compare

Inspect the [wrapper](lib.rs), [probe](probe.rs), [locked packages](Cargo.lock) and build scripts first. The runner builds and executes these programs. Use Rust 1.100.0, Node with WebAssembly and the [Entalith toolchain](../../../README.md). After installation and fetching, the two builds per case use `--offline --locked` in new directories. Each copy gets exactly one variant named `emit.rs`. An ordinary packet audit needs none of these builds.

```sh
work=$(mktemp -d)
study=experiments/application
rustup toolchain install 1.100.0 --profile minimal --target wasm32-unknown-unknown --no-self-update
cargo +1.100.0 fetch --locked --manifest-path "$study/registry/Cargo.toml"
python3 -ISB "$study/registry/check.py" --emit "$work/tables"
python3 -ISB "$study/connect.py" --registry
```

The [probe runner](check.py) checks every value and spelling, the padding, each filter decision, the bank bits on matching inputs and the [negative input](negative.json). It compares all 768 eight-byte rows with the archived return bytes and the [committed digests](observations.json). The [Wasm runner](run.mjs) calls all 2,048 slots per variant. Each of the 6,144 returns agreed with the native build on each of macOS and Ubuntu arm64. The additional Wasm build remaps the Cargo home to `/cargo` for path strings. The two hosts produced these same images.

| Caller | Wasm bytes | SHA-256 |
| --- | ---: | --- |
| Unchanged | 43,888 | `44c86dc4de3b5eee5b329419b47a60fcb5862a8838d2b9d5ad5cc1226953eb2a` |
| Reverse | 43,940 | `f56123a623b79921a939084737fd55496d2e2fef458411c18c155beba0e10fb6` |
| Fold | 43,907 | `55802621abd6b8a5c0f1018845c14225b47a33dba2dfdd4dbdda3143bd773a45` |

**Unsupported execution.** For each image the runner requests verification of eight actual returns for the control input. All three stop with exit 3 at the 16,384-byte artifact limit. No packet is issued. The 1,024-byte invocation limit and instruction checks are never reached. This result gives no information about which instruction would fail first. No limit was raised.

**Kernel result.** The [ordinary proof transfer](../RegistryMain.lean) uses all 64 returned bits per input, masks off the entire value byte and bit 3 of token byte three, and asks for input bits 5 to 7. It checks that the observed filter and the author's selected equations admit exactly the same inputs and preserve the answer. The positive proofs and both counterexample pairs apply to the recorded rows. Replay needs only the archived data and the reviewed Lean and Python sources. The compiler, collection procedure, byte order and relationship to a future run remain assumptions. No QR decoder or Qristal checkout takes part.

## A separate question about the encoder

What if the recipient also needs to know whether **all** values and tokens follow a supplied byte map and codebook, including rows outside the archive filter? The [optional profile](../../../docs/CODEBOOK.md) adds this obligation. Run the next checks with the tables from the rebuild above.

```sh
python3 -ISB "$study/registry/handoff.py" "$work/tables"
python3 -ISB "$study/registry/link.py"
```

[The first check](handoff.py) compares the independent questions with the new measurements. [The second](link.py) transfers between each codebook question and the original ordinary branch, with a changed-branch control. This extra work was outside the [participant comparison](../EFFORT.md).

## Which bit can the archive lose?

Take the seven token bytes for `b'B'` including three padding bytes. Ignore the value slot. Remove one of the 56 bits, keeping all the others at their observed values. Ask whether the remaining token bits fix the high three bits of the **original input**. Count from bit 0 in the first token byte, least significant bit first. Bit 19 is the missing bit in the participant task.

| Writer | Intact | Recoveries out of 56 | Missing positions that cause a conflict |
| --- | --- | ---: | --- |
| Original | Bank 2 | 55 | 21 |
| Reverse input bits | Bank 2 | 53 | 16, 17, 18 |
| Fold ASCII case | Conflict | 0 | All 56 |

For example, losing bit 21 hides the distinction between `B` and `b`. The original writer could have received 66 or 98, in different banks. For the reversing writer the candidates are 66 and 70, both in bank 2. Now lose bit 16 instead. The spellings of `B` and `C` agree on the remaining bits. The original inputs 66 and 67 agree on their bank, but reversing the bits gives 66 and 194. Changing the writer moves the risk to a different position.

```sh
python3 -ISBu "$study/registry/erasures.py" "$work/tables"
```

This [additional experiment](erasures.py) uses the tables from the rebuild. It enumerates the 256 original input indices directly from returned bytes for each mask. It then writes ordinary source files and independent questions in a temporary directory. Each graph reuses the unchanged provider with up to fifteen readers. The expected bank is 2 (64 under the projection mask 224), or a pair of inputs must establish a conflict.

The 168 missing-bit cases and three intact controls yielded 110 recoveries and 61 conflicts. All twelve positive packets reproduced byte for byte with sharing disabled in a separate workspace. All 171 opposite requests failed at the reader after checking its imported guarantee. This is a generated regression test for one observed token. It contributes no participant timings.

## How many bits must an archive keep?

Suppose the archive can copy the same fixed token positions for every record. The reader knows whether the writer used the original or reversed bit order. It must recover the original bank for **every** input byte. It cannot see the value slot, compute a new code at storage time or change the layout per writer.

**Seventeen positions suffice, and sixteen cannot work.** Copy positions `16, 17, 18, 21, 22, 25, 26, 27, 32, 33, 34, 35, 36, 40, 41, 42, 44`. In transmission order the seven mask bytes are `00 00 67 0e 1f 17 00`. Each writer has 169 distinct retained values. The sets coincide, but **149 of the 169 values need different answers** after the change of writer.

For example, input 1 under the original writer and input 128 under reversal return identical tokens. The retained bytes are `00 00 44 08 10 11 00`. The required banks are 0 and 4. Even a complete token cannot tell a reader which answer to give if the writer is unknown. With case folding, inputs 66 and 98 collide within one known writer. Keeping more token bits cannot fix either problem.

### Why seventeen is optimal

Take any two inputs to one writer whose banks differ. A usable layout must keep at least one position at which their tokens differ. [The search](erasures.py) starts with the empty mask, adds one differing bit whenever a pair remains indistinguishable, and discards supersets of surviving masks. It chooses the smallest number of copied bits, breaking ties by numeric mask.

The [Lean proof](../Archive.lean) checks the proposed layout and a lower bound independently of that search. Fresh replay uses 2,019 declarations with only `propext` and `Quot.sound`. Exchanging the two writers invalidates the submitted proof. A separate check rejects exchanged decoder entries.

- **Upper bound.** A candidate lookup table for each writer maps retained bits to a bank. The kernel checks the lookup on all 256 rows per writer, including any index collisions. It derives the [codebook contract](../../../library/codebook/Contract.lean) for the observation from each input. The table stores three-bit entries indexed by the retained integer modulo 1,207. This modulus only keeps the proof small.
- **Lower bound.** [Eighteen pairs](../Archive.lean) suffice. Count fifteen disjoint demands twice each. Count the three pairs among reversed inputs 0, 144 and 176 once each. Those pairs differ on the sets of positions `{25, 26}`, `{25, 30}` and `{26, 30}`. The kernel checks the bank differences and verifies from the returned rows that every token position hits at most two of the 33 counted demands. Sixteen positions can hit at most 32. This rules out every smaller fixed layout, even with a different decoding algorithm.

### Check all the reachable readings

Run [the proof](link.py) on the published tables. For the second command supply the rebuilt tables from [the wrapper experiment](#rebuild-and-compare).

```sh
python3 -ISB "$study/registry/link.py"
python3 -ISBu "$study/registry/erasures.py" "$work/tables" --layout
```

The [language check](erasures.py) groups the observations directly by their seven masked bytes. It writes one ordinary reader and one independent question per group per writer. For each wrong submission it tries the other writer's answer whenever that answer differs. For the remaining twenty groups per writer it flips the lowest bank bit. All 338 correct answers passed and all 338 wrong answers failed. A separate workspace audited 24 packets with proof sharing disabled.

The minimum applies to copying fixed positions from these recorded tokens. An encoder with access to the original input could store its three bank bits directly. The author experiment used a different mask and did not include this additional study.
