"""Closed data profiles from the approved installation. No workspace discovery."""
from __future__ import annotations

from dataclasses import dataclass
import re
import tomllib


@dataclass(frozen=True, slots=True)
class Profile:
    name: str
    schema: str
    library: str
    goal: str
    verifier: str | None = None
    project: str | None = None

    def interpretation(self) -> dict:
        return dict(target=self.name, goal=self.goal, moduleName=self.library, image=None,
                    rules=[], bindings=[])

    def driver(self, *, project: bool = False) -> str:
        if project:
            if self.project is None:
                raise ValueError(f"profile {self.name} does not support projects")
            return self.project
        if self.verifier is None:
            raise ValueError(f"profile {self.name} requires a project")
        return self.verifier


@dataclass(frozen=True, slots=True)
class Registry:
    entries: tuple[Profile, ...]

    @classmethod
    def read(cls, sources: dict[str, bytes]) -> Registry:
        raw = tomllib.loads(sources["review/profiles.toml"].decode())
        required = {"schema", "library", "goal"}
        entries = []
        for name, spec in raw.items():
            if (not re.fullmatch("[a-z][a-z0-9_]*", name) or not isinstance(spec, dict)
                    or set(spec) - {"project", "verifier"} != required
                    or not ({"project", "verifier"} & set(spec))
                    or not all(isinstance(s, str) for s in spec.values())
                    or not re.fullmatch(r"[a-z][a-z0-9_.]*/[1-9][0-9]*", spec["schema"])
                    or any(p.schema == spec["schema"] for p in entries)):
                raise ValueError(f"invalid or duplicate profile {name}")
            for field, value in spec.items():
                if field == "schema":
                    continue
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+", value):
                    raise ValueError(f"invalid {name}.{field}")
                if field != "goal" and value.replace(".", "/") + ".lean" not in sources:
                    raise ValueError(f"unreviewed module for {name}.{field}")
            entries.append(Profile(name, **spec))
        if not entries:
            raise ValueError("empty profile registry")
        return cls(tuple(entries))

    def project_schema(self, name: str) -> str:
        for entry in self.entries:
            if entry.name == name and entry.project is not None:
                return entry.schema
        raise ValueError("unsupported project profile")

    def select(self, name: str, schema: str) -> Profile:
        for entry in self.entries:
            if entry.name == name and entry.schema == schema:
                return entry
        raise ValueError(f"unregistered profile or schema for {name}")
