"""Controls for the staged publication checks, using synthetic inputs."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import unittest
from unittest.mock import patch

import check_docs as docs


class DocumentationTests(unittest.TestCase):
    def test_packages_stay_out_of_the_index(self):
        for suffix in ("vsix", "VSIX", "tar", "tar.gz", "tgz"):
            entry = f"100644 abcd 0\tbuild/extension.{suffix}\0".encode()
            with self.subTest(suffix=suffix), patch.object(docs, "git", return_value=entry) as git:
                with self.assertRaisesRegex(SystemExit, "Unexpected artifact"):
                    docs.main()
                git.assert_called_once_with("ls-files", "-s", "-z")

    def test_text_conventions(self):
        docs.check_text("empty", "")
        docs.check_text("sample", "line\n\n  indented\n")
        for sample, error in [("line", "final newline"), ("line\r\n", "LF line endings"),
                              ("bad \nmore\n", "trailing whitespace"), ("\t\n", "trailing whitespace")]:
            with self.subTest(sample=sample), self.assertRaisesRegex(SystemExit, error):
                docs.check_text("sample", sample)

    def test_links_ignore_fenced_examples(self):
        files = {
            "docs/start.md": "[Read](../README.md#try-it)\n~~~sh\n[bad](missing)\n~~~",
            "README.md": "# Try it\n````md\n```\n# Try it\n# Example\n`````",
        }
        with redirect_stdout(StringIO()):
            docs.check_links(files)
        files["docs/start.md"] = "[hidden](../README.md#example)"
        with self.assertRaisesRegex(SystemExit, "invalid link"):
            docs.check_links(files)

    def test_measurement_tables(self):
        table = "| Check | Time |\n| :--- | ---: |\n| A\\|B | 9 |\n"
        page = table + "\n" + table + "~~~md\n| ignore |\n~~~\n"
        docs.check_tables("ok", docs.prose("ok", page))
        for tail in ("| stale |\n", "| extra | data | here |\n", table):
            with self.subTest(tail=tail), self.assertRaisesRegex(SystemExit, "table"):
                docs.check_tables("mixed", docs.prose("mixed", table + tail))

    def test_malformed_fence(self):
        for end in ("~~~", "```", "````extra"):
            with self.subTest(end=end), self.assertRaisesRegex(SystemExit, "unclosed fence"):
                docs.check_links({"a.md": "````md\n# Inside\n" + end})

    def test_ambiguous_anchor(self):
        with self.assertRaisesRegex(SystemExit, "duplicate anchor"):
            docs.check_links({"a.md": "# Hello!\n### hello"})

    def test_private_references_even_in_code(self):
        for text in ("/" + "Users/alice/a", "/" + "home/user/a", "/" + "var/folders/x",
                     "/private/var/" + "folders/x", "C:" + r"\Users\name\x",
                     "d:" + "/users/example", "file:" + "///tmp/a",
                     "https://chatgpt." + "com/share/example"):
            with self.subTest(text=text), self.assertRaisesRegex(SystemExit, "private reference"):
                docs.check_links({"a.md": f"~~~\n{text}\n~~~"})

    def test_client_and_lock_follow_lake(self):
        package = dict(name="example", version="2", license="MIT")
        client = dict(package, version="2.1", license="(MIT)", dependencies={"lib": "1"})
        lock = dict(name="example", version="2.1", packages={"": client})
        api = "experiments/handoff/interfaces.json"
        inventory = "experiments/handoff/editor.sha256"
        interface = dict(editor="2.1", verifier="2", review_sha256=sha256(b"lock").hexdigest())
        files = {"editors/vscode/package.json": json.dumps(client),
                 "editors/vscode/package-lock.json": json.dumps(lock),
                 "review/inputs.toml": "lock", api: json.dumps(interface),
                 inventory: "1" * 64 + "  entalith-2.1.vsix\n"}
        docs.check_client(files, package)
        for field in interface:
            changed = json.dumps(dict(interface, **{field: "different"}))
            with self.subTest(field=field), self.assertRaises(SystemExit):
                docs.check_client({**files, api: changed}, package)
        for changed in (files[inventory] * 2, files[inventory].replace("2.1", "2"), "x" + files[inventory][1:]):
            with self.subTest(digest=changed), self.assertRaisesRegex(SystemExit, "VSIX"):
                docs.check_client({**files, inventory: changed}, package)
        for field in ("version", "name", "license", "dependencies"):
            changed = json.dumps(dict(client, **{field: "different"}))
            with self.subTest(field=field), self.assertRaisesRegex(SystemExit, "VS Code"):
                docs.check_client({**files, "editors/vscode/package.json": changed}, package)

    def test_roadmap_includes_open_work(self):
        plan = "S17–S18 in use, S24 open.\n~~~\nS25\n~~~"
        rows = "| S17–S18 | a | b |\n| S24 · partial | c | d |\n"
        docs.check_milestones({"docs/ROADMAP.md": plan, "docs/VALIDATION.md": rows})
        for changed in (rows.replace("S24", "S23"), rows + "| S18 | c | d |\n",
                        rows.replace("| S24 · partial", "| pending") + "See S24.\n"):
            with self.subTest(rows=changed), self.assertRaisesRegex(SystemExit, "roadmap ID"):
                docs.check_milestones({"docs/ROADMAP.md": plan, "docs/VALIDATION.md": changed})

    def test_each_recording_uses_the_current_review(self):
        lock = '[qristal]\ncommit = "selected"\n'
        sample = {"review": sha256(lock.encode()).hexdigest()}
        inventory = "synthetic launcher\n"
        current = dict(sample, host=sha256(inventory.encode()).hexdigest())
        records = {
            "experiments/authoring/timing.json": sample,
            "experiments/editor/results.json": {"per_session": sample},
            "experiments/editor/warm.json": sample,
            "experiments/repair/results.json": sample,
            "experiments/sampling/results.json": sample,
            "experiments/session/changes.json": sample,
            "experiments/session/flags.json": sample,
            "experiments/session/review.jsonl": sample,
            "experiments/session/cost.jsonl": sample,
            "experiments/session/interactive.jsonl": sample,
            "experiments/projects/changes.json": sample,
            "experiments/projects/reviews.json": sample,
            "experiments/projects/boundaries.json": sample,
            "experiments/projects/proofs.json": sample,
            "experiments/projects/entries.json": sample,
            "experiments/projects/performance.jsonl": sample,
            "experiments/projects/scope.json": sample,
            "experiments/application/comparison.json": sample,
            "experiments/address/results.json": sample,
            "experiments/handoff/reference.jsonl": sample,
            "experiments/handoff/matched.jsonl": sample,
            "experiments/handoff/repeated.jsonl": sample,
            "experiments/handoff/checked.jsonl": current,
            "experiments/handoff/project.jsonl": sample,
            "experiments/handoff/checked-project.jsonl": current,
            "experiments/handoff/exports.json": sample,
            "experiments/handoff/matrix.jsonl": {"result": sample},
            "experiments/callers/results.json": dict(sample, commit="selected"),
        }
        files = {name: json.dumps(data) + ("\n{}\n" if name.endswith(".jsonl") else "")
                 for name, data in records.items()}
        files["review/inputs.toml"] = lock
        files["review/preparation.sha256"] = inventory
        callers = "experiments/callers/results.json"
        name = "experiments/handoff/workflow.json"
        tasks = {}
        for domain in ("join", "registry"):
            steps = ["old", "issue", "audit", "wrong-claim", "wrong-goal", "wrong-source"]
            for edit in ("one", "two"):
                if edit == "two":
                    steps.extend(("cause", "misattributed"))
                tasks[f"{domain}-{edit}"] = {k: {"review_sha256": sample["review"]} for k in steps}
        files[name] = json.dumps(tasks)
        docs.check_measurements(files)
        for recording in ("experiments/handoff/checked.jsonl", "experiments/handoff/checked-project.jsonl"):
            with self.subTest(recording=recording), self.assertRaisesRegex(SystemExit, "launcher inventory"):
                docs.check_measurements({**files, recording: files[recording].replace(current["host"], "other")})
        tasks["registry-two"]["misattributed"]["review_sha256"] = "stale"
        with self.assertRaisesRegex(SystemExit, name):
            docs.check_measurements({**files, name: json.dumps(tasks)})
        del tasks["registry-two"]["misattributed"]
        with self.assertRaisesRegex(SystemExit, name):
            docs.check_measurements({**files, name: json.dumps(tasks)})
        with self.assertRaisesRegex(SystemExit, callers):
            docs.check_measurements({**files, callers: json.dumps(dict(sample, commit="stale"))})
        for name in records:
            with self.subTest(name=name), self.assertRaisesRegex(SystemExit, name):
                docs.check_measurements({**files, name: files[name].replace(sample["review"], "stale")})

    @staticmethod
    def capture(**updates):
        lock = '[qristal]\ncommit = "selected"\n'
        files = {"review/inputs.toml": lock}
        hashes = {}
        for name in ("probe.rs", "Main.lean", "runner.py"):
            files["experiments/callers/" + name] = name
            hashes[name] = sha256(name.encode()).hexdigest()
        study = sha256(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        files["experiments/callers/results.json"] = json.dumps(dict(study=study))
        pair = {"AddressMain.json": "1" * 64, "JoinMain.json": "2" * 64}
        data = dict(format="entalith.caller-study/2", files=pair, driver=hashes,
                    commit="selected", review=sha256(lock.encode()).hexdigest(),
                    builds={"qristal-codec": "3" * 64, "qristal-vision": "4" * 64},
                    rust=["host: aarch64-apple-darwin", "release: 1.100.0"])
        raw = json.dumps({**data, **updates}, sort_keys=True, indent=2) + "\n"
        digest = sha256(raw.encode()).hexdigest()
        files["experiments/application/manifest.json"] = raw
        files["experiments/application/HANDOFF.md"] = "expected=" + digest + "\n"
        return files, {**pair, "manifest.json": digest}

    def test_capture_bindings(self):
        files, digests = self.capture()
        docs.check_capture(files, digests)
        for name in (*files, "experiments/callers/extra.py"):
            edited = files.get(name, "") + " "
            if name.endswith("results.json"):
                edited = json.dumps(dict(study="stale"))
            if name.endswith("HANDOFF.md"):
                edited = files[name].replace("expected=", "expected=0")
            with self.subTest(name=name), self.assertRaises(SystemExit):
                docs.check_capture({**files, name: edited}, digests)
        for name in digests:
            with self.subTest(name=name), self.assertRaises(SystemExit):
                docs.check_capture(files, {**digests, name: "0" * 64})
        # Reprinting the digest in both places cannot rescue stale inputs.
        for key in ("driver", "commit", "review", "files", "format", "builds", "rust"):
            with self.subTest(key=key), self.assertRaises(SystemExit):
                docs.check_capture(*self.capture(**{key: "stale"}))

    def test_public_handoffs(self):
        folder = "experiments/application/"
        tags = ("registry-base", "registry-one", "join-base", "join-one")
        digests = {t: sha256(t.encode()).hexdigest() for t in tags}
        study = {"cases": {t: {"proof": {"packet": h}} for t, h in digests.items()}}
        lines = [f"{h}  {t}.vproof" for t, h in digests.items()]
        files, capture = self.capture()
        question = dict(revision="selected", build="4"*64, run=0, vertex=3, fixed=False)
        files["goals/address/Corner.json"] = json.dumps(question)
        address = dict(manifest=capture["manifest.json"], build=question["build"],
                       wrong_selection_refused=30,
                       results=[dict(run=r, vertex=v, fixed=v == 2 or r == 2, packet="0"*64)
                                for r in range(3) for v in (2, 3)])
        files["experiments/address/results.json"] = json.dumps(address)
        lines += [f"{h}  {name}" for name, h in capture.items()]
        lines += ["0" * 64 + "  " + name for name in (
            "literals.vproof", "address.vproof", "join-map.vproof", "join-conflict.vproof",
            "registry-map.vproof", "registry-conflict.vproof", "retain.vproof", "equal.vproof",
            "entalith-0.9.0.vsix", "entalith-verifier-0.9.0.tar")]

        def check(rows):
            docs.check_handoffs({**files, folder + "comparison.json": json.dumps(study),
                                 folder + "SHA256SUMS": "\n".join(rows)})

        check(lines)
        for change in ({"manifest": ""}, {"build": ""}, {"wrong_selection_refused": 29},
                       {"results": address["results"][:-1]}):
            files["experiments/address/results.json"] = json.dumps({**address, **change})
            with self.assertRaisesRegex(SystemExit, "address"):
                check(lines)
        files["experiments/address/results.json"] = json.dumps(address)
        with self.assertRaisesRegex(SystemExit, "address"):
            check([line.replace("0"*64, "1"*64) if line.endswith(" address.vproof") else line
                   for line in lines])
        for invalid in (lines[:-1], lines + lines[:1], lines[1:] + [lines[0].upper()],
                        [digests[tags[1]] + lines[0][64:]] + lines[1:]):
            with self.assertRaises(SystemExit):
                check(invalid)

    def test_lock_and_record_must_agree_with_inputs(self):
        files = {"a.lean": "import Init\n", "review/challenges.toml": "[x]\n[y]\n",
                 "review/profiles.toml": "[a]\n[b]\n[c]\n[d]\n"}
        lock = "[local]\n" + "".join(
            f'"{name}" = "{sha256(body.encode()).hexdigest()}"\n' for name, body in files.items()
        )
        files["review/inputs.toml"] = lock
        page = "docs/VALIDATION.md"
        digest = sha256(lock.encode()).hexdigest()
        files[page] = f"[review lock] {digest} 3 local inputs, 1 Lean modules, 2 challenges, 4 profiles"
        inventory = "review/preparation.sha256"
        host = ("bin/entalith-prepared", "preparation/store.py", "preparation/request.py")
        for name in host:
            files[name] = "source for " + name
        files[inventory] = "".join(f"{sha256(files[n].encode()).hexdigest()}  {n}\n"
                                   for n in ("review/inputs.toml", *host))
        docs.check_review(files)
        for name in (*host, inventory):
            with self.subTest(file=name), self.assertRaisesRegex(SystemExit, "preparation inventory"):
                docs.check_review({**files, name: files[name] + " "})
        for phrase in (digest, "3 local", "1 Lean", "2 challenges", "4 profiles"):
            changed = files[page].replace(phrase, "1" + phrase)
            with self.subTest(phrase=phrase), self.assertRaisesRegex(SystemExit, "summary"):
                docs.check_review({**files, page: changed})
        with self.assertRaisesRegex(SystemExit, "staged review lock"):
            docs.check_review({**files, "a.lean": "import Std\n"})


if __name__ == "__main__":
    unittest.main()
