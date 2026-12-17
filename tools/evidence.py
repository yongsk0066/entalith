"""Issue and audit data-only evidence. The caller always supplies the expected goal."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from goals import CHANGE, OBSERVATION, Goal, canonical, decode, fields
from replay import (ARTIFACT_LIMIT, PLAN_LIMIT, POLICY, Review, ReviewError, Workspace,
                    bounded_read, digest)

BUNDLE_FORMAT = "entalith.proof/1"
BUNDLE_LIMIT = 2_097_152
STATUSES = ("ACCEPTED", "REJECTED", "OPEN", "INVALID")


def refusal(review: Review | None, goal: Goal | None, mode: str, code: int, reason: str,
            hashes: dict) -> dict:
    """Identify captured inputs without claiming replay or a checked prefix."""
    if code not in (1, 3) or type(reason) is not str:
        raise ReviewError("invalid launcher refusal")
    report = dict(hashes, status=STATUSES[code], code=code, approved=False, mode=mode, reason=reason)
    if review is not None:
        report.update(review_sha256=review.identity, lean=review.lock["lean_commit"], policy=POLICY)
    if goal is not None:
        report.update(target=goal.target, goal_sha256=goal.identity)
    return report


@dataclass(frozen=True, slots=True)
class SuppliedFiles:
    """Exact caller-supplied bytes, before decoding or opening a packet."""

    sources: tuple[bytes, ...]
    artifact: bytes | None
    packet: bytes | None

    @classmethod
    def read(cls, sources: tuple[Path, ...], artifact: Path | None, packet: Path | None) -> SuppliedFiles:
        image = bounded_read(artifact, "artifact", ARTIFACT_LIMIT) if artifact else None
        data = bounded_read(packet, "bundle", BUNDLE_LIMIT) if packet else None
        return cls(tuple(bounded_read(p, "plan", PLAN_LIMIT) for p in sources), image, data)

    def hashes(self) -> dict:
        result = {}
        if len(self.sources) == 1:
            result["source_sha256"] = digest(self.sources[0])
        elif self.sources:
            result["sources_sha256"] = [digest(b) for b in self.sources]
        if self.artifact is not None:
            result["artifact_sha256"] = digest(self.artifact)
        if self.packet is not None:
            result["bundle_sha256"] = digest(self.packet)
        return result

    def refusal(self, review: Review, goal: Goal, mode: str, code: int, reason: str) -> dict:
        return refusal(review, goal, mode, code, reason, self.hashes())


@dataclass(frozen=True)
class Submission:
    goal: Goal
    source: str
    artifact: bytes | None = None
    check: bool = False

    def __post_init__(self):
        if type(self.goal) is not Goal or type(self.source) is not str or type(self.check) is not bool:
            raise TypeError("expected a goal, source text and Boolean check mode")
        if self.artifact is not None and type(self.artifact) is not bytes:
            raise TypeError("expected immutable artifact bytes")

    def request(self, review: Review) -> dict:
        if not self.source.isascii() or len(self.source) > PLAN_LIMIT:
            raise ValueError(f"expected ASCII source up to {PLAN_LIMIT} bytes")
        if self.artifact is not None and len(self.artifact) > ARTIFACT_LIMIT:
            raise ValueError(f"image exceeds {ARTIFACT_LIMIT} bytes")
        return self.goal.request(review, self.source, self.artifact, check=self.check)


@dataclass(frozen=True, slots=True)
class Snapshot:
    """Proof inputs only. The lock covers local and approved upstream sources."""

    item: Submission
    review: str
    lean: str
    policy: str
    payload: bytes

    @classmethod
    def capture(cls, review: Review, item: Submission) -> Snapshot:
        return cls(item, review.identity, review.lock["lean_commit"], POLICY,
                   canonical(item.request(review)))

    @property
    def identity(self) -> str:
        return digest(canonical({"goal": self.item.goal.identity, "request": digest(self.payload),
                                 "review": self.review, "lean": self.lean, "policy": self.policy}))


def _finish(ws: Workspace, snapshot: Snapshot, reply: dict) -> dict:
    if (snapshot.review, snapshot.lean, snapshot.policy) != (ws.review.identity, ws.commit, POLICY):
        raise ReviewError("replay environment changed")
    if canonical(reply.get("input")) != snapshot.payload:
        raise ReviewError("elaborated request differs from the submission")
    item = snapshot.item
    result = reply["report"]
    code = result.get("code")
    if type(code) is not int or code not in range(4):
        raise RuntimeError("invalid verdict from the kernel driver")
    target = item.goal.target
    approved = code == 0 and not item.check
    status = "TYPED" if item.check and code == 0 else STATUSES[code]
    report = dict(result, target=target, policy=POLICY, status=status, approved=approved,
                  mode="check" if item.check else "verify", scope=item.goal.scope(ws.review),
                  lean=ws.commit, review_sha256=ws.review.identity, inputs_sha256=snapshot.identity,
                  goal_sha256=item.goal.identity, source_sha256=digest(item.source.encode("ascii")))
    if item.goal.expected is not None and (not code or "model" in result):
        if canonical(result["model"]["target"]) != canonical(item.goal.expected):
            raise ReviewError("elaborated model differs from the decoded independent goal")
    if code == 0:
        judgments = [step["result"] for step in result["derivation"]]
        prefix = result["typed" if item.check else "checked"]
        if not judgments or prefix != judgments or judgments[-1] != result["goal"]:
            raise ReviewError("incomplete derivation from the kernel driver")
    if item.artifact is not None:
        report.update(artifact_sha256=digest(item.artifact), artifact_bytes=len(item.artifact))
        if item.goal.uses_image:
            # Cross-check the actual marked integer used by the elaborator.
            # The marker is the highest byte, including for a final zero.
            packed = "1" + item.artifact[::-1].hex()
            if (not code or "model" in result) and result["model"]["packed_hex"] != packed:
                raise ReviewError("elaborated image differs from the supplied bytes")
            if approved:
                report["matched_image"] = "goal SHA-256"
        elif not code and result.get("matched_image") != ws.review.challenges[target]["image"]:
            raise ReviewError("missing artifact comparison")
    return report


def _observations(ws: Workspace, requests: list[dict], goals: list[Goal]) -> list[dict]:
    # The Lean reader gets the independently acquired text. Keep the old
    # typed request for comparison and format-1 evidence identity.
    inputs = [dict(plan=r["plan"], typesOnly=r["typesOnly"], raw=g.raw.decode("ascii"))
              for r, g in zip(requests, goals, strict=True)]
    profile = ws.review.profiles.select("observation", OBSERVATION)
    rows = ws.run_profile(profile.name, profile.schema, inputs)
    reports = []
    for item, req, goal, row in zip(inputs, requests, goals, rows, strict=True):
        if canonical(row.get("input")) != canonical(item):
            raise ReviewError("elaborated request differs from the observation submission")
        goal.match_observation(row)
        if (req["review"] != profile.interpretation() or
                canonical(req["subject"]) != canonical({"affine": {"target": row["target"]}})):
            raise ReviewError("observation profile differs from the approved request")
        reports.append({"input": req, "report": row["report"]})
    return reports


def _changes(ws: Workspace, requests: list[dict], goals: list[Goal]) -> list[dict]:
    profile = ws.review.profiles.select("change", CHANGE)
    inputs = []
    for req, g in zip(requests, goals, strict=True):
        current, previous = g.questions
        inputs.append(dict(plan=req["plan"], typesOnly=req["typesOnly"], kind=g.description["kind"],
                           current=current.raw.decode("ascii"),
                           previous=previous.raw.decode("ascii") if previous else None))
    rows = ws.run_profile(profile.name, profile.schema, inputs)
    replies = []
    for item, req, g, row in zip(inputs, requests, goals, rows, strict=True):
        current, previous = g.questions
        texts = dict(current=canonical(current.description).decode("ascii"),
                     previous=canonical(previous.description).decode("ascii") if previous else None)
        if (canonical(row.get("input")) != canonical(item) or row.get("canonical") != texts or
                req["review"] != profile.interpretation() or
                canonical(row.get("target")) != canonical(req["subject"]["change"]["target"])):
            raise ReviewError("independent change selections or decoders disagree")
        replies.append({"input": req, "report": row["report"]})
    return replies


def run(ws: Workspace, submissions: list[Submission], *, aggregate: bool = False) -> list[dict]:
    if not ws.offline:
        raise ValueError("contract verification requires an installed toolchain")
    snapshots = [Snapshot.capture(ws.review, item) for item in submissions]
    requests = [decode(s.payload) for s in snapshots]
    if any("change" in req["subject"] for req in requests):
        if not all("change" in req["subject"] for req in requests):
            raise ValueError("submit change evidence in a separate batch")
        replies = _changes(ws, requests, [s.item.goal for s in snapshots])
    elif not aggregate and requests and all("affine" in item["subject"] for item in requests):
        replies = _observations(ws, requests, [s.item.goal for s in snapshots])
    else:
        replies = ws.run_requests(requests, language=True)
    return [_finish(ws, s, reply) for s, reply in zip(snapshots, replies, strict=True)]


def pack(item: Submission, report: dict) -> bytes:
    if item.check or report.get("approved") is not True:
        raise ValueError("only a verified derivation can be packaged")
    image = digest(item.artifact) if item.artifact is not None else None
    if (report.get("mode") != "verify" or report.get("goal_sha256") != item.goal.identity
            or report.get("source_sha256") != digest(item.source.encode("ascii"))
            or report.get("artifact_sha256") != image):
        raise ReviewError("verified report belongs to a different submission")
    envelope = {
        "format": BUNDLE_FORMAT,
        "goal": item.goal.description,
        "source": item.source,
        "image_hex": item.artifact.hex() if item.artifact is not None else None,
        "assumptions": {
            "scope": report["scope"],
            "axioms": report["axioms"],
            "policy": POLICY,
            "lean_commit": report["lean"],
            "review_sha256": report["review_sha256"],
        },
        "report": report,
    }
    data = canonical(envelope) + b"\n"
    if len(data) > BUNDLE_LIMIT:
        raise ValueError("proof bundle exceeds the audit size limit")
    return data


@dataclass(frozen=True)
class Packet:
    data: bytes
    item: Submission

    @classmethod
    def read(cls, review: Review, goal: Goal, data: bytes, *,
             source: str | None = None, artifact: bytes | None = None) -> Packet:
        if len(data) > BUNDLE_LIMIT:
            raise ValueError("proof bundle exceeds the audit size limit")
        envelope = decode(data)
        fields(envelope, {"format", "source", "goal", "image_hex", "assumptions", "report"},
               "bundle")
        if envelope["format"] != BUNDLE_FORMAT:
            raise ValueError(f"expected bundle format {BUNDLE_FORMAT}")
        if canonical(envelope["goal"]) != canonical(goal.description):
            raise ReviewError("bundled goal differs from the independent goal")
        assumptions = envelope["assumptions"]
        fields(assumptions, {"scope", "axioms", "policy", "lean_commit", "review_sha256"},
               "assumptions")
        if assumptions["review_sha256"] != review.identity:
            raise ReviewError("bundle belongs to a different review")
        if assumptions["lean_commit"] != review.lock["lean_commit"] or assumptions["policy"] != POLICY:
            raise ReviewError("bundle toolchain or policy differs from the review")
        submitted = envelope["source"]
        if not isinstance(submitted, str):
            raise ValueError("expected source text in the bundle")
        if source is not None and submitted != source:
            raise ReviewError("bundle differs from the supplied source")
        raw = envelope["image_hex"]
        image = None
        if raw is not None:
            if not isinstance(raw, str) or len(raw) > 2 * ARTIFACT_LIMIT:
                raise ValueError("invalid bundled image")
            image = bytes.fromhex(raw)
            if image.hex() != raw:
                raise ValueError("expected canonical image hex")
        if artifact is not None and image != artifact:
            raise ReviewError("bundle differs from the supplied artifact")
        # The saved report has no role in constructing this request.
        return cls(data, Submission(goal, submitted, image))

    def compare(self, fresh: dict) -> dict:
        if not fresh["approved"]:
            reason = fresh.get("reason", fresh["status"])
            return dict(fresh, status="REJECTED", mode="audit", code=1, replay_code=fresh["code"],
                        bundle_sha256=digest(self.data),
                        reason=f"bundle replay failed with {fresh['status']}. {reason}")
        # Include every byte, including assumptions, typed arguments and dependencies.
        # Python's structural equality alone would accept false in place of zero.
        if pack(self.item, fresh) != self.data:
            raise ReviewError("bundle differs from the canonical fresh replay")
        return dict(fresh, status="AUDITED", mode="audit", bundle_sha256=digest(self.data))
