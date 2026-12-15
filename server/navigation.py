"""Map the shared analysis index to standard LSP objects. All positions are UTF-16."""
from __future__ import annotations

from bisect import bisect_left

from repair.surface import providers


def units(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def older(symbol, line, role):
    proof = symbol["kind"] in ("derive", "claim", "compose", "bridge")
    return symbol["span"]["line"] < line and (proof if role == "proof" else symbol["kind"] == role)


def signature(rule: dict) -> str:
    if "input" in rule:
        return f"{rule['form']} using {rule['rule']} ({rule['input']})"
    args = ", ".join(p["slot"] + " : " + p["type"] for p in rule["premises"])
    if not args:
        args = ", ".join(rule.get("arguments", []))
    return f"{rule['rule']}({args}) → {rule['result']}"


def progress(node: dict, i: int, report: dict | None) -> str:
    # A preview can have a different binding. Map only the precise step that
    # was replayed, never an arbitrary step at the same index or line.
    if report and node["state"] == "assembled" and i < len(report.get("derivation", [])):
        strict = report["derivation"][i]
        keys = ("rule", "label", "theorem", "arguments", "result", "span", "generated")
        if all(node[k] == strict.get(k) for k in keys):
            for key, label in (("checked", "kernel checked"), ("typed", "typed only")):
                prefix = report.get(key, [])
                if i < len(prefix) and prefix[i] == node["result"]:
                    return label
    return node["state"]


def summary(r: dict) -> str:
    lines = [f"Snapshot · {r['mode']} · {r['status']} · {len(r.get('checked', []))} kernel checked"
             f" · {len(r.get('typed', []))} typed only"]
    if "goal_sha256" in r:
        lines.append("Goal SHA-256 " + r["goal_sha256"])
    if r.get("artifact_sha256"):
        origin = "embedded only" if r.get("artifact_origin") == "embedded" else "local file supplied"
        lines.append(f"Image ({origin}) {r['artifact_sha256']}")
    if r.get("reason"):
        lines.append(r["reason"])
    return "\n".join(lines)


class View:
    def __init__(self, text: str, analysis: dict):
        self.lines = text.split("\n")
        self.data = analysis
        self.index = analysis["index"]
        self.records = {r["span"]["line"]: r for r in self.index["records"]}
        self.numbers = sorted(self.records)

    def position(self, line: int, column: int) -> dict:
        n = max(0, min(line - 1, len(self.lines) - 1))
        text = self.lines[n].removesuffix("\r")
        return {"line": n, "character": units(text[:max(0, column - 1)])}

    def bounds(self, span: dict) -> dict:
        line = span["line"]
        return {"start": self.position(line, span["column"]),
                "end": self.position(line, span["end_column"])}

    def cursor(self, pos: dict) -> tuple[int, int]:
        n, k = pos["line"], pos["character"]
        if type(n) is not int or type(k) is not int or not 0 <= n < len(self.lines) or k < 0:
            raise ValueError("invalid position")
        text = self.lines[n].removesuffix("\r")
        # Only lexically valid (ASCII) records have a token index.
        return n+1, min(k, units(text))+1

    def token(self, line, col):
        row = self.records.get(line)
        if row:
            for i, token in enumerate(row["tokens"]):
                s = token["span"]
                if s["column"] <= col < s["end_column"]:
                    return i, token
        return None, None

    def ref(self, token):
        return next((r for r in self.index["references"] if r["span"] == token["span"]), None)

    def definition(self, pos: dict, uri: str):
        _, token = self.token(*self.cursor(pos))
        if token and (ref := self.ref(token)) and ref.get("definition"):
            return {"uri": uri, "range": self.bounds(ref["definition"])}
        return None

    def rules_at(self, line):
        # Registered signatures are shared. Specialized rules follow the
        # applications in order and can differ at every call site.
        if self.data["profile"] == "reviewed":
            return self.data["rules"]
        return [dict(r, arguments=a["arguments"])
                for a, r in zip(self.data["applications"], self.data["rules"], strict=True)
                if a["span"]["line"] == line]

    def symbols(self) -> list:
        kinds = {"module": 2, "contract": 11, "target": 11, "trace": 18, "branch": 23,
                 "certificate": 14, "candidates": 18, "schedule": 18}
        return [{"name": s["name"], "kind": kinds.get(s["kind"], 12), "detail": s["kind"],
                 "range": self.bounds(s["declaration"]), "selectionRange": self.bounds(s["span"])}
                for s in self.index["symbols"]]

    def diagnostics(self, report: dict | None = None) -> list:
        out = []

        def add(issue, phase, advisory=False):
            span = issue.get("span") or {"line": 1, "column": 1, "end_column": 1}
            message = issue["reason"]
            if issue.get("hint"):
                message += "\n" + issue["hint"]
            if issue.get("affected"):
                message += "\nAffected " + ", ".join(issue["affected"])
            if phase != "analysis":
                message += (f"\n{len(issue.get('checked', []))} kernel checked"
                            f" · {len(issue.get('typed', []))} typed only")
            if advisory:
                message = "After the gap · advisory only\n" + message
            out.append({"range": self.bounds(span), "severity": 2 if advisory else 1,
                        "source": "Entalith", "code": phase, "message": message,
                        "data": {k: issue[k] for k in ("index", "required", "affected", "step") if k in issue}})

        # The selected goal can change the first issue. Retain separate
        # advisory diagnostics without extending the kernel prefix.
        if report and report["code"]:
            add(report, report["mode"])
            for later in report.get("advisories", []):
                add(later, "advisory", True)
        else:
            for issue in self.data["issues"]:
                add(issue, "analysis")
                for later in issue.get("advisories", []):
                    add(later, "advisory", True)
        return out

    def hover(self, pos: dict, report: dict | None):
        line, col = self.cursor(pos)
        i, token = self.token(line, col)
        if token is None:
            return None
        row = self.records[line]
        ref = self.ref(token)
        text = token["text"]
        info = []
        if ref and ref["definition"]:
            info.append(f"{ref['role']} {text} · line {ref['definition']['line']}")
        if row["proof"] and i == 3:
            for rule in self.rules_at(line):
                if rule["rule"] == text:
                    info.append(signature(rule))
        for idx, a in enumerate(self.data["applications"]):
            if a["span"]["line"] != line:
                continue
            state = progress(a, idx, report)
            info.append(f"{a['label']} = {a['rule']} → {a['result']} · {state}")
            info.append(a["theorem"])
            for p in a["premises"]:
                if p["span"] == token["span"] or (i == 3 and p["state"] != "matched"):
                    supplied = (f"{p['argument']} supplies {p['supplied']}" if p["supplied"] else
                                f"{p['argument']} unresolved" if p["argument"] else "missing")
                    info.append(f"Slot {p['index']} · {a['rule']}.{p['slot']} requires {p['required']}"
                                f" · {supplied}")
                    info.append("Earlier evidence · " + (", ".join(p["candidates"]) or "none"))
                    if options := providers(self.data, a, p["index"]):
                        info.append("Matching rules · " + ", ".join(options))
        for event in self.data["events"]:
            if event["span"]["line"] == line:
                uses = ", ".join(event["applications"])
                rule = "dispatch" if self.data["profile"] == "sampling" else "execute"
                info.append(f"Event {event['index']+1} of {len(self.data['events'])} → {rule} ({uses})")
        if study := self.data.get("sampling"):
            if row["proof"] or row["tokens"][0]["text"] in ("contract", "schedule"):
                if study["route"] == "direct":
                    info.append("Preview · direct exclusion")
                elif study["charges"] is not None:
                    info.append(f"Preview · reservations {study['charges']}/{study['budget']}")
                info.append("Preview · " + study["summary"])
            for candidate in study["candidates"]:
                if candidate["span"]["line"] == line:
                    info.append("Calibration · " + candidate["detail"])
            for state in study["records"]:
                if state["span"]["line"] == line:
                    info.append("Before · " + state["before"]["detail"])
                    if "refusal" in state:
                        info.append("Refused · " + state["refusal"])
                    else:
                        info.append("After · " + state["after"]["detail"])
        for issue in self.data["issues"]:
            if issue["span"]["line"] == line:
                info.append(issue["reason"])
        if not info:
            for s in self.index["symbols"]:
                if s["span"] == token["span"]:
                    info.append(f"{s['kind']} {s['name']}")
        if (info or row["tokens"][0]["text"] == "contract") and self.data.get("goal"):
            info.insert(0, "Source goal · " + self.data["goal"])
        if report:
            info.append(summary(report))
        elif info:
            info.append("Analysis only · no proof checked")
        if not info:
            return None
        return {"contents": {"kind": "plaintext", "value": "\n".join(info)},
                "range": self.bounds(token["span"])}

    def completions(self, pos: dict) -> list:
        line, col = self.cursor(pos)
        row = self.records.get(line)
        role = ""
        slot = None
        options = {}

        def offer(name, detail, kind=14, priority=1):
            options.setdefault(name, {"label": name, "kind": kind, "detail": detail,
                                     "sortText": str(priority) + name})

        if row:
            for site in row["sites"]:
                if site["from"] <= col <= (site["to"] or 514):
                    role, slot = site["role"], site.get("index")
                    break
        if role == "rule":
            form = row["tokens"][0]["text"]
            for r in self.rules_at(line) + self.data["templates"]:
                if r["form"] == form or form == "derive":
                    offer(r["rule"], signature(r), 3)
        elif role in ("proof", "branch", "trace", "certificate", "schedule", "candidates"):
            premise = next((p for a in self.data["applications"] if a["span"]["line"] == line
                            for p in a["premises"] if p["index"] == slot), None)
            for s in self.index["symbols"]:
                if older(s, line, role):
                    if premise and s["name"] not in premise["candidates"]:
                        continue
                    detail = premise["required"] if premise else s["kind"]
                    offer(s["name"], f"{detail} · line {s['span']['line']}", 6)
        elif role == "challenge":
            for c in self.data["available"]:
                offer(c, "installed challenge", 9)
        elif role == "profile":
            for name in ("reviewed", "affine", "wasm", "sampling"):
                offer(name, "contract profile")
        elif row is None or len(row["tokens"]) == 1:
            j = bisect_left(self.numbers, line)
            prev = self.records[self.numbers[j-1]] if j else None
            block = ""
            if prev:
                first = prev["tokens"][0]["text"]
                block = first if first in ("trace", "certificate", "branch", "candidates", "schedule") else prev["block"]
            if not prev:
                names = ["module", "target"]
            elif block == "candidates":
                names = ["world"]
            elif block == "schedule":
                names = ["take", "cancel", "pause", "resume", "split", "witness", "narrow", "prune"]
            elif block == "trace":
                names = ["call", "trap", "byte", "write", "grow", "pages"]
            elif block == "branch":
                names = ["equation", "project", "observe"]
            elif block == "certificate":
                names = ["witness", "mix"]
            elif self.data["grammar"] == "plan":
                names = ["derive", "conclude"]
            elif first == "module":
                names = ["import"]
            elif first == "import":
                names = ["contract"]
            else:
                names = ["claim", "compose", "conclude"]
                if self.data["profile"] == "affine":
                    names += ["branch", "certificate", "bridge"]
                if self.data["profile"] == "sampling":
                    names += ["candidates", "schedule"]
                if self.data["profile"] == "wasm":
                    names = ["trace", "claim", "conclude"]
            for name in names:
                offer(name, "keyword")
        return list(options.values())
