"""Check the published edit schedule and compare fresh decisions without comparing speeds."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
RECORD = HERE / "matrix.jsonl"
REVIEW = json.loads((HERE / "interfaces.json").read_bytes())["review_sha256"]

# The reviewer fixes the outcomes independently of the implementations.
# A successful issue also requires a separate independent receipt.
ISSUE = (
    (0, "board wide literal early retain"),
    (1, "permute"),
    (2, "restrict restriction-map"),
    (3, "extend extension-map overlap conflict"),
    (4, "swap-columns reader-map recode"),
    (5, "move new-layout"),
    (6, "other-factor proof-body"),
    (7, "helper handler"),
    (9, "directed"),
    (10, "credits-7"),
    (11, "next-exposure"),
)
REFUSE = (
    (6, "bad-factor"), (7, "handler-reason outside"), (8, "memory image"),
    (10, "credits-3"), (12, "strict"),
)
PRIOR = {
    "wide": "permute restrict move other-factor bad-factor swap-columns proof-body handler strict",
    "restrict": "extend", "board": "helper missing new-layout", "retain": "image memory",
    "literal": "overlap conflict next-exposure", "early": "credits-7 credits-3"
}


def require(value, message):
    if not value:
        raise ValueError(message)


def expected():
    tests = {}
    for row, group in ISSUE:
        for name in group.split():
            tests[name] = (row, "ACCEPTED")
            tests[name + "-receipt"] = (row, "AUDITED")
    for row, group in REFUSE:
        for name in group.split():
            tests[name] = (row, "REJECTED")
    for row, name in ((7, "missing"), (8, "abi"), (13, "schema"), (13, "malformed"), (13, "bad-proposal")):
        tests[name] = (row, "INVALID")
    tests["loose"] = (9, "OPEN")
    for group in PRIOR.values():
        for name in group.split():
            tests[name + "-old"] = (tests[name][0], "REJECTED")
    for name in PRIOR["board"].split():
        tests[name + "-reuse"] = tests[name]
    for name in ("retain", "early"):
        tests[name + "-embedded"] = (0, "AUDITED")
    tests["restored"] = (13, "AUDITED")
    return tests


def hashes(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value)


def validate(lines):
    tests = expected()
    actual, times = {}, Counter()
    setups = ("current", "proof-body", "handler", "strict")
    reviews = {}
    for line in lines:
        entry = json.loads(line)
        name, result, costs = entry["label"], entry["result"], entry["costs"]
        require(set(entry) == {"label", "result", "costs"} and name not in actual, name)
        stats = costs["prepared"]
        fields = [k for k in stats if k.endswith("_ns")]
        require(all(type(stats[k]) is int and stats[k] >= 0 for k in fields), name)
        require(0 < stats["total_ns"] <= stats["elapsed_ns"] and
                sum(stats[k] for k in fields if k not in ("total_ns", "elapsed_ns")) <= stats["total_ns"],
                f"invalid stage times for {name}")
        actual[name] = result
        if name.endswith("/setup"):
            which = name.removesuffix("/setup")
            require(which in setups and set(costs) == {"prepared"} and stats["command"] == "prepare"
                    and stats["prepare_ns"] > 0 and result["modules"] > 0 and hashes(result["review"]), name)
            reviews[which] = result["review"]
            times["setup"] += stats["elapsed_ns"]
            continue
        require(name in tests and tests[name] == (result["row"], result["status"]), name)
        which = next((s for s in setups[1:] if name == s or name.startswith(s + "-")), "current")
        require(hashes(result["response"]) and result["review_sha256"] == reviews[which], name)
        require(set(costs) == {"clean", "prepared"} and set(costs["clean"]) == {"elapsed_ns"} and
                type(costs["clean"]["elapsed_ns"]) is int and costs["clean"]["elapsed_ns"] > 0, name)
        times["clean"] += costs["clean"]["elapsed_ns"]
        times["prepared"] += stats["elapsed_ns"]
        if result["status"] in ("ACCEPTED", "AUDITED"):
            require(hashes(result["bundle_sha256"]) and hashes(stats["request_sha256"])
                    and stats["restored"] > 0 and stats["replay_and_validation_ns"] > 0, name)
        if name.endswith("-reuse"):
            require("changes" in stats["work"], name)
    require(set(actual) == set(tests) | {s + "/setup" for s in setups}, "incomplete schedule")
    require(len(set(reviews.values())) == len(setups) and reviews["current"] == REVIEW, "review substitution")
    for name, row in actual.items():
        if row.get("status") == "AUDITED" or name.endswith("-reuse"):
            before = "wide" if name == "restored" else name.rsplit("-", 1)[0]
            require(row.get("bundle_sha256") == actual[before].get("bundle_sha256"), name)
    for previous, group in PRIOR.items():
        for name in group.split():
            require(actual[name + "-old"]["bundle_sha256"] == actual[previous]["bundle_sha256"], name)
    for name in ("outside", "malformed", "bad-proposal"):
        entry = actual[name]
        require(hashes(entry["manifest_sha256"]) and hashes(entry["selection_sha256"]), name)
    require(actual["bad-proposal"]["reuse_sha256"] == sha256(b"{").hexdigest()
            and actual["malformed"]["manifest_sha256"] == sha256(b"{").hexdigest()
            and "sources_sha256" not in actual["outside"]
            and "independent selection" in actual["outside"]["reason"], "project input controls")
    require(actual["schema"]["row"] == 13 and "propext" in actual["strict"]["reason"], "control")
    return actual, times


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repeat", type=Path, nargs="?", help="compare a new run against the record")
    args = parser.parse_args()
    records, times = validate(RECORD.read_text("ascii").splitlines())
    if args.repeat:
        second, times = validate(args.repeat.read_text("ascii").splitlines())
        require(second == records, [name for name in records if records[name] != second[name]])
    print(Counter(row.get("status", "SETUP") for row in records.values()))
    print("Control and change counts", sorted(Counter(r["row"] for r in records.values() if "row" in r).items()))
    print("Full decisions", sha256(json.dumps(records, sort_keys=True, separators=(",", ":")).encode()).hexdigest())
    print("Elapsed seconds", {k: round(v / 1e9, 3) for k, v in times.items()})


if __name__ == "__main__":
    main()
