#!/bin/sh
# Run under network denial on a clean worker with Python and Lean already installed.
set -eu
if [ "$#" -ne 5 ]; then
  echo "usage: sh $0 issue|audit packet-directory review lean-prefix imports" >&2
  exit 2
fi
mode=$1
packets=$2
review=$3
prefix=$4
imports=$5
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export HOME="$work/home" TMPDIR="$work/tmp"
mkdir -m 700 "$HOME" "$TMPDIR"
unset PYTHONPATH LEAN_PATH LEAN_SRC_PATH ELAN_HOME ELAN_TOOLCHAIN LAKE_HOME

python3 -ISB - <<'PY'
from pathlib import Path
import platform
import socket
if platform.system() == "Darwin":
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", 0))
        except PermissionError:
            print("Loopback bind denied")
        else:
            raise SystemExit("missing network restriction")
elif platform.system() == "Linux":
    if socket.if_nameindex() != [(1, "lo")] or Path("/proc/net/route").read_text().splitlines()[1:]:
        raise SystemExit("expected an isolated network namespace")
    print("Loopback only, no routes")
else:
    raise SystemExit("unsupported test host")
PY

set --
if [ "$mode" = issue ]; then
  python3 -ISB tests/test_install.py
  python3 -ISB tools/install.py archive "$work/entalith-verifier-0.9.0.tar" --review "$review"
  # Bind the private build inventory outside its tree. It is host-specific.
  prepared="$work/native"
  inventory=$(python3 -ISB tools/install.py prepare "$prepared" --review "$review" --lean-prefix "$prefix")
  check_native() {
    python3 -ISB tools/install.py check-native "$prepared" --review "$review" --inventory "$inventory"
  }
  check_native
  python3 -ISB experiments/application/registry/components.py "$work/images"
  python3 -ISB bin/entalith analyze contracts/filter/retain.ent --artifact "$work/images/retain.wasm" \
    --expect goals/filter/retain.json --lean-prefix "$prefix" --prepared "$prepared"
  printf '\n' >> "$prepared/analyzer"
  if check_native; then
    echo "accepted changed analyzer" >&2
    exit 1
  fi
  python3 -ISB - "$prepared" <<'PY'
from pathlib import Path
import sys, json, hashlib
folder = Path(sys.argv[1])
path = folder / "manifest.json"
data = json.loads(path.read_bytes())
data["products"]["analyzer"] = hashlib.sha256((folder / "analyzer").read_bytes()).hexdigest()
path.write_text(json.dumps(data, sort_keys=True) + "\n")
PY
  if check_native; then
    echo "accepted changed analyzer and manifest" >&2
    exit 1
  fi
  python3 -ISB - "$work" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
archive = Path(sys.argv[1]) / "entalith-verifier-0.9.0.tar"
pins = dict(reversed(row.split()) for row in Path("experiments/application/SHA256SUMS").read_text().splitlines())
if sha256(archive.read_bytes()).hexdigest() != pins[archive.name]:
    raise SystemExit("changed archive")
PY
  tar -xf "$work/entalith-verifier-0.9.0.tar" -C "$work"
  set -- --installed "$work/entalith"
fi

python3 -ISBu experiments/distribution/exchange.py "$mode" "$packets" \
  --escape --review "$review" --lean-prefix "$prefix" --imports "$imports" "$@"
