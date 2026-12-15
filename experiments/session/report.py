"""Validate and summarize the three recordings without fitting a timing threshold."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interactive
import measure
from workload import HERE, Review, canonical, digest, materialize, require
from evidence import Snapshot
from replay import dependencies, module_file


def read(folder, name, schema, review):
    header, *rows = [json.loads(line) for line in (folder / (name + ".jsonl")).read_bytes().splitlines()]
    require(header["format"] == f"entalith.{schema}/1" and header["review"] == review.identity, name)
    require(all("failed" not in row for row in rows), "trial failed")
    return header, rows


def p95(values):
    return sorted(values)[ceil(.95 * len(values))-1]


def pair(values, scale):
    return f"{median(values)/scale:.2f} / {p95(values)/scale:.2f}"


def wins(before, after):
    return sum(x > y for x, y in zip(before, after, strict=True))


def modules(review, *roots):
    seen = set()

    def visit(name):
        if name in seen:
            return
        seen.add(name)
        for dep in dependencies(review.sources[module_file(name).as_posix()]):
            visit(dep)

    for root in roots:
        visit(root)
    return seen - {"language.Main", "language.ObservationMain"}


def validate_cases(cases, review, edits):
    require(len(edits) == len(cases) == 15 and list(cases) == [e.label for e in edits], "workload")
    repeated = {}
    targets = {}
    for e in edits:
        case = cases[e.label]
        snapshot = Snapshot.capture(review, e.read(review))
        require(case["inputs"] == snapshot.identity and case["status"] == e.status, e.label)
        require(case == repeated.setdefault(snapshot.identity, case), "different results for repeated input")
        require(len(bytes.fromhex(case["report"])) == 32, "report digest")
        if case["status"] == "ACCEPTED":
            require(len(bytes.fromhex(case["packet"])) == 32 and case["size"] > 0, "packet")
        else:
            require("packet" not in case and "size" not in case, "unexpected packet")
        targets[e.label] = json.loads(snapshot.payload)["review"]["moduleName"]
    require(len(repeated) == 12 and sum("packet" in c for c in cases.values()) == 10, "identity coverage")
    return targets


def check_related(cases):
    """Require the same source and goal to give identical evidence across studies."""
    changes = json.loads((HERE / "changes.json").read_bytes())["changes"]
    for label, case in (("early", "original"), ("band", "band")):
        require(all(cases[label][k] == changes[case][k] for k in ("status", "inputs", "report")),
                (label, "change study"))
    editor = json.loads((HERE.parent / "editor/results.json").read_bytes())["per_session"]
    require(cases["reader"]["packet"] == editor["reader_bundle"], "editor packet")
    packets = json.loads((HERE.parent / "sampling/results.json").read_bytes())["packets"]
    for label, route in (("early", "symmetric"), ("direct", "direct")):
        require(packets[route] == dict(bytes=cases[label]["size"], sha256=cases[label]["packet"]),
                (label, "sampling packet"))


def check_round(rows, number, edits, review, targets):
    index = (number - 1) % len(measure.ARMS)
    rotated = measure.ARMS[index:] + measure.ARMS[:index]
    order = (rotated + ("audit",) if number % 2 else ("audit",) + rotated) + ("profile",)
    if not number % 2:
        edits = list(reversed(edits))
    labels = [e.label for e in edits]
    groups = defaultdict(list)
    for e in edits:
        groups[e.mode, e.expect, e.artifact].append(e.label)
    require(len(groups) == 8, "CLI groups")
    for arm, row in zip(order, rows, strict=True):
        require((row["round"], row["arm"]) == (number, arm), "trial order")
        expected = labels
        if arm == "groups":
            expected = [name for group in groups.values() for name in group]
        elif arm == "audit":
            expected = [name for name in labels if name in measure.AUDITS]
        elif arm == "profile":
            expected = labels[:1]
        require(row["order"] == expected, ("case order", arm))
        times = row["cumulative_us"]
        count = {"groups": len(groups), "mixed": 1}.get(arm, len(expected))
        require(len(times) == count and all(delta > 0 for delta in steps(row))
                and times[-1] <= row["total_us"], "completion times")
        require(min(row["self_maxrss"], row["children_maxrss"]) > 0, "missing resource data")
        builds = []
        active = modules(review, "language.Main") if arm == "linked" else set()
        prep = row["preparation"]
        if arm in ("linked", "profile"):
            initial = active or modules(review, "language.Main", targets[labels[0]])
            require(0 < prep["us"] < times[0] and prep["bytes"] > 0
                    and prep["modules"] == len(initial), "preparation")
        else:
            require(prep == {}, "unexpected preparation")
        if arm in ("session", "linked"):
            for name in labels:
                driver = ("language.ObservationMain" if arm != "linked" and
                          targets[name] == "library.binary.View" else "language.Main")
                current = modules(review, driver, targets[name])
                builds.append([len(current - active), len(current & active)])
                active |= current
        require(row["modules"] == builds, (arm, "unexpected module reuse"))


def steps(row):
    times = row["cumulative_us"]
    return [b-a for a, b in zip([0] + times[:-1], times, strict=True)]


def crossover(before, after):
    # The first completion strictly faster for all remaining prefixes.
    pairs = list(zip(before["cumulative_us"], after["cumulative_us"], strict=True))
    last = max((i+1 for i, (x, y) in enumerate(pairs) if y >= x), default=0)
    return str(last + 1) if last < len(pairs) else "never"


def first_use(arms):
    """A win over 15 requests can conceal extra work at the first edit."""
    lines = ["| First reply vs clean | Slower starts | Median difference s | Largest delay s |",
             "| --- | ---: | ---: | ---: |"]
    for name in ("session", "linked"):
        differences = [trial["cumulative_us"][0] - clean["cumulative_us"][0]
                       for clean, trial in zip(arms["clean"], arms[name], strict=True)]
        slower = sum(d > 0 for d in differences)
        delay = max(0, max(differences))
        lines.append(f"| {name} | {slower}/{len(differences)} | "
                     f"{median(differences)/1e6:+.2f} | {delay/1e6:.2f} |")
    return lines


def reviews(folder, review, replay):
    head, rows = read(folder, "review", "session-study", review)
    require(head["rounds"] == 5 and len(rows) == 35 and head["lean"] == review.lock["lean_commit"]
            and head["protocol"] == digest((HERE / "PROTOCOL.md").read_bytes()), "protocol")
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        edits = materialize(home / "inputs")
        targets = validate_cases(head["cases"], review, edits)
        check_related(head["cases"])
        if replay:
            require(canonical(measure.baseline(home, edits, review)) == canonical(head["cases"]),
                    "fresh reports or packets differ from the recorded review")
        for i in range(5):
            check_round(rows[i*7:i*7+7], i+1, edits, review, targets)

    require(head["os"] in ("Darwin", "Linux"), "unknown memory units")
    scale = 2**20 if head["os"] == "Darwin" else 1024
    arms = {arm: [r for r in rows if r["arm"] == arm] for arm in (*measure.ARMS, "profile", "audit")}
    lines = ["| Arm | Total s | First result s | Later results s | Peak parent / children MiB |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for arm in measure.ARMS:
        runs = arms[arm]
        total = pair([r["total_us"] for r in runs], 1e6)
        first = pair([steps(r)[0] for r in runs], 1e6) if arm not in ("mixed", "groups") else "batch"
        later = (pair([t for r in runs for t in steps(r)[1:]], 1e6)
                 if arm not in ("mixed", "groups") else "batch")
        rss = " / ".join(f"{max(r[key] for r in runs)/scale:.1f}"
                         for key in ("self_maxrss", "children_maxrss"))
        lines.append(f"| {arm} | {total} | {first} | {later} | {rss} |")
    lines.extend(["", "| Pair | Wins | Paired median speedup | Break-even by round |",
                  "| --- | ---: | ---: | --- |"])
    for a, b in (("clean", "session"), ("clean", "linked"), ("session", "linked"), ("groups", "mixed")):
        xs = [r["total_us"] for r in arms[a]]
        ys = [r["total_us"] for r in arms[b]]
        speedup = median(x/y for x, y in zip(xs, ys, strict=True))
        cuts = (", ".join(crossover(x, y) for x, y in zip(arms[a], arms[b], strict=True))
                if b != "mixed" else "batch")
        lines.append(f"| {b} vs {a} | {wins(xs, ys)}/5 | {speedup:.2f}× | {cuts} |")
    lines.extend(["", *first_use(arms), ""])
    totals = {tuple(map(sum, zip(*run["modules"], strict=True))) for run in arms["session"]}
    require(len(totals) == 1, "session compilation depends on request order")
    compiled, restored = totals.pop()
    lines.append(f"- Each session compiled {compiled} imports and restored {restored} "
                 f"out of {compiled + restored} required across the 15 requests.")
    for caption, arm in (("Session build in a separate run", "profile"), ("Native build and link", "linked")):
        samples = [r["preparation"] for r in arms[arm]]
        lines.append(f"- {caption} took {pair([s['us'] for s in samples], 1e6)} s.")
    for label in measure.AUDITS:
        times = [steps(r)[r["order"].index(label)] for r in arms["audit"]]
        lines.append(f"- Independent audit of {label} took {pair(times, 1e6)} s.")
    return lines


def checkpoints(folder, review):
    _, rows = read(folder, "cost", "continuation-study", review)
    expected = []
    for j in range(5):
        for n in (10, 64, 124):
            two = ["full", "part"] if (n // 2 + j) % 2 == 0 else ["part", "full"]
            order = ["save", *two] if j in (1, 2) else [*two, "save"]
            expected.extend((j, n, route) for route in order)
    require([(r["variant"], r["length"], r["route"]) for r in rows] == expected, "continuation order")
    lines = ["| Events | Proof | Declarations | Collect ms | Replay ms | Root ms | Total ms |",
             "| ---: | --- | ---: | ---: | ---: | ---: | ---: |"]
    fields = ("collect_ns", "replay_ns", "term_ns", "total_ns")
    for n in (10, 64, 124):
        for route in ("full", "part", "save"):
            data = [r for r in rows if r["length"] == n and r["route"] == route]
            size, = {r["declarations"] for r in data}
            for r in data:
                require(min(r[k] for k in fields) > 0 and sum(r[k] for k in fields[:3]) == r["total_ns"],
                        "unaccounted proof cost")
            times = " | ".join(pair([r[k] for r in data], 1e6) for k in fields)
            lines.append(f"| {n} | {route} | {size} | {times} |")
    return lines


def editor(folder, review):
    head, rows = read(folder, "interactive", "interactive", review)
    require(head["large"] == digest(interactive.LARGE.encode()) and head["small"] == digest(
        interactive.SMALL.encode()), "editor inputs")
    require(head["rounds"] == 8 and head["repeats"] == 6 and len(rows) == 32, "editor coverage")
    for i, row in enumerate(rows):
        run, arm = divmod(i, 4)
        require(row["round"] == run+1 and row["arm"] == interactive.ARMS[(run+arm) % 4], "rotation")
        require(row["replies"] == 259 and type(row["cancelled"]) is bool and row["startup_us"] > 0,
                "missing reply")
        require(len(row["samples_us"]) == 6 and all(0 < a < b <= c for a, b, c in row["samples_us"]),
                "burst timing")
    lines = ["| Scheduler and frame | Startup ms | Foreground ms | Whole burst ms | Cancellations |",
             "| --- | ---: | ---: | ---: | ---: |"]
    medians = {}
    for arm in interactive.ARMS:
        runs = [row for row in rows if row["arm"] == arm]
        startup = pair([r["startup_us"] for r in runs], 1000)
        front = pair([b-a for r in runs for a, b, _ in r["samples_us"]], 1000)
        drain = pair([c for r in runs for _, _, c in r["samples_us"]], 1000)
        lines.append(f"| {arm} | {startup} | {front} | {drain} | {sum(r['cancelled'] for r in runs)}/8 |")
        medians[arm] = ([median(b-a for a, b, _ in r["samples_us"]) for r in runs],
                        [median(c for _, _, c in r["samples_us"]) for r in runs])
    lines.extend(["", "| Change | Faster foreground rounds | Faster whole rounds |",
                  "| --- | ---: | ---: |"])
    for before, after in (("fifo-full", "fair-compact"), ("fifo-full", "fair-full"),
                          ("fifo-compact", "fair-compact"), ("fair-full", "fair-compact"),
                          ("fifo-full", "fifo-compact")):
        a, b = medians[before], medians[after]
        lines.append(f"| {before} → {after} | {wins(a[0], b[0])}/8 | {wins(a[1], b[1])}/8 |")
    for name in ("dense", "small"):
        sizes = head["frame_bytes"][name]
        require(0 < sizes["compact"] < sizes["full"], "unexpected frame sizes")
        lines.extend(["", f"The {name} worker reply shrank from {sizes['full']:,} to {sizes['compact']:,} bytes."])
    return lines


def main(args):
    review = Review.load()
    for title, lines in (
        ("review", reviews(args.folder, review, args.replay)),
        ("cost", checkpoints(args.folder, review)),
        ("interactive", editor(args.folder, review)),
    ):
        result = "\n".join(lines)
        if args.check:
            require((HERE / "README.md").read_text().count(result) == 1, f"update {title} table")
        print(result + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=HERE)
    p.add_argument("--check", action="store_true", help="also compare the published tables")
    p.add_argument("--replay", action="store_true", help="reconstruct all 15 baseline reports and 10 packets")
    main(p.parse_args())
