"""Run the frozen edits in one real client, then verify and audit the saved files."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
from zlib import crc32

from tasks import ROOT, changes, replacement, tasks, work
from client import Editor
from reference import cli


ARMS = ("manual", "editor", "generate")


def digest(data):
    return sha256(data).hexdigest()


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def write(path, text):
    with path.open("xb") as out:
        out.write(text.encode("ascii"))


def preserved(task, text, route):
    """Fixture-specific check independent of the repair planner and its source index."""
    if route in ("join", "exclude"):
        def fixed(s):
            return [line for line in s.splitlines(True) if not line.startswith(("claim ", "compose "))]
        require(fixed(task.initial) == fixed(text), "header, comment or conclusion changed")
        require("compose answer using " + route + "(" in text, "wrong reader route")
        if route == "exclude":
            require("using lift(seen, real);" in text and "using noRival;" in text, "lost the witness")
        else:
            require("using right;" in text, "no current right branch")
    elif task.name == "checksum":
        a = task.initial.splitlines(True)
        b = text.splitlines(True)
        require(a[:50] == b[:50] and a[51:] == b[51:], "checksum context changed")
        word = re.fullmatch(r"  witness ([01]{16});\n", b[50])[1]
        payload = bytes(int(word[i:i+8][::-1], 2) for i in (0, 8))
        require(crc32(b"B" + payload) & 0x9159 == 0x8019, "wrong independent checksum")
    elif task.name == "family":
        rest = re.sub(r"certificate \w+ for boardB at 42 observes 1 \{\n  witness [01]{3};\n  mix 1;\n}\n",
                      "", text, count=1)
        require(rest == task.initial, "existing family changed")
    else:
        require((task.manual or task.initial) == text, "unexpected edit")


def selection(folder, task):
    result = {"expect": "reader17"}
    if task.goal:
        goal = folder / (task.name + ".json")
        if not goal.exists():
            goal.write_bytes(task.goal)
        require(goal.read_bytes() == task.goal, "independent goal changed")
        result["expect"] = str(goal)
    if task.image:
        image = folder / (task.name + ".wasm")
        if not image.exists():
            image.write_bytes(task.image)
        require(image.read_bytes() == task.image, "artifact changed")
        result["artifact"] = str(image)
    return result


def propose(editor, task, generate):
    args = selection(editor.cases, task)
    attempt = editor.result(editor.request_edit("preview", selection=dict(args, generate=generate)))
    require("result" in attempt, attempt)
    result = attempt["result"]
    report = result["report"]
    require(report["approved"] is False and report["source_sha256"] == digest(task.initial.encode())
            and report["generate"] is generate and report["policy"] == "strict-constructive"
            and report["review_sha256"] == digest((ROOT / "review/inputs.toml").read_bytes()), "preview changed")
    return result["offer"], report


def apply(editor, offer, option):
    return editor.result(editor.request_edit("apply", offer=offer, proposal=option["id"]))


def trial(editor, task, arm, name, alternate=None):
    source = editor.cases / (name + ".ent")
    write(source, task.initial)
    selection(editor.cases, task)
    editor.call("open", name=name)
    require(editor.call("text") == task.initial, "different starting file")
    editor.call("symbols")
    row = dict(task=task.name, arm=arm, attempts=[], stale_refusals=0, discarded_lines=0,
               manual_lines=0, assisted_lines=0, selected=None)
    policy = arm != "manual"
    choice = task.route if alternate is None else alternate
    undo = task.name == "undo" and alternate is None
    for i in range(2 if undo else 1):
        option = None
        if policy:
            offer, report = propose(editor, task, arm == "generate")
            options = report["proposals"]
            row["expected"] = report["goal_sha256"]
            row["attempts"].append({p["route"]: p["proposed_sha256"] for p in options})
            require(len(options) == len(row["attempts"][-1]), "duplicate route")
            require(all(p["detail"] and p["diff"] for p in options), "missing preview")
            option = next((p for p in options if p["route"] == choice), None)
            if not options:
                require(report["notes"], "unexplained abstention")
                row["reason"] = report["notes"][0]
        if undo and not i:
            revision = editor.call("change", text=task.initial + "-- transient\n")
            require(editor.call("undo") > revision and editor.call("text") == task.initial, "undo failed")
            if policy:
                require(option, "missing stale control")
                rejected = apply(editor, offer, option)
                require("error" in rejected and "expired" in rejected["error"].lower(), rejected)
                row["stale_refusals"] += 1
            else:
                row["discarded_lines"] += work(task.initial, task.manual)
            require(editor.call("text") == task.initial, "old edit applied")
            editor.call("save")
            editor.call("symbols")
            continue
        if option:
            result = apply(editor, offer, option)
            require(result.get("result") == option["proposed_sha256"], result)
            row["selected"] = choice
        elif task.manual:
            require(alternate is None, "alternative not reproducible")
            editor.call("change", text=task.manual)
            require(editor.call("text") == task.manual, "manual reference differs")
    text = editor.call("text")
    preserved(task, text, choice)
    if option:
        row["changes"] = changes(task.initial, text)
    require(source.read_bytes() == task.initial.encode(), "unrequested disk write")
    if task.manual:
        row["assisted_lines" if option else "manual_lines"] = work(task.initial, text)
        require(editor.call("save"), "save failed")
    require(source.read_bytes() == text.encode(), "save changed the document")
    require(editor.call("close"), "document remained open")
    selection(editor.cases, task)
    row["source"] = digest(source.read_bytes())
    print(name, row["selected"] or ("manual" if task.manual else "stop"), row["source"][:12], flush=True)
    return row


def exercise(editor):
    results, extra, seen, alternatives = {}, {}, set(), {}
    for task in tasks():
        for arm in ARMS:
            name = task.name + "-" + arm
            row = results[name] = trial(editor, task, arm, name)
            key = (task.initial, task.goal, task.image)
            seen.add((key, row["source"]))
            for attempt in row["attempts"]:
                for route, sha in attempt.items():
                    alternatives[(key, sha)] = task, arm, route
    for key, (task, arm, route) in alternatives.items():
        if key in seen:
            continue
        name = task.name + "-also-" + route
        row = extra[name] = trial(editor, task, arm, name, route)
        require(row["source"] == key[1], "alternative changed since preview")
    require(not list(editor.home.rglob("*.vproof")), "repair produced a packet")
    return results, extra


def verify(folder, results, extra):
    cases = folder / "cases"
    known = {t.name: t for t in tasks()}
    starts = {}
    for task in known.values():
        before = folder / ("start-" + task.name + ".ent")
        write(before, task.initial)
        first = cli("verify", before, **selection(cases, task))
        require(first["status"] == task.starts and not first["approved"], first.get("reason"))
        starts[task.name] = dict(status=first["status"], goal=first["goal_sha256"],
                                 source=first["source_sha256"], reason=first["reason"])
        print(task.name, first["status"], first["reason"], flush=True)
    for name, row in {**results, **extra}.items():
        task = known[row["task"]]
        file = cases / (name + ".ent")
        require(digest(file.read_bytes()) == row["source"], name)
        args = selection(cases, task)
        packet = folder / (name + ".vproof")
        final = cli("verify", file, **args, bundle=packet)
        goal = starts[task.name]["goal"]
        require(final["goal_sha256"] == goal == row.get("expected", goal) and
                final["source_sha256"] == row["source"] and final["policy"] == "strict-constructive"
                and final["approved"] == bool(task.manual), name)
        row["verdict"] = final["status"]
        if task.manual:
            audited = cli("audit", file, **args, bundle=packet)
            require(audited["status"] == "AUDITED" and audited["approved"], name)
            for k in ("source_sha256", "goal_sha256", "inputs_sha256", "statement", "policy",
                      "dependencies", "checked", "axioms", "bundle_sha256", "review_sha256"):
                require(audited[k] == final[k], (name, k))
            row.update(audit=audited["status"], steps=len(final["checked"]), bundle=final["bundle_sha256"])
        else:
            require(not packet.exists() and row["source"] == starts[task.name]["source"], name)
        print(name, final["status"], row.get("audit", ""), flush=True)
    task = known["behavior"]
    source, expected = replacement(task)
    after = folder / "another.ent"
    goal = folder / "another.json"
    write(after, source)
    goal.write_bytes(expected)
    packet = folder / "another.vproof"
    check = cli("verify", after, goal, artifact=cases / "behavior.wasm", bundle=packet)
    require(check["approved"] and check["goal_sha256"] != starts[task.name]["goal"], "retargeted")
    audited = cli("audit", after, goal, artifact=cases / "behavior.wasm", bundle=packet)
    refused = cli("audit", after, **selection(cases, task), bundle=packet)
    require(audited["approved"] and audited["bundle_sha256"] == check["bundle_sha256"]
            and refused["reason"] == "bundled goal differs from the independent goal"
            and not refused["approved"], "packet crossed claims")
    return starts, dict(goal=check["goal_sha256"], source=check["source_sha256"], status=check["status"],
                        audit=audited["status"], original_goal=refused["status"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("client", choices=("neovim", "vscode"))
    p.add_argument("work", type=Path)
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--edits-only", action="store_true", help="development smoke test without replay")
    args = p.parse_args()
    folder = args.work.resolve()
    editor = Editor(args.client, folder, args.prepared.resolve())
    try:
        results, extra = exercise(editor)
    finally:
        editor.stop()
    data = dict(client=args.client, version=editor.version, system=platform.system(),
                architecture=platform.machine(), python=platform.python_version(),
                review=digest((ROOT / "review/inputs.toml").read_bytes()), trials=results, extra=extra)
    (folder / "edits.json").write_text(json.dumps(data, indent=2))
    if not args.edits_only:
        data["starts"], data["new_claim"] = verify(folder, results, extra)
        (folder / "results.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()
