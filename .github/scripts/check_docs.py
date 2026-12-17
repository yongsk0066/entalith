"""Review public paths and Markdown as staged, even if the working tree differs."""
from hashlib import sha256
import json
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


PRIVATE = re.compile(
    r"/(?:Users|home)/[^/\s]+/|/(?:private/)?var/folders/|[a-z]:[\\/]Users[\\/]"
    r"|\bfile:[/\\]|chatgpt\.com/share/",
    re.IGNORECASE,
)


def prose(name, body):
    """Line numbers and text outside backtick or tilde blocks."""
    fence = None
    for i, line in enumerate(body.splitlines(), 1):
        if fence:
            if fence.fullmatch(line):
                fence = None
            continue
        start = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if start:
            mark = start[1]
            fence = re.compile(rf" {{0,3}}{mark[0]}{{{len(mark)},}}[ \t]*")
            continue
        yield i, line
    require(fence is None, f"{name} contains an unclosed fence")


def headings(name, lines):
    anchors = set()
    for i, line in lines:
        heading = re.match(r"^ {0,3}#{1,6} +(.+)$", line)
        if heading:
            slug = re.sub(r"[^\w -]", "", heading[1].strip().lower()).replace(" ", "-")
            require(slug and slug not in anchors, f"{name}:{i} missing or duplicate anchor {slug}")
            anchors.add(slug)
    return anchors


def check_tables(name, lines):
    """Check pipe tables in prose. Adjacent rows can swallow another recording."""
    previous, width, last = None, None, 0
    for i, line in lines:
        if not (line.startswith("|") and line.endswith("|")):
            continue
        if last + 1 != i:
            previous = width = None
        cells = re.split(r"(?<!\\)\|", line[1:-1])
        if all(re.fullmatch(r"\s*:?-{3,}:?\s*", cell) for cell in cells) and previous is not None:
            require(width is None, f"{name}:{i} second table divider without a break")
            width = previous
        if width is not None:
            require(len(cells) == width, f"{name}:{i} table requires {width} columns")
        previous, last = len(cells), i


def check_milestones(files):
    """Match roadmap IDs to the current evidence table, including open work."""
    plan, results = "docs/ROADMAP.md", "docs/VALIDATION.md"
    expected = {item for _, line in prose(plan, files[plan])
                for item in re.findall(r"\bS[0-9]{2}\b", line)}
    found = []
    for _, line in prose(results, files[results]):
        if line.startswith("| S"):
            found.extend(re.findall(r"\bS[0-9]{2}\b", line.split("|", 2)[1]))
    require(expected and sorted(found) == sorted(expected),
            f"{results} needs each roadmap ID exactly once. Expected {sorted(expected)}, found {sorted(found)}")


def check_review(files):
    """Compare the staged inputs, lock and current record without running the launcher."""
    manifest = files["review/inputs.toml"]
    inputs = tomllib.loads(manifest)["local"]
    for source, expected in inputs.items():
        require(source in files and sha256(files[source].encode()).hexdigest() == expected,
                f"{source} differs from the staged review lock")
    prepared = ("review/inputs.toml", "bin/entalith-prepared", "preparation/store.py", "preparation/request.py")
    require(files["review/preparation.sha256"] == "".join(
        f"{sha256(files[name].encode()).hexdigest()}  {name}\n" for name in prepared),
        "Update the reviewed preparation inventory")
    modules = sum(name.endswith(".lean") for name in inputs)
    challenges = tomllib.loads(files["review/challenges.toml"])
    profiles = tomllib.loads(files["review/profiles.toml"])
    page = "docs/VALIDATION.md"
    record = [line for _, line in prose(page, files[page]) if "[review lock]" in line]
    require(len(record) == 1, f"{page} needs one review lock summary")
    for value in (sha256(manifest.encode()).hexdigest(), f"{len(inputs)} local inputs",
                  f"{modules} Lean modules", f"{len(challenges)} challenges", f"{len(profiles)} profiles"):
        require(re.search(rf"(?<!\w){re.escape(value)}(?!\w)", record[0]),
                f"{page} review lock summary should include {value}")


