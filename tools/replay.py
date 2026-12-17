#!/usr/bin/env python3
"""Stage approved Lean inputs in an empty directory and replay a data-only plan."""
from __future__ import annotations

import argparse
from collections.abc import Callable, Set
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from graphlib import TopologicalSorter
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import tomllib

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from profiles import Registry

ROOT = Path(__file__).resolve().parents[1]
POLICY = "strict-constructive"
PLAN_LIMIT = 16_384
ARTIFACT_LIMIT = 16_384


class CommandLine(argparse.ArgumentParser):
    def error(self, message: str):
        # Exit 2 is reserved for an open proof obligation.
        self.print_usage(sys.stderr)
        self.exit(3, f"{self.prog}: {message}\n")


class ReviewError(Exception):
    """An input failed to match the independent review."""


class ImportsRequired(ValueError):
    """The command needs an optional input outside the selected installation."""


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def inspect_source(label: str, data: bytes, expected: str) -> bytes:
    if digest(data) != expected:
        raise ReviewError(f"reviewed input changed: {label} (received {digest(data)})")
    return data


def regular_bytes(path: Path | str, limit: int, *, parent: int | None = None,
                  nofollow: bool = False, kind: str = "") -> bytes:
    """Read and bound the same open file description that we checked."""
    description = f"{kind} " if kind else ""
    flags = os.O_RDONLY | os.O_NONBLOCK | (os.O_NOFOLLOW if nofollow else 0)
    fd = os.open(path, flags, dir_fd=parent)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"expected a regular {description}file")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(limit + 1)
    finally:
        os.close(fd)
    if len(data) > limit:
        raise ValueError(f"{description}exceeds {limit} bytes")
    return data


def bounded_read(path: Path, kind: str, limit: int) -> bytes:
    try:
        return regular_bytes(path, limit, kind=kind)
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise ValueError(f"expected a regular {kind} file") from exc


def imports(data: bytes) -> list[str]:
    """Reviewed headers use one plain import per line, checked against Lean in tests."""
    return [line[7:].strip() for line in data.decode().splitlines() if line.startswith("import ")]


def read_plan(path: Path) -> str:
    return bounded_read(path, "plan", PLAN_LIMIT).decode("ascii")


def call(args, cwd, env=None, timeout=180) -> bytes:
    result = subprocess.run(args, cwd=cwd, env=env, check=False, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=timeout)
    if result.returncode:
        detail = (result.stdout + result.stderr).decode(errors="replace")[-2000:]
        raise RuntimeError(f"{args[0]} failed ({result.returncode}): {detail}")
    return result.stdout


@dataclass(frozen=True)
class Review:
    root: Path
    lock: dict
    identity: str
    sources: dict[str, bytes]
    challenges: dict
    profiles: Registry

    @classmethod
    def load(cls, root: Path = ROOT) -> Review:
        data = (root / "review/inputs.toml").read_bytes()
        lock = tomllib.loads(data.decode())
        if lock["schema"] != 2 or lock["policy"] != POLICY:
            raise ReviewError("unsupported review schema or policy")
        sources = {
            key: inspect_source(key, (root / key).read_bytes(), value)
            for key, value in lock["local"].items()
        }
        challenges = tomllib.loads(sources["review/challenges.toml"].decode())
        for name, case in challenges.items():
            for alias, binding in case.get("bindings", {}).items():
                fields = {"arguments", "premises", "result", "universes"}
                if (alias not in case["rules"] or not isinstance(binding, dict)
                        or set(binding) != fields
                        or not isinstance(binding["universes"], list)
                        or not all(type(n) is int and n == 0 for n in binding["universes"])
                        or not isinstance(binding["arguments"], list)
                        or not isinstance(binding["premises"], list)
                        or not all(isinstance(item, str) and item for item in [
                            *binding["arguments"], *binding["premises"], binding["result"]])):
                    raise ReviewError(f"invalid binding {name}.{alias}")
        try:
            profiles = Registry.read(sources)
        except (KeyError, ValueError) as error:
            raise ReviewError(f"invalid profile registry: {error}") from error
        return cls(root, lock, digest(data), sources, challenges, profiles)

    def request(self, target: str, plan: str, artifact: bytes | None = None) -> dict:
        if target not in self.challenges:
            raise ValueError(f"unknown challenge {target}")
        case = self.challenges[target]
        if artifact is not None and "image" not in case:
            raise ValueError(f"challenge {target} has no image")
        return {"review": {"target": target, "goal": case["goal"],
                           "moduleName": case["module"],
                           "image": case.get("image"),
                           "bindings": list(case.get("bindings", {}).items()),
                           "rules": list(case["rules"].items())}, "plan": plan,
                "artifact": list(artifact) if artifact is not None else None}

    def upstream(self, checkout: Path | None, module: str) -> bytes:
        pin = self.lock["qristal"]
        if checkout is None:
            raise ValueError(f"{module} needs --qristal with commit {pin['commit']}")
        obj = f"{pin['commit']}:formal/lean4/{module}.lean"
        data = call(["git", "--no-replace-objects", "cat-file", "blob", obj], checkout)
        return inspect_source(obj, data, pin["modules"][module])

    def resolve(self, *roots: str, upstream: Callable[[str], bytes] | None = None,
                built: Set[str] = frozenset()) -> dict[str, bytes]:
        """Use the same graph for local availability and actual compilation.

        The default is a pure query on the reviewed bytes. Only the build
        workspace supplies a reader for pinned external sources. Check the
        pinned digest here regardless of how those bytes were obtained.
        """
        sources: dict[str, bytes] = {}

        def visit(name):
            if name in sources or name in built:
                return
            path = str(module_file(name))
            if name in self.lock["qristal"]["modules"]:
                if upstream is None:
                    raise ImportsRequired(f"{name} requires --imports with approved source files")
                data = inspect_source(name, upstream(name), self.lock["qristal"]["modules"][name])
            elif path in self.sources:
                data = self.sources[path]
            else:
                raise ReviewError(f"unreviewed module {name}")
            sources[name] = data
            for dep in dependencies(data):
                visit(dep)

        for root in roots:
            visit(root)
        return sources


