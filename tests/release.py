"""Verify the shipped files after make pages release. No network or Git required."""
import hashlib
from pathlib import Path
import platform
import subprocess
import tarfile
import tempfile
import tomllib
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "kova-out/release-assets"
PAGES = ROOT / "kova-out/pages"
VERSION = tomllib.loads((ROOT / "kova.toml").read_text())["version"]
SKILL = ".agents/skills/servakov/SKILL.md"
TARGETS = ("linux-x86_64", "linux-arm64", "macos-arm64", "windows-x86_64", "windows-arm64")


def filename(target):
    return f"ServaKov-{target}" + (".zip" if target.startswith("windows") else ".tar.gz")


class Release(unittest.TestCase):
    def test_assets_and_checksums(self):
        names = {filename(target) for target in TARGETS} | {"ServaKov-browser-wasm.zip"}
        self.assertEqual({p.name for p in ASSETS.iterdir()}, names | {"SHA256SUMS"})
        expected = "".join(f"{hashlib.sha256((ASSETS / n).read_bytes()).hexdigest()}  {n}\n"
                           for n in sorted(names))
        self.assertEqual((ASSETS / "SHA256SUMS").read_text(), expected)
        with zipfile.ZipFile(ASSETS / "ServaKov-browser-wasm.zip") as bundle:
            prefix = "ServaKov-browser-wasm/"
            self.assertCountEqual(bundle.namelist(),
                                  [prefix + f for f in ("app.wasm", "app.js", "app.d.ts", "README.md")])
            for ext in ("wasm", "js", "d.ts"):
                self.assertEqual(bundle.read(prefix + "app." + ext),
                                 (PAGES / f"playground/app.{ext}").read_bytes())

    def test_cli_packages(self):
        for target in TARGETS:
            with self.subTest(target=target):
                prefix = f"ServaKov-{target}/"
                archive = ASSETS / filename(target)
                if archive.suffix == ".zip":
                    with zipfile.ZipFile(archive) as bundle:
                        self.assertCountEqual(bundle.namelist(), [prefix + "servakov.exe", prefix + SKILL])
                        self.assertEqual(bundle.read(prefix + SKILL), (ROOT / SKILL).read_bytes())
                        self.assertIsNone(bundle.testzip())
                else:
                    with tarfile.open(archive, "r:gz") as bundle:
                        self.assertCountEqual(bundle.getnames(), [prefix + "servakov", prefix + SKILL])
                        self.assertTrue(all(entry.isfile() for entry in bundle))
                        self.assertEqual(bundle.getmember(prefix + "servakov").mode, 0o755)
                        self.assertEqual(bundle.extractfile(prefix + SKILL).read(), (ROOT / SKILL).read_bytes())

    def test_packaged_cli(self):
        arch = {"amd64": "x86_64", "aarch64": "arm64", "arm64": "arm64", "x86_64": "x86_64"}[platform.machine().lower()]
        system = {"Darwin": "macos", "Windows": "windows", "Linux": "linux"}[platform.system()]
        target = system + "-" + arch
        with tempfile.TemporaryDirectory() as tmp:
            archive = ASSETS / filename(target)
            if system == "windows":
                cli = Path(tmp) / "servakov.exe"
                with zipfile.ZipFile(archive) as bundle:
                    cli.write_bytes(bundle.read(f"ServaKov-{target}/servakov.exe"))
            else:
                cli = Path(tmp) / "servakov"
                with tarfile.open(archive) as bundle:
                    member = bundle.getmember(f"ServaKov-{target}/servakov")
                    cli.write_bytes(bundle.extractfile(member).read())
                    cli.chmod(member.mode)

            def run(*args):
                return subprocess.check_output([cli, *args], cwd=tmp, text=True, env={"PATH": ""}, timeout=15)

            self.assertEqual(run("--version").strip(), "ServaKov " + VERSION)
            run("init", "example")
            self.assertIn("1 built", run("build", "example", "--strict"))
            self.assertIn("1 cached", run("build", "example", "--strict"))

    def test_pages_use_github_downloads(self):
        self.assertFalse((PAGES / "downloads").exists())
        self.assertFalse([p for p in PAGES.rglob("*") if p.name.endswith((".zip", ".tar.gz"))])
        origin = "https://github.com/USBashka/ServaKov"
        for locale in ("", "en", "es-AR"):
            home = (PAGES / locale / "index.html").read_text()
            self.assertIn(f"{origin}/archive/refs/tags/v{VERSION}.zip", home)
            self.assertIn(f"{origin}/releases/latest/download/ServaKov-linux-x86_64.tar.gz", home)
            self.assertIn(f"<span>v{VERSION}</span>", home)
            for ext in ("html", "md"):
                docs = (PAGES / locale / f"docs/index.{ext}").read_text()
                self.assertNotIn("/downloads/", docs)
                self.assertNotIn("serve ./dist", docs)
                self.assertIn("Source code (zip)", docs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
