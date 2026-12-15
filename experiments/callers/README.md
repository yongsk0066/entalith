# Following two Qristal results to their callers

A chart returned a payload while its search was still incomplete. In another test, the very same search status accompanied a miss. What could a contract promise a caller in each case?

The [targets](../../docs/QRISTAL.md#production-path) fix a [Qristal revision](https://github.com/yongsk0066/qristal/tree/32a1f7aeb52f8fdc4203a1220038c009104d770a). The [record](results.json) combines observations from test-only Rust calls with Lean checks on their captured inputs and returns. The proofs concern those values. The build, instrumentation and the correspondence to the running program remain trusted. These experiments do not add application-specific commands to the language.

## A hit with an incomplete search

[The harness](chart.rs) calls the actual `advance_chart` at `Proposal::Join`. It supplies a synthetic chart, three known facets and a fixed clock. It omits the camera, detector, fitting stages and wall-clock scheduling. Render two 222 by 222 grayscale images for `Entalith join A` and `Entalith join B` at version 3, error correction M, mask 2. Sample at six pixels per module. Leave function modules fixed. Displace one data region by a module to the left and another by a module down.

In both runs the chart returned `Decoded` from `Joined`. Its two chosen shifts were `[1,0]` and `[0,-1]`. Each took one verified choice among 25 combinations. The report was feasible, incomplete and unclipped, with neither stop flag set. These fields answer different questions.

1. Compare the returned coordinates with all original module coordinates. Independently reconstruct the join by sampling the whole base view and each shifted view and selecting the appropriate likelihood for each cell. Resampling only the final coordinates can change adaptive thresholds.
2. Compare the 841 returned likelihoods by their exact `f32` bits on that host. Run the same decoder again on the reconstructed grid. Compare data codewords, returned bytes and the requested text. A first-byte substitution differs from the replayed result.
3. Change A to B. The raster, grid signs, codewords and payload all change. [The recording](results.json) preserves portable digests of the raster and signs, the raw codewords, shifts and returns. The within-run comparison is stronger than a comparison of signs.

### Prove the selected join

The Rust recheck shares the sampler and parser with Qristal. [A separate proof](Chart.lean) takes the whole raster, view coordinates and likelihood bits, the two choices, search report, final grid, data words and returned bytes as **inputs to its type**. It uses captured views and an independent, limited [bit and byte recognizer](Words.lean). The [driver](JoinMain.lean) constructs an application of `Chart.certified` for each actual return and checks the computation in a fresh kernel.

- The selected option indices were `[1,4]`. Each index must select its actual translation. Each of 841 cells has to belong to the specified facet, carry the coordinates of the chosen view and land on the intended center. Its 32 returned bits must equal the captured likelihood there. Require a finite, nonzero magnitude and derive the hard bit from its sign.
- Render all 49,284 synthetic pixels again, including the border, and require exact equality with the captured raster. This binds the chosen sign plane to the test image. The proof does not derive floating-point likelihoods from a camera model.
- Read both format copies, traverse the data cells and undo mask 2. Check seven remainder bits and the exact stream, including the 44 data bytes, 26 parity bytes and zero polynomial remainder. Require one 15-byte segment, its terminator and padding. The returned payload must agree with that segment.
- A change to a returned value can preserve agreement between two copies of a trace. Check the old term against 24 changed chart types and recompute the failed conditions. Also exchange the two returns, and change all matching copies together in six trials. Both charts reject coordinated changes to grid, words and bytes. Separate format, remainder and parity controls exercise the two charts and the clipped case below.

This is a positive witness for each specific return with prescribed geometry, exact layout and no correction. It gives no uniqueness theorem, general QR parser theorem, error-correction guarantee or proof that the search would make the same choices on another image.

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

[A second capture](table.rs) fixes the same version-5 H mask-3 input for the first and fourth rows. The [counterexample](Clipped.lean) compares the entire option space, including the base, two masks and all 18 option grids. It exhibits a permitted pair among the 81 combinations. Recombine the grids at `[8,8]`, read both formats, undo the mask, deinterleave the four blocks and check all four polynomial remainders. The byte segments agree with the late return. The kernel proves `Permitted` and `¬Absent` even though the first call found nothing. Six changed bindings reject the old term and eight fresh checks fail as expected. A feasible status alone settles neither absence nor uniqueness.

## Which address stays fixed

For two vertices, write `x` for their integer difference. Two parallel rows with jumps 0 and `d` and weights `w ≥ v ≥ 0` give the objective `w |x| + v |x − d|`. At `x = 0` it costs `v |d|`. What is the least extra cost of moving to any nonzero integer?

[Threshold.lean](Threshold.lean) proves a lower bound and an attaining move. For `d = 0` the answer is `w + v`. Otherwise it is `w − v`, attained by a unit move toward `d`. Therefore `FixedAt w v d bound` holds exactly when the permitted excess is strictly smaller than this minimum. The theorem quantifies over all integers, including ties. Its five roots use only `propext` and `Quot.sound` under the pinned Lean version.

At `w = 6, v = 1, d = −1` the positive move costs seven extra units while the negative move costs five. Checking only the first would give the wrong answer at bound five. Raising `w` to seven makes the address fixed at five and movable at six.

[The Rust comparison](axis.rs) exercises `AxisFace::checked` with explicit balanced flows, `graph_tv_cost` at 19 shifts from −9 to 9, and `persistent` for both roots. Use `0 ≤ v ≤ w ≤ 12`, jumps −3 through 3 and excess budgets 0 through 8. There are 91 weight pairs, seven jumps, two choices of root and nine budgets. Each of the **11,466** queries runs with quotas 64 and 0.

- At quota 64 every bit for the non-root vertex agreed with the threshold. The root bit was always set.
- At excess five the 1,274 queries cover 637 distinct weight and jump combinations, each under both roots. The address stayed fixed in 494 queries (247 combinations). The minimum excess was five or six in 194 (97 combinations). The two unit moves gave opposite decisions in 612 (306 combinations).
- At quota zero there were 18 missed positives at five and no false positives on the full grid. A clear bit leaves the question open.

### Prove a two-axis return

The grid above tests the explicit-flow API. The [four-vertex call](axis.rs) also advances `GraphTvProgress` canonically, obtains a solution and calls `pinned` on it. It captures five ordered rows including two parallel rows, positions, dual slack and sign information, both axis masks and their intersection. At excess five, root 0 and quota 64 the first mask is `[1,1,1,1]`. The second and combined masks are `[1,1,1,0]`.

[The directed argument](Directed.lean) is parametric in the vertices and rows. A cut costing less than six must be constant within every group certified by sufficiently strong paths. A balanced transfer across the resulting groups charges at most the original directed crossing cost. Six units in each direction exclude both ways of separating the endpoints below six. Apply the cut persistence theorem to all integer assignments within five of the optimum.

[The concrete certificate](Pinned.lean) matches the recorded rows in order, reconstructs signed flow, proves feasibility and balance and proves minimality for each axis. It supplies both directions for every marked vertex, including the bridge with two contributions of three. The first three positions relative to the root must therefore stay `(0,0)`, `(1,0)` and `(0,1)` for **every** pair of assignments within the two budgets. At the tip an explicit second-axis move costs exactly five and changes its address. The counterexample justifies that particular clear bit. Other clear bits can result from a quota alone.

[The address driver](AddressMain.lean) checks 96 refusals including a change to each numeric field, row order, revision and build identity. [The kernel checks](Audit.lean) traverse 1,840 declarations for eight address roots and 1,612 for five join roots. The only reported axioms are `propext` and `Quot.sound`. They do not certify the compiler, unrestricted row enumeration, machine arithmetic, graph reduction code, cancellation behavior or all possible returns.

## Repeat the checks

Run from the Entalith root with the [pinned Lean](../../docs/AUDIT.md#prepare-once). The first command builds and replays the integer study with `leanchecker --fresh`. For the second, install Rust 1.100.0 with rustup and set `q` to a [Git repository containing the pinned objects](../README.md#optional-qristal-studies). Use a Python release with the `tarfile` data filter, such as 3.12.

```sh
python3 -ISB experiments/callers/check.py
python3 -ISB experiments/callers/check.py --qristal "$q"
```

[The runner](check.py) builds a temporary tree from Git objects, inserts test modules into that copy and runs the selected tests in two crates with `std`, `--locked` and `--offline`. It records the test binaries before and after the calls. The Git source stays untouched. [The capture adapter](receipt.py) transfers numbers to fixed local drivers. The public summary retains input and result digests including likelihood signs. Full floating-point bits and executable hashes belong to the host-specific capture.

### Compare captures across hosts

We built the two crates separately on macOS and on Ubuntu 24.04 in a container on the same Arm machine. Each host replayed the other capture against an independently supplied manifest digest. Both rejected all 13 changed bindings. The two pairs of test executables had different hashes.

For these captures, all 93 numeric address fields matched. Across the two chart calls, nine arrays per chart and 841 slots per array gave 15,138 comparisons. All matched down to the last `f32` bit. This count includes repeated values in different views and the returned grid. It exceeds the sign check in the portable summary. A different compiler or target may produce other magnitudes.

### Send the numbers to a reviewer

```sh
work=$(mktemp -d)
python3 -ISB experiments/callers/check.py --qristal "$q" --capture "$work/capture"
```

Obtain the printed manifest SHA-256 independently. Set `expected` to that value. On a recipient installation with the pinned Git objects, Lean and the approved study sources, run the following without Rust.

```sh
python3 -ISB experiments/callers/check.py --qristal "$q" --replay "$work/capture" --expect "$expected"
python3 -ISB experiments/callers/controls.py "$work/capture" "$expected"
```

The manifest binds both inputs, test executable hashes, revision, full Entalith review and the study files. A build hash is an identifier. Trust in its capture and the connection to the pinned source still comes from outside the theorem. The [13 binding controls](controls.py) make and modify their own temporary copy. These research captures are distinct from [project evidence](../../docs/PROJECTS.md#hand-off-a-project).
