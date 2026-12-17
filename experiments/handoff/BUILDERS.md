# Rebuild the three calls

Two AI builders, separate from implementation and from each other,
received [0.9.0 sources](https://github.com/yongsk0066/entalith/tree/6e04511a582b9576d052da63bcd96ec3515e001c)
in separate directories on one macOS arm64 host. One built the two
Qristal cases. The other built the Rust literal case and wrote a new
contract. Both checked disclosed results, and each relied on the
provider of the source snapshot. They had no editor or author build
cache. This was an engineering reproduction with known examples.
Independent human effort remains unmeasured.

Both used Lean 4.36.0, Rust 1.100.0 and the same reviewed verifier
inputs (150 local files). The Syn builder also used Node 26.15.0
and the Rust Wasm target. The examples below give the public checks
for the observations and challenges. The [release walkthrough](../application/HANDOFF.md)
specifies which files to give a recipient.

## Two real Qristal callers

The builder fetched [the pinned tree](https://github.com/yongsk0066/qristal/tree/32a1f7aeb52f8fdc4203a1220038c009104d770a)
into an empty object store and built the instrumented callers offline.
Both the [capture summary](../callers/results.json) and the
[join storage observations](../application/join/observations.json)
matched byte for byte. The builder reissued and audited four join
packets and six address packets in fresh processes.

- **Interrupted search.** Reading the header and data bytes of the two
  returned charts recovers the messages ending in A and B. On the A
  hit, rotating storage retained 16 possible inputs with suffix 1.
  Removing a bit admitted 32 with suffixes 1 and 5. The other capped
  search returned no hit. Raising the cap exposed a hit at (8, 8)
  in the same candidate space. A capped miss cannot establish absence.
- **Relative address.** From the recorded labels, edges and flows,
  the builder recovered 288 directed costs by max flow. These cover
  24 non-root vertices in two directions on two axes in three calls.
  Vertex 2 stays fixed. On the y axis moving vertex 3 cost 5, 5 and
  6 against budget 5, in order of the original edges, reversed edges,
  then a one-unit increase at original tag 4. Treating the first two
  moves as impossible contradicts a concrete labeling.

The public [cross-check](calls.py) enumerates all 16 assignments of
the four central cut vertices. It first checks that every other
vertex is a leaf joined only to the root by opposite arcs of weight
eight. Such a leaf can be moved to the root side for a cut between
central vertices. Its own separation costs exactly eight. The program
also checks the returned masks and erasures. Four single changes
stop at the returned payload (position 23), original edge order,
first x-axis insertion with a repeated edge, and erasure order.
The [trace of the graph proof](../callers/README.md#trace-the-chart-through-graph-reduction)
counts 2,236 declarations. The builder caught an earlier prose count
of 2,235.

Set `q` to a [repository containing the pinned objects](../README.md#optional-qristal-studies).
Review the instruments, compiler and input selection yourself. Choose
the manifest digest separately on receipt. Here it identifies a
fresh local run.

```sh
work=$(mktemp -d)
python3 -ISBu experiments/callers/check.py --qristal "$q" --capture "$work/calls"
pin=$(shasum -a 256 "$work/calls/manifest.json" | cut -d' ' -f1)
python3 -ISBu experiments/callers/check.py --qristal "$q" --replay "$work/calls" --expect "$pin"
python3 -ISBu experiments/handoff/calls.py "$work/calls" --expect "$pin"
python3 -ISBu experiments/address/check.py --capture "$work/calls" --expect "$pin" --qristal "$q"
python3 -ISBu experiments/application/connect.py --replay "$work/calls" --expect "$pin" \
  --transport contracts/changes/join-map.json
```

The argument starts with the captured finite calls. Compiler correctness,
instrumentation, their connection to the running program, the selected
graph and budget, the storage layout and the interruption mechanism
remain assumptions. No general camera or arbitrary graph claim follows.

## A separate Syn application

The other builder copied four checksum-verified packages into a clean
cache. The [Syn 3.0.10 study](../application/registry/README.md)
uses no Qristal imports. For each of three writers and 256 inputs the
native record matched all eight Wasm slot returns. That is 768 records
and 6,144 equal byte results. The seven existing literal, codebook
and component packets matched their release digests. The builder
then designed a different erasure, wrote [a contract](escape/Digit.ent),
supplied an encoder and consumers, and issued and independently
rechecked [four new packets](escape/README.md). No Core change was
needed.

The full compiled images measured 43,888, 43,940 and 43,907 bytes.
Each was refused above the 16,384-byte profile limit. The new
[execution link](Token.lean) covers the two small Wasm consumers
on a supplied record. It assumes the table and byte layout at their
boundary. The wrapper, library, compiler and collection still need
separate assurance. The larger program was measured.

## Failures kept separate

The Qristal builder first omitted a zero from its expected late-hit
record and missed the filename prefix on a refusal. The Syn builder
initially expected exit 3 for a mismatched packet which returned 1
and looked up a module status under the wrong field name. Both
corrected their own measurement scripts, repeated those checks and
verified that the supplied trees were unchanged. No proof, input
or rule was loosened to accommodate the scripts. Each builder
performed issuance and receipt for its own examples. A separate
[author and receiver](WALKTHROUGH.md) repeated the four public edits.
