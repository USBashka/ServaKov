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


def native_archive(stage, platform_name, cli, worker):
    """Include just the managed demo output and the two matching executables."""
    suffix = ".exe" if platform_name.startswith("windows-") else ""
    folder = stage / f"ServaKov-{platform_name}"
    (folder / SKILL.parent).mkdir(parents=True)
    shutil.copyfile(ROOT / SKILL, folder / SKILL)
    command = folder / ("servakov" + suffix)
    shutil.copyfile(cli, command)
    command.chmod(0o755)
    readme = (ROOT / "tools/release.md").read_text().replace("{target}", platform_name)
    if suffix:
        readme = readme.replace("```bash", "```powershell").replace("./servakov", ".\\servakov.exe")
        readme = readme.replace("`servakov`", "`servakov.exe`").replace("views.worker", "views.worker.exe")
    (folder / "README.md").write_text(readme)
    credits = (ROOT / "demo/CREDITS.md").read_text().replace("](public/", "](dist/public/")
    (folder / "CREDITS.md").write_text(credits)
    dist = ROOT / "demo/dist"
    names = []
    for name in (dist / ".servakov-files").read_text().splitlines():
        if name == "api/views.worker":
            src = worker
            name += suffix
        elif name.startswith("public/") and ".." not in Path(name).parts:
            src = dist / name
        else:
            raise ValueError(f"Unexpected output {name}")
        target = folder / "dist" / name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, target)
        target.chmod(0o755 if name.startswith("api/") else 0o644)
        names.append(name)
    if "api/views.worker" + suffix not in names:
        raise ValueError("Build the demo with its views worker before packaging")
    (folder / "dist/.servakov-files").write_text("".join(f"{name}\n" for name in names))
    if suffix:
        return Path(shutil.make_archive(str(folder), "zip", folder.parent, folder.name))
    path = stage / (folder.name + ".tar.gz")
    with tarfile.open(path, "w:gz") as archive:
        archive.add(folder, arcname=folder.name)
    return path


def package():
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("The website offers a Linux x86-64 download. Package it on Linux x86-64.")
    files = sorted(sources())
    if Path("src/workers.kova") not in files:
        raise RuntimeError("Use a complete checkout or source release")
    OUT.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(ROOT / "demo/public/preferences.js", ROOT / "site/public/preferences.js")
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
        shutil.copyfile(ROOT / SKILL, stage / SKILL.name)
        native_archive(stage, "linux-x86_64", CLI, ROOT / "demo/dist/api/views.worker")
        for file in stage.iterdir():
            if file.is_file():
                file.replace(OUT / file.name)


if __name__ == "__main__":
    package()