def installation(prefix: Path | None, review: Review) -> Path:
    if prefix is None:
        home = Path(os.environ.get("ELAN_HOME", Path.home() / ".elan"))
        toolchain = review.sources["lean-toolchain"].decode("ascii").strip()
        prefix = home / "toolchains" / toolchain.replace("/", "--").replace(":", "---")
    if not (prefix / "bin/lean").is_file():
        raise ValueError("pinned Lean is not installed here, supply --lean-prefix")
    return prefix


def dependencies(data: bytes) -> list[str]:
    return [name for name in imports(data) if name.split(".")[0] not in ("Init", "Std", "Lean")]


def module_file(module: str) -> Path:
    parts = module.split(".")
    if not all(part.isascii() and part.isidentifier() for part in parts):
        raise ReviewError(f"invalid module name {module}")
    return Path(*parts).with_suffix(".lean")


def installed_reader(directory: Path | None) -> Callable[[str], bytes] | None:
    if directory is None:
        return None
    return lambda name: bounded_read(directory / (name + ".lean"), "import", 4_194_304)


class Workspace:
    """Resolve a closed set of reviewed sources and run one selected driver."""

    def __init__(self, review: Review, work: Path, checkout: Path | None = None, *,
                 installed: Path | None = None, approved_imports: Path | None = None):
        self.review, self.work, self.checkout = review, work, checkout
        self.built: set[str] = set()
        self.offline = installed is not None
        self.approved_imports = approved_imports
        if installed is None:
            self.env = {k: v for k, v in os.environ.items()
                        if not k.startswith(("LEAN_", "LAKE_", "ELAN_TOOLCHAIN"))}
            prefix = Path(call(["lean", "--print-prefix"], review.root, self.env).decode().strip())
            self.env["PATH"] = str(prefix / "bin") + os.pathsep + self.env["PATH"]
        else:
            # No elan, Git, Lake, inherited module paths or external solver.
            prefix = installed.resolve()
            if os.pathsep in str(work) or os.pathsep in str(prefix):
                raise ReviewError("expected single directories for Lean and its module path")
            self.env = {"PATH": str(prefix / "bin"), "HOME": str(work), "TMPDIR": str(work)}
        self.env.update(LEAN_PATH=str(work), LEAN_SYSROOT=str(prefix))
        self.lean = str(prefix / "bin" / "lean")
        self.commit = call([self.lean, "--githash"], work, self.env).decode().strip()
        if self.commit != review.lock["lean_commit"]:
            raise ReviewError(f"unexpected Lean revision {self.commit}")

    def reader(self) -> Callable[[str], bytes] | None:
        if not self.offline:
            return lambda module: self.review.upstream(self.checkout, module)
        return installed_reader(self.approved_imports)

    def sources_for(self, *roots: str) -> dict[str, bytes]:
        """Resolve before building, including pinned imports requested by the reviewer."""
        return self.review.resolve(*roots, upstream=self.reader(), built=self.built)

    def stage(self, module: str, *, main: bool = False, emit_c: bool = False) -> None:
        self.compile(self.sources_for(module), main=module if main else None, emit_c=emit_c)

    def compile(self, sources: dict[str, bytes], *, main: str | None, emit_c: bool = False) -> None:
        graph = TopologicalSorter()
        for name, data in sources.items():
            if name not in self.built:
                graph.add(name, *(dep for dep in dependencies(data) if dep not in self.built))

        def compile_module(name):
            path = module_file(name)
            dest = self.work / path
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(sources[name])
            if name != main:
                flags = [] if name in self.review.lock["qristal"]["modules"] else ["-DautoImplicit=false"]
                if emit_c:
                    flags.extend(["-c", dest.with_suffix(".c")])
                call([self.lean, "-DwarningAsError=true", *flags, "-o", dest.with_suffix(".olean"),
                      str(path)], self.work, self.env)

        # Load and check every source before starting independent Lean
        # processes. Dependents see only completely built prerequisites.
        graph.prepare()
        with ThreadPoolExecutor(max_workers=3) as workers:
            while graph.is_active():
                ready = graph.get_ready()
                list(workers.map(compile_module, ready))
                graph.done(*ready)
                self.built.update(ready)

    def run_requests(self, requests: list[dict], *, language: bool) -> list[dict]:
        driver = "language.Main" if language else "audit.Main"
        return self.run_driver(driver, requests, *(item["review"]["moduleName"] for item in requests))

    def run_profile(self, name: str, schema: str, requests: list[dict], *, project: bool = False) -> list[dict]:
        profile = self.review.profiles.select(name, schema)
        rows = self.run_driver(profile.driver(project=project), requests, profile.library)
        binding = {"library": profile.library, "goal": profile.goal}
        if any(row.get("profile") != binding for row in rows):
            raise ReviewError("profile differs from the driver library or judgment")
        return rows

    def run_driver(self, driver: str, requests: list[dict], *modules: str) -> list[dict]:
        self.stage(driver, main=True)
        for module in modules:
            self.stage(module)
        return self.invoke(driver, requests, self.work)

    def invoke(self, driver: str, requests: list[dict], scratch: Path) -> list[dict]:
        payload = scratch / "requests.json"
        payload.write_text(json.dumps(requests), encoding="ascii")
        raw = call([self.lean, "-DautoImplicit=false", "-DwarningAsError=true", "--run",
                    module_file(driver), payload], self.work, self.env)
        reports = [json.loads(line) for line in raw.splitlines()]
        if len(reports) != len(requests):
            raise RuntimeError("unexpected number of replay reports")
        return reports

    def replay(self, requests: list[dict]) -> list[dict]:
        replies = self.run_requests(requests, language=False)
        reports = []
        for item, reply in zip(requests, replies, strict=True):
            if json.dumps(reply.get("input"), sort_keys=True) != json.dumps(item, sort_keys=True):
                raise ReviewError("decoded plan request differs from the submission")
            report = reply["report"]
            reports.append(report)
            target = item["review"]["target"]
            report.update(target=target, goal=item["review"]["goal"],
                          scope=self.review.challenges[target]["scope"],
                          policy=POLICY, lean=self.commit, review_sha256=self.review.identity,
                          plan_sha256=digest(item["plan"].encode()))
            if item["artifact"] is not None:
                report.update(artifact_sha256=digest(bytes(item["artifact"])),
                              artifact_bytes=len(item["artifact"]))
                if not report["code"] and report.get("matched_image") != item["review"]["image"]:
                    raise ReviewError("missing artifact comparison")
        return reports


