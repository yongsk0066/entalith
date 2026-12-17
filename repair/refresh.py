"""Stage only the observations selected by the caller. Never persist a partial edit."""
from __future__ import annotations

from goals import OBSERVATION
from repair.affine import complete
from repair.change import validate
from repair.surface import Edit, Source, apply
from replay import digest


def intent(model):
    """Changing a projection, branch identity or answer requires separate review."""
    return {**model, "epoch": None, "branches": [
        {k: v for k, v in branch.items() if k not in ("equations", "rhs")}
        for branch in model["branches"]
    ]}


def stage(old: Source, previous, goal) -> str:
    validate(old, previous)
    if old.data["state"] != "assembled" or not complete(old, previous.description):
        raise ValueError("refresh requires an assembled source with complete explicit certificates")
    if goal.description["format"] != OBSERVATION or intent(previous.description) != intent(goal.description):
        raise ValueError("different contract intent, review the new question separately")
    edits = []

    def update(token, value):
        if token["text"] != value:
            edits.append(old.token(token, value))

    # The Lean reader will compare the staged target with the selected question
    # again. Use the reader's actual occurrences, including duplicate rows.
    epoch = str(goal.description["epoch"])
    for record in old.rows:
        tokens = record["tokens"]
        if tokens[0]["text"] in ("contract", "certificate"):
            position = next(i for i, t in enumerate(tokens) if t["text"] == "at" and i >= 4)
            update(tokens[position + 1], epoch)

    for name, after in zip(old.data["model"]["branches"], goal.description["branches"], strict=True):
        equations = list(zip(after["equations"], after["rhs"], strict=True))
        spans = old.graph.locations[name, "equation"]
        for span, (mask, value) in zip(spans, equations, strict=False):
            tokens = old.records[span["line"]]["tokens"]
            update(tokens[1], mask)
            update(tokens[3], value)
        for span in spans[len(equations):]:
            start = old.offset(span)
            fragment = old.text[start:start + span["end_column"] - span["column"]]
            edits.append(Edit(start, fragment, ""))
        extra = equations[len(spans):]
        if extra:
            anchor = old.graph.locations[name, "project"][0]
            edits.append(old.insert(old.records[anchor["line"]],
                                    [f"equation {m} = {v};" for m, v in extra]))
        if len(equations) != len(spans):
            # Fit the syntax before rechecking every digit on the new equations.
            cert, = (c for c in old.graph.certificates if c["for"] == name)
            for span in old.graph.locations[cert["name"], "mix"]:
                token = old.records[span["line"]]["tokens"][1]
                update(token, token["text"][:len(equations)].ljust(len(equations), "0"))
    return apply(old.text, tuple(edits)) if edits else old.text


def provenance(data, staged: Source) -> dict:
    raw, question = data.previous
    return dict(mode="refresh" if data.selection.refresh else "compare",
                previous_source_sha256=digest(raw), previous_question_bytes_sha256=digest(question),
                current_question_bytes_sha256=digest(data.goal),
                model_source_sha256=digest(staged.text.encode("ascii")))


def rebase(saved: str, changed: str) -> Edit:
    """Offer a single replacement against the saved document, never the staged one."""
    prefix = 0
    while prefix < min(len(saved), len(changed)) and saved[prefix] == changed[prefix]:
        prefix += 1
    a, b = len(saved), len(changed)
    while min(a, b) > prefix and saved[a - 1] == changed[b - 1]:
        a -= 1
        b -= 1
    return Edit(prefix, saved[prefix:a], changed[prefix:b])
