# Can we recover one bit of a damaged record?

A three-byte record consists of header `A` or `B` and two unknown payload bytes. We have the low 16 bits of its CRC32, `0xEE1F`. The only question is whether the high bit of the first payload byte was set.

**Yes, for these 16 bits.** The two matching records have different first payload bytes. Both have the bit set. Losing just the highest of the retained checksum bits admits two more records with the bit clear.

| Evidence | Compatible records in hex | High bit of byte 1 |
| --- | --- | --- |
| Low 16 bits equal `0xEE1F` | `41 A5 18`, `41 C4 C0` | Always 1 |
| Low 15 bits equal `0x6E1F` | Both above and `42 29 12`, `42 48 CA` | Either 1 or 0 |

This is a deliberately selected finite example. It tests whether the [contract language](../../docs/LANGUAGE.md) can explain a useful partial result and detect when it stops following from the data. It gives no estimate of how often recovery succeeds on other records.

## Replay the proof

From the repository root with the [pinned toolchain installed](../../docs/AUDIT.md#prepare-once), use the ordinary driver. No new Lean module or rule registration is needed.

```sh
cd experiments/checksum
../../bin/entalith explain record.ent --expect record.json
work=$(mktemp -d)
../../bin/entalith verify record.ent --expect record.json --bundle "$work/record.vproof"
../../bin/entalith audit "$work/record.vproof" --expect record.json --source record.ent
cd ../..
```

The [goal](record.json) has two branches. The input digits are the bits of the first payload byte followed by those of the second, least significant first in each. The projection copies the first byte. The view `00000001` selects bit 7. Epoch 1 labels this observation.

The [proof](record.ent) has two different obligations.

- **Header A.** The witness is `A5 18`. XORing equation rows 4, 5, 8, 10 and 12, numbered from zero, leaves exactly bit 7 on the left and 1 on the right. This establishes the bit for every solution without proving a unique byte.
- **Header B.** XORing rows 0, 3, 5, 6, 10 and 15 leaves no input bits on the left and 1 on the right. This contradiction rules out the branch. The [agreement rule](../../docs/SEMANTICS.md#public-observations) retains both branches and the feasible witness from A.

## Which seven bits suffice?

Keeping the right **seven** bits can be more informative for this question than keeping the lowest fifteen. Number the checksum bits from the least significant bit at position zero. Keep positions 0, 3, 4, 6, 8, 12 and 15. The mask is `0x9159` and the retained value is `0x8019`.

```sh
bin/entalith explain experiments/checksum/seven.ent --expect experiments/checksum/seven.json
```

The [smaller goal](seven.json) leaves 512 payloads under each header. For either header every possible first byte from `80` to `FF` in hex still occurs. The [contract](seven.ent) uses a feasible witness per header and XORs all seven rows for each. Both sums establish that the high bit is set. The kernel checks this sufficiency argument.

**Why every selected bit matters.** Each record below has the flag clear and differs from `0xEE1F` in exactly one of the low 16 checksum positions. Omitting that position admits the counterexample even when all other positions are kept.

| Position omitted | Record in hex | Position omitted | Record in hex |
| ---: | --- | ---: | --- |
| 0 | `42 10 5E` | 3 | `42 5C 5E` |
| 4 | `41 2E 58` | 6 | `42 08 15` |
| 8 | `41 21 04` | 12 | `41 2E 2A` |
| 15 | `42 29 12` | | |

The [experiment](check.py) counts opposite answers by their checksum differences. For each mask of missing bits, it sums the counts for all subsets of that mask. Exactly 512 of the 65,536 possible retained masks force the flag to one. They are precisely the supersets of `0x9159`. A witness for the full checksum also works for every subset. This minimality result comes from exhaustive measurement for this reading, record layout and choice of flag.

## Check the link to running code

```sh
python3 -I experiments/checksum/check.py
# Optional second implementation with Go installed
python3 -I experiments/checksum/check.py --go
```

For a fixed header let $f(x)$ be the low 16 checksum bits. We obtained column $i$ from the change in $f$ between a zero payload and a payload with only bit $i$ set. We moved $f(0)$ to the right side of the equations by XOR with the retained checksum. The [experiment](check.py) reconstructs a predicted checksum from the stored rows and compares it to `zlib.crc32` on **all 131,072 inputs**. It also enumerates the possible records at both levels of information. The optional [Go program](oracle.go) independently computes the entire stream using `hash/crc32`. The order is A then B, each followed by all 65,536 little-endian payloads in numeric order. Each checksum contributes its low two bytes, least significant first.

On Apple Silicon with Python 3.15.3, zlib 1.2.12 and Go 1.27.5 both streams matched byte for byte. The stream SHA-256 was `d759afcbb64900e874e38113f0aea2edd6a20bfbe839ed26fc415e27a3a92b57`.

The experiment verifies and audits the original proof. It then deletes the last equation in each branch. The old bundle fails the independent goal check. The old source fails the row count check. Trimming the equations **and** the corresponding evidence bits in the source gets further. Header A still checks, but the contradiction for B fails. The separate enumeration above shows why no valid proof of the original answer is possible at the reduced precision.

**Boundary.** Lean checks the claim about the given binary equations. The connection to the two library implementations is measured by exhaustive execution on this finite domain. The kernel does not verify zlib, Go, the process that collected the checksum or the assumption that the two headers cover all cases.
