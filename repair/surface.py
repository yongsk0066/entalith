"""Precise edits over records and token ranges supplied by the Lean reader."""
from __future__ import annotations

from dataclasses import dataclass
from difflib import unified_diff

from replay import PLAN_LIMIT
from repair.graph import Graph


@dataclass(frozen=True)
class Edit:
    start: int
    old: str
    new: str


def apply(text: str, edits: tuple[Edit, ...]) -> str:
    """Copy every gap verbatim, including tabs, comments and line endings."""
    chunks, cursor, previous = [], 0, -1
    for e in sorted(edits, key=lambda e: e.start):
        if (e.start <= previous or e.start < cursor or e.start > len(text)
                or text[e.start:e.start + len(e.old)] != e.old or e.old == e.new):
            raise ValueError("ambiguous, overlapping or stale edit")
        chunks.extend((text[cursor:e.start], e.new))
        previous, cursor = e.start, e.start + len(e.old)
    result = "".join([*chunks, text[cursor:]])
    if not edits or text == result or not result.isascii() or len(result) > PLAN_LIMIT:
        raise ValueError("empty or out-of-bounds change")
    return result


@dataclass(frozen=True)
class Draft:
    route: str
    detail: str
    edits: tuple[Edit, ...]


def difference(before: str, after: str) -> str:
    # Edits preserve the original final terminator. Display with LF on all hosts.
    return "\n".join(unified_diff(before.splitlines(), after.splitlines(),
                                  "saved", "proposed", n=2, lineterm=""))


class Source:
    """One strict ASCII document. Coordinates from analysis are one-based and half open."""

    def __init__(self, text: str, analysis: dict):
        if not text.isascii() or analysis.get("binding") != "independent":
            raise ValueError("select an independent goal for the saved source")
        self.text = text
        self.data = analysis
        self.graph = Graph.build(text, analysis)
        self.rows = analysis["index"]["records"]
        self.records = {r["span"]["line"]: r for r in self.rows}
        self.names = {s["name"] for s in analysis["index"]["symbols"]}
        self.proofs = [r for r in self.rows if r["proof"]]
        self.lines = text.splitlines(keepends=True)
        self.offsets = []
        cursor = 0
        for line in self.lines:
            self.offsets.append(cursor)
            cursor += len(line)

    def offset(self, span: dict) -> int:
        return self.offsets[span["line"] - 1] + span["column"] - 1

    def token(self, token: dict, new: str) -> Edit:
        return Edit(self.offset(token["span"]), token["text"], new)

    def _remove_line(self, line: int) -> Edit:
        # Lean records occupy a complete line. The token span omits both
        # indentation and the terminator. Preserve the surrounding lines.
        return Edit(self.offsets[line - 1], self.lines[line - 1], "")

    def drop(self, line: int) -> Edit:
        if not self.records[line]["proof"]:
            raise ValueError("expected an unused proof step")
        return self._remove_line(line)

    def drop_equation(self, line: int) -> Edit:
        row = self.records[line]
        if row["block"] != "branch" or row["tokens"][0]["text"] != "equation":
            raise ValueError("expected a branch equation")
        return self._remove_line(line)

    def insert(self, row: dict, declarations: list[str]) -> Edit:
        index = row["span"]["line"] - 1
        old = self.lines[index]
        indent = old[:row["span"]["column"] - 1]
        end = "\r\n" if old.endswith("\r\n") else "\n"
        return Edit(self.offsets[index], "", "".join(indent + s + end for s in declarations))

    def append_arguments(self, row: dict, names: list[str]) -> Edit:
        """Insert after the final argument, or after the rule name in a bare application."""
        tokens = row["tokens"]
        has_args = tokens[-2]["text"] == ")"
        last = tokens[-3] if has_args else tokens[3]
        text = ", ".join(names)
        insertion = ", " + text if has_args else "(" + text + ")"
        return Edit(self.offset(last["span"]) + len(last["text"]), "", insertion)

    def fixed(self, *, omit_steps=()) -> list[str]:
        """Ordered context outside the evidence records and separately checked proof steps."""
        editable = {r["span"]["line"] for r in omit_steps if r["proof"]}
        certificate = False
        for row in self.rows:
            keyword = row["tokens"][0]["text"]
            if self.data["profile"] == "affine":
                certificate = certificate or keyword == "certificate"
                if certificate:
                    editable.add(row["span"]["line"])
                    certificate = keyword != "}"
            elif row["proof"]:
                editable.add(row["span"]["line"])
        return [text for i, text in enumerate(self.lines, 1) if i not in editable]


def fresh(used: set[str], stem: str) -> str:
    name, i = stem[:64], 0
    while name in used:
        i += 1
        name = stem[:64-len(str(i))] + str(i)
    used.add(name)
    return name


def providers(view: dict, node: dict, index: int) -> list[str]:
    """Read the registered type matches for the focused application only."""
    focus = view.get("focus") or {}
    if focus.get("label") == node["label"]:
        for choice in focus["choices"]:
            if choice["rule"] == node["rule"]:
                return choice["premises"][index]["providers"]
    return []
