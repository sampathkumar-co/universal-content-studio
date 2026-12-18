"""Install this Agent Skill into one project's Claude Code and Codex skill paths."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_manifest(source):
    manifest = json.loads((source / "MANIFEST.json").read_text(encoding="utf-8"))
    if manifest["name"] != "universal-content-studio":
        raise ValueError("Unexpected skill name")
    files = manifest["files"]
    if "SKILL.md" not in files or not all(
        re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", name)
        and all(part not in (".", "..") for part in name.split("/"))
        and not Path(name).is_absolute()
        for name in files
    ):
        raise ValueError("Unsafe or incomplete file manifest")
    for name, expected in files.items():
        path = source / name
        if not path.resolve().is_relative_to(source) or not path.is_file() or sha256(path) != expected:
            raise ValueError(f"Missing or modified release file: {name}")
    return manifest


def verify(destination, manifest, source):
    if not destination.is_dir() or destination.is_symlink() or getattr(destination, "is_junction", lambda: False)():
        return False
    digest = lambda relative: sha256(destination / relative)
    try:
        return (digest("MANIFEST.json") == sha256(source / "MANIFEST.json") and
                all((destination / path).resolve().is_relative_to(destination)
                    and digest(path) == expected for path, expected in manifest["files"].items()))
    except OSError:
        return False


def install(source, project, check_only=False):
    manifest = load_manifest(source)
    destinations = [project / folder / "skills" / manifest["name"] for folder in (".claude", ".agents")]
    for destination in destinations:
        if destination.resolve() != destination:
            raise ValueError(f"Skill path traverses a link or junction: {destination}")
        if check_only or destination.exists():
            if not verify(destination, manifest, source):
                raise ValueError(f"{destination} is missing or differs from this release")
    for destination in destinations:
        if check_only or destination.exists():
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".universal-content-studio-", dir=destination.parent) as folder:
            staged = Path(folder) / manifest["name"]
            staged.mkdir()
            for name in [*manifest["files"], "MANIFEST.json"]:
                item = staged / name
                item.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / name, item)
            if not verify(staged, manifest, source):
                raise ValueError("Staged install checksum failed")
            staged.rename(destination)
    return [str(destination) for destination in destinations]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path, help="Existing directory opened in both agents")
    cli.add_argument("--check", action="store_true", help="Verify both installs without writing")
    args = cli.parse_args()
    project = args.project.resolve(strict=True)
    if not project.is_dir():
        cli.error("Project must be an existing directory")
    for installed in install(Path(__file__).resolve().parent, project, args.check):
        print(installed)


if __name__ == "__main__":
    main()
