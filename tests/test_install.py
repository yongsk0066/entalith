"""A destination never authorizes itself, even if its own manifest agrees."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import install


class Install(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = sha256((ROOT / install.LOCK).read_bytes()).hexdigest()
        cls.files = install.approved(ROOT, cls.review)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "verifier"

    def test_interrupt(self):
        # Interrupt immediately before the only publication step.
        with patch.object(Path, "replace", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            install.install(self.folder, self.files)
        self.assertEqual(list(self.folder.iterdir()), [])
        with self.assertRaises(ValueError):
            install.check(self.folder, self.files)
        with self.assertRaises(FileExistsError):
            install.install(self.folder, self.files)
        fresh = self.folder.with_name("fresh")
        install.install(fresh, self.files)
        install.check(fresh, self.files)
        with self.assertRaises(FileExistsError):
            install.install(fresh, self.files)
        install.check(fresh, self.files)

    def test_policy_and_inputs(self):
        install.install(self.folder, self.files)
        root = self.folder
        with self.assertRaises(ValueError):
            install.approved(root, "0" * 64)
        path = root / install.LOCK
        original = path.read_bytes()
        path.write_bytes(original.replace(b"strict-constructive", b"other"))
        with self.assertRaisesRegex(ValueError, "review differs"):
            install.approved(root, self.review)
        with self.assertRaisesRegex(ValueError, "policy"):
            install.approved(root, sha256(path.read_bytes()).hexdigest())
        # Even bypassing check, the staged CLI must refuse this selection.
        cli = root / install.CLI
        result = subprocess.run([cli, "verify", "empty.ent", "--expect", "product", "--json"],
                                cwd=root, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("policy", json.loads(result.stdout)["reason"])
        path.write_bytes(original)
        cli.write_bytes(cli.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "changed input"):
            install.approved(root, self.review)
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            install.check(root, self.files)
        cli.unlink()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            install.check(root, self.files)

    def test_extras_and_links(self):
        install.install(self.folder, self.files)
        path = self.folder / "extra"
        for create in [lambda: path.write_bytes(b""),
                       lambda: path.hardlink_to(self.folder / install.LOCK),
                       lambda: path.symlink_to(self.folder / "bin", target_is_directory=True)]:
            create()
            with self.assertRaises(ValueError):
                install.check(self.folder, self.files)
            path.unlink()
        cli = self.folder / install.CLI
        cli.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "executable"):
            install.check(self.folder, self.files)

    def test_native_receipt(self):
        self.folder.mkdir()
        exe = self.folder / "analyzer"
        manifest = self.folder / "manifest.json"
        exe.write_bytes(b"local product")
        exe.chmod(0o700)

        def update():
            manifest.write_text(json.dumps({"review": self.review, "native": True,
                                           "products": {"analyzer": sha256(exe.read_bytes()).hexdigest()}}))

        update()
        receipt = install.native(self.folder, self.review)
        install.native(self.folder, self.review, receipt)
        exe.write_bytes(b"replacement")
        with self.assertRaisesRegex(ValueError, "product differs"):
            install.native(self.folder, self.review, receipt)
        update()
        with self.assertRaisesRegex(ValueError, "builder receipt"):
            install.native(self.folder, self.review, receipt)

    def test_archive(self):
        alternate = self.folder.with_name("other")
        install.archive(self.folder, self.files)
        install.archive(alternate, dict(reversed(list(self.files.items()))))
        self.assertEqual(self.folder.read_bytes(), alternate.read_bytes())
        with self.assertRaises(FileExistsError):
            install.archive(alternate, self.files)
        with tarfile.open(alternate, "r:") as tar:
            self.assertEqual(tar.getnames(), ["entalith/" + key for key in sorted(self.files)])
            for member in tar:
                name = member.name.removeprefix("entalith/")
                self.assertTrue(member.isfile())
                self.assertEqual(member.mode, 0o755 if name == install.CLI else 0o644)
                self.assertEqual(tar.extractfile(member).read(), self.files[name])


if __name__ == "__main__":
    unittest.main()
