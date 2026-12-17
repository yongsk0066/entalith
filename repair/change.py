"""Compare two independently bound observation models before replay."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from itertools import zip_longest

from goals import OBSERVATION, canonical
from repair.affine import Problem, dot, entries, existing
from repair.producer import Basis, equations, readings
from replay import digest


def mapping(before, after):
    """Partial occurrence correspondence. Reject a changed multiplicity.

    Index left to right *within* each equal (mask, right side) class.
    A missing unused row need not invalidate unrelated combinations.
    """
    counts = Counter(before)
    indices = defaultdict(deque)
    for i, row in enumerate(after):
        indices[row].append(i)
    same = {r for r in counts if counts[r] == len(indices[r])}
    return [indices[r].popleft() if r in same else None for r in before]


def transform(weights, positions, size):
    out = ["0"] * size
    for bit, pos in zip(weights, positions, strict=True):
        if bit == "1":
            if pos is None:
                return None
            out[pos] = "1"
    return "".join(out)


def contained(basis, constraints):
    return basis.contradiction is not None or all(
        basis.reduce(int(mask, 2), int(rhs))[:2] == (0, 0) for mask, rhs in constraints)


def relation(previous, current):
    """Compare sets on shared input columns and readings on their intersection."""
    if previous["id"] != current["id"] or previous["inputs"] != current["inputs"]:
        return dict(domain="unknown", reading="unknown", positions=[])
    before, after = equations(previous), equations(current)
    a, b, both = Basis(before), Basis(after), Basis(before + after)
    old_in_new, new_in_old = contained(a, after), contained(b, before)
    intersects = both.contradiction is None
    if old_in_new:
        domain = "equal" if new_in_old else "extension"
    elif new_in_old:
        domain = "restriction"
    else:
        domain = "overlap" if intersects else "disjoint"
    reading = "no common input"
    if intersects:
        if len(previous["observe"]) != len(current["observe"]):
            reading = "different widths"
        else:
            same = all(both.reduce(m ^ n, x ^ y)[:2] == (0, 0)
                       for (m, x), (n, y) in zip(readings(previous), readings(current), strict=True))
            reading = "equal" if same else "differs"
    return dict(domain=domain, reading=reading, positions=mapping(before, after),
                previous_empty=a.contradiction is not None, current_empty=b.contradiction is not None)


def changes(a, b):
    if a["inputs"] != b["inputs"]:
        yield dict(field="inputs", before=a["inputs"], after=b["inputs"])
    for field, rows, bits in (("equation", "equations", "rhs"), ("project", "project", "offset"),
                              ("observe", "observe", "bias")):
        def values(branch):
            return zip(branch[rows], branch[bits], strict=True)

        for i, (old, new) in enumerate(zip_longest(values(a), values(b))):
            if old != new:
                yield dict(field=field, row=i, before=old, after=new)


def consumers(src, name):
    """Follow the old or current ordered proof including implicit steps."""
    used = {c["name"] for c in src.data["model"]["certificates"] if c["for"] == name}
    result = []
    for app in src.data["applications"]:
        if (used.intersection(app["arguments"]) or
                (app["rule"] == "infer" and name in app["arguments"]) or
                (app["rule"] == "agree" and any(p["slot"] == name for p in app["premises"]))):
            used.add(app["label"])
            result.append(app["label"])
    return result


def validate(src, goal):
    if (goal.description["format"] != OBSERVATION or src.data["profile"] != "affine"
            or src.data["state"] not in ("assembled", "blocked")
            or canonical(src.data.get("model", {}).get("target")) != canonical(goal.expected)):
        raise ValueError("match both saved models to their independent observation goals first")


def derived(src):
    # Exclude locations and layout. A source-level route is not the checked proof term.
    certs = [{k: v for k, v in c.items() if k != "span"} for c in src.data["model"]["certificates"]]
    steps = [[t["text"] for t in r["tokens"]] for r in src.proofs]
    return certs, steps


def transfer(prior, problem: Problem, positions, retain):
    """Never convert a projection to an observation or the reverse.

    Even a copied witness must satisfy the new equations and observation.
    Determine the usable components before invoking any fallback solver.
    """
    old, rows = prior
    if (not rows or not positions or not all(existing(old, rows))
            or problem.stage not in ("new", old.stage)
            or (problem.stage == "new" and old.stage == "projection")):
        return None
    bits = [r["text"] for r in rows]
    empty = old.stage == "contradiction"
    word = None if empty else bits.pop(0)
    witness = problem.witness(word)
    if witness is not None and witness[1] == problem.answer and (
            problem.stage != "projection" or witness[0] == problem.value):
        kept = word
    else:
        kept = None
    n = 1 if empty else len(problem.value if problem.stage == "projection" else problem.answer)
    mixes = []
    for i in range(n):
        w = None
        if retain == "evidence" and i < len(bits):
            w = transform(bits[i], positions, len(problem.branch["rhs"]))
            if w is not None and not (all(problem.checks(None, [w])) if empty else problem.factor(i, w)):
                w = None
        mixes.append(w)
    failing = next((i for i, (mask, bit) in enumerate(equations(problem.branch))
                    if dot(mask, word) != int(bit)), None) if word is not None else None
    return dict(previous_word=word, retained_word=kept, failed_equation=failing,
                original=bits, transformed=mixes)


def lost_premises(before, after, mixes, samples):
    """Trace a same-branch conflict back through valid earlier observation mixes.

    The solver has evaluated both current samples and transfer has checked
    the old digits. Compare equal linear parts per bit. Both affine offsets
    cancel in a difference. See experiments/maintenance/Dependency.lean.
    """
    left, right = samples
    if (before["id"] != after["id"] or before["inputs"] != after["inputs"]
            or any(s["branch"] != after["id"] for s in samples)
            or len(before["observe"]) != len(after["observe"])):
        return []
    separating = [j for j, row in enumerate(before["equations"])
                  if dot(row, left["input"]) != dot(row, right["input"])]
    losses = []
    for i, (old, new, mix) in enumerate(zip(readings(before), readings(after), mixes, strict=True)):
        if old[0] != new[0] or left["reading"][i] == right["reading"][i]:
            continue
        rows = [j for j in separating if mix[j] == "1"]
        if len(rows) % 2:
            losses.append(dict(bit=i, previous_rows=rows))
    return losses


class Evolution:
    """One request. This object is discarded on selection or invalidation."""

    def __init__(self, old, old_goal, src, goal, retain):
        validate(old, old_goal)
        validate(src, goal)
        before, now = old_goal.description, goal.description
        previous = {p.branch["id"]: (name, p, rows) for name, p, rows in entries(old, before)}
        self.branches = {}
        self._observations = {}
        self.notes = []
        meta = [{"field": k, "before": before[k], "after": now[k]} for k in ("epoch", "answer")
                if before[k] != now[k]]
        order = [b["id"] for b in now["branches"]]
        if list(previous) != order:
            meta.append(dict(field="branch order", before=list(previous), after=order))
        if meta:
            self.notes.append("Changed " + ", ".join(
                f"{c['field']} {c['before']} to {c['after']}" for c in meta) + ". Recheck the root.")
        for name, problem, rows in entries(src, now):
            branch = problem.branch
            key = branch["id"]
            item = dict(id=key, name=name, consumers=consumers(src, name),
                        stage=problem.stage, carry=None, action="rebuild")
            self.branches[name] = item
            if key not in previous:
                item.update(domain="added")
                self.notes.append(f"{name} is a new branch. Supply evidence for it.")
                continue
            prior_name, prior, digits = previous[key]
            item.update(previous_name=prior_name, previous_consumers=consumers(old, prior_name),
                        previous_stage=prior.stage, changed=list(changes(prior.branch, branch)),
                        **relation(prior.branch, branch))
            if item["positions"]:
                positions = item["positions"]
                item["unmatched_before"] = [i for i, j in enumerate(positions) if j is None]
                item["unmatched_after"] = [j for j in range(len(branch["rhs"])) if j not in positions]
            item["carry"] = transfer((prior, digits), problem, item["positions"], retain)
            if item["carry"] and prior.stage == "observation":
                self._observations[key] = (name, prior.branch, branch)
            if rows and all(existing(problem, rows)):
                item["action"] = "keep current"
            self.notes.append(describe(item))
        removed = [dict(id=k, previous_consumers=consumers(old, v[0]))
                   for k, v in previous.items() if k not in order]
        self.report = dict(previous_goal_sha256=old_goal.identity,
                           previous_source_sha256=digest(old.text.encode()), retain=retain,
                           question_changed=before != now, route_changed=derived(old) != derived(src),
                           header=meta, branches=list(self.branches.values()), removed=removed,
                           root=src.data["root"], decision="fresh replay required")

    def trace_conflict(self, evidence):
        """Annotate only the advisory report. Leave the evidence packet input alone."""
        if evidence["kind"] != "conflict":
            return []
        samples = evidence["samples"]
        prior = self._observations.get(samples[0]["branch"])
        if prior is None:
            return []
        name, before, after = prior
        item = self.branches[name]
        losses = lost_premises(before, after, item["carry"]["original"], samples)
        if not losses:
            return []
        item["lost_premises"] = losses
        details = ", ".join(f"bit {x['bit']} used prior rows {x['previous_rows']}" for x in losses)
        return [f"{name} · {details}. The pair distinguishes each listed row. "
                "No XOR of current rows can reproduce it on the same input columns."]

    def recover(self, name, problem):
        item = self.branches[name]
        carry = item["carry"]
        if not carry:
            return problem.generate()
        word = carry["retained_word"]
        mix = carry["transformed"]
        if None not in mix and (word is not None or item["previous_stage"] == "contradiction"):
            item["action"] = "carry"
            return word, mix
        generated, fallback = problem.generate()
        if generated is None or item["previous_stage"] == "contradiction":
            return generated, fallback
        item["action"] = "fill gaps"
        return word or generated, [a or b for a, b in zip(mix, fallback, strict=True)]


def describe(item):
    detail = [f"{item['name']} · inputs {item['domain']} · reading on common inputs {item['reading']}"]
    if item["changed"]:
        change = item["changed"][0]
        row = f" row {change['row']}" if "row" in change else ""
        def show(value):
            return " ".join(value) if isinstance(value, tuple) else "absent" if value is None else str(value)

        detail.append(f"first change at {change['field']}{row} ({show(change['before'])} to {show(change['after'])})")
        if item.get("unmatched_before") or item.get("unmatched_after"):
            detail.append(f"unmatched equations, prior {item['unmatched_before']}, current {item['unmatched_after']}")
    path = item["previous_consumers"]
    if path:
        detail.append("prior use " + " → ".join(path))
    if carry := item["carry"]:
        if carry["previous_word"] is not None:
            if carry["failed_equation"] is not None:
                detail.append(f"previous witness fails equation row {carry['failed_equation']}")
            else:
                detail.append("witness still fits" if carry["retained_word"] else "replace the witness")
        mixes = carry["transformed"]
        detail.append(f"{sum(m is not None for m in mixes)}/{len(mixes)} combinations available")
    else:
        detail.append("no eligible prior evidence")
    return ". ".join(x[0].upper() + x[1:] if i else x for i, x in enumerate(detail)) + "."
