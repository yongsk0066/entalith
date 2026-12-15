"""Capture a flat, reviewer-selected project without following an author path."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import re
import stat

from goals import GOAL_LIMIT, OBSERVATION, Goal, canonical, decode, fields
from replay import PLAN_LIMIT, ReviewError, digest

PROJECT = "entalith.project/1"
ROOTS = "entalith.roots/1"
MAX_FILES = 16
MAX_EXPORTS = 8
MANIFEST_LIMIT = 16_384


def identifier(value) -> str:
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,63}", value):
        raise ValueError("expected an ASCII identifier of at most 64 characters")
    return value


def sequence(values, limit=MAX_FILES, *, empty=False):
    if not isinstance(values, list) or len(values) > limit or (not empty and not values):
        raise ValueError(f"expected {'0' if empty else '1'}..{limit} entries")
    return values


@contextmanager
def directory(path: Path):
    # The parent is a reviewer choice. All siblings are fixed, single
    # components. Hold that directory throughout the capture.
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        def read(name: str, limit: int):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            with os.fdopen(os.open(name, flags, dir_fd=fd), "rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError(f"expected a regular file for {name}")
                data = stream.read(limit + 1)
                if len(data) > limit:
                    raise ValueError(f"{name} exceeds {limit} bytes")
                return data
        yield read
    finally:
        os.close(fd)


@dataclass(frozen=True, slots=True)
class Root:
    module: str
    contract: str
    goal: Goal


@dataclass(frozen=True, slots=True)
class Selection:
    profile: str
    order: tuple[str, ...]
    roots: tuple[Root, ...]

    @classmethod
    def read(cls, path: Path) -> Selection:
        with directory(path) as read:
            spec = decode(read(path.name, MANIFEST_LIMIT))
            fields(spec, {"format", "profile", "modules", "roots"}, "independent selection")
            if spec["format"] != ROOTS:
                raise ValueError(f"expected {ROOTS}")
            profile = spec["profile"]
            if profile != "observation":
                raise ValueError("unsupported project profile")
            order = tuple(identifier(v) for v in sequence(spec["modules"]))
            if len({n.lower() for n in order}) != len(order):
                raise ValueError("duplicate or ambiguous module in selection")
            roots = []
            for item in sequence(spec["roots"]):
                fields(item, {"module", "contract"}, "root")
                name = identifier(item["module"])
                if name not in order or any(r.module == name for r in roots):
                    raise ValueError(f"unknown or duplicate root {name}")
                goal = Goal.from_file(read(name + ".json", GOAL_LIMIT))
                if goal.description["format"] != OBSERVATION:
                    raise ValueError(f"expected {OBSERVATION} for {name}")
                roots.append(Root(name, identifier(item["contract"]), goal))
        return cls(profile, order, tuple(roots))

    def description(self):
        return dict(format=ROOTS, profile=self.profile, modules=list(self.order), roots=[
            dict(module=r.module, contract=r.contract, goal=r.goal.description) for r in self.roots])

    @property
    def identity(self) -> str:
        return digest(canonical(self.description()))


@dataclass(frozen=True, slots=True)
class Project:
    manifest: bytes
    exports: tuple[tuple[str, ...], ...]
    sources: tuple[str, ...]

    @staticmethod
    def _manifest(manifest: bytes, selected: Selection) -> tuple[tuple[str, ...], ...]:
        if len(manifest) > MANIFEST_LIMIT:
            raise ValueError("oversized project manifest")
        spec = decode(manifest)
        fields(spec, {"format", "modules"}, "project")
        if spec["format"] != PROJECT:
            raise ValueError(f"expected {PROJECT}")
        order, exports = [], []
        for row in sequence(spec["modules"]):
            fields(row, {"name", "exports"}, "module")
            order.append(identifier(row["name"]))
            names = tuple(identifier(n) for n in sequence(row["exports"], MAX_EXPORTS, empty=True))
            if len(names) != len(set(names)):
                raise ValueError("duplicate export")
            exports.append(names)
        if tuple(order) != selected.order:
            raise ReviewError("module names or order differ from the independent selection")
        return tuple(exports)

    @classmethod
    def read(cls, path: Path, selected: Selection) -> Project:
        with directory(path) as read:
            manifest = read(path.name, MANIFEST_LIMIT)
            exports = cls._manifest(manifest, selected)
            sources = tuple(read(name + ".ent", PLAN_LIMIT).decode("ascii") for name in selected.order)
        return cls(manifest, exports, sources)

    @classmethod
    def unpack(cls, value, selected: Selection) -> Project:
        fields(value, {"manifest", "sources"}, "bundled project")
        if not isinstance(value["manifest"], str):
            raise ValueError("expected bundled manifest text")
        manifest = value["manifest"].encode("ascii")
        exports = cls._manifest(manifest, selected)
        sources = sequence(value["sources"])
        if len(sources) != len(selected.order) or any(
                type(s) is not str or not s.isascii() or len(s) > PLAN_LIMIT for s in sources):
            raise ValueError("missing or invalid embedded source")
        return cls(manifest, exports, tuple(sources))

    def description(self):
        return dict(manifest=self.manifest.decode("ascii"), sources=list(self.sources))

    @property
    def identity(self) -> str:
        return digest(canonical(self.description()))
