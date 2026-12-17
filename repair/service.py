"""Produce advisory previews and resolve a choice against the same captured inputs."""
from __future__ import annotations

from dataclasses import dataclass, replace

from evidence import Submission
from goals import OBSERVATION, Goal, canonical
from replay import PLAN_LIMIT, POLICY, ReviewError, digest
from repair import affine, refresh, reviewed, sampling
from repair.surface import Draft, Source, apply, difference, providers


@dataclass(frozen=True)
class Proposal:
    key: str
    draft: Draft
    text: str

    def describe(self, saved: str) -> dict:
        return dict(id=self.key, route=self.draft.route, detail=self.draft.detail,
                    diff=difference(saved, self.text), proposed_sha256=digest(self.text.encode()))


@dataclass(frozen=True)
class Preview:
    source: Source
    goal: Goal
    inputs: str
    review: str
    generate: bool
    proposals: tuple[Proposal, ...]
    notes: tuple[str, ...]
    impact: dict | None = None
    obstruction: dict | None = None
    transport: dict | None = None
    saved: str | None = None
    points: tuple[tuple[str, str], ...] = ()

    @property
    def original(self):
        return self.saved if self.saved is not None else self.source.text

    def attachment(self):
        item = self.transport or self.obstruction
        if item is None:
            return None
        text = canonical(item).decode("ascii") + "\n"
        binding = [item["format"], self.inputs, self.goal.identity, POLICY, text]
        if self.points:
            binding.append(self.points)
        key = digest(canonical(binding))
        kind = item["kind"]
        return Proposal(key, Draft(kind, f"Review a new .json file with --claim {kind}.", ()), text)

    def describe(self) -> dict:
        attachment = self.attachment()
        data = self.source.data
        open_slots = [dict(label=node["label"], rule=node["rule"],
                           providers=providers(data, node, slot["index"]), **slot)
                      for node, slot in self.source.graph.gaps()]
        correspondence = {"requested_pairs": [dict(current=x, earlier=y) for x, y in self.points]} if self.points else {}
        return dict(format="entalith.repair/1", approved=False, goal=data.get("goal"),
                    goal_sha256=self.goal.identity, source_sha256=digest(self.original.encode()),
                    review_sha256=self.review, policy=POLICY, inputs=self.inputs,
                    obligations=self.source.graph.describe(self.goal, self.review),
                    generate=self.generate, slots=open_slots, notes=list(self.notes),
                    impact=self.impact, obstruction=self.obstruction, transport=self.transport,
                    attachments=[attachment.describe("")] if attachment else [],
                    proposals=[p.describe(self.original) for p in self.proposals], **correspondence)

    def resolve(self, key: str, identity: str, *, attachment=False) -> Proposal:
        if self.inputs == identity:
            if attachment:
                item = self.attachment()
                if item is not None and key == item.key:
                    return item
                raise ValueError("stale or unknown attachment, request a fresh preview")
            for p in self.proposals:
                if p.key == key and apply(self.original, p.draft.edits) == p.text:
                    return p
        raise ValueError("stale or unknown repair, request a fresh preview")


