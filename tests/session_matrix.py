"""Differential replay. Fresh reference batches, then one process per session request."""
from __future__ import annotations

import argparse
from collections import Counter
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / k) for k in ("tests", "tools", "experiments/wasm")]
from contract_cases import cases, image_bytes
from evidence import pack, run
from goals import canonical
from images import neighbor
from replay import Review, ReviewError, Workspace, digest, installation
from review_session import ReviewSession
from sampling_cases import suite
from test_replay import ReplayTests


def require(test, reason):
    if not test:
        raise AssertionError(reason)


def controls(review, root):
    """The adversarial module has its own explicitly different, test-only review."""
    name = "tests/Adversarial.lean"
    extra = (ROOT / name).read_bytes()
    for label, data in {**review.sources, name: extra}.items():
        path = root / label
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    lock = (ROOT / "review/inputs.toml").read_text()
    (root / "review/inputs.toml").write_text(lock + f'"{name}" = "{digest(extra)}"\n')
    result = Review.load(root)
    require(result.identity != review.identity, "test review must be distinct")
    return result


def compare(review, prefix, imports, group, entries, session, *, reverse, linked=None):
    plans = group.startswith("plans")
    names, items, expected = zip(*entries, strict=True)
    require(len(names) == len(set(names)), "duplicate case")
    with tempfile.TemporaryDirectory() as empty:
        ws = Workspace(review, Path(empty), installed=prefix, approved_imports=imports)
        reports = []
        for i in range(0, len(items), 12):
            batch = list(items[i:i+12])
            reports.extend(ws.replay(batch) if plans else run(ws, batch, aggregate=True))
    packets = 0
    verdicts = Counter()
    # Keep the clean batches fixed while changing which imports a session
    # has seen and which other goals previously used them.
    requests = list(zip(names, items, reports, expected, strict=True))
    if reverse:
        requests.reverse()
    for i, (label, item, reference, want) in enumerate(requests, 1):
        with session.request() as ws:
            actual, = ws.replay([item]) if plans else run(ws, [item])
            if (actual["status"] if isinstance(want, str)
                    else actual["code"]) != want:
                raise AssertionError((group, label, "status", want, actual.get("reason")))
            if canonical(reference) != canonical(actual):
                raise AssertionError((group, label, "report", sorted(
                    k for k in reference.keys() | actual.keys()
                    if k not in reference or k not in actual or canonical(reference[k]) != canonical(actual[k]))))
            if not plans and actual["approved"]:
                require(pack(item, actual) == pack(item, reference), (group, label, "packet"))
                packets += 1
            verdicts[actual["code"]] += 1
        if linked is not None:
            alternate, _ = linked.replay(item)
            require(canonical(alternate) == canonical(reference), (group, label, "native report"))
            if alternate["approved"]:
                require(pack(item, alternate) == pack(item, reference), (group, label, "native packet"))
        if i % 24 == 0:
            print(group, i, "/", len(items), flush=True)
    print(group, len(items), "reports identical,", packets, "packets identical,", sorted(verdicts.items()),
          "including native" if linked else "source and session", flush=True)


def change_import(imports, contracts, stores):
    """Do not let an in-memory product hide a changed external dependency."""
    item, = [c.submission for c in contracts if c.name == "upstream"]
    path = imports / "Recovery.lean"  # our temporary copy of the pinned blob
    original, before = path.read_bytes(), path.stat()
    path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    for store in stores:
        require("Recovery" in store._modules, "upstream product was never retained")
        try:
            with store.request() as ws:
                run(ws, [item])
        except ReviewError as exc:
            require("reviewed input changed: Recovery " in str(exc), str(exc))
        else:
            raise AssertionError("a changed upstream file reused an earlier product")
        require(store.closed and not store._modules, "failed import must retire the store")
    print("Changed import refused before reuse by", len(stores), "stores", flush=True)


def main(checkout, native, reverse):
    review = Review.load()
    prefix = installation(None, review)
    with tempfile.TemporaryDirectory() as tmp:
        imports = Path(tmp) / "upstream" if checkout else None
        if checkout:
            imports.mkdir()
            for module in review.lock["qristal"]["modules"]:
                (imports / (module + ".lean")).write_bytes(review.upstream(checkout, module))
        session = ReviewSession(review, prefix, imports)
        plans = ReplayTests().registered_cases(review, checkout is not None)
        require(len(plans) == (102 if checkout else 97), "plan coverage")
        ordinary, extra = [], []
        for name, item, code, _ in plans:
            rows = extra if item["review"]["moduleName"] == "tests.Adversarial" else ordinary
            rows.append((name, item, code))
        print("Session order within each family", "reverse" if reverse else "forward", flush=True)
        compare(review, prefix, imports, "plans", ordinary, session, reverse=reverse)
        test = controls(review, Path(tmp) / "test")
        comparison = ReviewSession(test, prefix, imports)
        compare(test, prefix, imports, "plans with adversarial module", extra, comparison, reverse=reverse)
        comparison.close()

        linked = None
        if native:
            sys.path.insert(0, str(ROOT / "experiments/session"))
            from native import Linked
            linked = Linked(review, prefix, imports)
        contracts = cases(review, checkout is not None, image_bytes(review), neighbor())
        require(len(contracts) == (144 if checkout else 143), "contract coverage")
        compare(review, prefix, imports, "contracts", [(c.name, c.submission, c.code) for c in contracts],
                session, reverse=reverse, linked=linked)
        sampling = list(suite())
        require(len(sampling) == 90, "sampling coverage")
        compare(review, prefix, imports, "sampling", [(c.name, c.item, c.status) for c in sampling],
                session, reverse=reverse, linked=linked)
        if checkout:
            change_import(imports, contracts, [session, linked] if linked else [session])
        if linked:
            linked.close()
        session.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--qristal", type=Path)
    p.add_argument("--linked", action="store_true", help="also test the experimental native contract driver")
    p.add_argument("--reverse", action="store_true", help="reverse each family's session requests only")
    args = p.parse_args()
    main(args.qristal, args.linked, args.reverse)