def check_measurements(files):
    """Reject stale recordings before the slower fresh replay comparisons."""
    review = sha256(files["review/inputs.toml"].encode()).hexdigest()
    for name, field in (
        ("experiments/authoring/timing.json", None),
        ("experiments/editor/results.json", "per_session"),
        ("experiments/editor/warm.json", None),
        ("experiments/repair/results.json", None),
        ("experiments/sampling/results.json", None),
        ("experiments/session/changes.json", None),
        ("experiments/session/flags.json", None),
        ("experiments/session/cost.jsonl", None),
        ("experiments/session/review.jsonl", None),
        ("experiments/session/interactive.jsonl", None),
        ("experiments/projects/changes.json", None),
        ("experiments/projects/reviews.json", None),
        ("experiments/projects/boundaries.json", None),
        ("experiments/projects/proofs.json", None),
        ("experiments/projects/entries.json", None),
        ("experiments/projects/performance.jsonl", None),
        ("experiments/projects/scope.json", None),
        ("experiments/callers/results.json", None),
        ("experiments/application/comparison.json", None),
        ("experiments/address/results.json", None),
        ("experiments/handoff/reference.jsonl", None),
        ("experiments/handoff/matched.jsonl", None),
        ("experiments/handoff/repeated.jsonl", None),
        ("experiments/handoff/checked.jsonl", None),
        ("experiments/handoff/project.jsonl", None),
        ("experiments/handoff/checked-project.jsonl", None),
        ("experiments/handoff/exports.json", None),
        ("experiments/handoff/matrix.jsonl", "result"),
    ):
        require(name in files, f"Missing {name}")
        data = json.loads(files[name].partition("\n")[0] if name.endswith(".jsonl") else files[name])
        row = data.get(field) if field and isinstance(data, dict) else data
        require(isinstance(row, dict) and row.get("review") == review,
                f"{name} requires new measurements under the staged review lock")
        if name in ("experiments/handoff/checked.jsonl", "experiments/handoff/checked-project.jsonl"):
            require(row.get("host") == sha256(files["review/preparation.sha256"].encode()).hexdigest(),
                    f"{name} requires the measured launcher inventory")
    name = "experiments/handoff/workflow.json"
    require(name in files, f"Missing {name}")
    tasks = json.loads(files[name])
    require(isinstance(tasks, dict) and set(tasks) == {"join-one", "join-two", "registry-one", "registry-two"},
            f"{name} requires all four edits")
    for task, records in tasks.items():
        expected = {"old", "issue", "audit", "wrong-claim", "wrong-goal", "wrong-source"}
        if task.endswith("-two"):
            expected.update(("cause", "misattributed"))
        require(isinstance(records, dict) and set(records) == expected and
                all(isinstance(row, dict) and row.get("review_sha256") == review for row in records.values()),
                f"{name} requires complete records under the staged review lock for {task}")
    name = "experiments/callers/results.json"
    pin = tomllib.loads(files["review/inputs.toml"])["qristal"]["commit"]
    require(name in files and json.loads(files[name]).get("commit") == pin,
            f"{name} requires caller results for the pinned Qristal commit")


def check_capture(files, digests):
    """Recompute the manifest bindings from staged bytes without running the study."""
    base = "experiments/callers/"
    driver = {name[len(base):]: sha256(body.encode()).hexdigest()
              for name, body in sorted(files.items())
              if name.startswith(base) and "/" not in name[len(base):]
              and name.endswith((".lean", ".py", ".rs"))}
    results = json.loads(files[base + "results.json"])
    encoded = json.dumps(driver, separators=(",", ":")).encode("ascii")
    require(driver and results.get("study") == sha256(encoded).hexdigest(),
            "Caller results require the staged study sources")
    folder = "experiments/application/"
    raw = files[folder + "manifest.json"]
    manifest = json.loads(raw)
    digest = sha256(raw.encode()).hexdigest()
    expected = re.findall(r"^expected=(.*)$", files[folder + "HANDOFF.md"], re.M)
    require(digests["manifest.json"] == digest and expected == [digest],
            "The handoff and digest list must select the staged capture manifest")
    lock = files["review/inputs.toml"]
    bindings = dict(format="entalith.caller-study/2", driver=driver,
                    commit=tomllib.loads(lock)["qristal"]["commit"],
                    review=sha256(lock.encode()).hexdigest(),
                    files={k: digests[k] for k in ("AddressMain.json", "JoinMain.json")})
    require(isinstance(manifest, dict) and set(manifest) == set(bindings) | {"rust", "builds"}
            and raw == json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            "Unexpected capture manifest")
    for key, value in bindings.items():
        require(manifest[key] == value, f"Stale capture binding for {key}")
    builds = manifest["builds"]
    require(isinstance(builds, dict) and set(builds) == {"qristal-vision", "qristal-codec"}
            and all(isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h) for h in builds.values())
            and isinstance(manifest["rust"], list) and "host: aarch64-apple-darwin" in manifest["rust"]
            and "release: 1.100.0" in manifest["rust"], "Unexpected capture build")


