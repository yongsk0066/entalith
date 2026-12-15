"""Experiment only. Build the entry point as a native executable for this process."""
from __future__ import annotations

from functools import partial
import json
from pathlib import Path
import stat
import tempfile

from workload import Review, canonical, digest, require
from evidence import run
from replay import Workspace, call, module_file
from review_session import ReviewSession, _stamp


class Linked(ReviewSession):
    """Keep the selected closure, request echo and kernel replay unchanged.

    The experiment trusts the local build and loader, including the linker.
    Nothing from this arm is installed or consumed by another run.
    """

    def __init__(self, review: Review, prefix: Path, approved_imports: Path | None = None):
        super().__init__(review, prefix, approved_imports)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ws = Workspace(review, folder, installed=self.prefix)
            ws.stage("language.Main", emit_c=True)
            linker = self.prefix / "bin/leanc"
            flags = ["-O0", "-leanshared", "-Xlinker", "-rpath", "-Xlinker",
                     self.prefix / "lib/lean", "-o", "driver"]
            call([linker, *flags, *sorted(folder.rglob("*.c")), "-lleanshared"], folder, ws.env)
            self.executable = (folder / "driver").read_bytes()
            self.identity = digest(self.executable)
            self._modules = {name: (folder / module_file(name).with_suffix(".olean")).read_bytes()
                             for name in ws.built if name != "language.Main"}
            self._inventory = self._contents()
        self._check()

    def invoke(self, ws, driver, requests, scratch):
        require(driver == "language.Main" and len(requests) == 1, "expected one source request")
        payload = scratch / "requests.json"
        payload.write_bytes(canonical(requests))
        folder = scratch / "bin"
        folder.mkdir()
        binary = folder / "driver"
        binary.write_bytes(self.executable)
        binary.chmod(0o500)
        folder.chmod(0o500)

        def check():
            require(list(folder.iterdir()) == [binary] and stat.S_ISREG(binary.lstat().st_mode)
                    and digest(binary.read_bytes()) == self.identity, "driver changed")
            return _stamp(folder), _stamp(binary)

        before = check()
        lines = call([binary, payload], ws.work, ws.env).splitlines()
        require(check() == before and len(lines) == 1, "inconsistent native invocation")
        return [json.loads(lines[0])]

    def replay(self, item):
        with self.request() as ws:
            # Only this experimental instance substitutes the last launch.
            ws.invoke = partial(self.invoke, ws)
            report, = run(ws, [item], aggregate=True)
        return report, ws.build
