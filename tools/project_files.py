"""Capture a flat, reviewer-selected project without following an author path."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import errno
import json
import os
from pathlib import Path
import re

from goals import GOAL_LIMIT, OBSERVATION, Goal, canonical, decode, fields
from replay import PLAN_LIMIT, ReviewError, digest, regular_bytes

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
def reading(name: str):
    """Identify a bad input by its role or leaf name, even outside a source span."""
    try:
        yield
    except UnicodeDecodeError as exc:
        raise ValueError(f"{name} requires ASCII, invalid byte at offset {exc.start}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{name} has invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise OSError(f"{name} must not be a symbolic link") from exc
        raise type(exc)(f"cannot read {name} ({exc.strerror or exc})") from exc
    except ReviewError as exc:
        raise ReviewError(f"{name} {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"{name} {exc}") from exc


@contextmanager
def directory(path: Path):
    # The parent is a reviewer choice. All siblings are fixed, single
    # components. Hold that directory throughout the capture.
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        def read(name: str, limit: int):
            with reading(ascii(name)):
                return regular_bytes(name, limit, parent=fd, nofollow=True)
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
            data = read(path.name, MANIFEST_LIMIT)
            with reading(ascii(path.name)):
                spec = decode(data)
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
                data = read(name + ".json", GOAL_LIMIT)
                with reading(name + ".json"):
                    goal = Goal.from_file(data)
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
        return SourceCapture().read(path, selected)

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


@dataclass(slots=True)
class SourceCapture:
    """Retain exactly the bytes read, without reopening a file to explain a refusal."""

    manifest: bytes | None = None
    sources: tuple[bytes, ...] = ()

    def read(self, path: Path, selected: Selection) -> Project:
        with directory(path) as read:
            self.manifest = read(path.name, MANIFEST_LIMIT)
            with reading(ascii(path.name)):
                exports = Project._manifest(self.manifest, selected)
            self.sources = tuple(read(name + ".ent", PLAN_LIMIT) for name in selected.order)
        text = []
        for name, raw in zip(selected.order, self.sources, strict=True):
            with reading(name + ".ent"):
                text.append(raw.decode("ascii"))
        return Project(self.manifest, exports, tuple(text))

    def hashes(self) -> dict:
        result = {}
        if self.manifest is not None:
            result["manifest_sha256"] = digest(self.manifest)
        if self.sources:
            result["sources_sha256"] = [digest(data) for data in self.sources]
        return result
