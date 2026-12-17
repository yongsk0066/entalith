"""Recover the original clocks and check what the 0.8 producer could already do."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import reduce
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations
import json
from operator import xor
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "experiments/application"
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT), str(APP)]
import effort
from observation_oracle import worlds
from repair import change, producer

PRODUCER = "bca7d596a0107fe5c0a5fa804eb87f4dcb7a11b076a005a244296444469bae76"


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def elapsed():
    raw = json.loads((APP / "trials.json").read_bytes())
    study = effort.review(raw, APP / "submissions")
    require(study == json.loads((APP / "effort.json").read_bytes()), "inconsistent trial")
    totals = dict(ent=Counter(), lean=Counter())
    for entry in raw:
        case = entry["case"]
        _, route, stage = case.split("-")
        if stage == "base":
            continue
        row = study["rounds"][case]
        require(row["matched"], case)
        total = totals[route]
        for field in ("wall", "author", "handoff", "recipient"):
            total[field] += row[field + "_ms"]
        for cmd in entry["attempts"]:
            total["commands"] += cmd["elapsed_ms"]
            total["success" if cmd["code"] == 0 else "refusal"] += cmd["elapsed_ms"]
            if cmd["mode"] == "audit" and cmd["role"] == "author":
                total["extra"] += cmd["elapsed_ms"]
    delta = totals["ent"].copy()
    delta.subtract(totals["lean"])
    require(delta["wall"] == delta["author"] + delta["handoff"] + delta["recipient"] and
            delta["commands"] == delta["success"] + delta["refusal"], "overlap")
    out = ["| Four changes | Entalith s | Direct Lean s | Difference s |",
           "| --- | ---: | ---: | ---: |"]
    for field in ("wall", "author", "handoff", "recipient", "commands", "refusal", "success", "extra"):
        out.append(f"| {field} | {totals['ent'][field]/1000:.3f} | {totals['lean'][field]/1000:.3f} "
                   f"| {delta[field]/1000:+.3f} |")
    return "\n".join(out)


def signature(mask, rows):
    # Include the constant, so a changed RHS cannot silently preserve a row.
    return reduce(xor, (int(bits + rhs, 2) for c, (bits, rhs) in zip(mask, rows, strict=True)
                        if c == "1"), 0)


def check(app, previous):
    model, factors = [], []
    for stage in ("base", "one", "two"):
        goal = json.loads((APP / app / stage / "goal.json").read_bytes())
        branch, = goal["branches"]
        observed = {word: answer for word, _, answer in worlds(branch)}
        model.append(observed)
        if stage == "two":
            require(len(set(observed.values())) > 1, app)
            try:
                previous.solve(branch, goal["answer"])
            except previous.NoCertificate as e:
                require(observed[e.word] != goal["answer"], "unconfirmed rival")
            else:
                raise ValueError("expected a failed repair")
            continue
        proof = (APP / f"submissions/{app}-ent-{stage}/proof.ent").read_text()
        mixes = re.findall(r"mix ([01]+);", proof)
        witness, = re.findall(r"witness ([01]+);", proof)
        proposed, evidence = previous.solve(branch, goal["answer"])
        require(set(observed.values()) == {goal["answer"]} and witness in observed
                and proposed in observed and mixes == evidence, app)
        factors.append((producer.equations(branch), mixes, proposed))
    before, after, loss = model
    require(before == after if app == "join" else
            len(before.keys() & after.keys()) == 1 < len(before) == len(after), app)
    (old, src, x), (new, dst, y) = factors
    require(x == y and len(set(new)) == len(new), app)
    target = [signature(mask, old) for mask in src]
    count = 0
    for perm in permutations(new):
        positions = change.mapping(old, perm)
        moved = [change.transform(mask, positions, len(new)) for mask in src]
        require([signature(mask, perm) for mask in moved] == target, app)
        if not count:
            require(moved == dst, "different combinations")
        count += 1
    print(app, "0.8 proposed witness", x, "preserved combinations", len(src),
          "orders", count, "loss", dict(Counter(loss.values())))
    return count


def duplicates():
    # Enumerate all coefficient masks, including both, one and neither
    # occurrence. A nonzero RHS distinguishes two otherwise equal rows.
    rows = [("01", "0"), ("01", "1"), ("01", "0"), ("10", "1")]
    for perm in set(permutations(rows)):
        positions = change.mapping(rows, perm)
        require(sorted(positions) == list(range(len(rows))), "duplicate occurrence")
        for i in range(16):
            mask = f"{i:04b}"
            new = change.transform(mask, positions, len(perm))
            require(new.count("1") == mask.count("1")
                    and signature(mask, rows) == signature(new, perm), "row loss")
    for changed in (rows[1:], rows + rows[:1], rows[1:] + rows[1:2]):
        positions = change.mapping(rows, changed)
        require(change.transform("1000", positions, len(changed)) is None, "changed multiplicity")
        require(change.transform("0001", positions, len(changed)) is not None, "unused occurrence")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous", type=Path, help="trusted v0.8.0 tree")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    path = args.previous / "repair/producer.py"
    require(sha256(path.read_bytes()).hexdigest() == PRODUCER, "expected the released 0.8 producer")
    spec = spec_from_file_location("earlier_producer", path)
    earlier = module_from_spec(spec)
    spec.loader.exec_module(earlier)
    clocks = elapsed()
    print(clocks)
    if args.check:
        require(clocks in Path(__file__).with_name("COSTS.md").read_text(), "refresh original times")
    require(sum(check(domain, earlier) for domain in ("join", "registry")) == 45360, "order count")
    duplicates()
