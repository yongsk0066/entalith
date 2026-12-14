"""Source-level controls and their required diagnostic fragments."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import re

from evidence import Submission
from goals import Goal
from replay import ROOT, Review, digest, read_plan


def contract(name):
    return read_plan(ROOT / "contracts" / f"{name}.ent")


def goal(review, name):
    if name in review.challenges:
        return Goal.select(review, name)
    return Goal.select(review, str(ROOT / "goals" / f"{name}.json"))


def image_bytes(review, subject="Product"):
    rows = re.findall(rb"^  0x([0-9a-f]+)", review.sources[f"review/{subject}Image.lean"], re.M)
    marked = b"".join(bytes.fromhex(row.decode())[::-1] for row in rows)
    if marked[-1] != 1:
        raise AssertionError("image marker")
    return marked[:-1]


@dataclass(frozen=True)
class Case:
    name: str
    group: str
    submission: Submission
    code: int
    reason: str = ""
    token: str = ""


def replace(text, before, after):
    if before not in text:
        raise AssertionError(f"missing mutation target {before!r}")
    return text.replace(before, after, 1)


def cases(review: Review, upstream: bool, image: bytes, tiny: bytes, *, actual_first=False):
    rows = []

    def case(name, target, source, code=0, reason="", token="", *, group="syntax",
             check=False, artifact=None):
        g = goal(review, target) if isinstance(target, str) else target
        item = Submission(g, source, artifact, check)
        rows.append(Case(name, group, item, code, reason, token))

    r = contract("recovery")
    c = contract("covered")
    p = contract("parity")
    f = contract("product")
    for name, target in (("covered", "reader17"), ("exclude", "reader17"),
                         ("conflict", "reader18"), ("unique", "unique"),
                         ("recovery", "recovery"), ("parity", "parity"),
                         ("telemetry", "telemetry"), ("product", "product")):
        case(name, target, contract(name), group="example")
    for key, subject in (("repeat", "Product"), ("accumulate", "Accumulator")):
        source = contract(key)
        data = image_bytes(review, subject)
        case(key, key, source, group="example", artifact=data)
        without_frame = source.replace("claim stable using frame;", "")
        case(key + "-without-frame", key, replace(without_frame, "call, stable, call", "call"),
             2, f"compose.frame requires {subject}.Stable", group="semantic")
        case(key + "-frame-mismatch", key, replace(without_frame, "call, stable, call", "call, call, call"),
             1, f"compose.frame requires {subject}.Stable", group="semantic")
        case(key + "-artifact", key, source, 1, "artifact differs", group="semantic",
             artifact=data[:-1] + bytes([data[-1] ^ 1]))
    trace_cases(review, case, tiny, actual_first)
    gate = contract("gate")
    case("gate", "gate", gate, group="example")
    family = contract("family")
    case("family", "telemetry", family, group="example")
    case("paused", "reader17", contract("paused"), 2, "join.branchB requires Reader.Right", ")",
         group="example")
    case("stale", "reader17", contract("stale"), 1, "b proves Reader.RightLater", "b",
         group="example")
    if upstream:
        case("upstream", "qristal17", contract("upstream"), group="example")

    case("crlf", "reader17", c.replace("\n", "\r\n"))
    case("bare-cr", "reader17", c.rstrip() + "\r", 3, "expected ASCII", "\r")
    case("bare-cr-comment", "reader17", c + "--last\r", 3, "expected ASCII", "\r")
    case("tabs", "reader17", c.replace(" ", "\t"))
    case("whole-line-comment", "reader17", "-- by exact a\n" + c)
    case("no-final-newline", "reader17", c.rstrip())
    case("second-witness", "recovery", replace(r, "witness 100", "witness 011"))
    case("typed-only", "recovery", r, check=True)
    case("typed-bad-witness", "recovery", replace(r, "witness 100", "witness 101"), check=True)
    case("no-module", "reader17", c.split("\n", 1)[1], 3, "expected module")
    case("no-import", "reader17", replace(c, "import reviewed reader17;\n", ""),
         3, "expected import")
    case("no-interpretation", "reader17", replace(c, " = Reader.GlobalBytes", ""),
         3, "explicit interpretation")
    case("host-command", "reader17", replace(c, "claim seen", "#eval 1\nclaim seen"),
         3, "unexpected character", "#")
    case("host-term", "reader17", replace(c, "using witness;", "using by exact witness;"),
         3, "malformed rule arguments", "exact")
    case("trailing-record", "reader17", c + "claim hidden using witness;\n",
         3, "trailing declaration")
    case("duplicate", "reader17", replace(c, "claim real", "claim seen"),
         3, "duplicate name", "seen")
    case("forward-reference", "reader17", replace(c, "join(seen,", "join(answer,"),
         3, "needs earlier proof", "answer")
    case("disconnected", "reader17", replace(c, "claim seen", "claim other using right;\nclaim seen"),
         3, "unreachable step other")
    case("unregistered", "reader17", replace(c, "using right", "using guess"),
         1, "unregistered rule guess", "guess")
    case("missing-terminator", "reader17", replace(c, "conclude answer;", "conclude answer"),
         3, "expected conclude name;", "conclude answer")
    case("wrong-keyword", "reader17", replace(c, "conclude answer;", "finish answer;"),
         3, "expected a declaration", "finish")
    case("no-conclusion", "reader17", c.split("conclude")[0], 2, "missing conclusion")
    case("extra-premise", "reader17", replace(c, "parts, a, b)", "parts, a, b, seen)"),
         3, "no premise for seen", "seen")
    case("claim-for-join", "reader17", replace(c, "compose answer", "claim answer"),
         3, "requires a compose step")
    case("unknown-rule-form", "recovery", replace(r, "bridge left", "compose left"),
         3, "unsupported affine step")
    case("unclosed", "recovery", r.split("}")[0], 3, "unclosed declaration")
    case("invalid-bits", "recovery", replace(r, "110 =", "11x ="), 3, "literal bits", "11x")
    case("implicit-width", "recovery", replace(r, "witness 100", "witness 10"),
         3, "expected 3 bits", "10")
    case("noncanonical-epoch", "recovery", replace(r, "at 17", "at 017"),
         3, "canonical decimal", "017")
    case("missing-witness", "parity", replace(p, "  witness 10;\n  mix 1;\n", ""),
         2, "needs a feasible witness")
    case("missing-mix", "parity", replace(p, "  mix 1;\n", ""), 2, "needs a mix row")
    case("duplicate-id", "recovery", replace(r, "east id 18", "east id 17"),
         3, "duplicate branch identifier", "17")
    case("unknown-certificate", "recovery", replace(r, "factor(l)", "factor(missing)"),
         3, "one declared certificate", "missing")
    case("no-certificate", "parity", p[:p.index("certificate")] + p[p.index("claim stable"):],
         3, "requires one declared certificate")
    case("solver-import", "reader17", replace(c, "import reviewed reader17", "import Lean"),
         3, "expected import")
    case("line-limit", "reader17", "--" + "a" * 511 + "\n" + c, 3, "line exceeds")
    case("record-limit", "reader17", "a\n" * 257, 3, "more than 256 records")
    case("step-limit", "reader17", c.split("claim seen")[0] +
         "".join(f"claim x{i} using witness;\n" for i in range(65)), 3, "more than 64")
    case("image", "product", f, artifact=image)

    joined = r[:r.index("claim a")] + "compose result using agree over branches;\nconclude result;\n"
    case("iterate", "recovery", joined)
    case("reverse-certificates", "recovery",
         joined[:joined.index("certificate l")] +
         joined[joined.index("certificate r"):joined.index("compose result")] +
         joined[joined.index("certificate l"):joined.index("certificate r")] +
         joined[joined.index("compose result"):])
    case("missing-first", "recovery", joined[:joined.index("certificate l")] +
         joined[joined.index("certificate r"):], 2, "agree.west requires", "branches")
    behind = joined[:joined.index("certificate l")] + joined[joined.index("certificate r"):]
    case("bad-after-gap", "recovery", replace(behind, "witness 11;", "witness 00;"),
         2, "agree.west requires", "branches")
    case("gaps", "recovery", joined[:joined.index("certificate l")] +
         joined[joined.index("compose result"):], 2, "agree.west requires", "branches")
    case("missing-last", "recovery", joined[:joined.index("certificate r")] +
         joined[joined.index("compose result"):], 2, "agree.east requires", "branches")
    case("unused-certificate", "recovery", r[:r.index("claim b")] +
         "compose result using agree(left);\nconclude result;\n", 3, "unused certificate r", "r")
    case("mixed-forms", "recovery", replace(r, "agree(left, right)", "agree over branches"),
         3, "only proof step")
    case("unknown-iterator", "reader17", replace(c, "join(seen, real, all, parts, a, b)",
         "agree over branches"), 3, "requires the affine import", "over")
    case("generated-bad-witness", "telemetry", replace(family, "witness 011", "witness 001"),
         1, "witness does not satisfy", "001", group="semantic")

    # Contradictory alternatives count towards coverage, never existence.
    folded = gate[:gate.index("claim actual")] + "compose whole using agree over branches;\nconclude whole;\n"
    case("gate-expanded", "gate", folded)
    swapped = deepcopy(goal(review, "gate").description)
    swapped["branches"].reverse()
    late = (folded[:folded.index("branch live")] +
            folded[folded.index("branch dead"):folded.index("certificate on")] +
            folded[folded.index("branch live"):folded.index("branch dead")] +
            folded[folded.index("certificate on"):])
    case("gate-swapped", Goal(swapped), late)
    case("missing-refutation", "gate", replace(gate, "  mix 11;\n", ""), 2, "needs a contradiction row")
    case("extra-refutation", "gate", replace(gate, "  mix 11;", "  mix 11;\n  mix 10;"),
         3, "exactly one contradiction row")
    case("refutation-with-input", "gate", replace(gate, "mix 11;", "witness 10;"),
         3, "expected mix bits")
    case("refutation-width", "gate", replace(gate, "mix 11;", "mix 1;"), 3, "expected 2 bits", "1")
    case("omitted-refutation", "gate", folded[:folded.index("certificate absent")] +
         folded[folded.index("compose whole"):], 2, "agree.dead requires", "branches")
    case("wrong-refutation", "gate", replace(gate, "mix 11;", "mix 10;"),
         1, "must derive 0 = 1", "10", group="semantic")
    case("zero-refutation", "gate", replace(folded, "mix 11;", "mix 00;"),
         1, "must derive 0 = 1", "00", group="semantic")
    case("stale-refutation", "gate", replace(gate, "dead at 5", "dead at 6"),
         1, "belongs to epoch 6", "6", group="semantic")
    case("wrong-rule", "gate", replace(gate, "contradiction(absent)", "factor(absent)"),
         1, "absent requires contradiction", "factor", group="semantic")
    case("observe-contradiction", "gate",
         replace(gate, "compose whole using agree(actual, empty);",
                 "bridge forged using observe(empty);\ncompose whole using agree(actual, forged);"),
         1, "proves impossibility", "observe", group="semantic")
    case("empty-for-live", "gate", replace(gate, "agree(actual, empty)", "agree(empty, actual)"),
         1, "agree.live requires Aligned live", "empty", group="semantic")
    dead = deepcopy(swapped)
    del dead["branches"][1]
    dead_only = (late[:late.index("branch live")] + late[late.index("certificate absent"):])
    case("no-sample", Goal(dead), dead_only,
         1, "agree needs a feasible branch", "agree", group="semantic")
    # Supply an impossible claim about a feasible branch. A real witness on
    # another branch must never justify dropping the feasible alternative.
    live = deepcopy(goal(review, "gate").description)
    live["branches"][1]["rhs"] = "00"
    changed = replace(gate, "  equation 1 = 0;\n  equation 1 = 1;",
                      "  equation 1 = 0;\n  equation 1 = 0;")
    case("false-omission", Goal(live), changed,
         1, "must derive 0 = 1", "11", group="semantic")

    # Mutations preserve the grammar. Some also change the independent
    # target to exercise the mathematical check past the identity gate.
    for name, before, after, reason, token in (
        ("output", "unique bits 00", "unique bits 01", "output differs", "01"),
        ("branch", "west id 17", "west id 19", "branch identity", "19"),
        ("equation", "equation 110", "equation 010", "equation row 0", "010"),
        ("rhs", "110 = 1", "110 = 0", "equation bit 0", "0"),
        ("projection", "project 101", "project 100", "projection row 0", "100"),
        ("offset", "101 xor 1", "101 xor 0", "projection bit 0", "0"),
        ("observation", "observe 10", "observe 11", "observation row 0", "11"),
        ("bias", "observe 10 xor 0", "observe 10 xor 1", "observation bit 0", "1"),
        ("witness", "witness 100", "witness 101", "witness does not satisfy", "101"),
        ("combination", "mix 11", "mix 01", "reconstruct projection row 0", "01"),
        ("projected-value", "gives 00", "gives 10", "disagrees with the projection", "10"),
        ("stale-certificate", "west at 17", "west at 18", "belongs to epoch 18", "18"),
        ("swapped", "agree(left, right)", "agree(right, left)", "agree.west requires", "right"),
        ("raw-at-join", "bridge left using observe(a);", "", "agree.west requires", "a"),
    ):
        mutated = replace(r, before, after)
        if name == "raw-at-join":
            mutated = replace(mutated, "agree(left,", "agree(a,")
        case(name, "recovery", mutated, 1, reason, token, group="semantic")

    case("stale-epoch", "recovery", r.replace("at 17", "at 18"), 1, "expected epoch 17", "18",
         group="semantic")
    case("same-value-wrong-branch", "recovery", r[:r.index("certificate r")] +
         "claim a using factor(l);\nbridge left using observe(a);\n"
         "compose result using agree(left, left);\nconclude result;\n",
         1, "agree.east requires", "left", group="semantic")
    incomplete = r[:r.index("certificate r")] + r[r.index("claim a"):r.index("claim b")]
    case("missing-view", "recovery", incomplete + "compose result using agree(left);\nconclude result;\n",
         2, "agree.east requires Aligned east", ")", group="semantic")
    changed = deepcopy(goal(review, "recovery").description)
    changed["branches"][1]["bias"] = "01"
    case("changed-decoder", Goal(changed),
         replace(r, "observe 10 xor 1", "observe 10 xor 0"), 1,
         "east does not map the certified value", group="semantic")
    case("wrong-observed-value", "parity", replace(p, "observes 1", "observes 0"),
         1, "observes different bits", "0", group="semantic")
    case("wrong-observed-mix", "parity", replace(p, "mix 1", "mix 0"),
         1, "reconstruct observation row 0", "0", group="semantic")
    case("double-view", "parity", replace(p, "compose output using agree(stable)",
         "bridge again using observe(stable);\ncompose output using agree(again)"),
         1, "already gives an observation", group="semantic")
    case("wrong-import", "reader18", c, 1, "expected import reviewed reader18", "reader17",
         group="semantic")
    case("profile", "reader17", r, 1, "expected import reviewed reader17", group="semantic")
    case("weaker-root", "reader17", replace(c, "Reader.GlobalBytes", "Reader.Left"),
         1, "expected interpretation Reader.GlobalBytes", "Reader.Left", group="semantic")
    case("conclude-part", "reader17", c[:c.index("claim real")] + "conclude seen;\n",
         1, "received Reader.Witness", group="semantic")
    case("changed-image", "product", f, 1, "artifact differs", group="semantic",
         artifact=image[:-1] + bytes([image[-1] ^ 1]))
    case("forged-header", "product", "not a proof", 1, "artifact differs", group="semantic",
         artifact=image + b"\0")
    return rows


def trace_cases(review, case, tiny, actual_first):
    """Change just the source, then change both it and the independent goal."""
    data = image_bytes(review, "Accumulator")
    s, n = contract("session"), contract("neighbor")
    session, edge = goal(review, "session"), goal(review, "neighbor")
    case("session", session, s, group="example", artifact=data)
    case("neighbor", edge, n, group="example", artifact=tiny)

    def change(key, old, new, code, reason):
        case(key, edge, replace(n, old, new), code, reason, group="trace", artifact=tiny)

    change("wasm-import", "import wasm;", "import affine;", 3, "trace requires import wasm")
    change("wasm-export", "invoke neighbor", "invoke other", 1, "export differs")
    change("wasm-abi", "i32_i32_to_i32", "i64_to_i32", 1, "expected ABI")
    change("wasm-build", "hand_v1", "hand_v2", 1, "build label differs")
    change("wasm-step", "execute(edge)", "execute(other)", 3, "execute(edge)")
    change("wasm-certificate", "trace edge", "certificate edge", 3, "affine declarations")
    change("wasm-trailing", "trace edge", "trace edge more", 3, "expected trace name")
    change("wasm-number", "grow 1", "grow 01", 3, "canonical decimal")
    change("wasm-word", "trap 65535", "trap 4294967296", 3, "canonical decimal")
    change("wasm-byte", "value 255", "value 256", 3, "canonical decimal")
    change("wasm-reordered", "grow 1;", "pages 1;", 1, "event differs")
    change("wasm-gap", "grow 1;", "", 1, "event count differs")
    change("wasm-short", "conclude evidence;", "", 2, "missing conclusion")
    change("wasm-syntax", "trap 65535", "jump 65535", 3, "expected call")
    case("wasm-wrong-profile", edge, contract("product"), 1, "expected import wasm",
         group="trace", artifact=tiny)

    def submit(key, source, target, binary, code=0, reason="", *, check=False):
        obj = dict(deepcopy(target), image_sha256=digest(binary))
        case(key, Goal(obj), source, code, reason, check=check,
             group="trace", artifact=binary)

    submit("relabeled", n.replace("hand_v1", "hand_v2"), dict(edge.description, build="hand_v2"), tiny)
    submit("wasm-magic", n, edge.description, b"!" + tiny[1:], 1, "does not decode")
    submit("wasm-trailing-zero", n, edge.description, tiny + b"\0", 1, "does not decode")
    submit("wasm-unsupported", n, edge.description, tiny.replace(b"\x3a", b"\x36"), 1,
           "does not decode")
    submit("wasm-data", n, edge.description, tiny[:-1] + b"+", 1, "expected return")
    fixed = deepcopy(edge.description)
    fixed["events"][0][3] = 43
    submit("wasm-new-byte", n.replace("returns 42", "returns 43"), fixed, tiny[:-1] + b"+")
    for key, index, old, new, event, reason in [
        ("wasm-rollback", 3, "equals 3", "equals 0", ["byte", 65535, 0], "expected 0, observed 3"),
        ("wasm-no-trap", 2, "trap 65535 259", "call 65535 259 returns 0",
         ["call", 65535, 259, 0], "expected return 0, observed a trap"),
        ("wasm-false-trap", 0, "call 0 12 returns 42", "trap 0 12", ["trap", 0, 12], "did not trap, returned 42"),
        ("wasm-grow", 4, "grow 1", "grow 65536", ["grow", 65536], "growth exceeds"),
        ("wasm-oob", 6, "write 65536", "write 131072", ["write", 131072, 255], "write is out"),
        ("wasm-pages", 4, "grow 1", "pages 2", ["pages", 2], "page count 2, observed 1"),
    ]:
        raw = deepcopy(edge.description)
        raw["events"][index] = event
        submit(key, replace(n, old, new), raw, tiny, 1, reason)
    submit("wasm-typed", n, edge.description, tiny[:-1] + b"+", check=True)

    broken = deepcopy(session.description)
    broken["events"][7] = ["write", 1048576, 0]
    broken_source = replace(s, "write 1049345 value 77", "write 1048576 value 0")
    revised = deepcopy(broken)
    for i in (8, 9):
        revised["events"][i][-1] = 29
    revised["events"][10][-1] = 0
    pair = [
        ("wasm-table", broken_source, broken, data, 1, "expected return 28, observed 29"),
        ("wasm-actual", broken_source.replace(" 28;", " 29;").replace("equals 77", "equals 0"),
         revised, data),
    ]
    for args in reversed(pair) if actual_first else pair:
        submit(*args)
