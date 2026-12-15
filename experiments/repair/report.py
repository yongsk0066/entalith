"""Validate matched client observations and recompute proof-edit counts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "tools")]
from run import ARMS, digest, preserved, require
from tasks import changes, replacement, tasks, work
from goals import Goal, canonical
from replay import Review


def collect(paths):
    clients, common = {}, None
    for path in paths:
        data = json.loads(path.read_bytes())
        name = data.pop("client")
        clients[name] = {k: data.pop(k) for k in ("version", "architecture", "system", "python")}
        if common is not None:
            require(canonical(data) == canonical(common), "client results differ")
        common = data
    require(sorted(clients) == ["neovim", "vscode"], "supply both clients")
    return dict(clients=clients, **common)


def key(t, sha):
    # Equivalent task names can share an alternative, even after an undo.
    return t.initial, t.goal, t.image, sha


def valid(sha):
    return isinstance(sha, str) and re.fullmatch("[a-f0-9]{64}", sha)


def replay_edit(task, row):
    """Reconstruct the selected source without running an editor or the planner."""
    lines = task.initial.splitlines(True)
    for i, j, text in reversed(row["changes"]):
        require(type(i) is type(j) is int and 0 <= i <= j <= len(lines) and isinstance(text, str),
                "invalid edit")
        lines[i:j] = [text]
    final = "".join(lines)
    require(changes(task.initial, final) == row["changes"] and digest(final.encode()) == row["source"]
            and work(task.initial, final) == row["assisted_lines"] > 0 and not row["manual_lines"],
            "assisted work differs")
    preserved(task, final, row["selected"])


def table(data):
    review = Review.load()
    require(data["review"] == review.identity, "different review")
    require(sorted(data["clients"]) == ["neovim", "vscode"], "missing client")
    cases = {t.name: t for t in tasks()}
    starts, trials, extra = data["starts"], data["trials"], data["extra"]
    require(set(starts) == cases.keys(), "missing starting decisions")
    require(set(trials) == {name + "-" + arm for name in cases for arm in ARMS}, "unmatched arms")
    require(not set(extra).intersection(trials), "duplicate trial")
    audited, offered = set(), set()
    checks = [(0, "Manual"), (1, "Editor"), (2, "Editor with generation")]
    rows = ["| Arm | Proposals | Incorrect | Stale refusals | Assisted tasks | Direct lines · reader | "
            "Direct lines · affine | Assisted lines | Unresolved |", "| --- |" + " ---: |" * 8]
    for t in cases.values():
        start = starts[t.name]
        goal = Goal.from_file(t.goal) if t.goal else Goal.select(review, "reader17")
        require(start["status"] == t.starts and start["source"] == digest(t.initial.encode())
                and start["goal"] == goal.identity and start["reason"], f"initial {t.name}")
    changed, expected = replacement(cases["behavior"])
    require(data["new_claim"] == dict(status="ACCEPTED", source=digest(changed.encode()),
            goal=Goal.from_file(expected).identity, audit="AUDITED", original_goal="REJECTED")
            and data["new_claim"]["goal"] != starts["behavior"]["goal"],
            "missing separate positive control")
    for name, row in {**trials, **extra}.items():
        t = cases[row["task"]]
        start = starts[t.name]
        require(valid(row["source"]), "invalid final source")
        if row["selected"]:
            require(t.manual and row["selected"] in {"join", "exclude", "certificate"}, name)
            replay_edit(t, row)
        else:
            require("changes" not in row, name)
        if t.manual:
            require(row["verdict"] == "ACCEPTED" and row["audit"] == "AUDITED"
                    and valid(row["bundle"]) and type(row["steps"]) is int and row["steps"] > 0, name)
            audited.add(key(t, row["source"]))
        else:
            require(row["verdict"] == "REJECTED" and row["source"] == start["source"]
                    and not row["selected"] and "bundle" not in row and "audit" not in row, name)
        if name in extra:
            require(row["expected"] == start["goal"]
                    and row["attempts"][-1][row["selected"]] == row["source"], name)
    for n, label in checks:
        counts = [0] * 8
        for t in cases.values():
            name = t.name + "-" + ARMS[n]
            row = trials[name]
            require(row["arm"] == ARMS[n] and row["task"] == t.name, name)
            retry = int(t.name == "undo")
            approaches = row["attempts"]
            require(len(approaches) == (1 + retry if n else 0), name)
            require(row["stale_refusals"] == (retry if n else 0), name)
            require(row["discarded_lines"] == (2 if retry and not n else 0), name)
            require(all(type(row[k]) is int and row[k] >= 0 for k in
                        ("manual_lines", "assisted_lines", "stale_refusals", "discarded_lines")), name)
            if n:
                require(row["expected"] == starts[t.name]["goal"], name)
                if retry:
                    require(approaches[0] == approaches[1], "changed proposals after undo")
            for attempt in approaches:
                require(set(attempt) <= {"join", "exclude", "certificate"}, name)
                require(all(valid(sha) for sha in attempt.values()), name)
                offered.update(key(t, sha) for sha in attempt.values())
                counts[0] += len(attempt)
                counts[1] += sum(key(t, sha) not in audited for sha in attempt.values())
            if row["selected"]:
                require(n and row["selected"] == t.route and approaches[-1][t.route] == row["source"]
                        and row["assisted_lines"] > 0 and not row["manual_lines"], name)
                counts[3] += 1
            else:
                target = t.manual or t.initial
                require(row["source"] == digest(target.encode()) and not row["assisted_lines"]
                        and row["manual_lines"] == work(t.initial, target), name)
                if n:
                    require(row["reason"] and not approaches[-1], name)
            counts[2] += row["stale_refusals"]
            counts[4 if t.goal is None else 5] += row["manual_lines"]
            counts[6] += row["assisted_lines"]
            counts[7] += int(row["verdict"] != "ACCEPTED")
        rows.append("| " + label + " | " + " | ".join(map(str, counts)) + " |")
    require(offered <= audited, "unverified alternative")
    require(all(key(cases[x["task"]], x["source"]) in offered for x in extra.values()), "unrequested probe")
    return "\n".join(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--clients", type=Path, nargs=2, metavar=("NEOVIM", "VSCODE"))
    p.add_argument("--record", type=Path, help="write a new combined recording")
    p.add_argument("--check", action="store_true")
    p.add_argument("--compare", type=Path, help="compare a single fresh client run")
    args = p.parse_args()
    data = collect(args.clients) if args.clients else json.loads((HERE / "results.json").read_bytes())
    text = table(data)
    if args.compare:
        current = json.loads(args.compare.read_bytes())
        for part in ("review", "trials", "extra", "starts", "new_claim"):
            require(canonical(current[part]) == canonical(data[part]), f"fresh {part} differs")
    if args.record:
        with args.record.open("x") as new:
            json.dump(data, new, indent=2, sort_keys=True)
            new.write("\n")
    if args.check:
        require((HERE / "README.md").read_text(encoding="utf-8").count(text) == 1, "repair counts differ")
    print(text)


if __name__ == "__main__":
    main()
