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

    def witness(self, word):
        b = self.branch
        if not digits(word, b["inputs"]):
            return None
        if "".join(str(dot(eq, word)) for eq in b["equations"]) != b["rhs"]:
            return None
        projected = evaluate(b["project"], b["offset"], word)
        return projected, evaluate(b["observe"], b["bias"], projected)

    def factor(self, i: int, weights: str) -> bool:
        """A linear combination includes its affine constant, even without a witness."""
        b = self.branch
        if not digits(weights, len(b["rhs"])):
            return False
        mask = combine(weights, b["equations"])
        bit = dot(weights, b["rhs"])
        if self.stage == "projection":
            return mask == b["project"][i] and bit ^ int(b["offset"][i]) == int(self.value[i])
        row = b["observe"][i]
        bias = dot(row, b["offset"]) ^ int(b["bias"][i])
        return mask == combine(row, b["project"]) and bit ^ bias == int(self.answer[i])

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
        if empty:
            return [combine(mix[0], equations) == "0" * b["inputs"] and dot(mix[0], rhs) == 1]
        result = self.witness(word)
        witness = result is not None and result[1] == self.answer and (not raw or result[0] == self.value)
        return [witness, *(self.factor(i, w) for i, w in enumerate(mix))]

    def conflict(self, word) -> str | None:
        """A failed search is inconclusive. Check any concrete conflicting assignment."""
        result = self.witness(word)
        if result is None:
            return None
        projected, observed = result
        if observed != self.answer:
            return (f"Feasible input {word} yields {observed}. The goal requires {self.answer}. "
                    "Inspect the equations and observation before continuing.")
        if self.stage == "projection" and projected != self.value:
            return (f"Feasible input {word} projects to {projected}. The certificate declares gives "
                    f"{self.value}. Check the projection or prove just the observation with observes.")
        return None

    def generate(self):
        # Only the explicit generation path loads or calls the optional solver.
        from repair.producer import NoCertificate, solve
        request = deepcopy(self.branch)
        target = self.answer
        if self.stage == "projection":
            target = self.value
            n = len(target)
            request.update(observe=["0"*i + "1" + "0"*(n-i-1) for i in range(n)], bias="0"*n)
        try:
            result = solve(request, target)
        except NoCertificate as exc:
            raise ValueError(self.conflict(exc.word) or "No certificate found.") from None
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
    items = list(entries(src, goal))
    return (any(p.stage != "contradiction" for _, p, _ in items)
            and all(rows and all(existing(p, rows)) for _, p, rows in items))


def where(src, name, reason):
    cert = next((c for c in src.data["model"]["certificates"] if c["for"] == name), None)
    if cert:
        tokens = src.records[cert["span"]["line"]]["tokens"]
        span = tokens[7 if cert["stage"] != "contradiction" else 6]["span"]
    else:
        span = next(r["tokens"][1]["span"] for r in src.rows if r["tokens"][0]["text"] == "branch"
                    and r["tokens"][1]["text"] == name)
    return f"{name} at {span['line']}:{span['column']}  {reason}"


def extend_agreement(src, additions, facts, used, edits):
    """Supply an explicit suffix only when the existing arguments are already matched."""
    root = src.proofs[-1]
    if root["tokens"][4]["text"] == "over":
        edits.append(src.insert(src.proofs[0], additions))
        return []
    app = src.data["applications"][-1]
    slots = app["premises"]
    n = len(app["arguments"])
    if (app["rule"] != "agree" or app["span"] != root["span"] or n > len(slots)
            or any(p["state"] != "matched" for p in slots[:n])
            or any(p["state"] != "missing" for p in slots[n:])
            or [p["slot"] for p in slots[n:]] != list(facts)):
        raise ValueError("Match the earlier arguments of agree before extending the proof.")
    labels, claims = [], []
    for key, rule in facts.values():
        label = fresh(used, "aligned" if rule == "factor" else "empty")
        labels.append(label)
        claims.append(f"claim {label} using {rule}({key});")
    if len(src.proofs) == 1:
        edits.append(src.insert(root, additions + claims))
    else:
        edits.extend([src.insert(src.proofs[0], additions), src.insert(root, claims)])
    edits.append(src.append_arguments(root, labels))
    args = ", ".join([*app["arguments"], *labels])
    return [*claims, f"compose {app['label']} using agree({args});"]


def preserves(before: Source, after: Source) -> bool:
    """Keep old certificate headers, proof steps and arguments even when a suffix is added."""
    def headers(src):
        return {c["name"]: src.lines[c["span"]["line"] - 1] for c in src.data["model"]["certificates"]}

    previous, current = headers(before), headers(after)
    if not previous.items() <= current.items():
        return False
    if before.fixed() == after.fixed():
        return True
    # Compare the rest byte for byte, including the original explicit proof prefix.
    suffix = after.proofs[len(before.proofs) - 1:]
    if len(suffix) < 2 or before.fixed(omit_steps=before.proofs[-1:]) != after.fixed(omit_steps=suffix):
        return False
    old, new = (s.data["applications"][-1] for s in (before, after))
    args = old["arguments"]
    if (old["rule"] != "agree" or new["rule"] != "agree" or old["label"] != new["label"]
            or new["arguments"][:len(args)] != args):
        return False
    added = new["arguments"][len(args):]
    if len(added) != len(suffix) - 1:
        return False
    keys = set(current) - set(previous)
    for claim, label in zip(suffix[:-1], added, strict=True):
        tokens = [t["text"] for t in claim["tokens"]]
        if (tokens[:3] != ["claim", label, "using"] or tokens[3] not in {"factor", "contradiction"}
                or tokens[5] not in keys):
            return False
        keys.remove(tokens[5])
    return not keys


def suggest(src: Source, goal: dict, generate: bool, *, carry=None) -> tuple[list[Draft], list[str]]:
    edits, additions, needs, affected, facts = [], [], [], set(), {}
    used = src.names.copy()
    for name, problem, rows in entries(src, goal):
        if problem.stage != "new" and not rows:
            raise ValueError(f"{name} uses inferred evidence. Keep infer or supply an explicit certificate.")
        checks = existing(problem, rows) if rows else []
        if checks and all(checks):
            continue
        if rows and problem.stage != "contradiction":
            conflict = problem.conflict(rows[0]["text"])
            if conflict:
                raise ValueError(where(src, name, conflict))
        if not rows:
            needs.append(f"{name} needs a certificate for agreement or impossibility")
        for token, ok in zip(rows, checks, strict=True):
            if not ok:
                line = token["span"]["line"]
                kind = src.records[line]["tokens"][0]["text"]
                needs.append(f"{name} needs a valid {kind} at line {line}")
        if not generate:
            continue
        try:
            word, mix = carry(name, problem) if carry else problem.generate()
            if carry and not all(problem.checks(word, mix)):
                raise ValueError("assembled evidence failed the current question")
        except ValueError as exc:
            raise ValueError(where(src, name, str(exc))) from None
        affected.add(name)
        if not rows:
            key = fresh(used, "evidence")
            facts[name] = (key, "contradiction" if word is None else "factor")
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
    extension = extend_agreement(src, additions, facts, used, edits) if additions else []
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
    return [Draft("certificate", "\n".join(detail + extension), tuple(edits))], needs
