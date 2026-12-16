"""Check the driver echo, expose proof edges and identify the first break."""
from __future__ import annotations

from evidence import STATUSES
from goals import canonical
from project_files import Project, Selection
from replay import POLICY, Review, ReviewError, digest


def _semantic(obj):
    return {k: v for k, v in obj.items() if k != "span"}


def _bind_types(row: dict, types) -> None:
    """Hash the kernel inputs separately from their labels and dependency names."""
    if not isinstance(types, list) or len(types) != 2 or not isinstance(types[1], list):
        raise ReviewError("missing project judgments")
    goal, checked = types
    steps = row["report"]["derivation"]
    if not steps or len(steps) != len(checked):
        raise ReviewError("incomplete project judgments")

    def ground(expr):
        if type(expr) is int:
            return expr >= 0
        if not isinstance(expr, list) or len(expr) != 2:
            return False
        head, arg = expr
        if isinstance(head, str):
            return bool(head) and type(arg) is int and arg >= 0
        return isinstance(head, list) and ground(head) and ground(arg)

    def key(expr):
        if not isinstance(expr, list) or not ground(expr):
            raise ReviewError("invalid ground proposition")
        return digest(canonical(["entalith.ground/1", expr]))

    row["type_sha256"] = key(goal)
    for step, pair in zip(steps, checked, strict=True):
        if not isinstance(pair, list) or len(pair) != 2 or pair[0] != step["label"]:
            raise ReviewError("unexpected project judgment order")
        step["type_sha256"] = key(pair[1])
    if steps[-1]["type_sha256"] != row["type_sha256"]:
        raise ReviewError("final judgment differs from the requested proposition")


def _identify(row: dict, earlier: dict, scope: dict) -> None:
    """Identify typed objects separately from presentation, locations and the decision.

    Each public fact records only the part its clients consume. A change
    to the exporter's final display does not change its internal projection.
    """
    report = row["report"]
    model = report["model"]
    claims = {f["label"]: f for f in row["exports"]}
    recipes = {r["label"]: r["recipe"] for r in row["recipes"]}
    steps = [_semantic(s) for s in report["derivation"]]
    edges = []
    incoming = {}
    for e in row["edges"]:
        parent = earlier[e["provider"]]
        proof = parent["export_sha256"][e["exported"]]
        incoming[e["label"]] = proof
        edges.append(dict(_semantic(e), proof=proof))
    # A different compiler entry point can require new evidence without
    # changing the meaning of the closed proposition.
    statement = dict(interpretation=scope["interpretation_sha256"], contract=report["contract"],
                     target=model["target"], type_sha256=row["type_sha256"], statement=report["statement"])
    row["statement_sha256"] = digest(canonical(statement))
    proof = dict(statement=row["statement_sha256"], environment=scope, dependencies=report["dependencies"],
                 axioms=report["axioms"], steps=steps, imports=edges, published=row["exports"],
                 recipes=recipes, certificates=[_semantic(c) for c in model["certificates"]])
    row["proof_sha256"] = digest(canonical(proof))
    row["export_sha256"] = {
        s["label"]: digest(canonical(dict(environment=scope, step=s, fact=claims[s["label"]],
                                          dependency=incoming.get(s["label"]))))
        for s in steps if s["label"] in claims
    }


def _problem(row: dict, earlier: dict) -> dict:
    report = row["report"]
    name = row["name"]
    line = report.get("line")
    item = dict(module=name, line=line, reason=report["reason"])
    if "span" in report:
        item["span"] = report["span"]
    if "blocked_import" not in report:
        return item
    for edge in row["edges"]:
        if edge["label"] != report["blocked_import"] or edge["span"]["line"] != line:
            continue
        item["premise"] = edge["provider"] + "." + edge["exported"]
        parent = earlier.get(edge["provider"])
        if parent and "failure" in parent:
            item["cause"] = parent["failure"]
        elif parent and edge["exported"] in parent.get("export_sha256", {}):
            origin = next(s for s in parent["report"]["derivation"] if s["label"] == edge["exported"])
            item["declaration"] = dict(module=parent["name"], span=origin["span"])
        return item
    raise ReviewError("unreported blocked proof edge")


