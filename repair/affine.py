"""Check candidate digits independently before turning any of them into source edits."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from repair.surface import Draft, Source, fresh


def dot(a: str, b: str) -> int:
    return sum(x == y == "1" for x, y in zip(a, b, strict=True)) % 2


def combine(weights, rows):
    return "".join(str(dot(weights, col)) for col in zip(*rows, strict=True))


def evaluate(rows, bias, word):
    return "".join(str(dot(row, word) ^ int(offset)) for row, offset in zip(rows, bias, strict=True))


def digits(word, width):
    return type(word) is str and len(word) == width and not (set(word) - {"0", "1"})


@dataclass(frozen=True)
class Problem:
    branch: dict
    answer: str
    stage: str
    value: str | None

    def checks(self, word, mix) -> list[bool]:
        """One Boolean per evidence row. Check bits in printed order, without elimination."""
        b = self.branch
        equations, rhs = b["equations"], b["rhs"]
        empty = word is None
        if (self.stage == "contradiction" and not empty) or (empty and self.stage not in ("contradiction", "new")):
            raise ValueError("cannot change the kind of an existing certificate")
        raw = self.stage == "projection"
        count = 1 if empty else len(b["project"]) if raw else len(self.answer)
        if (type(mix) is not list or len(mix) != count or not all(digits(x, len(rhs)) for x in mix)
                or (not empty and not digits(word, b["inputs"]))):
            raise ValueError("malformed certificate candidate")
        rows = [combine(w, equations) for w in mix]
        if empty:
            return [rows == ["0" * b["inputs"]] and dot(mix[0], rhs) == 1]
        projected = evaluate(b["project"], b["offset"], word)
        observed = evaluate(b["observe"], b["bias"], projected)
        witness = ("".join(str(dot(eq, word)) for eq in equations) == rhs and observed == self.answer
                   and (not raw or projected == self.value))
        targets = b["project"] if raw else [combine(row, b["project"]) for row in b["observe"]]
        return [witness, *(a == z for a, z in zip(rows, targets, strict=True))]

    def generate(self):
        # Only the explicit generation path loads or calls the optional solver.
        from repair.producer import solve
        request = deepcopy(self.branch)
        target = self.answer
        if self.stage == "projection":
            target = self.value
            n = len(target)
            request.update(observe=["0"*i + "1" + "0"*(n-i-1) for i in range(n)], bias="0"*n)
        result = solve(request, target)
        if type(result) is not tuple or len(result) != 2 or not all(self.checks(*result)):
            raise ValueError("candidate fails its equations, observation or row combinations")
        return result


def entries(src: Source, goal: dict):
    model = src.data["model"]
    certs = {c["for"]: c for c in model["certificates"]}
    for name, branch in zip(model["branches"], goal["branches"], strict=True):
        cert = certs.get(name)
        stage = cert["stage"] if cert else "new"
        value = None
        rows = []
        if cert:
            number = cert["span"]["line"]
            if stage == "projection":
                value = format(cert["value"], f"0{len(branch['project'])}b")[::-1]
            for r in src.rows:
                if r["span"]["line"] > number:
                    if r["block"] != "certificate":
                        break
                    rows.append(r["tokens"][1])
        yield name, Problem(branch, goal["answer"], stage, value), rows


def existing(problem: Problem, rows: list[dict]) -> list[bool]:
    bits = [token["text"] for token in rows]
    word = None if problem.stage == "contradiction" else bits.pop(0)
    return problem.checks(word, bits)


def complete(src: Source, goal: dict) -> bool:
    return all(rows and all(existing(p, rows)) for _, p, rows in entries(src, goal))


def suggest(src: Source, goal: dict, generate: bool) -> tuple[list[Draft], list[str]]:
    edits, additions, needs, affected = [], [], [], set()
    used = src.names.copy()
    for name, problem, rows in entries(src, goal):
        checks = existing(problem, rows) if rows else []
        if checks and all(checks):
            continue
        if not rows:
            needs.append(f"{name} needs a certificate for agreement or impossibility")
        for token, ok in zip(rows, checks, strict=True):
            if not ok:
                line = token["span"]["line"]
                kind = src.records[line]["tokens"][0]["text"]
                needs.append(f"{name} needs a valid {kind} at line {line}")
        if not generate:
            continue
        word, mix = problem.generate()
        affected.add(name)
        if not rows:
            key = fresh(used, "evidence")
            mode = "impossible" if word is None else "observes " + goal["answer"]
            additions.append(f"certificate {key} for {name} at {goal['epoch']} {mode} {{")
            if word is not None:
                additions.append(f"  witness {word};")
            additions.extend(f"  mix {bits};" for bits in mix)
            additions.append("}")
        else:
            values = mix if word is None else [word, *mix]
            for token, ok, value in zip(rows, checks, values, strict=True):
                if not ok and token["text"] != value:
                    edits.append(src.token(token, value))
    if additions:
        edits.append(src.insert(src.proofs[0], additions))
    if not edits:
        return [], needs
    # Pair each changed declaration with the written step that consumes
    # it. Implicit uses share a single source record in a branch family.
    declarations = {c["name"]: c for c in src.data["model"]["certificates"] if c["for"] in affected}
    detail = [src.lines[c["span"]["line"] - 1].strip() for c in declarations.values()]
    detail.extend(line for line in additions if line.startswith("certificate "))
    for row in src.proofs:
        tokens = row["tokens"]
        if tokens[4]["text"] == "over" or (len(tokens) > 5 and tokens[5]["text"] in declarations):
            detail.append(src.lines[row["span"]["line"] - 1].strip())
    return [Draft("certificate", "\n".join(detail), tuple(edits))], needs