def check_handoffs(files):
    """Bind the digest list to the reissued proofs and recorded numeric capture."""
    folder = "experiments/application/"
    cases = json.loads(files[folder + "comparison.json"])["cases"]
    packets = {f"{app}-{step}.vproof": cases[f"{app}-{step}"]["proof"]["packet"]
               for app in ("join", "registry") for step in ("base", "one")}
    expected = set(packets) | {"manifest.json", "AddressMain.json", "JoinMain.json",
                               "entalith-0.9.0.vsix", "entalith-verifier-0.9.0.tar"}
    expected.update(f"{item}.vproof" for item in (
        "literals", "address", "join-map", "join-conflict", "registry-map", "registry-conflict",
        "retain", "equal"))
    digests = {}
    for line in files[folder + "SHA256SUMS"].splitlines():
        value, _, name = line.partition("  ")
        require(name in expected and re.fullmatch(r"[0-9a-f]{64}", value),
                f"Malformed or duplicate handoff digest {name}")
        expected.remove(name)
        digests[name] = value
        if name in packets:
            require(packets[name] == value, f"Stale handoff digest {name}")
    require(not expected, f"Missing handoff entries {sorted(expected)}")
    check_capture(files, digests)
    capture = json.loads(files[folder + "manifest.json"])
    address = json.loads(files["experiments/address/results.json"])
    request = json.loads(files["goals/address/Corner.json"])
    rows = address.get("results", [])
    require(address.get("manifest") == digests["manifest.json"]
            and address.get("build") == capture["builds"]["qristal-vision"] == request.get("build")
            and request.get("revision") == capture["commit"]
            and address.get("wrong_selection_refused") == 30
            and [(r.get("run"), r.get("vertex")) for r in rows] ==
            [(run, vertex) for run in range(3) for vertex in (2, 3)],
            "Repeat the six address questions against the staged capture")
    matched = [r for r in rows if (r["run"], r["vertex"]) == (request["run"], request["vertex"])]
    require(len(matched) == 1 and matched[0].get("fixed") is request["fixed"]
            and matched[0].get("packet") == digests["address.vproof"], "Stale address packet")


def check_text(name, body):
    require("\r" not in body, f"{name} must use LF line endings")
    require(not body or body.endswith("\n"), f"{name} needs a final newline")
    require(not re.search(r"[ \t]+$", body, re.M), f"{name} contains trailing whitespace")


def check_client(files, package):
    client = json.loads(files["editors/vscode/package.json"])
    lock = json.loads(files["editors/vscode/package-lock.json"])
    root = lock["packages"][""]
    require(package["name"] == client["name"] == root["name"] == lock["name"],
            "VS Code name differs from Lake or npm")
    # The client can add an opt-in capability without changing historical proof identities.
    interface = json.loads(files["experiments/handoff/interfaces.json"])
    require(interface["verifier"] == package["version"] and
            interface["review_sha256"] == sha256(files["review/inputs.toml"].encode()).hexdigest(),
            "Verifier differs from the selected interface")
    require(interface["editor"] == client["version"] == root["version"] == lock["version"],
            "VS Code version differs from the selected interface or npm")
    name = f'entalith-{client["version"]}.vsix'
    require(re.fullmatch(r"[0-9a-f]{64}  " + re.escape(name) + r"\n",
                         files["experiments/handoff/editor.sha256"]), "Missing development VSIX digest")
    require(client["license"] == root["license"] == f'({package["license"]})',
            "VS Code license differs from Lake or npm")
    require(client["dependencies"] == root["dependencies"], "VS Code dependencies differ from npm")


