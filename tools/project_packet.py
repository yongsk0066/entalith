"""Evidence for an ordered proof graph. A packet can suggest work or face audit."""
from __future__ import annotations

from goals import OBSERVATION, canonical, decode, fields
from project_files import MAX_EXPORTS, Project, Selection, identifier, sequence
from replay import POLICY, Review, ReviewError, digest, module_file

FORMAT = "entalith.proof/2"
LIMIT = 8_388_608


# The reviewed, transitive Python imports of tools/projects.py. The layer
# test derives these from source. Acquisition, editor and session lifetimes
# are separate from comparing a derivation or proposing a calculation.
HOST = frozenset(f"tools/{m}.py" for m in (
    "projects", "project_files", "project_packet", "project_report", "evidence", "goals",
    "profiles", "replay", "codebook", "address",
))


def dependencies(review: Review, selection: Selection, *, upstream=None) -> dict:
    """Conservative build slice for a recipe candidate. Never replaces the full lock."""
    profile = review.profiles.select(selection.profile, selection.schema)
    driver = profile.driver(project=True)
    modules = review.resolve(driver, profile.library, upstream=upstream)
    resolved = {str(module_file(m)): data for m, data in modules.items()}
    files = set(resolved)
    files.update(HOST)
    # A project cannot select a registered challenge. The complete catalogue
    # still participates in Review.load and every decision and audit.
    files.add("lean-toolchain")
    library = {name: digest(data) for name, data in
               review.resolve(profile.library, upstream=modules.__getitem__).items()}
    interpretation = dict(profile=profile.name, library=profile.library, schema=profile.schema,
                          goal=profile.goal, lean=review.lock["lean_commit"])
    meaning = digest(canonical(dict(interpretation, definitions=library)))
    return dict(interpretation, driver=driver, policy=POLICY, interpretation_sha256=meaning,
                files={k: digest(resolved[k] if k in resolved else review.sources[k]) for k in sorted(files)})


def pack(selected: Selection, project: Project, report: dict) -> bytes:
    if (report.get("approved") is not True or report.get("mode") != "project"
            or report["selection_sha256"] != selected.identity
            or report["project_sha256"] != project.identity):
        raise ReviewError("project evidence does not match this successful verification")
    data = canonical(dict(format=FORMAT, selection=selected.description(),
                          project=project.description(), report=report)) + b"\n"
    if len(data) > LIMIT:
        raise ValueError("project packet too large")
    return data


def envelope(data: bytes) -> dict:
    if len(data) > LIMIT:
        raise ValueError("project packet too large")
    packet = decode(data)
    fields(packet, {"format", "selection", "project", "report"}, "project packet")
    if packet["format"] != FORMAT or type(packet["report"]) is not dict:
        raise ValueError(f"expected project packet {FORMAT}")
    return packet


def for_audit(data: bytes, review: Review, selected: Selection, source: Project | None) -> Project:
    packet = envelope(data)
    if canonical(packet["selection"]) != canonical(selected.description()):
        raise ReviewError("packet differs from the independent root selection")
    saved = packet["report"]
    if (saved.get("review_sha256") != review.identity or saved.get("policy") != POLICY
            or saved.get("lean") != review.lock["lean_commit"]):
        raise ReviewError("packet belongs to a different review, policy or toolchain")
    project = Project.unpack(packet["project"], selected)
    if source is not None and source != project:
        raise ReviewError("packet differs from the supplied project")
    return project


def _nat(n):
    return type(n) is int and 0 <= n < 2**32


def _vector(v):
    return type(v) is list and 1 <= len(v) <= 16 and all(_nat(x) for x in v)


def _recipe(r):
    if not isinstance(r, dict) or r.keys() != {"input", "mix", "subject", "value"}:
        return False
    if not (_nat(r["input"]) and _nat(r["value"]) and _vector(r["mix"])):
        return False
    s = r["subject"]
    if not isinstance(s, dict) or s.keys() != {"epoch", "branch", "inputs", "equations", "rhs", "project"}:
        return False
    p = s["project"]
    return (all(_nat(s[k]) for k in ("epoch", "branch", "inputs", "rhs")) and _vector(s["equations"])
            and isinstance(p, dict) and p.keys() == {"rows", "offset"} and _vector(p["rows"])
            and _nat(p["offset"]))


def suggestions(previous: dict, project: Project, scope: dict) -> dict[str, list]:
    """Read bounded data only. A matching inventory authorizes no declaration."""
    if scope["schema"] != OBSERVATION or canonical(previous.get("environment")) != canonical(scope):
        return {}
    hints = {}
    for record in sequence(previous.get("modules")):
        if not isinstance(record, dict):
            raise ValueError("expected a previous module")
        name = identifier(record.get("name"))
        if name not in project.order:
            continue
        if name in hints:
            raise ValueError("ambiguous previous module")
        rows = sequence(record.get("recipes"), MAX_EXPORTS, empty=True)
        labels = set()
        for row in rows:
            fields(row, {"label", "recipe"}, "recipe proposal")
            label = identifier(row["label"])
            if label in labels or not _recipe(row["recipe"]):
                raise ValueError("invalid or ambiguous projection recipe")
            labels.add(label)
        hints[name] = rows
    return hints


def changes(previous: dict, current: dict) -> dict:
    """Advisory comparison only. Never use these digests to skip an obligation."""
    prior = previous.get("modules")
    by_name = {item["name"]: item for item in prior
               if isinstance(item, dict) and isinstance(item.get("name"), str)} if isinstance(prior, list) else {}
    changed = {}
    for item in current["modules"]:
        old = by_name.get(item["name"], {})
        if item["report"]["code"]:
            reason = "unproved"
        elif item["statement_sha256"] != old.get("statement_sha256"):
            reason = "statement"
        elif item["proof_sha256"] != old.get("proof_sha256"):
            reason = "derivation"
        elif item["source_sha256"] != old.get("source_sha256"):
            reason = "source"
        else:
            reason = "same"
        changed[item["name"]] = reason
    return changed