def _validate_success(row: dict, expected: dict, earlier: dict) -> None:
    report = row["report"]
    steps = report["derivation"]
    by_label = {s["label"]: s for s in steps}
    if (not steps or len(by_label) != len(steps)
            or [s["result"] for s in steps] != report["checked"]
            or [s["theorem"] for s in steps] != report["used"]
            or not set(report["used"]) <= set(report["dependencies"])
            or not set(report["statement"]) <= set(report["dependencies"])
            or steps[-1]["result"] != report["goal"]
            or [e["label"] for e in row["exports"]] != list(expected["exports"])
            or not set(report["axioms"]) <= {"propext", "Quot.sound"}):
        raise ReviewError("unconfirmed project derivation")
    if expected["root"] and (report["contract"] != expected["root"]["contractName"]
                             or canonical(report["model"]["target"]) != canonical(row["target"])):
        raise ReviewError("project model differs from independent goal")
    proposed = [s["label"] for s in steps if s["rule"] == "infer"]
    if proposed != [r["label"] for r in row["recipes"]]:
        raise ReviewError("unreported inferred projection")
    published = {f["label"]: f for f in row["exports"]}
    for label, fact in published.items():
        if label not in by_label or by_label[label]["theorem"] != fact["theorem"]:
            raise ReviewError("unreported export")
    for proposal in row["recipes"]:
        label = proposal["label"]
        if label in published and canonical(proposal["recipe"]) != canonical(published[label]["recipe"]):
            raise ReviewError("export differs from inferred projection")
    uses = [(s["label"], s["arguments"]) for s in steps if s["rule"] == "borrow"]
    if uses != [(e["label"], [e["provider"], e["exported"], e["subject"]]) for e in row["edges"]]:
        raise ReviewError("unreported proof edge")
    for edge in row["edges"]:
        provider = earlier.get(edge["provider"])
        if not provider or edge["exported"] not in provider.get("export_sha256", {}):
            raise ReviewError("missing or unchecked proof dependency")
        source = next(f for f in provider["exports"] if f["label"] == edge["exported"])
        source_step = next(s for s in provider["report"]["derivation"] if s["label"] == edge["exported"])
        label = edge["label"]
        if (source["theorem"] != by_label[label]["theorem"] or
                source_step["type_sha256"] != by_label[label]["type_sha256"] or
                label in published and canonical(dict(source, label=label)) != canonical(published[label])):
            raise ReviewError("changed imported judgment")


def finish(review: Review, selected: Selection, project: Project, scope: dict,
           request: dict, reply: dict) -> dict:
    if canonical(reply.get("input")) != canonical(request):
        raise ReviewError("project request echo mismatch")
    roots = {r.module: r for r in selected.roots}
    earlier = {}
    modules = reply["modules"]
    first = None
    for expected, row in zip(request["files"], modules, strict=True):
        name = expected["moduleName"]
        if row["name"] != name:
            raise ReviewError("unexpected module order")
        if name in roots:
            roots[name].goal.match(scope["schema"], row)
            row["goal_sha256"] = roots[name].goal.identity
        elif row["target"] is not None or row["canonical"] is not None:
            raise ReviewError("a local proof acquired an independent goal")
        row["source_sha256"] = digest(expected["plan"].encode("ascii"))
        code = row["report"]["code"]
        if type(code) is not int or code not in range(4):
            raise ReviewError("invalid module verdict")
        types = row.pop("types")
        if code:
            if types is not None:
                raise ReviewError("refused module supplied checked judgments")
            row["failure"] = _problem(row, earlier)
            if first is None:
                first = row
        else:
            _bind_types(row, types)
            _validate_success(row, expected, earlier)
            _identify(row, earlier, scope)
        earlier[name] = row
    unrelated = None
    if first is None:
        needed = set(roots)
        for row in reversed(modules):
            if row["name"] not in needed:
                unrelated = row["name"]
            else:
                needed.update(e["provider"] for e in row["edges"])
    code = first["report"]["code"] if first else (3 if unrelated else 0)
    report = dict(mode="project", code=code, status=STATUSES[code], approved=code == 0,
                  roots=list(roots), selection_sha256=selected.identity, project_sha256=project.identity,
                  policy=POLICY, lean=review.lock["lean_commit"], review_sha256=review.identity,
                  environment=scope, modules=modules)
    if not selected.scope.exact:
        report.update(roots_sha256=digest(canonical(selected.questions())),
                      reads_sha256=digest(canonical(selected.scope.description())))
    if first:
        report.update(reason=first["report"]["reason"], first=first["failure"])
    elif unrelated:
        reason = f"unreachable module {unrelated}"
        report.update(reason=reason, first=dict(module=unrelated, line=0, reason=reason))
    return report


def render(report: dict, work: dict) -> str:
    lines = [f"{report['status']}  project  {', '.join(report['roots'])}"]
    for row in report["modules"]:
        r, name = row["report"], row["name"]
        if "failure" in row:
            issue = row["failure"]
            lines.append(f"  {name}:{issue['line'] or 0}  {STATUSES[r['code']]}  {issue['reason']}")
            while "cause" in issue:
                edge = issue["premise"]
                issue = issue["cause"]
                lines.append(f"    via {edge} at {issue['module']}:{issue['line'] or 0}  {issue['reason']}")
            if origin := issue.get("declaration"):
                lines.append(f"    {issue['premise']} declared at {origin['module']}:{origin['span']['line']}")
        else:
            lines.append(f"  {name}.{r['contract']}  {r['goal']}")
            lines.extend(f"    {edge['label']} from {edge['provider']}.{edge['exported']}"
                         for edge in row["edges"])
    if "first" in report and not any("failure" in row for row in report["modules"]):
        lines.append(report["reason"])
    if "changes" in work:
        lines.append("changes vs unaudited packet  " + ", ".join(f"{k} {v}" for k, v in work["changes"].items()))
        lines.append("reused recipes  " + (", ".join(work["recipes"]) or "none"))
    lines.append(f"review    {report['review_sha256']}  {report['policy']}")
    if "bundle_sha256" in report:
        lines.append("bundle    " + report["bundle_sha256"])
    return "\n".join(lines)
