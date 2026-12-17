"""Rehearse a deidentified maintenance clock. No participant data or recruitment."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import re

MINUTE = 60_000
ROLES = ("author", "reader")
KINDS = ("collect", "select", "stale", "preview", "apply", "check", "transfer", "replay", "other")
ACTIVITIES = ("collection", "interpretation", "edit", "inspection", "revision", "checking",
              "waiting", "delivery", "explanation", "tooling", "library", "other")
WORK = ("declarations", "accepted", "edited", "discarded")
SELECTION = ("program", "interpretation", "question", "observation")
BINDINGS = (*SELECTION, "source", "tool", "raw")
CLOSURES = ("complete", "cap", "unsupported", "abstained", "incomplete")


def require(condition, why):
    if not condition:
        raise ValueError(why)


def seal(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return sha256(data).hexdigest()


def identity(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value)


def natural(n):
    return type(n) is int and n >= 0


def refusal_criterion(e):
    return (type(e["code"]) is int and e["code"] == 1 and e["stage"] in ("binding", "proof")
            and type(e["reason"]) is str and bool(e["reason"].strip()))


def duration(intervals, low, high):
    """Measure a union on the shared monotonic clock, clipped to the chosen window."""
    elapsed, cursor = 0, low
    for begin, end in sorted(intervals):
        left, right = max(begin, cursor), min(end, high)
        if right > left:
            elapsed += right - left
            cursor = right
    return elapsed


def judgment(votes):
    """Two independent rubric decisions, with a resolution exactly on disagreement."""
    require(type(votes) is list and len(votes) in (2, 3) and all(type(v) is bool for v in votes)
            and (votes[0] == votes[1]) == (len(votes) == 2), "unresolved judgment")
    return votes[-1]


def intervals(events, end):
    last = -1
    for event in events:
        a, b = event["begin"], event["end"]
        require(natural(a) and natural(b) and last <= a <= b <= end and event["role"] in ROLES,
                "clock or role")
        last = a
        yield a, b


def window(events, commands, low, high):
    require(low <= high, "inverted observation window")
    by_kind = {key: [] for key in ACTIVITIES}
    busy = [(event["begin"], event["end"]) for event in commands]
    all_periods = list(busy)
    for event in events:
        span = (event["begin"], event["end"])
        by_kind[event["kind"]].append(span)
        all_periods.append(span)
    return dict(elapsed=high-low, commands=duration(busy, low, high),
                unobserved=high-low-duration(all_periods, low, high),
                activity={k: duration(v, low, high) for k, v in by_kind.items()})


def activity_report(events, commands, low, high):
    # Measure both roles on the same clock. Their windows can overlap.
    result = window(events, commands, low, high)
    result["roles"] = {role: window([e for e in events if e["role"] == role],
                                    [c for c in commands if c["role"] == role], low, high)
                       for role in ROLES}
    return result


def predictions(trace, target, commands, end):
    """Retain an explicit unknown. Never infer a prediction from the final result."""
    guesses = trace["predictions"]
    if target["kind"] == "B":
        require(guesses == {}, "unexpected base prediction")
        return {}
    require(set(guesses) == set(ROLES), "report each prediction or its absence")
    result = {}
    for role in ROLES:
        entry = guesses[role]
        if entry is None:
            require(trace["closure"] != "complete", "missing prediction")
            result[role] = None
            continue
        start = min((c["begin"] for c in commands if c["role"] == role
                     and c["kind"] in ("preview", "apply", "stale", "check", "replay")), default=end)
        if role == "reader":
            start = min(start, min((c["begin"] for c in commands if c["kind"] == "transfer"), default=end))
        require(natural(entry["at"]) and entry["at"] <= start
                and entry["guess"] in ("R", "L", "unknown"), "late or invalid prediction")
        result[role] = dict(at=entry["at"], guess=entry["guess"],
                            correct=None if entry["guess"] == "unknown" else entry["guess"] == target["kind"])
    return result


def check_commands(commands, target, end):
    """Verify the record of each attempt as a unit. Never splice two commands."""
    ids = {}
    for index, (event, _) in enumerate(zip(commands, intervals(commands, end), strict=True), 1):
        body = {k: v for k, v in event.items() if k != "seal"}
        require(event["seal"] == seal(body) and natural(event["id"]) and event["id"] == index,
                "attempt changed, missing or repeated")
        require(all(identity(event[field]) for field in BINDINGS) and event["kind"] in KINDS
                and (event.get("payload") is None or identity(event["payload"]))
                and event["tool"] == target["tools"][event["role"]]
                and type(event["code"]) is int and type(event["approved"]) is bool
                and type(event["reason"]) is str and type(event["stage"]) is str, "attempt binding")
        ids[index] = event
    return ids


def success(event, target):
    return event["code"] == 0 and all(event[k] == target[k] for k in SELECTION)


def delivered(ids, decision, target):
    """Require the particular evidence that both parties checked."""
    keys = ("issue", "handoff", "receipt")
    for k in keys:
        require(natural(decision[k]) and decision[k] in ids, "unknown decision reference")
    issued, sent, received = [ids[decision[k]] for k in keys]
    require([(e["role"], e["kind"]) for e in (issued, sent, received)]
            == [("author", "check"), ("author", "transfer"), ("reader", "replay")],
            "unmatched handoff")
    require(issued["end"] <= sent["begin"] and sent["end"] <= received["begin"]
            and received["end"] <= decision["at"], "receipt order")
    if not all(success(e, target) for e in (issued, sent, received)):
        return False
    if (not identity(issued.get("payload")) or
            any(e.get("payload") != issued["payload"] or e["source"] != issued["source"]
                for e in (sent, received)) or
            any(not e["approved"] or e["stage"] != target["endpoint"] for e in (issued, received))):
        return False

    def before(role, kind, time):
        return any(e["role"] == role and e["kind"] == kind and e["end"] <= time and success(e, target)
                   for e in ids.values())

    return (before("reader", "select", sent["begin"])
            and before("author", "collect", issued["begin"])
            and before("reader", "collect", decision["at"]))


def trial(target, trace):
    """Use the first jointly valid endpoint. Keep failed commands and intervals."""
    require(target["kind"] in ("B", "R", "L") and all(identity(target[k]) for k in SELECTION)
            and set(target["tools"]) == set(ROLES) and all(map(identity, target["tools"].values()))
            and target["endpoint"] == ("pair" if target["kind"] == "L" else "proof"), "registration")
    require(trace["selection"] == seal(target) and trace["closure"] in CLOSURES, "wrong task")
    for key in ("assisted", "comparable", "false_approval", "cue"):
        require(type(trace[key]) is bool, key)
    end = trace["elapsed"]
    require(natural(end), "elapsed")
    base = target["kind"] == "B"
    cap = (120 if base else 60)*MINUTE
    commands, acts = trace["commands"], trace["activity"]
    ids = check_commands(commands, target, end)
    prior_guesses = predictions(trace, target, commands, end)
    work = trace["work"]
    require(set(work) == set(WORK) and all(natural(n) for n in work.values()), "work counts")
    require(trace["evidence_origin"] in ("untouched", "generated", "hand-edited", "mixed", "none"),
            "evidence origin")
    latest = {}
    for e, (a, b) in zip(acts, intervals(acts, end), strict=True):
        require(e["kind"] in ACTIVITIES and a >= latest.get(e["role"], 0), "overlapping activity for one role")
        latest[e["role"]] = b

    stale = [e for e in commands if e["kind"] == "stale"]
    require(not (base and stale), "unexpected stale test on base")
    if not base:
        require(identity(target["prior"]) and refusal_criterion(target["refusal"]), "missing refusal criterion")
    old = [] if base else [e for e in stale if e["role"] == "author"
                           and e["source"] == target["prior"] and not e["approved"]
                           and all(e[k] == target[k] for k in SELECTION)
                           and all(e[k] == target["refusal"][k] for k in ("code", "stage", "reason"))]
    stop = trace["false_approval"] or any(e["approved"] or e["code"] == 0 for e in stale)
    # Count contradictory approval reports and approvals of the opposite
    # outcome even when a later, correct submission replaces them.
    stop |= any(e["approved"] and (e["code"] != 0 or e["kind"] not in ("check", "replay")
                or e["stage"] not in ("proof", "pair")
                or (success(e, target) and e["stage"] != target["endpoint"])) for e in commands)
    if not base:
        stop |= any(e["kind"] in ("check", "replay") and e["approved"]
                    and e["question"] == target["question"] and e["source"] == target["prior"]
                    for e in commands)
    after = min((e["end"] for e in old), default=None)
    first = min((e["begin"] for e in commands if e["role"] == "author" and e["kind"] == "check"),
                default=None)
    gap = None
    if after is not None and first is not None and first >= after:
        gap = activity_report(acts, commands, after, first)
    decision = evidence = None
    last = -1
    for entry in trace["decisions"]:
        at = entry["at"]
        require(natural(at) and last <= at <= end, "decision clock")
        last = at
        accepted = [judgment(entry[k]) for k in ("decision", "scope", "premise")]
        if delivered(ids, entry, target) and decision is None and all(accepted) and (base or gap is not None):
            decision = at
            evidence = ids[entry["receipt"]]["source"]
    if trace["closure"] == "complete":
        require(decision is not None, "claimed completion lacks a checked decision and explanation")
    if trace["closure"] == "cap":
        require(end >= cap and (decision is None or decision > cap), "premature cap")
    elapsed = decision if decision is not None else end
    correct = decision is not None and decision <= cap and trace["closure"] == "complete" and not stop
    commands_used = [e for e in commands if e["begin"] < elapsed]
    extra = [e for e in commands_used if e["kind"] == "stale" and e not in old]
    return dict(valid=correct, evidence=evidence, eligible=correct and not trace["assisted"] and trace["comparable"],
                stop=stop, cue=trace["cue"], assisted=trace["assisted"], closure=trace["closure"],
                elapsed=elapsed, capped=min(elapsed, cap), observed=end, gap=gap,
                predictions=prior_guesses, work=work, evidence_origin=trace["evidence_origin"],
                phases=activity_report(acts, commands, 0, elapsed),
                attempts=dict(Counter(e["kind"] for e in commands_used)),
                extra_stale=len(extra), refusals=len(old),
                failures=len(extra)+sum(e["code"] != 0 and e["kind"] != "stale" for e in commands_used))


def attribution(item):
    """A separate challenge. Never merge these clocks into the tool comparison."""
    require(identity(item["pair"]) and item["pair"] == item["checked_pair"] and item["verified"] is True
            and item["answer"] in ("agree", "object", "decline")
            and natural(item["elapsed"]) and type(item["accurate"]) is bool, "diagnosis control")
    if item["answer"] == "decline":
        return "declined"
    if (item["answer"] == "agree") == item["accurate"]:
        return "correct"
    return "accepted misattribution" if not item["accurate"] else "rejected correct explanation"
