"""Build the full Kova 0.3.2 release matrix on Linux x86-64 via make release."""
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zipfile

from package_site import CLI, OUT, ROOT, native_archive

DEST = ROOT / "kova-out/release-assets"
TARGETS = ("linux-x86_64", "linux-arm64", "macos-arm64", "windows-x86_64", "windows-arm64")


def check_arch(binary, target):
    """Check the machine type in the executable itself, including the demo handler."""
    data = binary.read_bytes()
    if target.startswith("linux-"):
        valid = data[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", data, 18)[0] == (
            183 if target.endswith("arm64") else 62)
    elif target.startswith("windows-"):
        pe = struct.unpack_from("<I", data, 60)[0]
        valid = (data[:2] == b"MZ" and data[pe:pe+4] == b"PE\0\0"
                 and struct.unpack_from("<H", data, pe+4)[0] == (
                     0xaa64 if target.endswith("arm64") else 0x8664))
    else:
        valid = struct.unpack_from("<II", data) == (0xfeedfacf, 0x0100000c)
    if not valid:
        raise ValueError(f"{binary} is not a {target} executable")


def worker_source(temp):
    # Reuse the CLI's actual worker wrapper, isolated from old incremental builds.
    root = temp / "worker"
    (root / "pages").mkdir(parents=True)
    (root / "pages/index.html.md").write_text("# Gallery\n")
    shutil.copytree(ROOT / "demo/generated/server", root / "generated/server")
    subprocess.run([CLI, "build", root, "--strict"], cwd=ROOT, check=True)
    source, = (root / ".servakov/bin").glob("*/views.kova")
    return source


def package_targets(temp, artifacts):
    source = worker_source(temp)
    for target in TARGETS:
        if target == "linux-x86_64":
            # Use exactly the same files that the website offers for download.
            check_arch(CLI, target)
            check_arch(ROOT / "demo/dist/api/views.worker", target)
            shutil.copyfile(OUT / "ServaKov-linux-x86_64.tar.gz", artifacts / "ServaKov-linux-x86_64.tar.gz")
            continue
        out = temp / target
        suffix = ".exe" if target.startswith("windows-") else ""
        cmd = ["kova", "build", "--release", f"--target={target}", f"--out-dir={out}"]
        subprocess.run(cmd, check=True, cwd=ROOT)
        subprocess.run([*cmd, source], check=True, cwd=ROOT)
        cli, worker = out / ("servakov" + suffix), out / ("views" + suffix)
        check_arch(cli, target)
        check_arch(worker, target)
        archive = native_archive(temp, target, cli, worker)
        archive.rename(artifacts / archive.name)


def package():
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        temp = Path(tmp)
        artifacts = temp / "assets"
        artifacts.mkdir()
        package_targets(temp, artifacts)
        for file in ("ServaKov-source.zip", "SKILL.md", "benchmark.zip"):
            shutil.copyfile(OUT / file, artifacts / file)
        with zipfile.ZipFile(artifacts / "ServaKov-browser-wasm.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
            for ext in ("wasm", "js", "d.ts"):
                name = f"app.{ext}"
                bundle.write(ROOT / "site/public/playground" / name, f"ServaKov-browser-wasm/{name}")
            bundle.write(ROOT / "tools/wasm.md", "ServaKov-browser-wasm/README.md")
        shutil.make_archive(str(artifacts / "ServaKov-site"), "zip", ROOT / "kova-out/pages")
        hashes = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
                  for path in sorted(artifacts.iterdir())]
        (artifacts / "SHA256SUMS").write_text("".join(hashes))
        if DEST.exists():
            if not (DEST / "SHA256SUMS").is_file() or DEST.is_symlink():
                raise RuntimeError(f"Unexpected release directory: {DEST}")
            DEST.rename(temp / "previous")
        artifacts.rename(DEST)
    print(f"Release assets → {DEST.relative_to(ROOT)}")


if __name__ == "__main__":
    package()