def check(files):
    for name, body in files.items():
        check_text(name, body)
    for required in (
        "README.md",
        "docs/README.md",
        "docs/ANALYSIS.md",
        "docs/EDITOR.md",
        "docs/REPAIR.md",
        "docs/SAMPLING.md",
        "docs/SESSION.md",
        "docs/PREPARATION.md",
        "docs/COMPATIBILITY.md",
        "bin/entalith-explain",
        "bin/entalith-prepared",
        "preparation/store.py",
        "preparation/request.py",
        "review/preparation.sha256",
        "experiments/handoff/interfaces.json",
        "experiments/handoff/editor.sha256",
        "experiments/handoff/README.md",
        "experiments/handoff/PROTOCOL.md",
        "experiments/handoff/RESULTS.md",
        "experiments/handoff/MATRIX.md",
        "experiments/handoff/BOARD.md",
        "experiments/handoff/PROJECT.md",
        "experiments/handoff/PREPARATION.md",
        "experiments/handoff/BUILDERS.md",
        "experiments/handoff/WALKTHROUGH.md",
        "experiments/handoff/REHEARSAL.md",
        "docs/PROJECTS.md",
        "docs/CODEBOOK.md",
        "docs/EXTENDING.md",
        "docs/CHANGE.md",
        "docs/ADDRESS.md",
        "docs/VALIDATION-080.md",
        "experiments/distribution/README.md",
        "experiments/maintenance/PROTOCOL.md",
        "experiments/maintenance/COMMITMENTS.sha256",
        "experiments/projects/SCOPE.md",
        "experiments/application/README.md",
        "experiments/application/HANDOFF.md",
        "experiments/application/manifest.json",
        "experiments/application/SHA256SUMS",
        "experiments/application/SELECTION.md",
        "experiments/application/COMMITMENTS.sha256",
        "experiments/application/TRIAL.md",
        "experiments/application/EFFORT.md",
        "experiments/application/registry/README.md",
        "experiments/projects/PROTOCOL.md",
        "experiments/projects/AUTHORING.md",
        "experiments/projects/README.md",
        "experiments/session/PROTOCOL.md",
        "experiments/session/README.md",
        "experiments/callers/README.md",
        "experiments/sampling/PROTOCOL.md",
        "experiments/sampling/FOLLOWUP.md",
        "experiments/sampling/README.md",
        "bin/entalith-search",
        "experiments/repair/PROTOCOL.md",
        "experiments/repair/README.md",
        "bin/entalith-repair",
        "experiments/editor/README.md",
        "editors/vscode/package.json",
        "editors/vscode/package-lock.json",
        "docs/VALIDATION.md",
        "review/inputs.toml",
        "review/challenges.toml",
        "review/profiles.toml",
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
    check_review(files)
    check_milestones(files)
    check_measurements(files)
    check_handoffs(files)
    check_client(files, package)
    check_links(files)


def check_links(files):
    pages = {}
    for name, body in files.items():
        require(not PRIVATE.search(body), f"{name} contains a private reference")
        if name.endswith(".md"):
            pages[name] = list(prose(name, body))
            check_tables(name, pages[name])
    anchors = {name: headings(name, lines) for name, lines in pages.items()}
    links = 0
    for name, lines in pages.items():
        for i, line in lines:
            for link in re.findall(r"\]\(([^)]*)\)", line):
                url = urlsplit(link)
                if url.scheme == "https" and url.netloc:
                    continue
                path = unquote(url.path)
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
                why = f"{name}:{i} invalid link {link}"
                require(not url.scheme and not url.netloc and dest in files and link, why)
                if url.fragment and dest.endswith(".md"):
                    require(unquote(url.fragment) in anchors[dest], why)
                links += 1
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
        require(not name.lower().endswith((".zip", ".tar", ".tar.gz", ".tgz", ".vsix",
                                           ".log", ".wasm", ".wat", ".olean", ".vproof")),
                f"Unexpected artifact {name}")
        files[name] = git("cat-file", "blob", oid).decode()
    check(files)


if __name__ == "__main__":
    main()
