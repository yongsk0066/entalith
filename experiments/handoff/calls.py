"""Additional, numeric cross-check of two caller boundaries in an anchored capture."""
from copy import deepcopy
from itertools import product
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "callers"), str(HERE.parents[1] / "tools")]
from receipt import read, require
from replay import Review


def joins(charts):
    first, second, miss, success, late = charts
    for chart, symbol in ((first, b"A"), (second, b"B")):
        require(chart[21] == chart[24] == chart[27] and len(chart[21]) == 841, "chosen return grid")
        require(chart[22] == chart[25] == chart[28] and len(chart[22]) == 44, "chosen return words")
        # The mode and count take twelve bits, followed by fifteen bytes.
        bits = "".join(format(octet, "08b") for octet in chart[22])
        require(bits[:12] == "010000001111" and bits[132:136] == "0000", "byte segment")
        payload = int(bits[12:132], 2).to_bytes(15, "big")
        require(payload == b"Entalith join " + symbol, "decoded message")
        for i in (26, 23, 29):
            require(bytes(chart[i]) == payload, f"payload at return {i}")
        require(chart[22][16] >> 4 == payload[-1] & 15, "suffix")
    require(miss[2:6] == success[2:6], "different search space")
    require(miss[6][3:7] == [64, 12, 1, 0] and miss[7:] == [[], []], "clipped return")
    require(success[6][3:7] == [81, 81, 0, 0] and success[7] == late[0] == [8, 8]
            and success[8] == late[3] and bool(late[3]), "late success")


def directed(costs):
    """Exhaust cuts for the four central vertices and the root-only leaves.

    Each leaf has exactly two opposite arcs of equal weight eight to the
    root. For a central pair, moving leaves to the root side never raises
    the cost. For a leaf, separating only that leaf attains the lower bound.
    """
    core = []
    for leaf in range(4, 25):
        spokes = [(u, v, w) for u, v, w in costs if leaf in (u, v)]
        require(sorted(spokes) == [(0, leaf, 8), (leaf, 0, 8)], "unconnected leaf")
    for color in product((0, 1), repeat=4):
        cost = sum(w for u, v, w in costs if u < 4 and v < 4 and color[u] and not color[v])
        core.append((color, cost))
    return [(8, 8) if v >= 4 else tuple(min(c for side, c in core if side[0] == bit and side[v] != bit)
                                        for bit in (0, 1)) for v in range(1, 25)]


def address(run, trace):
    edges = trace[28:55]
    require([e[0] for e in edges] == list(range(26, -1, -1) if run else range(27)), "edge occurrence")
    original = sorted(edges)
    require(original[1][1:] == original[2][1:] == [0, 2, 0, 1, 2], "expected parallel edges")
    require(original[4] == [4, 0, 3, 1, 1, 7 if run == 2 else 6], "weight change")
    masks, offset = [], 108
    for axis in range(2):
        require(trace[offset] == [0, 5, 64], "root or budget")
        labels = [p[axis] for p in trace[80:105]]
        graph = [[] for _ in labels]
        groups = trace[offset+137]
        divergence = [0] * len(labels)
        for j, (_, u, v, dx, dy, weight) in enumerate(edges):
            residual = labels[v] - labels[u] - (dx, dy)[axis]
            flux = (weight - trace[105+axis][j]) * (-1 if trace[107][j] >> axis & 1 else 1)
            require(abs(flux) <= weight and flux * residual == abs(residual) * weight, "dual")
            divergence[u] -= flux
            divergence[v] += flux
            if not residual:
                graph[u].append((v, 2*j, weight - flux))
                graph[v].append((u, 2*j+1, weight + flux))
        require(not any(divergence), "circulation")
        costs, reduced = [], []
        for u, adjacent in enumerate(graph):
            for v, slot, price in adjacent:
                costs.append((u, v, price))
                if groups[u] != groups[v] and price:
                    reduced.append([len(reduced), u, slot, groups[u], groups[v], min(6, price)])
        offset += 138
        for j, entry in enumerate(reduced):
            require(trace[offset+j] == entry, f"axis {axis} insertion {j}")
        offset += len(reduced)
        costs_by_vertex = directed(costs)
        masks.append([1, *(int(min(pair) > 5) for pair in costs_by_vertex)])

        def energy(z, direction=axis):
            return sum(w * abs(z[v] - z[u] - (dx, dy)[direction]) for _, u, v, dx, dy, w in edges)

        moved = labels.copy()
        moved[3] -= 1
        delta = energy(moved) - energy(labels)
        if axis == 1:
            require(delta == min(costs_by_vertex[2]) == (5, 5, 6)[run], "vertex 3 cost")
    require(trace[offset:offset+2] == masks, "returned masks")
    both = [a & b for a, b in zip(*masks, strict=True)]
    require(trace[-2] == both and both[2] and both[3] == (run == 2), "mask intersection")
    require(trace[-1] == ([] if run == 2 else [210, 211, 239, 240]), "erasure order")


def refuse(original, check, edit, link):
    record = deepcopy(original)
    edit(record)
    try:
        check(record)
    except AssertionError as exc:
        require(str(exc) == link, (str(exc), link))
        print("Stopped at", link)
        return
    raise ValueError("missed corruption")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--expect", required=True)
    args = parser.parse_args()
    axis, charts = read(args.capture, Review.load(), args.expect)
    joins(charts)
    seams = axis["seams"]
    require(len(seams) == 3, "expected three address calls")
    for run, data in enumerate(seams):
        address(run, data)
    print("Two payloads, one clipped search and 288 directed minimum costs matched")

    def swap(t):
        t[29], t[30] = t[30], t[29]

    def duplicate(t):
        require(t[246][2] == 2 and t[247][2] == 4 and t[246][3:] == t[247][3:], "slot control")
        t[246][2] = t[247][2]

    def returned(t):
        t[0][23][0] ^= 1

    def cell(t):
        t[-1][0] ^= 1

    refuse(charts, joins, returned, "payload at return 23")
    for edit, link in ((swap, "edge occurrence"), (duplicate, "axis 0 insertion 0"), (cell, "erasure order")):
        refuse(seams[0], lambda t: address(0, t), edit, link)


if __name__ == "__main__":
    main()
