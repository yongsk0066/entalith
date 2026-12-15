"""Compare the shared analyzer with the strict pipeline, including failures."""
import asyncio
from collections import Counter

from contract_cases import contract
from evidence import STATUSES
from frontend import Analyzer, Prepared, catalogue
from replay import ROOT


def exercise(test):
    modules = catalogue(test.review, test.imports is not None)
    ws = test.ws
    ws.stage("language.Service", main=True)
    for entry in modules:
        ws.stage(entry["moduleName"])
    asyncio.run(compare(test, Analyzer(Prepared(ws, modules))))


def check_view(test, view):
    """The analyzer must never attest to a proof, even on a complete file."""
    test.assertEqual(view["grammar"], "contract")
    test.assertEqual(view["binding"], "independent")
    test.assertIs(view["approved"], False)
    for key in ("checked", "typed", "dependencies", "axioms"):
        test.assertNotIn(key, view)


def check_matrix(test, matrix, title):
    """Compare the complete published cross-tabulation with emitted statuses."""
    columns = (*STATUSES, "TYPED")
    states = ("assembled", "blocked", "incomplete")
    header = f"| {title} | " + " | ".join(s.title() for s in columns) + " | Total |"
    page = (ROOT / "docs/VALIDATION.md").read_text()
    test.assertEqual(page.count(header), 1)
    table = page.split(header + "\n", 1)[1].split("\n\n", 1)[0].splitlines()[1:]
    expected = []
    totals = Counter()
    for state in states:
        row = [matrix[state, status] for status in columns]
        totals.update(dict(zip(columns, row, strict=True)))
        expected.append(f"| {state.title()} | " + " | ".join(map(str, [*row, sum(row)])) + " |")
    test.assertEqual(totals.total(), matrix.total())
    expected.append("| Total | " + " | ".join(str(totals[s]) for s in columns)
                    + f" | {matrix.total()} |")
    test.assertEqual(table, expected)


def check_assembly(test, view, report):
    """Compare only frontend results. A later proof test can fail or remain open."""
    if view["issues"]:
        issue, = view["issues"]
        for key in ("code", "span", "reason", "required", "affected", "advisories"):
            test.assertEqual(issue.get(key), report.get(key), key)
    elif report["code"]:
        test.assertIn(report["status"], ("REJECTED", "OPEN"))
        test.assertLess(len(report["checked"]), len(report["derivation"]))
    nodes = [n for n in view["applications"] if n["state"] == "assembled"]
    for node, step in zip(nodes, report.get("derivation", []), strict=True):
        for key in ("rule", "label", "theorem", "arguments", "result", "generated", "span"):
            test.assertEqual(node[key], step[key], key)
        for slot, old in zip(node["premises"], step["premises"], strict=True):
            test.assertEqual(slot["state"], "matched")
            test.assertEqual((slot["slot"], slot["argument"], slot["required"]),
                             (old["slot"], old["argument"], old["type"]))


async def compare(test, analyzer):
    matrix = Counter()
    try:
        for name, case in test.rows.items():
            item = case.submission
            view = await analyzer.query(item.source, item.request(test.review))
            report = test.reports[name]
            matrix[view["state"], report["status"]] += 1
            with test.subTest(case=name):
                check_view(test, view)
                # A reviewed image comparison runs before parsing in replay.
                # The analysis process performs no kernel work, even here.
                if report.get("line") == 0:
                    test.assertIn("artifact differs from reviewed", report["reason"])
                    test.assertEqual(view["state"], "incomplete" if name == "forged-header" else "assembled")
                    continue
                if "model" in view:
                    test.assertEqual(view["profile"], "affine")
                    test.assertEqual(view["model"]["target"], item.goal.expected)
                    if "model" in report:
                        test.assertEqual(view["model"], report["model"])
                if view.get("focus"):
                    test.assertEqual(view["profile"], "reviewed")
                    test.assertEqual(view["focus"]["label"], view["applications"][-1]["label"])
                check_assembly(test, view, report)
                if report["code"] and not view["issues"]:
                    test.assertEqual(report["status"], "REJECTED")
        print("analysis/strict pairs", sorted(matrix.items()), flush=True)
        if test.imports is not None:
            check_matrix(test, matrix, "Analysis")
        await compare_plans(test, analyzer)
        await inspect_examples(test, analyzer)
    finally:
        await analyzer.close()


