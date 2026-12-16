"""Run one study command. Private local evidence can include paths and failed drafts."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODES = {"verify": ".ent", "audit": ".ent", "direct": ".lean", "conflict": ".json"}


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("source", type=Path)
    parser.add_argument("--expect", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True, help="new private directory per attempt")
    parser.add_argument("--bundle", type=Path)
    args = parser.parse_args()
    mode = args.mode
    if (args.bundle is not None) != (mode in ("verify", "audit")):
        parser.error("verify and audit require --bundle, other modes omit it")
    if args.source.suffix != MODES[mode]:
        parser.error("unexpected source suffix")
    log = args.log
    log.mkdir(parents=True)
    start = monotonic_ns()
    record = dict(mode=mode, start=utc(), inputs={})

    def snapshot(path, name):
        data = path.read_bytes()
        (log / name).write_bytes(data)
        record["inputs"][name] = sha256(data).hexdigest()

    snapshot(args.source, "candidate" + MODES[mode])
    snapshot(args.expect, "goal.json")
    if mode == "audit":
        snapshot(args.bundle, "packet.vproof")
    if mode == "verify":
        cmd = [ROOT / "bin/entalith", mode, args.source, "--bundle", args.bundle]
    elif mode == "audit":
        cmd = [ROOT / "bin/entalith", mode, args.bundle, "--source", args.source]
    else:
        script = "direct.py" if mode == "direct" else "pair.py"
        cmd = [HERE / script, args.source]
    code = 124
    try:
        result = subprocess.run([sys.executable, "-ISB", *cmd, "--expect", args.expect],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=480)
        out, err, code = result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired as exc:
        out, err = exc.stdout or b"", (exc.stderr or b"") + b"\nCommand timeout\n"
    record.update(end=utc(), elapsed_ms=round((monotonic_ns() - start) / 1e6), code=code)
    if mode == "verify" and code == 0:
        record["issued"] = sha256(args.bundle.read_bytes()).hexdigest()
    (log / "stdout").write_bytes(out)
    (log / "stderr").write_bytes(err)
    (log / "attempt.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    sys.stdout.buffer.write(out)
    sys.stderr.buffer.write(err)
    return code


if __name__ == "__main__":
    sys.exit(main())
