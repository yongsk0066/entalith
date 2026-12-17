"""Record one trial action. Retain diagnostic text and input snapshots privately."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = ROOT / "experiments/application"
sys.path.insert(0, str(HERE))
from meter import stamp


def plan(folder, action, choice, fresh, log):
    task = json.loads((folder / "task.json").read_text())
    role, arm = task["role"], task["arm"]
    direct = arm in ("LG", "LX")
    if arm not in ("LG", "LX", "GE", "EX") or role not in ("author", "recipient"):
        raise ValueError("unknown role or arm")
    author = role == "author"
    question = folder / "question"
    goal = question / "goal.json"
    base = folder.parent / "base"
    answer = folder / "answer"
    filename = "Study.lean" if direct else "proof.ent"
    proof = answer / filename
    packet = answer / "result.vproof"
    inputs = [folder / "prediction.md", goal, folder / "task.json"]
    if not inputs[0].read_text().strip():
        raise ValueError("record a prediction first")
    created = None
    if (choice is not None) != (action == "apply") or (fresh and action not in ("preview", "apply")):
        raise ValueError("use an ID with apply and --fresh only for generation")
    if action == "observe":
        domain = json.loads((question / "input.json").read_bytes())["domain"]
        materials = APP / {"join": "join", "literal": "registry"}[domain]
        command = [HERE / "observe.py", question, "--materials", materials, "--log", log / "table.json"]
    elif action == "arithmetic":
        script = folder / "arithmetic.py"
        inputs.append(script)
        command = [script]
    elif action == "pair":
        pair = answer / "pair.json"
        inputs.append(pair)
        command = [APP / "pair.py", pair, "--expect", goal]
    elif action in ("preview", "apply"):
        if arm != "GE" or not author:
            raise ValueError("generation requires the GE author arm")
        model = folder / "model.ent"
        inputs.append(model)
        command = [ROOT / "bin/entalith-repair", model, "--expect", goal, "--generate", "--json",
                   "--prepared", ROOT.parent / "prepared"]
        if folder != base and not fresh:
            old, original = base / "answer/proof.ent", base / "question/goal.json"
            inputs.extend([old, original])
            command.extend(["--previous", old, "--previous-expect", original])
        if choice:
            if not re.fullmatch("[0-9a-f]{64}", choice):
                raise ValueError("supply a full proposal ID")
            command.extend(["--choose", choice, "--out", proof])
            created = proof
    else:
        if action == "stale":
            if folder == base or not author:
                raise ValueError("only an author on an edit retries the original")
            proof = base / "answer" / filename
        inputs.append(proof)
        if direct:
            command = [HERE / "direct.py", proof]
        elif not author:
            inputs.append(packet)
            command = [ROOT / "bin/entalith", "audit", packet, "--source", proof]
        else:
            command = [ROOT / "bin/entalith", "verify", proof]
            if action == "proof":
                command.extend(["--bundle", packet])
                created = packet
        command.extend(["--expect", goal, "--json"])
    return command, inputs, created


def run(args):
    folder = args.folder.resolve(strict=True)
    attempts = folder / "attempts"
    attempts.mkdir(exist_ok=True)
    log = attempts / f"{len(list(attempts.iterdir()))+1:03}"
    log.mkdir()
    start = monotonic_ns()
    record = dict(action=args.action, start=stamp(), inputs={}, fresh=args.fresh)
    (log / "start.json").write_text(json.dumps(record) + "\n")

    def keep(path, name):
        raw = path.read_bytes()
        (log / name).write_bytes(raw)
        return sha256(raw).hexdigest()

    out, err, code = b"", b"", 3
    try:
        command, files, product = plan(folder, args.action, args.choice, args.fresh, log)
        record["command"] = list(map(str, command))
        for i, f in enumerate(files):
            name = f"{i}-{f.name}"
            record["inputs"][name] = keep(f, name)
        proc = subprocess.run([sys.executable, "-ISB", *command], cwd=folder, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=600)
        out, err, code = proc.stdout, proc.stderr, proc.returncode
        if product is not None and not code:
            record["issued"] = keep(product, "issued" + product.suffix)
    except subprocess.TimeoutExpired as exc:
        out, err, code = exc.stdout or b"", (exc.stderr or b"") + b"\nCommand timeout\n", 124
    except (OSError, KeyError, ValueError) as exc:
        err = str(exc).encode()
        code = 3
    (log / "stdout").write_bytes(out)
    (log / "stderr").write_bytes(err)
    record.update(end=stamp(), elapsed_ms=round((monotonic_ns()-start)/1e6, 3), code=code,
                  stdout=sha256(out).hexdigest(), stderr=sha256(err).hexdigest())
    (log / "attempt.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(log.name, args.action, "exit", code, record["elapsed_ms"], "ms", flush=True)
    if args.action in ("proof", "stale") and out.startswith(b"{"):
        result = json.loads(out)
        fields = ("status", "reason", "code", "checked", "approved", "goal", "goal_sha256",
                  "source_sha256", "bundle_sha256", "axioms", "policy")
        print(json.dumps({k: result[k] for k in fields if k in result}))
    else:
        sys.stdout.buffer.write(out)
    sys.stderr.buffer.write(err)
    return code


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("folder", type=Path, help="one released folder, for example 1/base")
    p.add_argument("action", choices=("observe", "arithmetic", "stale", "proof", "pair", "preview", "apply"))
    p.add_argument("choice", nargs="?")
    p.add_argument("--fresh", action="store_true", help="GE only, generate without the base")
    sys.exit(run(p.parse_args()))
