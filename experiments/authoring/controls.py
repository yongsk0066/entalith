"""Follow-up controls for the data producer, branch expansion and review invalidation."""
from __future__ import annotations

from pathlib import Path
import tempfile

from evidence import Packet, Submission, pack, run
from fixtures import change, edits
from goals import Goal, observation
from observation_oracle import tiny
from propose import propose
from replay import Review, ReviewError, Workspace, digest


def family(t):
    root = t.source.split("compose ")[-1].split()[0]
    return (t.source.split("claim ")[0] + f"compose {root} using agree over branches;\n"
            f"conclude {root};\n")


def boundaries():
    for width, outputs, branches in ((32, 16, 1), (8, 1, 8)):
        def unit(i, n):
            return "".join("1" if j == i else "0" for j in range(n))
        rows = [unit(i, width) for i in range(outputs)]
        answer = "1" * outputs
        model = {"format": "entalith.observation/1", "epoch": 2**32 - 1, "answer": answer,
                 "branches": [
                     {"id": 2**32 - 1 - i, "inputs": width, "equations": rows, "rhs": answer,
                      "project": rows, "offset": "0" * outputs, "bias": "0" * outputs,
                      "observe": [unit(j, outputs) for j in range(outputs)]}
                     for i in range(branches)]}
        yield Goal(model, observation(model))


def expanded(ws, index, baseline):
    """Compare the initial manual forms with deterministic expansion."""
    keys = [f"{domain}/{size}" for domain in ("recovery", "telemetry") for size in ("one", "two")]
    selected = [index[k] for k in keys]
    explicit = [Submission(t.target, family(t)) for t in selected]
    candidates = [Submission(t.target, propose(t.target.description)) for t in selected]
    matrix = [*explicit, *candidates, *(Submission(g, propose(g.description)) for g in boundaries())]
    replies = run(ws, matrix)
    if not all(r["approved"] for r in replies):
        raise AssertionError("branch expansion or proposal failed")
    results = {}
    for i, t in enumerate(selected):
        old = baseline[t.name]
        folded = replies[i]
        suggested = replies[i + len(keys)]
        for field in ("statement", "dependencies", "used", "checked", "axioms"):
            if folded[field] != old[field]:
                raise AssertionError(f"{t.name}: expansion changed {field}")
        if any(suggested[k] != old[k] for k in ("statement", "goal_sha256", "axioms")):
            raise AssertionError(f"{t.name}: producer changed the goal or assumptions")
        prior = family(index[t.parent]) if t.parent else ""
        results[t.name] = {
            "family_edits": edits(prior, explicit[i].source, False),
            "proposed_bytes": len(candidates[i].source.encode()),
            "generated_steps": sum(s["generated"] for s in folded["derivation"]),
            "identical_closure": True,
        }

    # Compare the optional producer's coverage against an independent oracle.
    successes = 0
    for key, obj, _, truth, _ in tiny(observed=True):
        try:
            propose(obj)
        except ValueError:
            if truth:
                raise AssertionError(f"missed the true answer for {key}")
        else:
            if not truth:
                raise AssertionError(f"proposed a false answer for {key}")
            successes += 1
    if successes != 44:
        raise AssertionError(successes)
    return results


def revise(review, prefix, path, edit, item, original):
    """A deliberately different test review. Never write to the approved tree."""
    receipt = pack(item, original)
    with tempfile.TemporaryDirectory(prefix="changed-study-") as work:
        root = Path(work)
        for name, data in review.sources.items():
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        manifest = root / "review/inputs.toml"
        initial = (review.root / "review/inputs.toml").read_text()
        manifest.write_text(initial)
        revised = edit(review.sources[path].decode()).encode()
        (root / path).write_bytes(revised)
        try:
            Review.load(root)
        except ReviewError as exc:
            if path not in str(exc):
                raise
        else:
            raise AssertionError("changed source bypassed review")
        manifest.write_text(change(initial, digest(review.sources[path]), digest(revised)))
        replacement = Review.load(root)
        try:
            Packet.read(replacement, item.goal, receipt)
        except ReviewError as exc:
            if "different review" not in str(exc):
                raise
        else:
            raise AssertionError("previous approval was reused")
        dest = root / "fresh"
        dest.mkdir()
        new, = run(Workspace(replacement, dest, installed=prefix), [item])
    same = ("status", "approved", "goal", "statement", "axioms", "checked", "policy", "goal_sha256")
    if not new["approved"] or any(new[k] != original[k] for k in same):
        raise AssertionError(f"{path} changed the claim or policy decision")
    return {"changed_file": path, "old_receipt": "rejected", "fresh": new["status"],
            "before": len(original["dependencies"]), "after": len(new["dependencies"])}


