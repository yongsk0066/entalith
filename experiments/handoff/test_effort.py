"""Synthetic harness failures only. No retained source, timing or participant data."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from effort import MINUTE, attribution, judgment, seal, trial
from study import assignments, cell, compare, interval, preflight, recovery, score, validate


def example(kind="R", duration=100, *, tools=None, form="fixture", arm="EG"):
    earlier = seal([form, "B", "proof"])
    current = seal([form, kind, "proof"])
    refusal = dict(stage="binding", reason="old epoch", code=1)
    if tools is None:
        tools = {role: seal([arm, role]) for role in ("author", "reader")}
    target = dict(kind=kind, tools=tools, endpoint="pair" if kind == "L" else "proof",
                  question=seal([form, kind, "goal"]), observation=seal([form, kind, "capture"]),
                  program=seal([form, kind, "program"]), interpretation=seal([form, "intent"]))
    if kind != "B":
        target.update(refusals={a: refusal for a in ("EG", "LE", "EE", "EC", "LC")},
                      refusal=refusal, prior=earlier)
    commands = []

    def command(action, role, begin, end, **patch):
        row = dict(id=len(commands)+1, kind=action, role=role, begin=begin, end=end,
                   tool=tools[role], source=current, question=target["question"],
                   program=target["program"], interpretation=target["interpretation"],
                   observation=target["observation"], code=0, stage=action, approved=False,
                   reason="", raw=seal([form, action, role, begin, end]))
        if action in ("check", "transfer", "replay"):
            row["payload"] = seal([form, kind, arm, "bytes sent"])
        row.update(patch)
        row["seal"] = seal(row)
        commands.append(row)
        return row["id"]

    command("select", "reader", 0, 1)
    command("collect", "author", 1, 8)
    command("collect", "reader", 2, 9)
    if kind != "B":
        command("stale", "author", 8, 11, source=earlier, **refusal)
    if arm == "EG":
        command("preview", "author", 15, 24)
        command("preview", "author", 20, 25)
    issue = command("check", "author", 31, 41, approved=True, stage=target["endpoint"])
    sent = command("transfer", "author", 41, 43)
    received = command("replay", "reader", 44, 49, approved=True, stage=target["endpoint"])
    decisions = [dict(at=duration, issue=issue, handoff=sent, receipt=received,
                      decision=[True, True], scope=[True, True], premise=[True, False, True])]
    acts = [dict(kind=kind, role="author", begin=a, end=b)
            for kind, a, b in (("edit", 11, 13), ("waiting", 25, 27), ("inspection", 27, 30))]
    predictions = {} if kind == "B" else dict(author=dict(at=5, guess="unknown"), reader=dict(at=6, guess="L"))
    work = dict(declarations=2, accepted=int(arm == "EG"), edited=0, discarded=int(arm == "EG"))
    trace = dict(selection=seal(target), commands=commands, activity=acts, decisions=decisions,
                 predictions=predictions, work=work, evidence_origin="generated" if arm == "EG" else "hand-edited",
                 elapsed=duration, assisted=False, comparable=True, false_approval=False,
                 cue=False, closure="complete")
    return target, trace


def registration():
    arms = ("EG", "LE", "EE", "EC", "LC")
    tools = {a: {r: seal([a, r]) for r in ("author", "reader")} for a in arms}
    forms, trials = {}, {}
    for slot, blocks in assignments().items():
        trials[slot] = []
        for label in blocks:
            phase, domain, arm, form, first = label
            base = "/".join((phase, domain, form))
            tasks = []
            for kind in ("BRL" if first == "R" else "BLR"):
                key = base + "/" + kind
                target, trace = example(kind, 90 if arm == "EG" else 100, tools=tools[arm], form=base, arm=arm)
                forms[key] = {k: v for k, v in target.items() if k not in ("tools", "prior", "refusal")}
                tasks.append(dict(task=key, trace=trace, exit_source=seal([base, kind, "proof"]),
                                  base_source=seal([base, "B", "proof"])))
            trials[slot].append(dict(label=list(label), setup=40, orientation=15, tasks=tasks))
    return (dict(forms=forms, tools=tools, rubric=seal("rubric"), dependencies=seal("dependencies"),
                 instructions=seal("practice")), trials)


def sign(event, **changes):
    event.update(changes)
    event.pop("seal")
    event["seal"] = seal(event)


class Rehearsal(unittest.TestCase):
    def test_clock(self):
        target, trace = example()
        result = trial(target, trace)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["gap"]["elapsed"], 20)
        self.assertEqual(result["gap"]["commands"], 10)
        self.assertEqual(result["gap"]["activity"]["waiting"], 2)
        self.assertEqual(result["gap"]["unobserved"], 3)
        self.assertEqual(result["attempts"]["preview"], 2)
        self.assertTrue(judgment([False, True, True]))
        with self.assertRaisesRegex(ValueError, "judgment"):
            judgment([False, True])

    def test_roles_and_predictions(self):
        target, trace = example()
        result = trial(target, trace)
        self.assertIsNone(result["predictions"]["author"]["correct"])
        self.assertIs(result["predictions"]["reader"]["correct"], False)
        self.assertEqual(result["gap"]["roles"]["author"]["commands"], 10)
        self.assertEqual(result["gap"]["roles"]["reader"]["commands"], 0)
        for role, late in (("author", 9), ("reader", 42)):
            bad = deepcopy(trace)
            bad["predictions"][role]["at"] = late
            with self.assertRaisesRegex(ValueError, "prediction"):
                trial(target, bad)
        trace["work"]["edited"] = True
        with self.assertRaisesRegex(ValueError, "work counts"):
            trial(target, trace)

    def test_opposite_approval_then_correct(self):
        target, trace = example("L")
        attempts = trace["commands"]
        extra = deepcopy(attempts[-3])
        sign(extra, stage="proof", begin=30, end=31)
        attempts.insert(-3, extra)
        for i, event in enumerate(attempts, 1):
            sign(event, id=i)
        for key in ("issue", "handoff", "receipt"):
            trace["decisions"][0][key] += 1
        result = trial(target, trace)
        self.assertTrue(result["stop"])
        self.assertFalse(result["eligible"])

    def test_attempt_integrity(self):
        for field in ("question", "observation", "program", "interpretation",
                      "source", "stage", "reason", "code", "tool"):
            target, trace = example()
            attempt = trace["commands"][3]
            sign(attempt, **{field: 3 if field == "code" else seal("other")})
            with self.assertRaises(ValueError):
                trial(target, trace)
        target, trace = example()
        trace["commands"][3]["raw"] = seal("copied reply")
        with self.assertRaisesRegex(ValueError, "attempt"):
            trial(target, trace)
        target, trace = example()
        other = deepcopy(trace["commands"][3])
        sign(other, id=5, source=seal("other"))
        sign(trace["commands"][3], reason="compiler error", stage="tool")
        trace["commands"].insert(4, other)
        for i, event in enumerate(trace["commands"], 1):
            sign(event, id=i)
        for key in ("issue", "handoff", "receipt"):
            trace["decisions"][0][key] += 1
        with self.assertRaisesRegex(ValueError, "completion"):
            trial(target, trace)

    def test_stop_even_after_retry(self):
        target, trace = example()
        trace["commands"].insert(3, deepcopy(trace["commands"][3]))
        sign(trace["commands"][3], code=0, approved=True)
        for i, event in enumerate(trace["commands"], 1):
            sign(event, id=i)
        for key in ("issue", "handoff", "receipt"):
            trace["decisions"][0][key] += 1
        result = trial(target, trace)
        self.assertTrue(result["stop"])
        self.assertFalse(result["eligible"])

    def test_handoff(self):
        for index in (0, 1, 2, -3, -2, -1):
            target, trace = example("L")
            sign(trace["commands"][index], observation=seal("wrong collection"))
            with self.assertRaisesRegex(ValueError, "completion"):
                trial(target, trace)
        target, trace = example()
        sign(trace["commands"][-1], source=target["prior"])
        with self.assertRaisesRegex(ValueError, "completion"):
            trial(target, trace)
        target, trace = example()
        trace["decisions"].insert(0, dict(trace["decisions"][0], at=55, premise=[False, False]))
        self.assertEqual(trial(target, trace)["elapsed"], 100)
        trace["activity"][1]["begin"] = 12
        with self.assertRaisesRegex(ValueError, "overlapping"):
            trial(target, trace)

    def test_measurement_and_delivery(self):
        for key in ("program", "interpretation", "payload"):
            for index in (-3, -2, -1):
                target, trace = example()
                sign(trace["commands"][index], **{key: seal("different bytes")})
                with self.subTest(key=key, operation=index), self.assertRaisesRegex(ValueError, "completion"):
                    trial(target, trace)
        target, trace = example("L")
        for event in trace["commands"][-3:]:
            sign(event, payload=None)
        with self.assertRaisesRegex(ValueError, "completion"):
            trial(target, trace)
        target, trace = example()
        sign(trace["commands"][4], approved=True)
        result = trial(target, trace)
        self.assertTrue(result["stop"])
        self.assertFalse(result["eligible"])

    def test_check_later_decisions_without_moving_the_endpoint(self):
        target, trace = example()
        trace["elapsed"] = 120
        trace["decisions"].append(dict(trace["decisions"][0], at=120))
        self.assertEqual(trial(target, trace)["elapsed"], 100)
        trace["decisions"][-1]["at"] = 95
        with self.assertRaisesRegex(ValueError, "decision clock"):
            trial(target, trace)

    def test_censored(self):
        for kind, cap in (("B", 120), ("R", 60), ("L", 60)):
            target, trace = example(kind, cap*MINUTE+1)
            trace["closure"] = "cap"
            result = trial(target, trace)
            self.assertFalse(result["valid"])
            self.assertEqual(result["capped"], cap*MINUTE)
            self.assertGreater(result["observed"], result["capped"])
        target, trace = example()
        for closure in ("abstained", "unsupported", "incomplete"):
            trace.update(closure=closure, decisions=[])
            self.assertFalse(trial(target, trace)["eligible"])

    def test_wrong_explanation(self):
        control = dict(pair=seal("pair"), checked_pair=seal("pair"), verified=True, accurate=False,
                       answer="agree", elapsed=30)
        self.assertEqual(attribution(control), "accepted misattribution")
        self.assertEqual(attribution(dict(control, answer="object", accurate=True)),
                         "rejected correct explanation")
        self.assertEqual(attribution(dict(control, answer="decline")), "declined")
        with self.assertRaises(ValueError):
            attribution(dict(control, pair=seal("different")))

    def test_pair(self):
        self.assertEqual(recovery([5, 5, 5, 5], [10, 1, 1, 9]),
                         dict(delta=[5, 1, -3, 1], first=2, reversals=[3], sustained=None))
        blocks = {arm: dict(order="LR", setup=5, orientation=0,
                  times={k: trial(*example(k, n)) for k in "BRL"}) for arm, n in (("LE", 100), ("EG", 90))}
        self.assertTrue(compare(blocks)["win"])
        blocks["EG"]["orientation"] = 35
        self.assertEqual(compare(blocks)["cumulative"]["delta"], [25, 15, 5])
        self.assertTrue(compare(blocks)["win"])
        blocks["EG"]["times"]["L"]["elapsed"] = 91
        self.assertFalse(compare(blocks)["win"])
        blocks["EG"]["times"]["L"]["elapsed"] = 80
        blocks["EG"]["times"]["R"]["elapsed"] = 100
        self.assertFalse(compare(blocks)["win"])
        blocks["EG"]["times"]["R"]["elapsed"] = 90
        blocks["LE"]["times"]["B"]["eligible"] = False
        self.assertFalse(compare(blocks)["win"])
        self.assertEqual(interval(32, 0)[0], 0.)
        self.assertEqual(interval(32, 32)[1], 1.)
        self.assertAlmostEqual(interval(32, 32)[0], .025**(1/32))
        with self.assertRaises(ValueError):
            cell([compare(None)])

    def test_before_disclosure(self):
        reg, _ = registration()
        self.assertEqual(preflight(reg, seal(reg)), assignments())
        with self.assertRaisesRegex(ValueError, "registration"):
            preflight(reg, seal("other"))
        refusal = reg["forms"]["primary/join/A/R"]["refusals"]["EG"]
        for changes in (dict(code=True), dict(reason=1), dict(reason=" "), dict(stage="compiler")):
            prior = refusal.copy()
            refusal.update(changes)
            with self.assertRaisesRegex(ValueError, "stale control"):
                preflight(reg, seal(reg))
            refusal.update(prior)

    def test_partial_blocks(self):
        reg, trials = registration()
        slot = trials["primary-00"]
        base = slot[0]["tasks"][0]
        base["exit_source"] = None
        trace = base["trace"]
        trace.update(commands=trace["commands"][:2], activity=[], decisions=[], elapsed=14,
                     evidence_origin="none", closure="incomplete")
        slot[0]["tasks"][1:] = [None, None]
        pilot = trials["pilot-join-00"]
        pilot[next(i for i, row in enumerate(pilot) if row["label"][2] == "LC")] = None
        result = score(reg, trials, seal(reg))
        seen = result["records"]["primary-00"][0]
        self.assertEqual((seen["setup"], seen["times"]["B"]["elapsed"]), (40, 14))
        self.assertEqual(seen["times"]["B"]["attempts"], {"select": 1, "collect": 1})
        self.assertIsNone(seen["times"]["R"])
        for domain, missing in (("join", 1), ("literal", 0)):
            cell = result["cells"]["primary-" + domain]
            self.assertEqual((cell["missing"], cell["wins"], cell["thresholds_met"]),
                             (missing, 32 - missing, not missing))
        pilot_result = result["pilot"]["pilot-join-00"]
        self.assertIsNone(pilot_result["LE-LC"])
        self.assertIsNotNone(pilot_result["EG-EE"])

        # A false approval in an observed fork still stops a partial comparison.
        fork = slot[1]["tasks"][1]
        sign(fork["trace"]["commands"][3], code=0, approved=True)
        fork["trace"].update(closure="incomplete", decisions=[])
        slot[1]["tasks"][2] = None
        result = score(reg, trials, seal(reg))
        self.assertEqual(result["stop"], ["primary-00"])
        self.assertTrue(result["cells"]["primary-join"]["stop"])
        self.assertFalse(result["pairs"]["primary-join"][0]["win"])

        slot[1]["tasks"][0] = None
        with self.assertRaisesRegex(ValueError, "base"):
            score(reg, trials, seal(reg))
        slot[1]["tasks"].pop()
        with self.assertRaisesRegex(ValueError, "task list"):
            score(reg, trials, seal(reg))

    def test_complete_schedule(self):
        reg, trials = registration()
        result = score(reg, trials, seal(reg))
        self.assertEqual(len(trials), 84)
        self.assertEqual(len(reg["forms"]), 54)
        self.assertEqual(len(result["cells"]), 4)
        self.assertEqual(result["pilot"]["pilot-join-00"]["EG-EE"], dict(B=-10, R=-10, L=-10))
        self.assertTrue(all(c["thresholds_met"] for c in result["cells"].values()))
        primary = result["cells"]["primary-join"]
        self.assertEqual(primary["possible_wins"], [32, 32])
        for field in ("by_order", "by_eg_form"):
            self.assertEqual([row["assigned"] for row in primary[field].values()], [16, 16])
        trials["primary-00"] = None
        entry = trials["primary-01"][0]["tasks"][1]
        entry["trace"]["assisted"] = True
        for part in trials["primary-03"]:
            part["tasks"][1]["trace"]["cue"] = True
        result = score(reg, trials, seal(reg))
        self.assertFalse(result["cells"]["primary-join"]["thresholds_met"])
        self.assertFalse(result["cells"]["primary-literal"]["thresholds_met"])
        self.assertEqual(result["cells"]["replication-join"]["wins"], 32)
        for domain in ("join", "literal"):
            main = result["cells"]["primary-" + domain]
            self.assertEqual(main["possible_wins"], [main["wins"], main["wins"] + 1])
            self.assertEqual(main["no_reported_cue"]["assigned"], 30)
            for field in ("by_order", "by_eg_form"):
                self.assertEqual(sum(v["missing"] for v in main[field].values()), 1)
        trials["primary-02"][0]["tasks"].reverse()
        with self.assertRaisesRegex(ValueError, "order"):
            score(reg, trials, seal(reg))
        reg["forms"]["primary/join/A/B"]["program"] = reg["forms"]["pilot/join/A/B"]["program"]
        with self.assertRaisesRegex(ValueError, "repeated"):
            validate(reg, assignments())
        with self.assertRaisesRegex(ValueError, "registration"):
            score(reg, trials, seal(None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
