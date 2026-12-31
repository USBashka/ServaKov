"""Package the five native CLIs and the browser renderer via make release."""
import gzip
import hashlib
import io
from pathlib import Path
import struct
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "kova-out/release-assets"
SKILL = Path(".agents/skills/servakov/SKILL.md")
TARGETS = ("linux-x86_64", "linux-arm64", "macos-arm64", "windows-x86_64", "windows-arm64")


def check_arch(binary, target):
    """Check the machine type in the executable itself."""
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


def archive(folder, target, files):
    """Only explicit inputs, with fixed permissions and timestamps for reproducibility."""
    name = f"ServaKov-{target}"
    if target.startswith("windows-") or target == "browser-wasm":
        with zipfile.ZipFile(folder / (name + ".zip"), "w") as bundle:
            for path, src in files.items():
                entry = zipfile.ZipInfo(f"{name}/{path}")
                entry.external_attr = (0o100755 if path.endswith(".exe") else 0o100644) << 16
                bundle.writestr(entry, src.read_bytes(), zipfile.ZIP_DEFLATED, compresslevel=9)
    else:
        with (folder / (name + ".tar.gz")).open("wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w") as bundle:
                    for path, src in files.items():
                        data = src.read_bytes()
                        entry = tarfile.TarInfo(f"{name}/{path}")
                        entry.mode = 0o755 if path == "servakov" else 0o644
                        entry.size = len(data)
                        bundle.addfile(entry, io.BytesIO(data))


def package():
    DEST.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        temp = Path(tmp)
        artifacts = temp / "assets"
        artifacts.mkdir()
        for target in TARGETS:
            out = temp / target
            exe = "servakov.exe" if target.startswith("windows-") else "servakov"
            subprocess.run(["kova", "build", "--release", f"--target={target}", f"--out-dir={out}"],
                           check=True, cwd=ROOT)
            check_arch(out / exe, target)
            archive(artifacts, target, {exe: out / exe, SKILL.as_posix(): ROOT / SKILL})

        wasm = ROOT / "site/public/playground"
        archive(artifacts, "browser-wasm", {
            "app.wasm": wasm / "app.wasm",
            "app.js": wasm / "app.js",
            "app.d.ts": wasm / "app.d.ts",
            "README.md": ROOT / "tools/wasm.md",
        })
        hashes = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
                  for path in sorted(artifacts.iterdir())]
        (artifacts / "SHA256SUMS").write_text("".join(hashes), newline="\n")
        if DEST.exists():
            if not (DEST / "SHA256SUMS").is_file() or DEST.is_symlink():
                raise RuntimeError(f"Unexpected release directory: {DEST}")
            DEST.rename(temp / "previous")
        artifacts.rename(DEST)
    print(f"Release assets → {DEST.relative_to(ROOT)}")


if __name__ == "__main__":
    package()
