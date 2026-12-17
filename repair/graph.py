"""Read-only projection of Lean Assembly and its source index for one analysis.

The elaborator supplies premise order and matches by Expr equality. Names here
locate occurrences. No graph operation supplies a proof or decides type equality.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from goals import canonical
from replay import POLICY, digest


@dataclass(frozen=True, slots=True)
class Step:
    application: dict
    # Step ordinals are local to this assembly. None is a missing premise.
    inputs: tuple[int | None, ...]
    facts: tuple[str, ...]

    def describe(self):
        app = self.application
        slots = [dict(index=i, slot=s["slot"], argument=s["argument"], required=s["required"],
                      span=s["span"], state=s["state"], provider=p)
                 for i, (s, p) in enumerate(zip(app["premises"], self.inputs, strict=True))]
        return dict(label=app["label"], span=app["span"], state=app["state"], rule=app["rule"],
                    theorem=app["theorem"], result=app["result"], generated=app["generated"],
                    arguments=app["arguments"], premises=slots, conditions=app["conditions"],
                    facts=list(self.facts))

    def strict(self):
        """The common fields that the clean verifier's derivation reconstructs."""
        app = self.application
        return dict((k, app[k]) for k in ("span", "label", "generated", "rule", "theorem",
                                         "arguments", "result")) | {
            "premises": [dict(slot=s["slot"], argument=s["argument"], type=s["required"])
                         for s in app["premises"]]}


def occurrences(index):
    """Retain failed lookups, repeated arguments and ordered import occurrences."""
    links = []
    by_line = defaultdict(dict)
    for r in index["references"]:
        link = dict(r)
        if r["role"] in ("provider", "export"):
            link["resolution"] = "project"
            by_line[r["span"]["line"]][r["role"]] = r["name"]
        else:
            link["resolution"] = "local" if r["definition"] is not None else "unresolved"
        links.append(link)
    return tuple(links), tuple(dict(line=n, **pair) for n, pair in by_line.items() if "provider" in pair)


@dataclass(frozen=True, slots=True)
class Graph:
    state: str
    steps: tuple[Step, ...]
    certificates: tuple[dict, ...]
    references: tuple[dict, ...]
    imports: tuple[dict, ...]
    locations: dict
    source: str

    @classmethod
    def build(cls, text, view):
        if view.get("approved") is not False:
            raise ValueError("analysis cannot carry approval")
        index = view["index"]
        references, imports = occurrences(index)
        certificates = tuple(view.get("model", {}).get("certificates", ()))
        owner = {c["name"]: c["for"] for c in certificates if "for" in c}
        locations = defaultdict(list)
        block = None
        for row in index["records"]:
            tokens = row["tokens"]
            if not tokens:
                continue
            kind = tokens[0]["text"]
            if row["block"] not in ("branch", "certificate"):
                block = tokens[1]["text"] if kind in ("branch", "certificate") and len(tokens) > 1 else None
            elif block is not None and kind in ("equation", "project", "observe", "mix", "witness"):
                locations[block, kind].append(row["span"])
        seen, steps = {}, []
        for app in view["applications"]:
            inputs, facts = [], []
            for i, slot in enumerate(app["premises"]):
                provider = seen.get(slot["argument"])
                if i != slot["index"] or (slot["state"] == "matched" and provider is None):
                    raise ValueError("invalid ordered premise in analysis")
                inputs.append(provider)
                if app["rule"] == "agree":
                    facts.append(slot["slot"])
            for name in app["arguments"]:
                if name in owner:
                    facts.append(owner[name])
                elif app["rule"] == "infer":
                    facts.append(name)
            if app["label"] in seen:
                raise ValueError("duplicate proof occurrence")
            seen[app["label"]] = len(steps)
            steps.append(Step(app, tuple(inputs), tuple(dict.fromkeys(facts))))
        return cls(view["state"], tuple(steps), certificates, references, imports,
                   {k: tuple(v) for k, v in locations.items()}, digest(text.encode("ascii")))

    def consumers(self, fact):
        affected = set()
        for i, node in enumerate(self.steps):
            if fact in node.facts or any(j in affected for j in node.inputs):
                affected.add(i)
                yield node.application["label"]

    def at(self, name, kind, index):
        spans = self.locations.get((name, kind), ())
        return spans[index] if 0 <= index < len(spans) else None

    def gaps(self):
        for step in self.steps:
            for slot in step.application["premises"]:
                if slot["state"] != "matched":
                    yield step.application, slot

    def written(self, records):
        """Include references beyond a blocked prefix for source editing only."""
        references = defaultdict(list)
        for site in self.references:
            if site["role"] == "proof" and site["index"] is not None:
                references[site["span"]["line"]].append(site["name"])
        for row in records:
            yield row["tokens"][1]["text"], row, references[row["span"]["line"]]

    def describe(self, goal, review):
        return dict(format="entalith.obligations/1", approved=False, state=self.state,
                    source_sha256=self.source, goal_sha256=goal.identity,
                    review_sha256=review, policy=POLICY,
                    steps=[s.describe() for s in self.steps], imports=list(self.imports),
                    references=list(self.references), certificates=list(self.certificates),
                    occurrences=[dict(name=k, kind=f, spans=list(v)) for (k, f), v in self.locations.items()])

    def compare(self, report, goal, review):
        """Cross-check an independently obtained report. Never use this result to accept a packet."""
        if (report.get("goal_sha256") != goal.identity or report.get("source_sha256") != self.source
                or report.get("review_sha256") != review or report.get("policy") != POLICY):
            raise ValueError("different obligation inputs")
        strict = report.get("derivation", [])
        nodes = [step.strict() for step in self.steps if step.application["state"] == "assembled"]
        fields = ("span", "label", "generated", "rule", "theorem", "arguments", "result", "premises")
        visible = [{k: s.get(k) for k in fields} for s in strict]
        if canonical(nodes) != canonical(visible):
            raise ValueError("ordered obligations differ from replay")
        if report.get("approved") and (self.state != "assembled" or not nodes or
                                       report.get("checked") != [n["result"] for n in nodes]):
            raise ValueError("incomplete obligations for replay")
        return len(nodes)