def change_controls(review, prefix, index, baseline):
    reader, model = index["reader/cover"], index["recovery/two"]

    def unrelated(text):
        return text + "\ntheorem unrelatedStudyFact : True := True.intro\n"

    def tactic(text):
        return change(text, "  certify _ _ _ (factor s.index (bits _ value)) s.system (w.data s)\n"
                      "    (Bool.and_eq_true_iff.mp ok).2",
                      "  by\n    have checked := certify _ _ _ (factor s.index (bits _ value)) s.system\n"
                      "      (w.data s) (Bool.and_eq_true_iff.mp ok).2\n    exact ⟨checked.1, checked.2⟩")

    return {
        "unrelated": revise(review, prefix, "proofs/Reader.lean", unrelated,
                            Submission(reader.target, reader.source), baseline[reader.name]),
        "proof": revise(review, prefix, "library/binary/Observation.lean", tactic,
                        Submission(model.target, model.source), baseline[model.name]),
    }


def heterogeneous_controls(ws):
    """Hold the claim fixed, damage evidence, then change the model on both sides."""
    from copy import deepcopy
    from observation_oracle import heterogeneous, worlds

    submissions = []
    count = branches = ambiguous = feasible = 0
    for model in heterogeneous():
        count += 1
        for branch in model["branches"]:
            solutions = list(worlds(branch))
            if {out for _, _, out in solutions} != {model["answer"]}:
                raise AssertionError("fixture disagrees with enumeration")
            branches += 1
            feasible += len(solutions)
            ambiguous += len({raw for _, raw, _ in solutions}) > 1
        target = Goal(model, observation(model))
        text = propose(model)
        submissions.append((Submission(target, text), ""))

        # The first equation always has a nonzero coefficient.
        start = text.index("  mix ") + len("  mix ")
        bad = text[:start] + str(1 - int(text[start])) + text[start+1:]
        submissions.append((Submission(target, bad), "reconstruct observation row"))

        changed = deepcopy(model)
        first = changed["branches"][0]
        before = first["bias"]
        after = str(1 - int(before[0])) + before[1:]
        first["bias"] = after
        if {out for _, _, out in worlds(first)} == {model["answer"]}:
            raise AssertionError("decoder mutation has no effect")
        new = text.replace(f"observe 110 xor {before[0]};", f"observe 110 xor {after[0]};", 1)
        other = Goal(changed, observation(changed))
        submissions.append((Submission(other, new), "disagrees with the observation"))

    for offset in range(0, len(submissions), 24):
        group = submissions[offset:offset+24]
        results = run(ws, [s for s, _ in group])
        for (_, reason), result in zip(group, results, strict=True):
            if (result["approved"] != (not reason) or result["code"] != int(bool(reason))
                    or reason not in result.get("reason", "")):
                raise AssertionError(result.get("reason", "unexpected verdict"))
    return {"models": count, "branches": branches, "raw_ambiguous": ambiguous,
            "feasible": feasible, "verified": count, "refused": 2 * count}


def union_controls(ws):
    """Check every attempted proof and separately replay generated positive cases."""
    from observation_oracle import pairs

    batch = []
    both = one = impossible = 0
    for model, source, truth, empty in pairs():
        goal = Goal(model, observation(model))
        batch.append((Submission(goal, source), truth))
        try:
            suggested = propose(model)
        except ValueError:
            if truth:
                raise AssertionError("missed a true union")
        else:
            if not truth:
                raise AssertionError("producer returned a false union")
            batch.append((Submission(goal, suggested), True))
        both += truth and empty == 0
        one += truth and empty == 1
        impossible += empty == 2
    if (both, one, impossible, len(batch)) != (8, 16, 8, 152):
        raise AssertionError("unexpected union coverage")
    for offset in range(0, len(batch), 24):
        block = batch[offset:offset+24]
        results = run(ws, [item for item, _ in block])
        for (item, yes), result in zip(block, results, strict=True):
            if result["approved"] != yes or result["code"] != int(not yes):
                raise AssertionError((item.goal.description, result.get("reason")))
    return {"models": 128, "two_feasible_true": both, "one_feasible_true": one,
            "all_empty_refused": impossible, "false_refused": 128 - both - one,
            "additional_proposals_verified": both + one}