def render(report: dict) -> str:
    status = ["ACCEPTED", "REJECTED", "OPEN", "INVALID"][report["code"]]
    lines = [f"{status}  {report['target']}  {report['goal']}", report["scope"]]
    if reason := report.get("reason"):
        prefix = f"line {report['line']}  " if report.get("line") else ""
        lines.append(prefix + reason)
    if report.get("path"):
        lines.append("via     " + " -> ".join(report["path"]))
    if image := report.get("matched_image"):
        lines.append(f"matched {image}  {report['artifact_sha256']}")
    if "dependencies" in report:
        lines.extend(["rules   " + ", ".join(report["used"]),
                      f"closure {len(report['statement'])} statement, "
                      f"{len(report['dependencies'])} total declarations",
                      "axioms  " + (", ".join(report["axioms"]) or "none")])
    if report["code"] and report.get("checked"):
        lines.append("checked prefix  " + ", ".join(report["checked"]))
    lines.append(f"review  {report['review_sha256']}  {report['policy']}")
    return "\n".join(lines)


def main() -> int:
    parser = CommandLine(description=__doc__, allow_abbrev=False)
    parser.add_argument("challenge", help="reviewer-selected name from review/challenges.toml")
    parser.add_argument("plan", type=Path, help="restricted derivation file")
    parser.add_argument("--qristal", type=Path, help="local Git object source for optional cases")
    parser.add_argument("--artifact", type=Path, help="compare exact file bytes with a reviewed image")
    parser.add_argument("--json", action="store_true", help="include full dependency lists")
    args = parser.parse_args()
    try:
        review = Review.load()
        data = bounded_read(args.artifact, "artifact", ARTIFACT_LIMIT) if args.artifact else None
        request = review.request(args.challenge, read_plan(args.plan), data)
        with tempfile.TemporaryDirectory(prefix="entalith-") as tmp:
            [report] = Workspace(review, Path(tmp), args.qristal).replay([request])
        print(json.dumps(report, sort_keys=True) if args.json else render(report))
        return report["code"]
    except (ReviewError, OSError, ValueError, RuntimeError, KeyError, subprocess.TimeoutExpired) as exc:
        code = 1 if isinstance(exc, ReviewError) else 3
        if args.json:
            print(json.dumps({"code": code, "reason": str(exc)}))
        else:
            print(f"Review stopped: {exc}", file=sys.stderr)
        return code


if __name__ == "__main__":
    raise SystemExit(main())
