"""Build an installable, reproducible VSIX in an empty directory from the npm lock."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.sax.saxutils import escape, quoteattr
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "editors/vscode"
FILES = ("package.json", "extension.cjs", "entalith.tmLanguage.json", "language-configuration.json")
TYPES = {"vsixmanifest": "text/xml", "json": "application/json", "txt": "text/plain",
         "js": "application/javascript", "cjs": "application/javascript", "mjs": "application/javascript"}


def manifest(package):
    name, version, publisher, engine = map(quoteattr, (
        package["name"], package["version"], package["publisher"], package["engines"]["vscode"]))
    return f'''<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011"
                 xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">
  <Metadata>
    <Identity Language="en-US" Id={name} Version={version} Publisher={publisher}/>
    <DisplayName>{escape(package["displayName"])}</DisplayName>
    <Description xml:space="preserve">{escape(package["description"])}</Description>
    <Categories>{escape(",".join(package["categories"]))}</Categories>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value={engine}/>
      <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="workspace"/>
    </Properties>
    <License>extension/LICENSE.txt</License>
  </Metadata>
  <Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" d:Addressable="true"/>
    <Asset Type="Microsoft.VisualStudio.Services.Content.License" Path="extension/LICENSE.txt" d:Addressable="true"/>
  </Assets>
</PackageManifest>
'''.encode("utf-8")


def content_types():
    entries = "".join(f'<Default Extension="{ext}" ContentType="{kind}"/>\n' for ext, kind in TYPES.items())
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
            + entries + '</Types>\n').encode("utf-8")


def files(folder, offline):
    for name in ("package.json", "package-lock.json"):
        shutil.copyfile(HERE / name, folder / name)
    subprocess.run(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund",
                    *(["--offline"] if offline else [])], cwd=folder, check=True)
    package = json.loads((folder / "package.json").read_bytes())
    lock = json.loads((folder / "package-lock.json").read_bytes())["packages"]
    if package["version"] != lock[""]["version"]:
        raise ValueError("version mismatch in npm lock")
    result = {"extension/" + name: (HERE / name).read_bytes() for name in FILES}
    result["[Content_Types].xml"] = content_types()
    result["extension.vsixmanifest"] = manifest(package)
    result["extension/LICENSE.txt"] = (b"Entalith is available under Apache-2.0 OR MIT.\n"
                                       b"See THIRD-PARTY.txt for the bundled runtime dependencies.\n\n"
                                       + (ROOT / "LICENSE-APACHE").read_bytes() + b"\n"
                                       + (ROOT / "LICENSE-MIT").read_bytes())
    notices = []
    for key, spec in sorted(lock.items()):
        if not key:
            continue
        dep = folder / key
        if not dep.resolve().is_relative_to(folder.resolve()) or not spec.get("integrity"):
            raise ValueError("expected an integrity-pinned dependency")
        info = json.loads((dep / "package.json").read_bytes())
        if info["version"] != spec["version"] or key != "node_modules/" + info["name"]:
            raise ValueError(f"unexpected dependency {key}")
        labels = []
        for path in sorted(dep.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"unexpected link under {key}")
            if not path.is_file():
                continue
            if path.name.lower().startswith(("license", "notice", "copyright")):
                labels.append(path.read_bytes())
            elif path.suffix in (".js", ".cjs", ".mjs", ".json"):
                result["extension/" + path.relative_to(folder).as_posix()] = path.read_bytes()
        if not labels:
            raise ValueError(f"no license for {key}")
        notices.append(f'{info["name"]} {info["version"]}\n{spec["integrity"]}\n\n'.encode()
                       + b"\n".join(labels))
    result["extension/THIRD-PARTY.txt"] = b"\n\n".join(notices)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new .vsix file")
    parser.add_argument("--offline", action="store_true", help="use only already cached npm packages")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        contents = files(Path(temporary), args.offline)
    with ZipFile(args.output, "x") as archive:
        for name, data in sorted(contents.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    print(sha256(args.output.read_bytes()).hexdigest(), args.output.name, len(contents), "files")


if __name__ == "__main__":
    main()
