"""Compile the required Loom modules and replay two isolated WP comparisons."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

LOOM = "78928abc9054b31d0bea85985496490baae95244"
MATHLIB = "f897ebcf72cd16f89ab4577d0c826cd14afaafc7"
loom, mathlib = (Path(x).resolve() for x in sys.argv[1:])
here = Path(__file__).resolve().parent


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
    for module in ("Entalith/Core/Rule", "review/Bounded", "proofs/Bounded"):
        path = Path(module + ".lean")
        (work / path).parent.mkdir(exist_ok=True, parents=True)
        (work / path).write_bytes((here.parents[1] / path).read_bytes())
        subprocess.run([compiler, "-o", path.with_suffix(".olean"), path],
                       cwd=work, env=env, check=True)

    for name in ("Choice.lean", "BoundedLoom.lean"):
        result = subprocess.check_output([compiler, here / name], cwd=work, env=env, text=True)
        print(result, end="")
        if name == "BoundedLoom.lean":
            assert_free = "'BoundedLoom.operational' does not depend on any axioms"
            if assert_free not in result:
                raise SystemExit("Recheck the operational correspondence")
            for lemma in ("adequate", "localRule", "valid", "invalid"):
                line = next((s for s in result.splitlines() if f"'BoundedLoom.{lemma}'" in s), "")
                if "Classical.choice" not in line:
                    raise SystemExit("Reassess Loom dependency policy")
