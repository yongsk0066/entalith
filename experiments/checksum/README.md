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

## Recover two fields

A second reader needs bit 4 of the same payload byte. Both matching bytes, `A5` and `C4`, have bit 7 set and bit 4 clear. [Fields](fields/proof/Fields.ent) uses a [projection group](../../docs/PROJECTS.md#export-only-the-projections) with a single claim. It proves `10` in that order, with no display or extra contract to discharge. [High](fields/proof/High.ent) and [Bit4](fields/proof/Bit4.ent) import this one result and prove the two [independently specified answers](fields/goals/roots.json).

```sh
work=$(mktemp -d)
case_dir=experiments/checksum/fields
bin/entalith project "$case_dir/proof/project.json" --expect "$case_dir/goals/roots.json" \
  --bundle "$work/fields.vproof"
bin/entalith audit-project "$work/fields.vproof" --expect "$case_dir/goals/roots.json" \
  --source "$case_dir/proof/project.json"
```

The shared proof needs a single projection. This model uses 17 input bits. The first 16 encode the two payload bytes and the last selects A or B. In the [original questions](record.json) the payload coefficients coincide under both headers. The XOR of their two right sides supplies the last column. We obtained the source equations separately by probing zero and the 17 unit vectors. [The check](fields.py) compares the predicted low checksum bits with the complete stream of 131,072 actual results. The kernel sees only the declared equations.

**Lose one of the 16 checksum bits.** For each position, delete its equation in all three files and in both goals. Exactly four records remain possible. The table groups the results by which answers are still forced, using zero-based positions.

| Missing checksum bit | Recovered fields | Shared project | Separate proofs |
| --- | --- | --- | ---: |
| 2, 5, 7, 9, 10, 14 | Both | Accepted | 12 of 12 |
| 1, 11, 13 | Bit 7 | Open | 3 of 6 |
| 4, 6, 8, 12, 15 | Bit 4 | Open | 5 of 10 |
| 0, 3 | Neither | Open | 0 of 4 |

The pair proof recovered 12 individual answers. Direct certificates recovered **20 of 32** under the very same goals. Each uses `41 A5 18` as witness. After dropping the missing coordinate, the proposed combinations come from `0x9159` for bit 7 and `0x280B` for bit 4. The verifier refused all 12 failing combinations. Independent enumeration established ambiguity in each of those cases. A refusal alone would only diagnose the proposed proof.

The two views together read every projected bit. [A general result](../projects/README.md#when-do-the-answers-recover-the-shared-fact) shows why proving both separate answers is equivalent to pinning the pair and reading those answers back. It needs a common source for both questions. Here we use the same two headers and the same retained checksum bits for each comparison.

Use a shared lemma when the application needs the pair together. If a reader can still use a single field after a loss, give that field a separate proof. For example, remove bit 15. The two additional records are `42 29 12` and `42 48 CA`. All four have low 15 bits `0x6E1F`. The two new records both clear the high bit that was set in `41 A5 18` and `41 C4 C0`. All four have bit 4 clear. The joint proof is open and the second reader still proves zero. This additional comparison uses the public CLI and was separate from the [predeclared board edits](../projects/PROTOCOL.md).

```sh
python3 -ISB experiments/checksum/fields.py --keep "$work/loss" --audit-all
python3 -ISB experiments/checksum/refute.py --compare "$work/loss"
bin/entalith explain "$work/loss/15/Bit4.ent" --expect "$work/loss/15/goals/Bit4.json"
```

Each edit refuses the initial packet against the changed selection. All 27 successful packets pass a separate cold audit with supplied source, counting the initial pair, six edited projects and 20 individual proofs. Omit `--audit-all` to audit just the initial pair and the bit 4 repair for a missing bit 15. Omit `--keep` to use a temporary directory.

### Prove that the other answers are impossible

The [separate counterexample check](refute.py) uses the same 32 goal files. On each of the twelve ambiguous questions it chooses two inputs from enumeration. [The theorem](Conflict.lean) checks that both satisfy the equations at the required epoch and yield distinct observations. It refutes every proposed unique answer for that model. A [fresh kernel](Refute.lean) checks the application at the negation of the actual decoded goal. Replacing the second input with the first fails, as does restoring the missing equation. All 24 negative controls failed at the comparison with `true`. Replay reached 1,519 declarations with only `propext` and `Quot.sound` as axioms.

The project and single-file commands issue only the successful proofs here. The counterexample study runs separately. Its conclusions concern the supplied equations. The exhaustive comparison connects them to the record format and the tested code.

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
