"""Build a small set of complete alternatives from type matches computed by Lean."""
from __future__ import annotations

import re

from repair.surface import Draft, Edit, Source, fresh


def call(rule: str, args: list[str]) -> str:
    return rule + ("(" + ", ".join(args) + ")" if args else "")


def replace_call(src, row, node, rule, args):
    """Preserve formatting around individual matched arguments on the original route."""
    tokens = row["tokens"]
    old = node["arguments"]
    if rule != node["rule"] or len(args) < len(old):
        start = src.offset(tokens[3]["span"])
        end = src.offset(tokens[-1]["span"])
        return [Edit(start, src.text[start:end].rstrip(), call(rule, args))]
    edits = [src.token(tokens[5 + 2*i], arg)
             for i, arg in enumerate(args[:len(old)]) if arg != old[i]]
    if len(old) < len(args):
        if old:
            last = tokens[-3]
            suffix = ", " + ", ".join(args[len(old):])
        else:
            last = tokens[3]
            suffix = call("", args)
        edits.append(Edit(src.offset(last["span"]) + len(last["text"]), "", suffix))
    return edits


def route(src: Source, node: dict, choice: dict, choices: dict) -> Draft | None:
    row = src.records[node["span"]["line"]]
    original = choice["rule"] == node["rule"]
    if original and node["state"] == "assembled":
        return None
    used = src.names.copy()
    providers, introduced, args = {}, {}, []
    substitutions, replaced = [], []
    for index, slot in enumerate(choice["premises"]):
        prior = slot["candidates"]
        if prior:
            supplied = node["arguments"][index] if original and index < len(node["arguments"]) else None
            args.append(supplied if supplied in prior else prior[0])
            continue
        # Prefer a single bridge reusing earlier evidence to a closed fact.
        # Do not recursively search or substitute a theorem for the entire claim.
        available = [choices[r] for r in slot["providers"]
                     if all(p["candidates"] for p in choices[r]["premises"])]
        if not available:
            return None
        provider = max(available, key=lambda opt: len(opt["premises"]))
        rule = provider["rule"]
        # A wrong leaf with exactly one use can keep its declaration,
        # incidental whitespace and reference. Never retarget a shared proof.
        if original and not provider["premises"] and index < len(node["arguments"]):
            old = node["arguments"][index]
            refs = [r for r in src.data["index"]["references"] if r["name"] == old]
            if len(refs) == 1 and refs[0]["definition"]:
                tokens = src.records[refs[0]["definition"]["line"]]["tokens"]
                if tokens[0]["text"] == "claim":
                    substitutions.append(src.token(tokens[3], rule))
                    replaced.append(f"claim {old} using {rule};")
                    providers[rule] = old
                    args.append(old)
                    continue
        if rule not in providers:
            inputs = [p["candidates"][0] for p in provider["premises"]]
            stem = slot["slot"] if re.fullmatch("[A-Za-z][A-Za-z0-9_]*", slot["slot"]) else rule
            name = providers[rule] = fresh(used, stem)
            introduced[name] = (rule, inputs)
        args.append(providers[rule])

    # The parser requires one connected derivation. Walk backwards from
    # conclude, preserving evidence shared with any other surviving step.
    graph = {}
    for r in src.proofs:
        tokens = r["tokens"]
        graph[tokens[1]["text"]] = (r, [t["text"] for t in tokens[5:-2:2]])
    needed = {src.rows[-1]["tokens"][1]["text"]}
    edits, retired = substitutions, []
    for name, (record, old) in reversed(graph.items()):
        if name == node["label"]:
            needed.update(args)
            for _, inputs in introduced.values():
                needed.update(inputs)
        elif name in needed:
            needed.update(old)
        else:
            retired.append(name)
            edits.append(src.drop(record["span"]["line"]))

    lines = []
    for name, (rule, inputs) in introduced.items():
        form = "compose" if inputs else "claim"
        lines.append(f"{form} {name} using {call(rule, inputs)};")
    if lines:
        edits.append(src.insert(row, lines))
    rule = choice["rule"]
    edits.extend(replace_call(src, row, node, rule, args))
    if not edits:
        return None
    detail = [*replaced, *lines, f"compose {node['label']} using {call(rule, args)};"]
    if retired:
        detail.append("Retire unused steps · " + ", ".join(reversed(retired)))
    return Draft(rule, "\n".join(detail), tuple(edits))


def alternatives(src: Source) -> list[Draft]:
    data = src.data
    focus = data.get("focus")
    if not focus:
        return []
    node = data["applications"][-1]
    if node["label"] != focus["label"] or not node["premises"]:
        return []
    choices = {r["rule"]: r for r in focus["choices"]}
    ordered = sorted(choices.values(), key=lambda c: c["rule"] != node["rule"])
    return [d for c in ordered if c["sameResult"] and c["premises"]
            if (d := route(src, node, c, choices)) is not None]
