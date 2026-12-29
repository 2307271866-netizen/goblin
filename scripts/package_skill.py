"""Build a local zip or install a fresh copy without replacing an existing skill."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "goblin"
RESOURCES = (
    "SKILL.md", "LICENSE", "agents/openai.yaml", "assets/compare.html",
    "references/coordination.md", "references/exploration.md", "references/interface.md",
    "references/preferences.md", "references/product.md", "references/software.md",
    "references/writing.md",
)


def files():
    """Only distribute named resources. A local reference may contain personal notes."""
    for name in RESOURCES:
        path = SOURCE / name
        if not path.is_file() or path.resolve() != path.absolute():
            raise ValueError(f"Invalid resource: {path}")
        yield path.relative_to(SOURCE), path.read_bytes()


def install(project):
    project = Path(project).resolve(strict=True)
    if not project.is_dir():
        raise NotADirectoryError(project)
    dest = project / ".agents/skills/goblin"
    if dest.resolve() != dest:
        raise ValueError("Refusing a linked skill path")
    if dest.exists():
        raise FileExistsError(dest)
    resources = list(files())
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="goblin-install-", dir=dest.parent.parent) as temp:
        stage = Path(temp) / "goblin"
        for rel, data in resources:
            path = stage / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
        if dest.exists() or dest.resolve() != dest:
            raise FileExistsError(dest)
        stage.rename(dest)
    return dest


def build(dest):
    resources = list(files())
    dest.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(dest, "w") as archive:
        for rel, data in resources:
            item = ZipInfo("goblin/" + rel.as_posix(), (2026, 12, 27, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=ZIP_DEFLATED)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", type=Path, metavar="PROJECT")
    args = parser.parse_args()
    if args.install:
        try:
            print(install(args.install))
        except (ValueError, OSError) as err:
            parser.error(f"Installation stopped, no overwrite: {err}")
    else:
        print(build(ROOT / "dist/goblin.zip"))