async def preview(analyzer, runner, data, *, generate: bool, transport: bool = False, points=()) -> Preview:
    selection, files = data.selection, data.supplied
    if (type(generate) is not bool or selection.command != "repair" or selection.bundle is not None
            or files.packet is not None):
        raise ValueError("expected a repair selection without a bundle")
    review = runner.review
    goal = Goal.select(review, selection.expect) if data.goal is None else Goal.from_file(data.goal)
    text = files.sources[0].decode("ascii")
    identity = data.identity

    async def inspect(source, selected=goal):
        request = Submission(selected, source, files.artifact, True).request(review)
        return Source(source, await analyzer.query(source, request))

    notes = []
    evolution = obstruction = mapped = None
    if type(transport) is not bool or (transport and not (generate and data.previous)):
        raise ValueError("transport requires generation and a previous observation")
    if points and not transport:
        raise ValueError("input correspondences require a preservation proposal")
    if data.previous:
        from repair.change import Evolution
        raw, question = data.previous
        old_goal = Goal.from_file(question, schema=OBSERVATION)
        old = await inspect(raw.decode("ascii"), old_goal)
    staged = refresh.stage(old, old_goal, goal) if selection.refresh else text
    src = await inspect(staged)
    view = src.data
    if data.previous:
        evolution = Evolution(old, old_goal, src, goal, selection.retain)
        evolution.report["origin"] = refresh.provenance(data, src)
        if selection.refresh:
            notes.append("Review the selected observations and proposed evidence together. "
                         "The saved source has not changed.")
        notes.extend(evolution.notes)
        if transport:
            from repair.transport import propose
            try:
                if old.data["state"] != "assembled" or not affine.complete(old, old_goal.description):
                    raise ValueError("supply a complete earlier proof with explicit certificates")
                carry = evolution.report["branches"][0]["carry"]
                candidate = propose(old.text, old_goal, goal, points=points,
                                    prior_word=carry["retained_word"] if carry else None)
                if len(canonical(candidate)) + 1 > PLAN_LIMIT:
                    raise ValueError("transport evidence exceeds the source limit")
                mapped = candidate
                notes.append("Candidate input substitution. Verify both questions with --claim preserve.")
                if points:
                    notes.append(f"One substitution for {len(points)} selected pairs. "
                                 "Check those pairs separately with entalith-explain --map-input.")
            except ValueError as exc:
                notes.append(f"No transport offered. {exc}")
    for issue in view["issues"]:
        span = issue["span"]
        reason = f"{span['line']}:{span['column']}  {issue['reason']}"
        notes.append(reason)
        if hint := issue.get("hint"):
            notes.append(hint[0].upper() + hint[1:])
    drafts, offered = [], []

    def finish():
        if not runner.matches(data, text):
            raise ReviewError("saved inputs changed during preview")
        return Preview(src, goal, identity, data.review, generate, tuple(offered), tuple(notes),
                       evolution.report if evolution else None, obstruction, mapped, text, points)

    if points:
        # An ordinary proof would not answer the requested correspondence.
        return finish()
    image = review.challenges.get(goal.target, {}).get("image")
    if view["grammar"] != "contract":
        notes.append("Repair is available for module contracts. Use plan replay for target plans.")
    elif goal.sampling:
        drafts = sampling.suggest(src)
        if not drafts:
            notes.append("No keep-list edit offered for this schedule. Verify to check the requested answer.")
    elif goal.wasm:
        notes.append("Run verify to check the trace. A different return requires a separate claim.")
    elif view["state"] == "incomplete":
        notes.append("Complete the declaration and match the independent goal before requesting edits.")
        for ref in view["index"]["references"]:
            if ref["role"] == "certificate" and not ref["definition"]:
                notes.append(f"Restore the referenced certificate {ref['name']} before generating its digits.")
    elif image and files.artifact is None:
        notes.append("Supply the reviewed program image to compare a proof edit.")
    elif goal.expected is None:
        drafts = reviewed.alternatives(src)
    else:
        try:
            drafts, needs = affine.suggest(src, goal.description, generate,
                                           carry=evolution.recover if evolution else None)
            notes.extend(needs)
            if needs and not generate:
                notes.append("Supply evidence by hand or request certificate generation.")
        except ValueError as exc:
            notes.append(f"No complete certificate. {exc}")
    if selection.refresh and not drafts and staged != text and affine.complete(src, goal.description):
        drafts = [Draft("refresh", "Recheck the existing digits against the revised facts.", ())]
    for draft in drafts:
        try:
            changed = apply(staged, draft.edits) if draft.edits else staged
            if selection.refresh:
                draft = replace(draft, edits=(refresh.rebase(text, changed),))
                if apply(text, draft.edits) != changed:
                    raise ValueError("could not bind the proposal to the saved source")
            after = await inspect(changed)
            if (after.data["state"] != "assembled" or after.data["grammar"] != "contract"
                    or after.data["profile"] != view["profile"]):
                why = [i["reason"] for i in after.data["issues"]]
                raise ValueError(why[0] if why else "unrelated records would change")
            if goal.sampling:
                if not sampling.preserves(src, after):
                    raise ValueError("the change would alter more than one verified survivor list")
            elif goal.expected is not None:
                if not affine.preserves(src, after):
                    raise ValueError("unrelated records would change")
                if not affine.complete(after, goal.description):
                    raise ValueError("missing or invalid certificate evidence")
            elif src.fixed() != after.fixed():
                raise ValueError("unrelated records would change")
            if image:
                # Only the ordinary checker can compare a registered image with its Lean constant.
                check = replace(data, selection=replace(selection, command="check"),
                                supplied=replace(files, sources=(changed.encode(),)))
                result = await runner.run(check)
                if result.report["status"] != "TYPED":
                    raise ValueError(result.report["reason"])
            key = digest(canonical(["entalith.repair/1", identity, goal.identity, POLICY,
                                    generate, draft.route, changed]))
            offered.append(Proposal(key, draft, changed))
        except ValueError as exc:
            notes.append(f"Withheld {draft.route}. {exc}")
    if (generate and not offered and view.get("model") and goal.description["format"] == OBSERVATION
            and not affine.complete(src, goal.description)):
        from repair.obstruction import explain, propose
        try:
            obstruction = propose(goal)
            if obstruction:
                notes.append(explain(obstruction))
                if evolution:
                    notes.extend(evolution.trace_conflict(obstruction))
            else:
                notes.append("No refutation found. The proof is still unchecked.")
        except ValueError as exc:
            notes.append(f"Inconclusive search. {exc}")
    if not offered:
        if not notes:
            notes.append("No repair identified. Verify to check the actual proof.")
        elif goal.expected is None and view["state"] == "blocked":
            notes.append("No complete edit can be offered for this gap. Supply the missing evidence.")
    return finish()
