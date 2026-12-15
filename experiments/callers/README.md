# Following two Qristal results to their callers

A chart returned a payload while its search was still incomplete. In another test, the very same search status accompanied a miss. What could a contract promise a caller in each case?

Use the [two target statements](../../docs/QRISTAL.md#production-path) and the pinned [Qristal revision](https://github.com/yongsk0066/qristal/tree/32a1f7aeb52f8fdc4203a1220038c009104d770a). The [record](results.json) contains measurements from test-only Rust calls. The mathematical proof below covers integer objectives. A bridge from program execution to these statements is still required.

## A hit with an incomplete search

[The harness](chart.rs) calls the actual `advance_chart` at `Proposal::Join`. It supplies a synthetic chart, three known facets and a fixed clock. It omits the camera, detector, fitting stages and wall-clock scheduling. Render two 222 by 222 grayscale images for `Entalith join A` and `Entalith join B` at version 3, error correction M, mask 2. Sample at six pixels per module. Leave function modules fixed. Displace one data region by a module to the left and another by a module down.

In both runs the chart returned `Decoded` from `Joined`. Its two chosen shifts were `[1,0]` and `[0,-1]`. Each took one verified choice among 25 combinations. The report was feasible, incomplete and unclipped, with neither stop flag set. These fields answer different questions.

1. Compare the returned coordinates with all original module coordinates. Independently reconstruct the join by sampling the whole base view and each shifted view and selecting the appropriate likelihood for each cell. Resampling only the final coordinates can change adaptive thresholds.
2. Compare the 841 returned likelihoods by their exact `f32` bits on that host. Run the same decoder again on the reconstructed grid. Compare data codewords, returned bytes and the requested text. A first-byte substitution differs from the replayed result.
3. Change A to B. The raster, grid signs, codewords and payload all change. [The recording](results.json) preserves portable digests of the raster and signs, the raw codewords, shifts and returns. The within-run comparison is stronger than a comparison of signs.

The recheck shares the implementation of sampling and decoding with Qristal. It tests which values reached the caller. It supplies no independent proof of floating-point behavior, parser correctness, global uniqueness or capture of a physical symbol.

### A miss under a cap

[Six separate codec controls](caps.rs) use the upstream synthetic option tables. All produced 81 strict matches, a feasible status, no budget or ledger stop and an incomplete report. The accepting pair, if found, was `[8,8]`. Each hit decoded again from the returned grid.

| Syntax screen | Collision fixture | Retain / verify caps | Verified | Dropped / retained unchecked | Payload |
| --- | --- | --- | ---: | ---: | --- |
| Off | No | 64 / 12 | 12 | 17 / 52 | None |
| Off | No | 64 / 81 | 64 | 17 / 0 | None |
| Off | No | 81 / 12 | 12 | 0 / 69 | None |
| Off | No | 81 / 81 | 81 | 0 / 0 | Found |
| On | No | 64 / 12 | 1 | 0 / 0 | Found |
| On | Yes | 64 / 12 | 1 | 0 / 0 | Found |

The first three rows were clipped. The final row had 80 collisions. The positive with both caps raised refutes absence inferred from the earlier misses. A sound uniqueness claim would need a justification for each unchecked rival, including any eliminated by a screen.

## Which address stays fixed

For two vertices, write `x` for their integer difference. Two parallel rows with jumps 0 and `d` and weights `w ≥ v ≥ 0` give the objective `w |x| + v |x − d|`. At `x = 0` it costs `v |d|`. What is the least extra cost of moving to any nonzero integer?

[Threshold.lean](Threshold.lean) proves a lower bound and an attaining move. For `d = 0` the answer is `w + v`. Otherwise it is `w − v`, attained by a unit move toward `d`. Therefore `FixedAt w v d bound` holds exactly when the permitted excess is strictly smaller than this minimum. The theorem quantifies over all integers, including ties. Its five roots use only `propext` and `Quot.sound` under the pinned Lean version.

At `w = 6, v = 1, d = −1` the positive move costs seven extra units while the negative move costs five. Checking only the first would give the wrong answer at bound five. Raising `w` to seven makes the address fixed at five and movable at six.

[The Rust comparison](axis.rs) exercises `AxisFace::checked` with explicit balanced flows, `graph_tv_cost` at 19 shifts from −9 to 9, and `persistent` for both roots. Use `0 ≤ v ≤ w ≤ 12`, jumps −3 through 3 and excess budgets 0 through 8. There are 91 weight pairs, seven jumps, two choices of root and nine budgets. Each of the **11,466** queries runs with quotas 64 and 0.

- At quota 64 every bit for the non-root vertex agreed with the threshold. The root bit was always set.
- At excess five the 1,274 queries cover 637 distinct weight and jump combinations, each under both roots. The address stayed fixed in 494 queries (247 combinations). The minimum excess was five or six in 194 (97 combinations). The two unit moves gave opposite decisions in 612 (306 combinations).
- At quota zero there were 18 missed positives at five and no false positives on the full grid. A clear bit leaves the question open.

These calls use the explicit-flow entry point. [The chart's actual address path](../../docs/QRISTAL.md#relative-addresses) reconstructs flow, reduces a graph and intersects both axes. Stable row identities, indices, arithmetic and both directed cut arguments for that path remain open.

## Repeat the checks

Run from the Entalith root with the [pinned Lean](../../docs/AUDIT.md#prepare-once). The first command builds and replays the integer study with `leanchecker --fresh`. For the second, install Rust 1.100.0 with rustup and set `q` to a [Git repository containing the pinned objects](../README.md#optional-qristal-studies). Use a Python release with the `tarfile` data filter, such as 3.12.

```sh
python3 -ISB experiments/callers/check.py
python3 -ISB experiments/callers/check.py --qristal "$q"
```

[The runner](check.py) creates a new temporary source tree from Git objects. It inserts the three test modules in that copy, runs the crate library tests with `std`, `--locked` and `--offline` and compares every recorded field. The checkout is untouched. The experiment trusts the compiler, test instrumentation, pinned inputs and host. These ordinary Rust tests and the Lean study stay outside the verifier's input lock. No caller result enters a public proof packet.
