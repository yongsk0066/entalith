"""Conservative, advisory project impact. Never supplies a proof or permission."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import zip_longest
import re

from evidence import STATUSES
from goals import canonical
from project_files import Project, Selection, identifier, sequence
import project_packet as packet
from repair.graph import occurrences
from replay import POLICY, Review, ReviewError, digest, regular_bytes


@dataclass(frozen=True)
class Inputs:
    review: Review
    selected: Selection
    project: Project
    previous: bytes

    @classmethod
    def read(cls, review, manifest, expect, previous):
        roots = Selection.read(expect, review)
        return cls(review, roots, Project.read(manifest, roots),
                   regular_bytes(previous, packet.LIMIT, nofollow=True))

    def binding(self):
        return dict(review_sha256=self.review.identity, selection_sha256=self.selected.identity,
                    project_sha256=self.project.identity, previous_sha256=digest(self.previous))


@dataclass(frozen=True)
class Source:
    rows: list
    providers: list
    complete: bool
    view: dict

    @classmethod
    async def read(cls, analyzer, text, *, full=False):
        view = await analyzer.query(text, compact=not full)
        index = view["index"]
        rows = [(row["span"], [t["text"] for t in row["tokens"]]) for row in index["records"]]
        # Both edges and words come from the same Lean reader used for
        # navigation. Partial syntax can expand the work, never reduce it.
        _, edges = occurrences(index)
        return cls(rows, list(edges), "root" in view and view["grammar"] == "contract", view)

    def difference(self, old):
        for before, after in zip_longest(old.rows, self.rows, fillvalue=(None, [])):
            if before[1] != after[1]:
                slot, (was, now) = next((i, pair) for i, pair in
                                        enumerate(zip_longest(before[1], after[1])) if pair[0] != pair[1])
                return dict(previous=before[0], current=after[0], token=slot + 1, was=was, now=now)
        return None


def _questions(selection):
    if type(selection) is not dict:
        raise ValueError("missing earlier selection")
    roots = sequence(selection.get("roots"))
    answers = {}
    for root in roots:
        if type(root) is not dict:
            raise ValueError("invalid earlier question")
        name = identifier(root.get("module"))
        if name in answers:
            raise ValueError("duplicate earlier question")
        answers[name] = canonical(root)
    return answers


def _summarize(item, records, decision):
    return dict(format="entalith.impact/1", approved=False, **item.binding(), decision=decision,
                modules=records, predicted=[n for n, v in records.items() if v["work"] != "candidate"],
                candidates=[n for n, v in records.items() if v["work"] == "candidate"],
                unknown=[n for n, v in records.items() if v["work"] == "unknown"])


def _module_results(modules, sources, code):
    failed = None
    for row, source in zip(modules, sources, strict=True):
        status = row.get("report")
        if (not isinstance(status, dict) or not isinstance(source, str)
                or row.get("source_sha256") != digest(source.encode("ascii"))):
            raise ValueError("missing module result or changed source")
        local = status.get("code")
        if (type(local) is not int or local not in range(4) or local and not code
                or not local and not all(type(row.get(k)) is str and re.fullmatch("[0-9a-f]{64}", row[k])
                                         for k in ("statement_sha256", "proof_sha256"))):
            raise ValueError("inconsistent module result")
        if local and failed is None:
            failed = row
    return failed


def _baseline(data):
    """Check the internal bindings that a diff needs. Only an audit can establish the proof."""
    old = packet.envelope(data)
    prior = old["report"]
    if (type(old["project"]) is not dict or prior.get("mode") != "project"
            or prior.get("approved") is not True or prior.get("status") != STATUSES[0]
            or type(prior.get("code")) is not int or prior["code"] != 0
            or prior.get("policy") != POLICY or prior.get("roots") != list(_questions(old["selection"]))
            or any(prior.get(key + "_sha256") != digest(canonical(old[key]))
                   for key in ("project", "selection"))):
        raise ValueError("inconsistent earlier project or selection")
    modules = sequence(prior.get("modules"))
    names = {identifier(row.get("name")) for row in modules if type(row) is dict}
    if len(names) != len(modules) or not names.issuperset(prior["roots"]):
        raise ValueError("missing or duplicate earlier modules")
    _module_results(modules, sequence(old["project"].get("sources")), 0)
    return old


async def forecast(item: Inputs, analyzer, *, upstream=None, project_exports=True):
    selected, project = item.selected, item.project
    selected.authorize(project.order)
    old = _baseline(item.previous)
    prior = old["report"]
    decision = []
    for field, equal in (
        ("review", prior.get("review_sha256") == item.review.identity),
        ("questions", canonical(old["selection"]) == canonical(selected.description())),
        ("source", canonical(old["project"]) == canonical(project.description())),
    ):
        if not equal:
            decision.append(field)

    def all_unknown(reason):
        return _summarize(item, {n: dict(work="unknown", reasons=[reason]) for n in project.order},
                          decision)

    try:
        scope = packet.dependencies(item.review, selected, upstream=upstream)
    except (OSError, ValueError, ReviewError):
        return all_unknown("missing or incompatible dependency")
    if canonical(prior.get("environment")) != canonical(scope):
        return all_unknown("changed interpretation or proof environment")
    try:
        original = Project.unpack(old["project"], selected)
        before = _questions(old["selection"])
    except (ReviewError, ValueError, KeyError, TypeError):
        return all_unknown("prior input outside the current selection")
    if tuple(row["name"] for row in prior["modules"]) != original.order:
        raise ValueError("earlier report disagrees with its manifest")
    if project.order != original.order:
        return all_unknown("module order or membership changed")
    now = _questions(selected.description())
    if project == original and now == before:
        return _summarize(item, {n: dict(work="candidate", reasons=[]) for n in project.order}, decision)
    if analyzer is None:
        return all_unknown("no analysis available")
    result = {}
    for i, name in enumerate(project.order):
        same = original.sources[i] == project.sources[i]
        inspect = bool(project_exports and not same and selected.profile == "observation"
                       and name not in before and name not in now and project.exports[i]
                       and project.exports[i] == original.exports[i] and "review" not in decision)
        # Ask once per source. The CLI and the editor queue have different
        # defaults for compact indices. Neither default selects semantics.
        after = await Source.read(analyzer, project.sources[i], full=inspect)
        prior_source = after if same else await Source.read(analyzer, original.sources[i], full=inspect)
        first = after.difference(prior_source)
        reasons = []
        if first:
            reasons.append("records")
        if project.exports[i] != original.exports[i]:
            reasons.append("exports")
        if before.get(name) != now.get(name):
            reasons.append("question")
        unknown = not after.complete or not prior_source.complete
        if unknown:
            reasons.append("incomplete syntax")
        links, held = [], []
        for edge in after.providers:
            provider = result.get(edge["provider"])
            if provider and edge.get("export") in provider.get("stable_exports", {}):
                held.append(edge)
            elif not provider or provider["work"] != "candidate":
                links.append(edge)
                unknown |= not provider or provider["work"] == "unknown"
        if links:
            reasons.append("imported premise")
        result[name] = dict(work="unknown" if unknown else "recheck" if reasons else "candidate",
                            reasons=reasons, first=first, via=links, moved=not same and not first)
        if held:
            result[name]["stable_inputs"] = held
        if inspect and first and not unknown and not after.providers and not prior_source.providers:
            from repair.exports import stable
            facts = stable(name, project.exports[i], original.sources[i], prior_source.view,
                           project.sources[i], after.view, prior["modules"][i], scope)
            if facts:
                result[name]["stable_exports"] = facts
    return _summarize(item, result, decision)


def compare(item: Inputs, prediction: dict, report: dict):
    """Score a saved prediction against the actual post-replay classifications."""
    if (prediction.get("format") != "entalith.impact/1" or prediction.get("approved") is not False
            or any(prediction.get(k) != v or (k != "previous_sha256" and report.get(k) != v)
                   for k, v in item.binding().items())):
        raise ValueError("stale forecast or project result")
    modules = sequence(report.get("modules"))
    names = [m.get("name") for m in modules if isinstance(m, dict)]
    if tuple(names) != item.project.order or len(modules) != len(names):
        raise ValueError("unexpected replay modules")
    if (report.get("mode") != "project" or report.get("policy") != POLICY
            or report.get("lean") != item.review.lock["lean_commit"]
            or report.get("roots") != [r.module for r in item.selected.roots]):
        raise ValueError("compare against a project verification with the selected roots and policy")
    code = report.get("code")
    if (type(code) is not int or code not in range(4) or report.get("approved") is not (code == 0)
            or report.get("status") != STATUSES[code]):
        raise ValueError("inconsistent replay result")
    entries = prediction.get("modules")
    if (type(entries) is not dict or set(entries) != set(names)
            or not all(type(v) is dict and v.get("work") in ("candidate", "unknown", "recheck")
                       for v in entries.values())):
        raise ValueError("invalid forecast modules")
    expected = _summarize(item, {n: entries[n] for n in names}, prediction.get("decision"))
    if any(prediction.get(k) != expected[k] for k in ("predicted", "candidates", "unknown")):
        raise ValueError("inconsistent forecast summary")
    predicted = expected["predicted"]
    failed = _module_results(modules, item.project.sources, code)
    # The headline of an advisory explanation must agree with the first
    # failed module. A graph-level reachability error can follow local successes.
    first = report.get("first")
    if code:
        if (type(first) is not dict or first.get("module") not in names
                or not isinstance(first.get("reason"), str) or first["reason"] != report.get("reason")
                or "line" not in first or first["line"] is not None and type(first["line"]) is not int):
            raise ValueError("invalid first failure")
        if failed is None:
            if code != 3 or first["line"] != 0 or first["reason"] != "unreachable module " + first["module"]:
                raise ValueError("unexpected project failure")
        elif (first["module"] != failed["name"] or code != failed["report"]["code"]
              or first["reason"] != failed["report"].get("reason")
              or canonical(first) != canonical(failed.get("failure"))):
            raise ValueError("inconsistent first failure")
    elif "first" in report or "reason" in report:
        raise ValueError("unexpected failure on success")
    changes = packet.changes(_baseline(item.previous)["report"], report)
    affected = [n for n in names if changes[n] not in ("same", "source")]
    roots = {r.module for r in item.selected.roots}
    from repair.exports import trace
    return dict(approved=False, changes=changes, affected=affected, consumption=trace(report),
                missed=[n for n in affected if n not in predicted],
                excess=[n for n in predicted if n not in affected],
                unchanged_rechecked=[n for n in names if n not in affected],
                failed_roots=[n for n in names if n in roots and changes[n] == "unproved"],
                first=report.get("first"))


def describe_forecast(result):
    notes = []
    for name, row in result["modules"].items():
        reasons = ", ".join(row["reasons"])
        through = [f"{e['provider']}.{e.get('export', '?')}" for e in row.get("via", [])]
        notes.append("  ".join(filter(None, (name, row["work"], reasons, ", ".join(through)))))
        for edge in row.get("stable_inputs", []):
            notes.append(f"  {edge['provider']}.{edge['export']} · equal raw projection and proof inputs")
        if first := row.get("first"):
            span = first["current"] or first["previous"]
            notes.append(f"  line {span['line']}  token {first['token']}  "
                         f"{first['was'] or '(absent)'} → {first['now'] or '(absent)'}")
    notes.append("Recheck all modules under the current selection. No prior verdict is inherited.")
    return dict(result, notes=notes, proposals=[])


def describe_comparison(score):
    result = dict(format="entalith.comparison/1", **score)
    notes = [f"{name}  " + (", ".join(result[name]) or "none") for name in
             ("affected", "missed", "excess", "unchanged_rechecked", "failed_roots")]
    for use in score["consumption"]["links"]:
        if use["recorded_match"]:
            path = [f"{hop['module']}.{hop['label']}" for hop in use["chain"]]
            path.append(f"{use['consumer']}.{use['label']}")
            notes.append("Recorded premises  " + " → ".join(path))
    if first := result["first"]:
        reason = first["reason"]
        if not reason.isprintable():
            reason = repr(reason)
        notes.append(f"First break  {first['module']}:{first['line']}  {reason}")
    return dict(result, notes=notes, proposals=[])
