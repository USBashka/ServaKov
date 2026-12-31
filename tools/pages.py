"""Assemble the static website and gallery for hosting under a GitHub project URL."""
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "kova-out/pages"


def markup(text, path, gallery):
    # Keep tutorial code (including absolute URLs in the editable example) unchanged.
    prefix = "../" * (len(path.parts) - 1) or "./"
    if path.suffix == ".html":
        if gallery:
            locale = re.search(r'<html lang="([^"]+)">', text)[1]
            home = "" if locale == "ru" else locale + "/"
            text = text.replace("<html lang=", "<html data-static lang=", 1)
            text = text.replace("</footer>", f'<a href="{prefix}../{home}">ServaKov</a></footer>')
        else:
            text = re.sub(r"<!-- demo-link (/\S*) (.*?) -->", r'<a href="/demo\1">\2</a>', text)
        return re.sub(r"""(\b(?:href|src)=["'])/(?!/)""", lambda m: m[1]+prefix, text)
    fenced = False
    result = []
    for line in text.splitlines(keepends=True):
        if line.startswith("```"):
            fenced = not fenced
        if not fenced:
            line = re.sub(r"\]\(/(?!/)", "](" + prefix, line)
        result.append(line)
    return "".join(result)


def stage(project, target):
    dist = ROOT / project / "dist"
    public = dist / "public"
    for name in (dist / ".servakov-files").read_text().splitlines():
        if not name.startswith("public/"):
            continue
        path = Path(name).relative_to("public")
        # Older checkouts may still have the generated v0.3.1 download mirrors.
        if project == "site" and path.parts[0] == "downloads":
            continue
        src, dest = public / path, target / path
        if ".." in path.parts or not src.resolve().is_relative_to(public.resolve()):
            raise ValueError(f"Unexpected output {name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".html" or path.name == "llms.txt" or path.suffix == ".md":
            dest.write_text(markup(src.read_text(), path, project == "demo"))
        else:
            shutil.copyfile(src, dest)
    credits = (ROOT / project / "CREDITS.md").read_text().replace("](public/", "](")
    (target / "CREDITS.md").write_text(credits)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=OUT.parent) as tmp:
        pages = Path(tmp) / "public"
        stage("site", pages)
        stage("demo", pages / "demo")
        (pages / ".nojekyll").touch()
        if OUT.exists():
            if not (OUT / ".nojekyll").is_file() or (OUT / ".git").exists():
                raise ValueError(f"{OUT} is not a Pages build directory")
            OUT.rename(Path(tmp) / "previous")
        pages.rename(OUT)
    print(f"GitHub Pages → {OUT.relative_to(ROOT)}")
