"""Run identical scenarios through isolated, real editor APIs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/wasm"))
from images import neighbor


def wait_for(predicate, seconds=90, note="condition"):
    start = time.monotonic()
    while time.monotonic() - start < seconds:
        result = predicate()
        if result:
            return result
        time.sleep(.02)
    raise TimeoutError(note)


class Editor:
    def __init__(self, kind: str, home: Path, prepared: Path):
        self.kind, self.home = kind, home
        self.cases = home / "cases"
        self.cases.mkdir(parents=True)
        self.request = 0
        (home / "prepared").write_text(str(prepared))
        (home / "cases/reader.ent").write_bytes((ROOT / "contracts/paused.ent").read_bytes())
        for name in ("family", "repeat", "neighbor", "covered", "gate"):
            shutil.copy(ROOT / f"contracts/{name}.ent", self.cases)
        shutil.copy(ROOT / "examples/direct.ent", self.cases)
        shutil.copy(ROOT / "goals/neighbor.json", self.cases)
        (self.cases / "neighbor.wasm").write_bytes(neighbor())
        # Neither editor should build the document's workspace.
        (self.cases / "lakefile.lean").write_text('import Lake\n#eval IO.FS.writeFile "ran" "bad"\n')
        client = home / "client"
        adapter = client / "editors" / kind
        original = ROOT / "editors" / kind
        shutil.copytree(original, adapter, ignore=shutil.ignore_patterns("node_modules"))
        (client / "bin").mkdir()
        launcher = client / "bin/entalith-lsp"
        launcher.write_text("#!/usr/bin/env -S python3 -ISB\nimport os,sys\n"
                            f"open({str(home/'launched')!r},'a').close()\n"
                            f"os.execv(sys.executable,[sys.executable,'-ISB',{str(HERE/'held.py')!r},"
                            f"{str(home)!r}])\n")
        launcher.chmod(0o700)
        if kind == "neovim":
            env = dict(os.environ, ENTALITH_TEST_DIR=str(home),
                       **{f"XDG_{p}_HOME": str(home / p) for p in ("CONFIG", "STATE", "DATA", "CACHE")})
            cmd = ["nvim", "--headless", "-i", "NONE", "-u", "NONE", "-n", "-l", HERE / "neovim.lua"]
        else:
            env = dict(os.environ)
            deps = original / "node_modules"
            if not deps.is_dir():
                raise ValueError("run npm ci --ignore-scripts under editors/vscode")
            (adapter / "node_modules").symlink_to(deps, target_is_directory=True)
            shutil.copy(HERE / "vscode.cjs", home)
            user = home / "profile/User"
            user.mkdir(parents=True)
            (user / "settings.json").write_text(json.dumps({
                "telemetry.telemetryLevel": "off", "update.mode": "none",
                "workbench.startupEditor": "none", "security.workspace.trust.enabled": False,
                "extensions.autoCheckUpdates": False, "extensions.autoUpdate": False,
                "editor.wordBasedSuggestions": "off", "files.hotExit": "off",
            }))
            cmd = ["code", "--new-window", "--disable-extensions", "--skip-welcome", "--disable-updates",
                   "--skip-release-notes", f"--user-data-dir={home/'profile'}",
                   f"--extensions-dir={home/'extensions'}", f"--extensionDevelopmentPath={adapter}",
                   f"--extensionTestsPath={home/'vscode.cjs'}", self.cases]
        with (home / "host.log").open("wb") as log:
            self.process = subprocess.Popen(cmd, cwd=self.cases, env=env, stdout=log, stderr=log,
                                            stdin=subprocess.DEVNULL)
        self.version = self.call("version")

    def call(self, op, **options):
        tmp, ready, answer = [self.home / name for name in ("sending", "command", "answer")]
        tmp.write_text(json.dumps(dict(options, op=op)))
        tmp.replace(ready)

        def available():
            if answer.exists():
                return True
            # The macOS code launcher may exit before its extension host does.
            if self.process.poll() is not None and (self.kind == "neovim" or self.process.returncode):
                raise RuntimeError((self.home / "host.log").read_text()[-1500:] or "editor stopped")
            return False

        wait_for(available, 120, f"{self.kind} did not complete {op}")
        value = json.loads(answer.read_bytes())
        answer.unlink()
        if "error" in value:
            raise RuntimeError(f"{self.kind} {op}. {value['error']}")
        return value.get("value")

    def request_edit(self, op, **options):
        self.request += 1
        self.call(op, id=self.request, **options)
        return self.request

    def begin(self, mode="verify", **selection):
        self.request += 1
        self.call("begin", mode=mode, selection=selection, id=self.request)
        return self.request

    def result(self, request):
        return wait_for(lambda: self.call("job", id=request), 400, f"request {request} timed out")

    def diagnostics(self, text="", phase=None):
        last = []

        def seen():
            nonlocal last
            last = self.call("diagnostics")
            return (not last if not text else
                    any(text in d["text"] and (not phase or d["phase"] == phase) for d in last))

        try:
            wait_for(seen, 8, f"missing diagnostic {text!r}")
        except TimeoutError as exc:
            raise AssertionError(last) from exc
        return last

    def stop(self):
        (self.home / "hold").unlink(missing_ok=True)
        if self.process.poll() is None or self.kind == "vscode":
            self.call("stop")
        self.process.wait(timeout=20)
        if (self.home / "started").exists():
            wait_for((self.home / "stopped").exists, 20, "server did not exit")
        if (self.cases / "ran").exists():
            raise AssertionError("workspace code ran")
