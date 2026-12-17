"""Run a fixed study driver with imports from the selected review.

Only the experiment names listed by the caller may come from the study tree.
The data handed to Lean cannot add modules. These drivers are outside the verifier.
"""
from __future__ import annotations

import json

from replay import Workspace, call, dependencies, module_file


def run_study(ws: Workspace, driver: str, modules: tuple[str, ...], data: dict | list) -> dict:
    main = "experiments." + driver
    study = {}
    for name in (driver, *modules):
        module = "experiments." + name
        study[module] = (ws.review.root / module_file(module)).read_bytes()

    # A helper can import a reviewed dependency that the entry point never names.
    # Resolve those imports as a group before starting any Lean process.
    roots = {dep for source in study.values() for dep in dependencies(source) if dep not in study}
    ws.compile(ws.sources_for(*sorted(roots)) | study, main=main)
    path = ws.work / "study.json"
    path.write_text(json.dumps(data))
    cmd = [ws.lean, "-DwarningAsError=true", "-DautoImplicit=false", "--run", module_file(main), path]
    return json.loads(call(cmd, ws.work, ws.env, timeout=420))
