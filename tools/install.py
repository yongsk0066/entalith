"""Prepare a private source verifier or check a separately pinned installation."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import sys
import tarfile
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
LOCK = "review/inputs.toml"
CLI = "bin/entalith"
NOTICES = ("LICENSE-APACHE", "LICENSE-MIT")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def approved(root, expected):
    """The installer, trusted checkout and chosen review are supplied independently."""
    root = root.resolve()
    raw = (root / LOCK).read_bytes()
    require(sha256(raw).hexdigest() == expected, "review differs from selection")
    pin = tomllib.loads(raw.decode("utf-8"))
    require(pin["schema"] == 2 and pin["policy"] == "strict-constructive", "unsupported review schema or policy")
    files = {LOCK: raw}
    for name, checksum in pin["local"].items():
        path = root / name
        require(path.resolve() == path and path.is_relative_to(root)
                and path.relative_to(root).as_posix() == name and name not in (*NOTICES, LOCK),
                "invalid input path")
        data = path.read_bytes()
        require(sha256(data).hexdigest() == checksum, "changed input " + name)
        files[name] = data
    require(CLI in files, "missing verifier")
    for name in NOTICES:
        files[name] = (root / name).read_bytes()
    return files


def inventory(folder):
    """Reject redirects, including redirected directories that a glob could skip."""
    require(not folder.is_symlink() and folder.is_dir(), "expected a private installation")
    seen = set()
    queue = [folder]
    while queue:
        for path in queue.pop().iterdir():
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                queue.append(path)
            else:
                require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                        "unexpected link or special file")
                seen.add(path.relative_to(folder).as_posix())
    return seen


def check(folder, files):
    require(inventory(folder) == set(files), "incomplete or unexpected installation files")
    for name, data in files.items():
        require((folder / name).read_bytes() == data, "installed bytes differ for " + name)
    require(os.access(folder / CLI, os.X_OK), "launcher is not executable")


def install(folder, files):
    if os.path.lexists(folder):
        raise FileExistsError("select a new directory for each installation")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".entalith-", dir=folder.parent) as tmp:
        stage = Path(tmp) / "kit"
        stage.mkdir(mode=0o700)
        for name, data in files.items():
            path = stage / name
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as out:
                out.write(data)
            path.chmod(0o700 if name == CLI else 0o600)
        check(stage, files)
        # Reserve the name before rename. A crash can leave an empty
        # reservation, never a runnable partial tree at the destination.
        folder.mkdir(mode=0o700)
        stage.replace(folder)


def archive(output, files):
    with tarfile.open(output, "x", format=tarfile.USTAR_FORMAT) as tar:
        for name, data in sorted(files.items()):
            entry = tarfile.TarInfo("entalith/" + name)
            entry.size = len(data)
            entry.mode = 0o755 if name == CLI else 0o644
            tar.addfile(entry, BytesIO(data))
    print(sha256(output.read_bytes()).hexdigest(), output.name)


def native(folder, review, expected=None):
    """A receipt kept by the builder outside the installation detects paired edits."""
    paths = inventory(folder)
    require("manifest.json" in paths and "analyzer" in paths, "missing native installation")
    raw = (folder / "manifest.json").read_bytes()
    fingerprint = sha256(raw).hexdigest()
    if expected is not None:
        require(fingerprint == expected, "prepared inventory differs from builder receipt")
    data = json.loads(raw)
    require(data["review"] == review and data["native"] is True
            and set(data["products"]) == paths - {"manifest.json"}, "different native build")
    for name in sorted(paths - {"manifest.json"}):
        require(sha256((folder / name).read_bytes()).hexdigest() == data["products"][name],
                "native product differs for " + name)
    require(os.access(folder / "analyzer", os.X_OK), "missing executable permission")
    return fingerprint


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("action", choices=("install", "check", "archive", "prepare", "check-native"))
    p.add_argument("path", type=Path)
    p.add_argument("--review", required=True, help="independently approved SHA-256 of review/inputs.toml")
    p.add_argument("--inventory", help="SHA-256 reported by this machine at preparation")
    p.add_argument("--lean-prefix", type=Path)
    p.add_argument("--imports", type=Path)
    args = p.parse_args()
    if (args.action == "check-native") != (args.inventory is not None):
        p.error("use --inventory with check-native")
    if (args.lean_prefix or args.imports) and args.action != "prepare":
        p.error("only prepare accepts --imports and --lean-prefix")
    files = approved(ROOT, args.review)
    if args.action == "archive":
        archive(args.path, files)
    elif args.action in ("prepare", "check-native"):
        if args.action == "prepare":
            # Only the trusted source tree builds an analyzer. Never run
            # a product from an archive or from a verification subject.
            sys.path.insert(0, str(ROOT / "tools"))
            from frontend import prepare
            from replay import installation, Review, ReviewError
            try:
                review = Review.load()
                require(review.identity == args.review, "checkout changed before preparation")
                prepare(review, args.path, installation(args.lean_prefix, review), args.imports)
            except (ReviewError, RuntimeError) as exc:
                raise ValueError(str(exc)) from exc
        print(native(args.path, args.review, args.inventory))
    else:
        if args.action == "install":
            install(args.path, files)
        check(args.path, files)
        print("Checked", len(files), "files against review", args.review)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Installation refused. {exc}")
