"""Compile only the Loom modules needed for Choice, using a prepared Mathlib checkout."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

LOOM = "78928abc9054b31d0bea85985496490baae95244"
MATHLIB = "f897ebcf72cd16f89ab4577d0c826cd14afaafc7"
loom, mathlib = (Path(x).resolve() for x in sys.argv[1:])
probe = Path(__file__).with_name("Choice.lean").resolve()


def read(root, *args):
    return subprocess.check_output(args, cwd=root, text=True).strip()


if read(mathlib, "git", "rev-parse", "HEAD") != MATHLIB:
    raise SystemExit("Unexpected Mathlib revision")
if "version 4.24.0," not in read(mathlib, "lake", "env", "lean", "--version"):
    raise SystemExit("Expected Lean 4.24.0")
paths = read(mathlib, "lake", "env", "printenv", "LEAN_PATH").split(os.pathsep)
compiler = read(mathlib, "lake", "env", "lean", "--print-prefix") + "/bin/lean"
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(
        [tmp] + [str(mathlib / p) for p in paths if p]))
    built = set()

    def build(module):
        if module in built:
            return
        path = Path(module.replace(".", "/") + ".lean")
        source = subprocess.check_output(
            ["git", "show", f"{LOOM}:{path}"], cwd=loom, text=True)
        for dep in re.findall(r"^import (Loom\.\S+)", source, re.M):
            build(dep)
        (work / path).parent.mkdir(exist_ok=True, parents=True)
        (work / path).write_text(source)
        subprocess.run([compiler, "-o", path.with_suffix(".olean"), path],
                       cwd=work, env=env, check=True)
        built.add(module)

    build("Loom.MonadAlgebras.NonDetT.Basic")
    print(f"Built {len(built)} Loom modules", flush=True)
    subprocess.run([compiler, probe], cwd=work, env=env, check=True)
