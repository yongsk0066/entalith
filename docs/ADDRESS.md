# Does this corner stay at the same address?

On a small chart, a solver has placed vertex 3 at `(1,1)` relative to vertex 0. Let each axis spend up to five units more than its minimum cost. Must every allowed placement give the same relative position?

In the [first run](../goals/address/Corner.json) the answer is **no**. Keep the first axis and move the corner's second coordinate from 1 to 0. The additional cost is five. After a row reversal and a change of one weight from 6 to 7 the answer is **yes**. Checking that stronger statement requires a lower bound for every competing placement.

## Verify a chosen address

Start at the repository root with the [approved toolchain](AUDIT.md#prepare-once). Fetch one reviewed dependency into a temporary Git repository. To work offline, bring the approved `GraphFace.lean` instead. No Qristal build or author cache is required.

```sh
work=$(mktemp -d)
q="$work/objects"
pin=32a1f7aeb52f8fdc4203a1220038c009104d770a
git init -q --bare "$q"
git -C "$q" fetch --depth=1 --no-tags https://github.com/yongsk0066/qristal.git "$pin"
imports="$work/imports"
mkdir "$imports"
git -C "$q" --no-replace-objects cat-file blob "$pin:formal/lean4/GraphFace.lean" > "$imports/GraphFace.lean"
```

The reviewer supplies [the selection](../goals/address/roots.json) and the adjacent `Corner.json`. The contributor supplies [a graph](../contracts/address/Seam.ent) and [one reader](../contracts/address/Corner.ent).

```sh
bin/entalith project contracts/address/project.json --expect goals/address/roots.json \
  --imports "$imports" --bundle "$work/address.vproof"
bin/entalith audit-project "$work/address.vproof" --expect goals/address/roots.json \
  --imports "$imports" --source contracts/address/project.json
```

Expect `ACCEPTED` and `AUDITED`. The reviewer can omit `--source` to inspect the embedded project against the chosen question. Omitting the reviewed dependency prevents replay. Replacing just the reader or the independently requested answer cannot turn a proof of movement into one of stability.

## What crosses the boundary

[Seam](../contracts/address/Seam.ent) certifies `Valid request` and exports one premise, `bound`. [Corner](../contracts/address/Corner.ent) uses `borrow(Seam, bound, corner)` and `locate`. The linker checks the full request, including occurrences with identical endpoints and costs. A proof about a different graph, recorded ordering or executable identifier has the wrong type. A local editor can resolve `corner` and check syntax. Only [project review](PROJECTS.md) has the provider and the independent root selection.

The [address theorem](../adapters/qristal/Address.lean) first checks each axis separately.

1. Check tight residuals, circulation and the recorded minimum. Use sufficiently strong paths to justify grouping vertices for cheap cuts.
2. Recompute the ordered directed arcs. Check all eight colorings of the three groups. For each marked vertex both ways of separating it from the anchor cost at least `excess + 1`. The [directed cut argument](../adapters/qristal/Directed.lean) lifts that bound to **all integer placements** within the budget.
3. For an unmarked vertex, verify an actual alternative placement under the same bound. The current certificate format supplies at most one alternative per axis. A shared placement must move every unmarked vertex on that axis. A graph needing several different alternatives may require another proof format.
4. Intersect the two masks and reconstruct the ordered erasure list. For each unset bit, translate the stored point by `(7,7)` and visit the two rows and columns ending there, row first. Keep cells inside the 29 by 29 grid and number them from zero.

The final `Contract` includes validity, the vertex bound, agreement with the returned bit and the mathematical answer. For `fixed` both coordinates agree **relative to the anchor** in every pair of permitted placements. For `movable` there exists a permitted pair with a different relative address. The other coordinate may stay at its optimum. Absolute coordinates, pixels and the uniqueness of a decoded payload do not follow.

## Fields and limits

See the [record grammar](LANGUAGE.md#contract-grammar), [data model](../library/address/Model.lean), [project reader](../language/AddressInput.lean) and [independent question decoder](../tools/address.py). Indices start at zero.

| Field | Contract and independent selection |
| --- | --- |
| Identity | `revision` has 40 lowercase hex digits and must match the approved revision. `build` has 64. Their encoding preserves leading zeros. `run` is 0–2, `anchor` and `vertex` are 0–24, `excess` is 0–63. |
| `point` | 25 ordered vertices with integer x and y. Signed magnitudes in the source are at most 65,535. Write `n7` for −7. JSON uses −7 as a number. |
| `row` | 27 occurrences. Tag before permutation, source, destination, horizontal and vertical jumps, nonnegative weight up to 65,535, horizontal and vertical flows. Tags 0–26 occur once each. Preserve parallel rows. |
| `axis` | x then y. Each has a 25-bit mask in vertex order, 25 group numbers from 0 to 2 and at most 54 arc records. |
| `arc` | Source vertex, direction slot 0–53 after permutation, two group numbers and price 0–64. Preserve insertion order. |
| `reps`, `alternative` | Proof data only. Supply three representatives by group. Leave the alternative empty or give 25 signed coordinates. |
| `both`, `erasures` | The 25-bit intersection and up to 100 ordered indices 0–840. |
| `focus` | One vertex. `fixed` selects `true` in the independent `entalith.address/1` JSON, `movable` selects `false`. |

For the provider interface, independent type readback and implementation costs, see [adding a project profile](EXTENDING.md#what-the-address-cost).

## Compare with the caller

Obtain the [release capture](../experiments/application/HANDOFF.md) in `files`. Retain `work`, `q` and `imports` from above. Choose the answer and vertex independently. For example the third run uses a stronger edge.

```sh
pin_capture=f37d7d0c4063ca1665a7cee6bfcd2d12ed1e4409fa1706765dba252dd23724e7
for part in questions project; do
  python3 -ISB experiments/address/chart.py "$part" "$work/$part" --capture "$files" \
    --manifest "$pin_capture" --run 2 --vertex 3 --status fixed
done
bin/entalith project "$work/project/project.json" --expect "$work/questions/roots.json" \
  --imports "$imports" --bundle "$work/fixed.vproof"
bin/entalith audit-project "$work/fixed.vproof" --expect "$work/questions/roots.json" --imports "$imports"
python3 -ISB experiments/address/check.py --capture "$files" --expect "$pin_capture" --qristal "$q"
```

The [comparison](../experiments/address/check.py) selects vertices 2 and 3 on each of three runs. It checks six distinct statements and six audits with sharing disabled, and refuses the 30 substitutions of another selection. Runs 0 and 1 have 24 marked vertices and erasures 210, 211, 239 and 240. Run 2 has 25 marked vertices and no erasures.

Both study projections use the same [capture reader](../experiments/address/chart.py). Independent choice of the question does not establish that this reader extracted the right data. The [separate direct Lean study](../experiments/callers/README.md#trace-the-chart-through-graph-reduction) additionally checks the work arrays, callback order and chart coordinates. The project proves the graph and query obligations over the selected data. The link to a real Qristal run still relies on collection, instrumentation, compilation and the recorded build identity. A bare clear bit from an arbitrary interrupted solver cannot be read as a proof of mobility.