async def compare_plans(test, analyzer):
    sources = {}
    for p in sorted((ROOT / "examples").glob("*.ent")):
        if test.imports is None and p.stem in ("upstream", "graph", "net"):
            continue
        sources[p.stem] = p.read_bytes().decode("ascii")
    targets = {k: text.split(";", 1)[0].split()[1] for k, text in sources.items()}
    direct = sources["direct"]
    sources.update(crlf=direct.replace("\n", "\r\n"), leading="\r" + direct,
                   terminal=direct.rstrip("\n") + "\r", comment="-- x\r x\n" + direct,
                   interior=direct.replace("seen using", "seen\rusing"))
    requests = [test.review.request(targets.get(name, "reader17"), text)
                for name, text in sources.items()]
    for (name, text), strict in zip(sources.items(), test.ws.replay(requests), strict=True):
        with test.subTest(plan=name):
            view = await analyzer.query(text)
            test.assertEqual(view["grammar"], "plan")
            test.assertFalse(view["approved"])
            expected = {"paused": 2, "interior": 3}.get(name, 0)
            test.assertEqual(strict["code"], expected)
            test.assertEqual(view["state"], {0: "assembled", 2: "blocked", 3: "incomplete"}[expected])
            nodes = [n for n in view["applications"] if n["state"] == "assembled"]
            test.assertEqual([n["result"] for n in nodes], strict.get("checked", []))
            if expected:
                issue, = view["issues"]
                test.assertEqual((issue["code"], issue["reason"]), (expected, strict["reason"]))
    view = await analyzer.query("\r" + contract("covered"))
    test.assertEqual(view["grammar"], "contract")
    test.assertEqual(view["state"], "incomplete")
    test.assertEqual(view["issues"][0]["code"], 3)


async def inspect_examples(test, analyzer):
    paused = await analyzer.query(contract("paused"))
    test.assertEqual(paused["binding"], "preview")
    test.assertEqual([a["state"] for a in paused["applications"]], ["assembled"]*5 + ["blocked"])
    gap = paused["applications"][-1]["premises"][-1]
    test.assertEqual((gap["slot"], gap["required"], gap["argument"], gap["state"]),
                     ("branchB", "Reader.Right", None, "missing"))
    test.assertEqual(gap["span"], {"line": 11, "column": 52, "end_column": 53})
    test.assertEqual(paused["issues"][0]["affected"], ["answer", "payload"])
    choices = {c["rule"]: c for c in paused["focus"]["choices"]}
    test.assertEqual(paused["focus"]["label"], "answer")
    test.assertEqual([name for name, c in choices.items() if c["sameResult"]], ["join", "exclude", "byHand"])
    test.assertEqual(choices["join"]["premises"][-1]["providers"], ["right"])
    test.assertEqual(choices["exclude"]["premises"][0]["providers"], ["lift", "feasible"])
    test.assertEqual([p["candidates"] for p in choices["lift"]["premises"]], [["seen"], ["real"]])
    stale = await analyzer.query(contract("stale"))
    bad = stale["applications"][-1]["premises"][-1]
    test.assertEqual((bad["argument"], bad["supplied"], bad["state"]),
                     ("b", "Reader.RightLater", "mismatch"))
    family = await analyzer.query(contract("family"))
    generated = [a for a in family["applications"] if a["span"]["line"] == 19 and a["generated"]]
    test.assertEqual([a["rule"] for a in generated], ["factor", "observe"])
    test.assertEqual(generated[1]["premises"][0]["argument"], generated[0]["label"])
    later = await analyzer.query(test.rows["bad-after-gap"].submission.source)
    test.assertIn("east", later["issues"][0]["advisories"][0]["reason"])
    test.assertEqual([a["state"] for a in later["applications"]], ["blocked"])
    neighbor = await analyzer.query(contract("neighbor"))
    test.assertEqual([a["rule"] for a in neighbor["applications"]], ["execute"])
    test.assertEqual([e["applications"] for e in neighbor["events"]], [["evidence"]]*9)
    test.assertEqual(neighbor["events"][3]["span"]["line"], 9)
    repeat = await analyzer.query(contract("repeat"))
    uses = [r for r in repeat["index"]["references"] if r["name"] == "call"]
    test.assertEqual([u["index"] for u in uses], [0, 2])
    test.assertEqual([u["definition"]["line"] for u in uses], [12, 12])
    slots = repeat["applications"][-2]["premises"]
    test.assertEqual([p["slot"] for p in slots], ["first", "frame", "second"])
    test.assertEqual(slots[1]["required"], "Product.Stable")
    for broken in ("claim a using", "claim a using left", "claim a using @", "claim a using 😀;"):
        view = await analyzer.query(contract("covered").replace("claim a using left;", broken))
        test.assertEqual(view["state"], "incomplete")
        test.assertFalse(view["applications"])
        test.assertIn("b", [s["name"] for s in view["index"]["symbols"]])
        ref = next(r for r in view["index"]["references"] if r["name"] == "b")
        test.assertEqual(ref["definition"]["line"], 10)
