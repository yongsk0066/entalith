"""Fixed file inputs for the edit sequence. Each consumer reads its own files."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLI = ROOT / "bin/entalith"
sys.path[:0] = [str(ROOT / name) for name in ("tools", "experiments/sampling", "experiments/wasm")]
from evidence import Submission
from fixtures import image
from goals import Goal, canonical
from images import neighbor
from replay import Review as Review, digest as digest


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


@dataclass(frozen=True)
class Edit:
    label: str
    status: str
    source: Path
    expect: str
    artifact: Path | None = None

    @property
    def mode(self):
        return "check" if self.status == "TYPED" else "verify"

    def read(self, review):
        return Submission(Goal.select(review, self.expect), self.source.read_bytes().decode("ascii"),
                          self.artifact.read_bytes() if self.artifact else None, self.mode == "check")

    def options(self):
        extra = ["--artifact", self.artifact] if self.artifact else []
        return ["--expect", self.expect, "--json", *extra]

    def command(self, dest):
        fields = dict(source=str(self.source), mode=self.mode, expect=self.expect)
        if self.artifact:
            fields["artifact"] = str(self.artifact)
        if self.mode == "verify":
            fields["bundle"] = str(dest)
        return canonical(fields) + b"\n"


def materialize(home: Path) -> list[Edit]:
    home.mkdir()
    for name, data in (("sampling", image()), ("neighbor", neighbor())):
        (home / f"{name}.wasm").write_bytes(data)
    edits = []

    def add(label, path, goal, status="ACCEPTED", artifact=None, change=None):
        source = home / f"{label}.ent"
        body = (ROOT / f"contracts/{path}.ent").read_bytes()
        expect = "reader17" if goal == "reader17" else str(ROOT / f"goals/{goal}.json")
        if change:
            before, after = change
            require(body.count(before) == 1, f"{label} source changed")
            body = body.replace(before, after)
        if label in ("changed", "band"):
            description = json.loads(Path(expect).read_bytes())
            if label == "changed":
                require(description["events"][3][2] == 3, "trace goal changed")
                description["events"][3][2] = 0
            else:
                require(description["observed"] == [20, 20], "sampling goal changed")
                description["observed"] = [19, 21]
            expect = str(home / f"{label}.json")
            Path(expect).write_bytes(canonical(description))
        source.write_bytes(body)
        edits.append(Edit(label, status, source, expect, home / f"{artifact}.wasm" if artifact else None))

    reader = "sampling/reader"
    add("reader", "covered", "reader17")
    add("neighbor", "neighbor", "neighbor", artifact="neighbor")
    add("paused", "sampling/paused", reader, "OPEN", "sampling")
    add("parity", "parity", "parity")
    add("stale", "stale", "reader17", "REJECTED")
    add("direct", "sampling/direct", reader, artifact="sampling")
    add("changed", "neighbor", "neighbor", "REJECTED", "neighbor",
        (b"byte 65535 equals 3;", b"byte 65535 equals 0;"))
    add("typed", "covered", "reader17", "TYPED")
    add("early", "sampling/early", reader, artifact="sampling")
    add("refuted", "sampling/refuted", "sampling/refuted", "REJECTED", "sampling")
    add("newline", "covered", "reader17", change=(b"module Reader;", b"module Reader;\r\n"))
    add("band", "sampling/early", reader, artifact="sampling", change=(b"band 20 20", b"band 19 21"))
    add("neighbor2", "neighbor", "neighbor", artifact="neighbor")
    add("reader2", "covered", "reader17")
    add("early2", "sampling/early", reader, artifact="sampling")
    return edits
