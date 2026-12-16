"""Run the public repair, changed-program and late-delivery scenarios in one editor."""
from __future__ import annotations

import argparse
from hashlib import sha256
import html
import json
from pathlib import Path
import time

from client import Editor, ROOT, neighbor, wait_for
from reference import altered, checksum_source, cli


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def canonical(value):
    # JSON scalars are typed. False and zero must not compare equal.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def source(name):
    return (ROOT / f"contracts/{name}.ent").read_text()


class Study:
    def __init__(self, editor: Editor):
        self.e = editor
        self.q, self.home = editor.call, editor.home
        self.records = {}
        self.measure = {"editor": editor.kind, "version": editor.version, "durations_ms": {},
                        "locations": {}, "outcomes": {}, "late": [], "stale_approvals": 0}

    def elapsed(self, name, start):
        value = round(1000 * (time.monotonic() - start), 1)
        self.measure["durations_ms"][name] = value
        print(self.e.kind, name, value, "ms", flush=True)

    def hover(self, line, col):
        value = html.unescape(self.q("hover", line=line, col=col)).replace("\\", "")
        return " ".join(value.split())

    def unapproved(self, line, col):
        value = self.hover(line, col)
        require("Analysis only" in value and "ACCEPTED" not in value and "AUDITED" not in value, value)

    def diagnostic(self, name, text, phase, line, col, end=None):
        items = self.e.diagnostics(text, phase)
        match = next(d for d in items if text in d["text"] and d["phase"] == phase)
        pos = [match["line"]+1, match["col"]+1, match["endcol"]+1]
        require(pos[:2] == [line, col] and (end is None or pos[2] == end), match)
        self.measure["locations"][name] = pos

    def review(self, key, want, mode="verify", **selection):
        start = time.monotonic()
        request = self.e.begin(mode, **selection)
        if key == "paused":
            wait_for((self.home / "running").exists, 10, "verifier not running")
            now = time.monotonic()
            require("answer" in self.q("symbols"), "navigation during verification")
            require("Reader.Right" in self.hover(10, 51), "missing hover during verification")
            require((self.home / "running").exists(), "navigation completed only after verification")
            self.elapsed("symbols_and_hover_during_verify", now)
        response = self.e.result(request)
        self.elapsed(key, start)
        require("report" in response, response)
        report = response["report"]
        require(report["status"] == want and report["approved"] == (want in ("ACCEPTED", "AUDITED")),
                [key, report["status"], report.get("reason")])
        self.records[key] = report
        self.measure["outcomes"][key] = want
        return report

    def reader(self):
        start = time.monotonic()
        self.q("open", name="reader")
        self.diagnostic("paused", "join.branchB requires Reader.Right", "analysis", 11, 52, 53)
        self.elapsed("first_diagnostic", start)
        if self.e.kind == "neovim":
            require(self.q("stale_clear"), "older empty diagnostics cleared a current issue")
        self.unapproved(10, 51)
        rules = self.q("completion", line=4, col=17)
        require("right" in rules and "join" not in rules, rules)
        require(self.q("definition", line=10, col=29) == [4], "seen declaration")
        require("payload" in self.q("symbols"), "missing contract symbol")
        report = self.review("paused", "OPEN", expect="reader17")
        require(len(report["checked"]) == 5 and "5 kernel checked" in self.hover(10, 51), "prefix")
        self.diagnostic("prefix", "5 kernel checked", "verify", 11, 52, 53)
        broken = source("covered").replace("claim a using left;", "claim a using")
        self.q("change", text=broken)
        require("b" in self.q("symbols"), "recovery lost independent proof")
        require(self.q("definition", line=10, col=53) == [9], "recovery lost b")
        denied = self.e.result(self.e.begin(expect="reader17"))
        require("error" in denied and not (self.home / "running").exists(), denied)
        start = time.monotonic()
        self.q("change", text=source("covered"))
        self.unapproved(10, 53)
        self.e.diagnostics()
        self.elapsed("repair_to_clear_and_hover", start)
        require(self.q("save"), "save repair")
        require((self.e.cases / "reader.ent").read_bytes() == source("covered").encode(), "repair bytes")
        report = self.review("covered", "ACCEPTED", expect="reader17", bundle=str(self.home/"reader.vproof"))
        require(len(report["checked"]) == 7 and "ACCEPTED" in self.hover(10, 53), "positive reader")
        require(self.q("close"), "close approved tab")
        self.q("open", name="reader")
        self.unapproved(10, 53)
        self.q("change", text=source("stale"))
        self.diagnostic("stale", "Reader.RightLater", "analysis", 11, 54)
        require(self.q("save"), "save wrong exposure")
        self.review("stale", "REJECTED", expect="reader17")
        self.diagnostic("wrong_exposure", "Reader.RightLater", "verify", 11, 54)
        self.q("close")

    def navigate(self):
        self.q("open", name="repeat")
        for slot, col in ((0, 27), (2, 41)):
            require(self.q("definition", line=13, col=col) == [11], "call definition")
            text = self.hover(13, col)
            require(f"Slot {slot}" in text and "Product.OneCall" in text, text)
            require("call" in self.q("completion", line=13, col=col), "call completion")
        frame = self.hover(13, 33)
        require("Product.Stable" in frame and "Slot 1" in frame, frame)
        self.q("open", name="family")
        text = self.hover(18, 12)
        require("boardA.factor" in text and "boardA.observe" in text, text)
        self.q("open", name="direct")
        require(self.q("definition", line=3, col=30) == [1], "plan definition")
        invalid = "\tclaim a using 😀;"
        bad = source("covered").replace("claim a using left;", invalid).replace("\n", "\r\n")
        (self.e.cases / "unicode.ent").write_bytes(bad.encode())
        self.q("open", name="unicode")
        col = invalid.index("😀")+1
        self.diagnostic("utf16", "expected ASCII", "analysis", 9, col, col+2)
        require("b" in self.q("symbols"), "recovery across invalid Unicode")
        self.q("close")

    def project_names(self):
        for source_name, label, line, col in (("Original", "samples", 55, 28), ("Bank", "archive", 8, 47)):
            self.q("open", name=source_name)
            self.diagnostic(source_name, "requires a project and an independent root", "analysis", 2, 1, 17)
            require(self.q("definition", line=line, col=col) == [4], label)
            require(label in self.q("completion", line=line, col=col), label)
            self.unapproved(line, col)
            if source_name == "Bank":
                # Both examples exist on disk. Seeing the provider in an
                # earlier buffer must not give its names local definitions.
                for other in (28, 38):
                    require(not self.q("definition", line=line, col=other), "unexpected cross-file lookup")
            self.q("close")

    def checksum(self):
        path = self.e.cases / "crc.ent"
        goal = self.e.cases / "crc.json"
        original = (ROOT / "experiments/checksum/seven.json").read_bytes()
        goal.write_bytes(original)
        path.write_text(checksum_source("c800"))
        self.q("open", name="crc")
        self.unapproved(49, 13)
        self.e.diagnostics()
        shape = self.review("checksum-shape", "TYPED", mode="check", expect=str(goal))
        require(len(shape["typed"]) == 3, "expected three type-correct steps")
        bad = self.review("checksum-bad", "REJECTED", expect=str(goal))
        self.diagnostic("witness", "second witness does not satisfy", "verify", 51, 11, 27)
        require(len(bad["checked"]) == 1 and "highBit" in bad["affected"], "wrong proof boundary")
        require("headerA.factor" in self.hover(44, 13) and "· kernel checked" in self.hover(44, 13),
                "lost verified branch")
        require("· kernel checked" not in self.hover(49, 13), "rejected witness counted as checked")
        self.q("change", text=checksum_source("a3ff"))
        self.unapproved(49, 13)
        self.e.diagnostics()
        require(self.q("save"), "save new witness")
        ok = self.review("checksum", "ACCEPTED", expect=str(goal), bundle=str(self.home / "flag.vproof"))
        require(len(ok["checked"]) == 3 and goal.read_bytes() == original, "changed checksum goal")
        require(shape["goal_sha256"] == bad["goal_sha256"] == ok["goal_sha256"], "different goal")
        self.q("close")

    def trace(self):
        self.q("open", name="neighbor")
        text = self.hover(8, 3)
        require("Event 4 of 9" in text and "execute" in text, text)
        image = self.e.cases / "neighbor.wasm"
        goal = self.e.cases / "neighbor.json"
        packet = str(self.home / "neighbor.vproof")
        inputs = {"expect": str(goal), "artifact": str(image)}
        self.review("neighbor", "ACCEPTED", bundle=packet, **inputs)
        require("ACCEPTED" in self.hover(8, 3), "positive trace")
        start = time.monotonic()
        image.write_bytes(neighbor()[:-1] + bytes([43]))
        self.unapproved(8, 3)
        self.elapsed("replacement_to_fresh_hover", start)
        stale = self.review("digest", "REJECTED", **inputs)
        require("goal SHA-256" in stale["reason"], stale["reason"])
        require(stale["source_sha256"] == sha256((self.e.cases / "neighbor.ent").read_bytes()).hexdigest()
                and stale["artifact_sha256"] == sha256(image.read_bytes()).hexdigest()
                and "matched_image" not in stale and "inputs_sha256" not in stale, "input refusal")
        goal.write_text(altered(goal, image.read_bytes()))
        typed = self.review("check", "TYPED", mode="check", **inputs)
        require(len(typed["typed"]) == 1 and "typed only" in self.hover(15, 8), "typing only")
        failed = self.review("verify", "REJECTED", **inputs)
        require(failed["checked"] == [], "failed execution")
        self.diagnostic("return", "expected return 42, observed 43", "verify", 6, 3)
        goal.write_bytes((ROOT / "goals/neighbor.json").read_bytes())
        embedded = self.review("embedded", "AUDITED", mode="audit", expect=str(goal), bundle=packet)
        require(embedded["artifact_origin"] == "embedded" and "embedded only" in self.hover(8, 3),
                "embedded audit")
        image.write_bytes(neighbor())
        self.review("supplied", "AUDITED", mode="audit", bundle=packet, **inputs)
        require("local file supplied" in self.hover(8, 3), "separate image comparison")
        goal.write_text(altered(goal, neighbor(), rollback=True))
        self.unapproved(8, 3)
        self.q("change", text=source("neighbor").replace("equals 3;", "equals 0;"))
        require(self.q("save"), "save trace")
        bad = self.review("rollback", "REJECTED", **inputs)
        require(not bad["checked"], "rollback checked a prefix")
        self.diagnostic("trap", "expected 0, observed 3", "verify", 9, 3)
        self.q("close")

    def late(self):
        self.q("open", name="covered")
        active = self.home / "running"
        number = self.e.begin(expect="reader17")
        wait_for(active.exists, 10, "no running verifier")
        time.sleep(.25)
        start = time.monotonic()
        self.q("cancel")
        require("error" in self.e.result(number), "cancel failed")
        wait_for(lambda: not active.exists(), 15, "verifier was not reaped")
        self.elapsed("cancel_and_reap", start)
        (self.home / "fail").touch()
        failed = self.e.result(self.e.begin(expect="reader17"))
        require("error" in failed, "crashed verifier returned a result")
        (self.home / "fail").unlink()
        self.unapproved(10, 53)
        for case in ("cancel", "worker", "reopen", "undo"):
            start = time.monotonic()
            hold, late, ready = [self.home / name for name in ("hold", "late", "ready")]
            ready.unlink(missing_ok=True)
            late.unlink(missing_ok=True)
            hold.touch()
            packet = self.home / f"{case}.vproof"
            request = self.e.begin(expect="reader17", bundle=str(packet))
            wait_for(ready.exists, 360, f"no held approval for {case}")
            if case == "cancel":
                self.q("cancel")
            elif case == "worker":
                (self.home / "interrupt").touch()
                wait_for(lambda: not (self.home / "interrupt").exists(), 5, "worker not stopped")
            elif case == "reopen":
                require(self.q("close"), "tab close failed")
                self.q("open", name="covered")
            else:
                edited = self.q("change", text=source("stale"))
                self.diagnostic("undo_edit", "Reader.RightLater", "analysis", 11, 54)
                require(self.q("text") == source("stale"), "edit did not reach the document")
                restored = self.q("undo")
                require(restored > edited and self.q("text") == source("covered"), "undo failed")
                require(self.q("save"), "save after undo failed")
            # Release the genuine acceptance after the old ticket has been retired.
            wait_for(lambda number=request: self.q("job", id=number), 20, f"no invalidation for {case}")
            hold.unlink()
            wait_for(late.exists, 10, "no delayed completion")
            require(late.read_bytes() == ready.read_bytes(), "different late result")
            response = self.e.result(request)
            if "report" in response or packet.exists():
                self.measure["stale_approvals"] += 1
                raise AssertionError(f"stale {case} result")
            require("answer" in self.q("symbols"), "navigation lost")
            self.unapproved(10, 53)
            self.measure["late"].append(case)
            self.elapsed("late_" + case, start)
        self.review("recovered", "ACCEPTED", expect="reader17", bundle=str(self.home/"fresh.vproof"))
        require("ACCEPTED" in self.hover(10, 53), "lost positive control")

    def syntax(self):
        repeat, trace = (self.q("syntax", name=n) for n in ("repeat", "neighbor"))
        gate = dict(self.q("syntax", name="gate"))
        require(gate["impossible"] == gate["observes"]
                and gate["impossible"].endswith(("entModifier", "storage.modifier.entalith")), gate)
        for name, groups in (
            ("Original", {"table": "declaration", "map code read": "control", "codebook encoding": "modifier"}),
            ("Bank", {"filter": "declaration", "under mask": "modifier"}),
        ):
            path = self.e.cases / f"{name}.ent"
            path.write_bytes((ROOT / "contracts/literals" / path.name).read_bytes())
            wanted = {token: kind for words, kind in groups.items() for token in words.split()}
            styles = dict(self.q("syntax", name=name, tokens=list(wanted)))
            for token, kind in wanted.items():
                vim_group = {"declaration": "entDeclaration", "control": "entKeyword", "modifier": "entModifier"}
                require(styles[token].endswith((vim_group[kind], f".{kind}.entalith")), (token, styles))
        require(not (self.home / "launched").exists(), "server started during offline highlighting")
        labels = [[v for token, v in tokens if token == "call"] for tokens in (repeat, trace)]
        require(all(len(row) == 3 for row in labels) and set(labels[0]).isdisjoint(labels[1]), labels)
        self.measure["highlight"] = [row[0] for row in labels]

    def finish(self, baseline):
        require((self.home / "stopped").exists(), "audit needs a stopped server")
        self.records["reader-audit"] = cli("audit", self.e.cases/"covered.ent", "reader17",
                                           bundle=self.home/"reader.vproof")
        self.records["checksum-audit"] = cli("audit", self.e.cases / "crc.ent",
                                              ROOT / "experiments/checksum/seven.json",
                                              bundle=self.home / "flag.vproof")
        for name in ("reader-audit", "checksum-audit"):
            self.measure["outcomes"][name] = self.records[name]["status"]
            require(self.records[name]["status"] == "AUDITED", f"independent {name}")
        full = json.loads(baseline.read_bytes())
        for key, report in self.records.items():
            prior = full["covered" if key == "recovered" else key]
            if canonical(report) != canonical(prior):
                changed = sorted(k for k in report.keys() | prior.keys()
                                 if k not in report or k not in prior or canonical(report[k]) != canonical(prior[k]))
                raise AssertionError((key, changed))
        require(self.records.keys() == full.keys() | {"recovered"}, "incomplete comparison")
        self.measure["identical_reports"] = len(self.records)
        self.measure["review"] = self.records["covered"]["review_sha256"]
        self.measure["reader_bundle"] = sha256((self.home / "reader.vproof").read_bytes()).hexdigest()
        (self.home / "results.json").write_text(json.dumps(self.measure, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("editor", choices=("neovim", "vscode"))
    p.add_argument("work", type=Path)
    p.add_argument("--prepared", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    args = p.parse_args()
    e = Editor(args.editor, args.work.resolve(), args.prepared.resolve())
    study = Study(e)
    try:
        study.syntax()
        study.reader()
        study.navigate()
        study.project_names()
        study.checksum()
        study.trace()
        study.late()
    finally:
        e.stop()
        (e.home / "reports.json").write_text(json.dumps(study.records))
    study.finish(args.reference)
    print(json.dumps(study.measure))


if __name__ == "__main__":
    main()
