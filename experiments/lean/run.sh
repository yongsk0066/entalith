#!/bin/sh
set -eu
src=$(cd "${1:?pass a Qristal repository}" && pwd -P)
out=${2:?pass a fresh output directory}
rev=32a1f7aeb52f8fdc4203a1220038c009104d770a
export GIT_NO_REPLACE_OBJECTS=1
git -C "$src" cat-file -e "$rev^{commit}"
mkdir "$out"
cp experiments/lean/Bridge.lean "$out/"
mkdir -p "$out/adapters/qristal"
cp adapters/qristal/Flow.lean "$out/adapters/qristal/"
cd "$out"
export LEAN_PATH=.
git -C "$src" show "$rev:formal/lean4/lean-toolchain" > lean-toolchain
test "$(cat lean-toolchain)" = leanprover/lean4:v4.36.0
lean --version
for module in GraphFace Recovery; do
    git -C "$src" show "$rev:formal/lean4/$module.lean" > "$module.lean"
    lean -o "$module.olean" "$module.lean"
done
lean -DwarningAsError=true -o adapters/qristal/Flow.olean adapters/qristal/Flow.lean
lean -DwarningAsError=true Bridge.lean > audit.txt || { cat audit.txt; exit 1; }
cat audit.txt
python3 - <<'PY'
import re
from pathlib import Path

expected = set("transport zero_net_balanced shifted_minimum inhabited_payload no_widening empty_agreement unbalanced_edge".split())
for line in Path("audit.txt").read_text().splitlines():
    m = re.fullmatch(r"'(?:Study|Entalith\.Flow)\.(\w+)' (?:does not depend on any axioms|depends on axioms: \[(.+)\])", line)
    if not m or m[1] not in expected:
        raise SystemExit("Unexpected diagnostic: " + line)
    expected.remove(m[1])
    if m[2] and set(m[2].split(", ")) - {"propext", "Quot.sound"}:
        raise SystemExit("Unapproved dependency: " + line)
if expected:
    raise SystemExit("Missing audit entries: " + repr(expected))
PY
