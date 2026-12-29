"""Prepare downloadable release artifacts before building the project website."""
from pathlib import Path
import platform
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site/public/downloads"
CLI = ROOT / "kova-out/release/servakov"
SKILL = Path(".agents/skills/servakov/SKILL.md")
SOURCE_LIST = "SOURCES.txt"


def sources():
    if (ROOT / ".git").exists():
        paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    else:
        paths = (ROOT / SOURCE_LIST).read_text().splitlines()
    for path in paths:
        if not path:
            continue
        name = Path(path)
        if name.is_absolute() or ".." in name.parts or (ROOT / name).is_symlink():
            raise ValueError(f"Unexpected path {name}")
        if name.parts[0] in ("src", "tests", "docs", "benchmarks", "tools", "site", "demo") or name in (
            SKILL, Path("Makefile"), Path("README.md"), Path("kova.toml"), Path(".gitignore")
        ):
            yield name


def package():
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("The website offers a Linux x86-64 download. Package it on Linux x86-64.")
    files = sorted(sources())
    if Path("src/workers.kova") not in files:
        raise RuntimeError("Use a complete checkout or source release")
    OUT.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "kova-out") as temp:
        stage = Path(temp)
        with zipfile.ZipFile(stage / "ServaKov-source.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                archive.write(ROOT / path, Path("ServaKov") / path)
            archive.writestr("ServaKov/" + SOURCE_LIST, "".join(f"{p}\n" for p in files))
        with zipfile.ZipFile(stage / "benchmark.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for path in files:
                if path.is_relative_to("benchmarks/http"):
                    archive.write(ROOT / path, path.relative_to("benchmarks"))
            archive.write(ROOT / "site/public/results.json", "http/results.json")
        folder = stage / "ServaKov-linux-x86_64"
        (folder / SKILL.parent).mkdir(parents=True)
        shutil.copyfile(ROOT / SKILL, folder / SKILL)
        shutil.copyfile(ROOT / SKILL, stage / SKILL.name)
        shutil.copy2(CLI, folder / "servakov")
        (folder / "servakov").chmod(0o755)
        (folder / "README.md").write_text((ROOT / "tools/release.md").read_text())
        credits = (ROOT / "demo/CREDITS.md").read_text().replace("](public/", "](dist/public/")
        (folder / "CREDITS.md").write_text(credits)
        dist = ROOT / "demo/dist"
        manifest = dist / ".servakov-files"
        for name in manifest.read_text().splitlines():
            if not name.startswith(("public/", "api/")) or ".." in Path(name).parts:
                raise ValueError(f"Unexpected output {name}")
            target = folder / "dist" / name
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copy2(dist / name, target)
        shutil.copy2(manifest, folder / "dist/.servakov-files")
        with tarfile.open(stage / (folder.name + ".tar.gz"), "w:gz") as archive:
            archive.add(folder, arcname=folder.name)
        for file in stage.iterdir():
            if file.is_file():
                file.replace(OUT / file.name)


if __name__ == "__main__":
    package()
