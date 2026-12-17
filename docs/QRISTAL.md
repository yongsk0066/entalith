# Qristal as a case study

A QR reader can find a valid word on a grid whose estimated positions are wrong. The [upstream measurements](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/docs/BENCHMARKS.md) report a maximum module center error of 30.80 pixels among 627 successful reads in a 768-image simulation. A separate camera run recorded one overrun in 3,380 calls against a 42 ms budget. These are upstream observations. We reran the [formal checks and small probes](MEASUREMENTS.md), not the camera tests.

## Claims and missing evidence

The table records what a caller can reuse from the pinned revision. Each row has a separate proof obligation.

| Subject | Evidence available | Open obligation |
| --- | --- | --- |
| Fixed graph | [GraphFace](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/formal/lean4/GraphFace.lean#L162) gives optimality under feasibility and balance | Check that the graph receiving the answer is the one that issued the witness |
| Relative addresses | [Cut persistence](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/formal/lean4/GraphFace.lean#L304) relates separation cuts to excess energy | Relate the two directed checks and contracted graph to the original edge list |
| Binary reducer | [Quotient feasibility](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/formal/lean4/Recovery.lean#L53) assumes a linear reducer with change and annihilation laws | Supply those laws for the actual packed elimination |
| Fixed affine branch | [Rank gain](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-codec/src/observability.rs#L42) works on up to 64 columns without a right-hand side | Supply feasibility, variable ordering and the output offset |
| Payload | [Geometry cover](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/formal/lean4/Recovery.lean#L666) transfers agreement through a parser | Construct the cover from the search and bind the parser to returned bytes |
| Field product | [GF lookup](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-codec/src/gf_rs.rs#L24) supplies the computation in two [verified Wasm wrappers](TARGET.md#two-calls). The accumulator adds an experimental XOR and store | Relate those builds to the original Rust and a particular caller's memory. The byte accumulator is separate from graph excess accounting |
| Observation order | [Common continuations](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/formal/lean4/ObservationOrder.lean#L92) preserve an ordered prefix under the stated step function | Relate actual scheduling, early success and ledger charges to that function |
| Recovery protocol | [Two cells and two words](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/formal/tla/RecoveryProtocol.tla#L87) distinguish incomplete search, ambiguity, absence and global acceptance | Check that a pause cannot commit pending evidence and a changed identity invalidates old constraints |
| Frontier | [Three jobs](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/formal/tla/LatticeFrontier.tla#L15) exercise ownership and budget transitions | Prove a concrete transition preserves the abstract invariant. Wall time needs separate measurements |

## Theorem reuse in 0.0.1

**Proved.** The [flow lemma](../adapters/qristal/Flow.lean) supplies the upstream balance premise from zero net flow on a complete, duplicate-free vertex enumeration. The [graph proof](../proofs/Graph.lean) uses a bridge from a proposed shift h to the assignment z + h. It applies `GraphFace.optimal` and `GraphFace.exact_gap` to [a Boolean two-edge cycle](../review/Graph.lean) with jump −1, weight 2 and flow 2 on both edges. Zero coordinates are optimal and the energy gap equals excess for every integer shift. Each edge carries nonzero flow. A separate proof refutes the analogous conclusion for a single edge of jump 1 and zero flow.

**Proved.** The [recovery proof](../proofs/Upstream.lean) builds a two-region cover for [an idealized exposure](../review/Reader.lean). Its outer sets can include infeasible words. The original `Recovery.geometry_cover_payload` transfers their agreement, and a realized witness supplies existence. The [direct proof](../proofs/Baseline.lean) uses the same `Reader.GlobalBytes` statement. Replay the [optional challenges](REPLAY.md#inspect-other-challenges) against the pinned source. Whether a real detector constructed those regions and returned that byte remains open.

## What 0.0.5 adds

- **Graph.** [The net-flow plan](../examples/net.ent) specializes the same certificate theorem used by the binary examples. The [enumeration](../proofs/GraphFlow.lean) covers each Boolean vertex exactly once. Checking zero net flow supplies balance and proves the original `Graph.Minimum` goal. A tight edge alone can still lower energy when shifted. The arithmetic is over mathematical integers.
- **Arithmetic.** [The exact export](TARGET.md) has a call contract in the scoped Wasm semantics. Its [source fixture](SOURCE.md) has separate evidence. The artifact proof reads the real data bytes and requires no compiler correctness assumption.
- **Recovery.** The [binary checks](SEMANTICS.md#binary-certificates) use explicit equations, output projection, ordered columns and branch identity. The [publication model](SEMANTICS.md#publication-safety) proves that two jobs cannot issue stale evidence under its transition function. Neither result establishes that a specific packed reducer or live scheduler implements the model.

## Production path

**Two targets, two kinds of evidence.** The address claim protects differences under an integer objective. The join claim binds a returned payload to one invocation and preserves uncertainty about other answers. The [caller study](../experiments/callers/README.md) records Rust returns and checks the corresponding mathematical claims in Lean. Both still need the bridge to an independently authored caller contract and the actual implementation.

### Relative addresses

[AxisFace::checked](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-vision/src/lattice_transport/optimal_face.rs#L61) accepts an explicit flow. The direct calls we found in the upstream crates are tests. The [chart path](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-vision/src/chart_atlas.rs#L2560) obtains a root and calls `CutSolution::pinned`. For each axis, [axis](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-vision/src/lattice_transport/optimal_face.rs#L445) reconstructs flow from sign and slack, computes a residual and invokes the same `from_rows` check. The two persistence masks are intersected. The result informs an erasure proposal.

**Target A.** Fix the two row sequences, integer objectives, chosen root, returned assignment and `CutSolution::pinned` masks of one successful invocation at excess five. For every vertex with its combined bit set, every alternative assignment within five of the minimum on each axis has the same two coordinate differences from the root. Both directed cuts separating the vertex and root must cost at least six. A clear bit can reflect a quota or interruption. It does not certify a move.

**Proved for one captured return in 0.7.** The [four-vertex case](../experiments/callers/README.md#prove-a-two-axis-return) enters the canonical solver and calls `pinned`. Its five ordered rows and both signed flows have a kernel-checked certificate. Feasibility, balance and two directed transfers establish the minimum on each axis and preserve both coordinates relative to the root for the three marked vertices. A permitted move of the last vertex changes one coordinate.

**0.9 independent questions.** [Select a stable or movable address](ADDRESS.md) from these measurements. The project borrows a certified graph and checks the specified vertex at a given budget. The pinned graph semantics are required for replay. Check the measured origin and the extraction of coordinates from the two runs separately.

**0.8 chart captures.** [Trace the chart through graph reduction](../experiments/callers/README.md#trace-the-chart-through-graph-reduction). The kernel checks both passes and each reduced network for three calls at `Proposal::Cut`. Two equal rows retain distinct identities through a reversal. A weight edit changes the two-axis intersection from 24 to 25 fixed vertices and the erasure proposal from four cells to none. A general theorem accounts for the cost of each reduced cut up to its threshold.

**Open.** Relate arbitrary Rust enumerations to the mathematical rows. Prove the implementation respects indexing, arithmetic bounds, caller selection, cancellation and allocation failures in general. The traces use fixed successful executions and trusted instrumentation.

[Two parallel rows](../experiments/callers/README.md#which-address-stays-fixed) admit an exact threshold proof. On a finite grid the explicit-flow entry point agreed in all 11,466 full-quota queries. At excess five, checking one direction alone can be wrong. With quota zero the test missed 18 fixed cases at that bound.

### Interrupted join

The [chart caller](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-vision/src/chart_atlas.rs#L2842-L2902) records the join status, presence of a payload, completeness, clipping and two stop flags separately. A hit reaches a decoded result marked `Joined`. The [search](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-codec/src/quotient_join.rs#L638-L687) can return a hit before [finalizing the report](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-codec/src/quotient_join/fault.rs#L78-L84).

[Controlled examples](https://github.com/yongsk0066/qristal/blob/32a1f7aeb52f8fdc4203a1220038c009104d770a/crates/qristal-codec/src/quotient_join/caps.rs#L162-L201) expose both directions of the mistake. One returns the payload at choices `[8,8]` while the search is incomplete. Another retains 64 of 81 matches, verifies 12 and reports feasible with no payload. Allowing all 81 in the second example recovers the late payload. The examples exercise the search in isolation.

**Target B.** Fix the raster, chart at the join proposal, options, build, parser, budget and trace of one invocation. For a `Joined` return, exhibit choices that reconstruct the returned grid, coordinates, codewords and payload through the selected views and acceptance checks. Require independent exclusions for all other possible payloads before asserting uniqueness. A clipped miss with unchecked candidates leaves absence open.

**Proved for captured returns in 0.7.** Two [chart calls](../experiments/callers/README.md#prove-the-selected-join) use prescribed geometry. For each, check the chosen views and all 841 coordinates and likelihood bit patterns. Repaint the synthetic image and check the format, data, parity and payload of a narrow, error-free layout. The final grid and bytes are the actual recorded return. For a [clipped miss](../experiments/callers/README.md#a-miss-under-a-cap) a second invocation with larger caps selects a permitted pair in the same option space. Its witness rules out absence.

**0.8 downstream question.** [The layout proof](../experiments/callers/README.md#what-can-be-recovered-from-the-hit) connects a data nibble to the final payload byte. The [storage task](../experiments/application/join/TASK.md) changes the downstream implementation while keeping the question fixed. It tests what a reader can recover from one hit.

**Open.** Derive the captured likelihoods and intermediate views from the sampler, connect the limited recognition rule to general parser behavior and account for every competing answer before claiming uniqueness. The tests do not exercise detection or fitting from an unprepared image.

For both callers, [a numeric capture](../experiments/callers/README.md#send-the-numbers-to-a-reviewer) includes the revision, build identity, selected inputs, relevant intermediates and return. Obtain the expected digest independently. The trusted instrumentation and unproved source-to-binary steps leave [S22](ROADMAP.md#10--demonstrate-reuse-and-maintenance) open.

## A counterexample to pruning

Take two vertices and one edge with weight six and observed jump zero. The energy is `6 |z₂ − z₁|`. The two addresses agree at every solution within five units of the minimum. A sensor model that allows a one-cell observation error still permits a true difference of one. Pruning that possibility can discard the original while every optimization theorem remains true.

Before using the cut to exclude worlds, prove that every feasible world maps into the protected cost range, or exclude the discarded worlds directly from the observation constraints. Without such evidence, let the graph order the search. This distinction also applies to learned scores and top-k lists.
