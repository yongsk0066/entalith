"""Review public paths and Markdown as staged, even if the working tree differs."""
from pathlib import Path
import posixpath
import re
import subprocess
import tomllib
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def headings(body):
    return {
        re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
        for h in re.findall(r"^#{1,6} +(.+)$", body, re.M)
    }


def check(files):
    for required in (
        "README.md",
        "docs/README.md",
        "lakefile.toml",
        "SECURITY.md",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        "LICENSE-APACHE",
        "LICENSE-MIT",
        ".gitignore",
    ):
        require(required in files, f"Missing {required}")
    require(".personal_docs/" in files[".gitignore"].splitlines(), "Missing private directory rule")
    package = tomllib.loads(files["lakefile.toml"])
    require(package.get("license") == "Apache-2.0 OR MIT", "Unexpected Lake license expression")
    require(package.get("licenseFiles") == ["LICENSE-APACHE", "LICENSE-MIT"],
            "Lake must list both license files")
    require(package.get("reservoir") is False, "Review package indexing before enabling Reservoir")
    links = 0
    for name, body in files.items():
        require(not re.search(r"/(?:Users|home)/[^/\s]+/|file:/\/|chatgpt\.com/share/", body),
                f"{name} contains a private reference")
        if not name.endswith(".md"):
            continue
        fence = None
        for i, line in enumerate(body.splitlines(), 1):
            marker = line.lstrip()[:3]
            if marker in ("```", "~~~") and fence in (None, marker):
                fence = marker if fence is None else None
                continue
            if fence:
                continue
            for link in re.findall(r"\]\(([^)]*)\)", line):
                url = urlsplit(link)
                if url.scheme == "https" and url.netloc:
                    continue
                path = unquote(url.path)
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
                why = f"{name}:{i} invalid link {link}"
                require(not url.scheme and not url.netloc and dest in files and link, why)
                if url.fragment and dest.endswith(".md"):
                    require(unquote(url.fragment) in headings(files[dest]), why)
                links += 1
        require(fence is None, f"{name} contains an unclosed fence")
    print(f"{len(files)} staged files, {links} local links checked")


def main():
    files = {}
    for entry in git("ls-files", "-s", "-z").decode().split("\0"):
        if not entry:
            continue
        meta, name = entry.split("\t", 1)
        mode, oid, stage = meta.split()
        require(mode in ("100644", "100755") and stage == "0", f"Unexpected index entry {name}")
        for part in name.casefold().split("/"):
            require(part not in {".personal_docs", ".lake", "target", "node_modules", "__pycache__"}
                    and not part.startswith(".env"), f"Private or generated path {name}")
        require(not name.lower().endswith((".zip", ".log", ".wasm", ".wat", ".olean", ".vproof")),
                f"Unexpected artifact {name}")
        files[name] = git("cat-file", "blob", oid).decode()
    check(files)


if __name__ == "__main__":
    main()
