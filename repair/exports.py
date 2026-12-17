"""Project a checked-shape local derivation onto the public facts its consumers name.

This is a forecast. Always replay the replacement provider and its consumers.
"""
from __future__ import annotations

from goals import canonical
from repair.affine import Problem
from repair.graph import Graph
from replay import digest


def expect(condition):
    if not condition:
        raise ValueError("unresolved export dependencies")


def little(value, width):
    expect(type(value) is int and 0 <= value < 2 ** width)
    return format(value, f"0{width}b")[::-1]


def projection(branch, width, answer, cert):
    """Validate the raw projection and its private observation independently."""
    src, view = branch["source"], branch["view"]
    eq, inputs = src["equations"], src["inputs"]
    rows = src["project"]["rows"]
    size = len(rows)
    expect(cert["stage"] == "projection" and cert["branch"] == src["branch"]
           and cert["epoch"] == src["epoch"] and len(view["rows"]) == width)
    value = little(cert["value"], size)
    model = dict(id=src["branch"], inputs=inputs, equations=[little(r, inputs) for r in eq],
                 rhs=little(src["rhs"], len(eq)), project=[little(r, inputs) for r in rows],
                 offset=little(src["project"]["offset"], size),
                 observe=[little(r, size) for r in view["rows"]], bias=little(view["offset"], width))
    problem = Problem(model, little(answer, width), "projection", value)
    expect(all(problem.checks(little(cert["input"], inputs), [little(m, len(eq)) for m in cert["mix"]])))
    return dict(subject=src, value=cert["value"], input=cert["input"], mix=cert["mix"])


def project(text, view, module, exports, scope):
    """Recognize complete, local projection → observation → agreement graphs.

    These terms have no incoming theorem or helper. Each public application
    depends on a raw subject, including the ordered column and equation data,
    its witness and combinations, one fully applied rule and the environment.
    """
    graph = Graph.build(text, view)
    names = [s["name"] for s in view["index"]["symbols"] if s["kind"] == "module"]
    expect(names == [module] and view["grammar"] == "contract" and view["profile"] == "affine"
           and graph.state == "assembled" and not view["issues"] and not graph.imports)
    model = view["model"]
    target = model["target"]
    count = len(model["branches"])
    root = graph.steps[-1]
    expect(root.application["rule"] == "agree" and len(root.inputs) == count
           and len(graph.certificates) == count and len(graph.steps) == 2 * count + 1)
    seen, facts = set(), {}
    for name, branch, pos in zip(model["branches"], target["branches"], root.inputs, strict=True):
        expect(pos is not None and pos not in seen)
        bridge = graph.steps[pos]
        expect(bridge.application["rule"] == "observe")
        parent, = bridge.inputs
        expect(parent is not None and parent not in seen)
        seen.update((pos, parent))
        raw = graph.steps[parent]
        app = raw.application
        expect(not raw.inputs and app["rule"] in ("infer", "factor") and
               app["theorem"] == "Entalith.Observation.certified" and
               branch["source"]["epoch"] == target["epoch"])
        cert, = [c for c in graph.certificates if c["for"] == name]
        expect((app["rule"] == "infer" and app["arguments"] == [name] and cert["name"] == app["label"])
               or (app["rule"] == "factor" and app["arguments"] == [cert["name"]]))
        recipe = projection(branch, target["width"], target["answer"], cert)
        label = app["label"]
        if label in exports:
            step = raw.strict()
            del step["span"]
            facts[label] = dict(fact=dict(label=label, recipe=recipe, theorem=app["theorem"]),
                                step=step, environment=scope, parents=[])
    expect(set(facts) == set(exports))
    return facts


def stable(module, exports, earlier, a, current, b, baseline, scope):
    """Compare full records, including proof data. A digest alone cannot stop propagation."""
    try:
        before = project(earlier, a, module, exports, scope)
        after = project(current, b, module, exports, scope)
        expect(not baseline["edges"] and canonical(baseline["report"]["model"]) == canonical(a["model"]))
        expect(canonical(baseline["exports"]) == canonical([before[key]["fact"] for key in exports]))
        result = {}
        for key in exports:
            left, right = canonical(before[key]), canonical(after[key])
            stamp = digest(left)
            if stamp == digest(right) and left == right:
                result[key] = dict(dependencies_sha256=stamp, comparison="equal raw projection and evidence")
        return result
    except (KeyError, TypeError, IndexError, ValueError):
        return {}


def trace(report):
    """Follow each named consumption through any re-exports in the supplied report.

    This traces a claim in a report. It does not authenticate the report,
    replace replay or authorize using a previously checked theorem.
    """
    env = report["environment"]
    providers, links = {}, []
    for module in report["modules"]:
        status = module["report"]
        steps = {s["label"]: s for s in status.get("derivation", [])}
        inherited = {}
        for edge in module.get("edges", []):
            path = providers.get((edge["provider"], edge["exported"]))
            label = edge["label"]
            step = steps.get(label)
            linked = bool(path and step and step.get("type_sha256") == path[-1]["type_sha256"])
            links.append(dict(consumer=module["name"], label=label, provider=edge["provider"],
                              exported=edge["exported"], span=edge.get("span"),
                              recorded_match=linked, chain=path or []))
            inherited[label] = path if linked else None
        if status["code"]:
            continue
        for export in module.get("exports", []):
            label = export["label"]
            parent = inherited.get(label, [])
            if parent is None:
                continue
            step = steps[label]
            providers[module["name"], label] = [*parent, dict(
                module=module["name"], label=label, span=step["span"], rule=step["rule"],
                theorem=step["theorem"], judgment=step["result"], type_sha256=step["type_sha256"],
                evidence_sha256=digest(canonical(export)), proof_sha256=module["export_sha256"][label])]
    return dict(definitions_sha256=env["interpretation_sha256"], environment_sha256=digest(canonical(env)),
                review_sha256=report["review_sha256"], policy=report["policy"], links=links)
