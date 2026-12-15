"""Prove the twelve one-bit ambiguities using witnesses from exhaustive search."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
from fields import FIELDS, READERS, assignments, edit, require
from replay import Review, Workspace, call, installation


def pairs(home, compare):
    for missing, words in enumerate(assignments()):
        folder = edit(home, missing)
        for name, (bit, _) in READERS.items():
            path = Path("goals") / f"{name}.json"
            raw = (folder / path).read_bytes()
            if compare:
                require(raw == (compare / str(missing) / path).read_bytes(), (missing, name))
            x = words[0]
            y = next((w for w in words if ((x ^ w) >> bit) & 1), None)
            if y is not None:
                print("Lost", missing, name, f"inputs {x:05X} and {y:05X}")
                yield dict(question=raw.decode("ascii"), original=(FIELDS / path).read_text(),
                           x=x, y=y)


def replay(work, compare):
    data = list(pairs(work, compare))
    require(len(data) == 12, "ambiguous questions")
    (work / "pairs.json").write_text(json.dumps(data))
    review = Review.load()
    ws = Workspace(review, work, installed=installation(None, review))
    for module in ("language.ObservationGoal", "language.Terms", "audit.Kernel"):
        ws.stage(module)
    study = Path("experiments/checksum/Conflict.lean")
    (work / study).parent.mkdir(parents=True)
    (work / study).write_bytes((HERE / study.name).read_bytes())
    (work / "Refute.lean").write_bytes((HERE / "Refute.lean").read_bytes())
    lean = [ws.lean, "-DautoImplicit=false", "-DwarningAsError=true"]
    call([*lean, "-o", study.with_suffix(".olean"), study], work, ws.env)
    out = call([*lean, "--run", "Refute.lean", "pairs.json"], work, ws.env, timeout=600)
    result = json.loads(out)
    require(result == dict(refuted=12, refused=24, dependencies=1519,
                           axioms=["propext", "Quot.sound"]), result)
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path, help="also match every edited goal from fields.py --keep")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        replay(Path(folder), args.compare)
