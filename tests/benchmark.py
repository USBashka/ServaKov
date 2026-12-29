"""Measure release CLI wall time including startup, cache and file I/O.

Fixtures and edits are prepared outside timers. The driver uses only the
standard library. When measuring v0.1, its external tools must be on PATH.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
COUNTS = re.compile(r"pages (\d+) built, (\d+) cached\s+api (\d+) built, (\d+) cached")
ARTICLE = """---
title: "Дневник №{i}"
description: >-
  Утренний маршрут по долине.
  Список вещей и заметки.
tags: [путешествия, горы]
---
# День {i}

Мы прошли **перевал** и свернули к [озеру](/lake/).

## Что взять

- Вода и *еда*
- Карта и компас
- Красная куртка

> Перед выходом проверьте прогноз.

| Точка | Км |
| --- | ---: |
| Источник | 2 |
| Перевал | 6 |

```text
route-{i}
```
"""


def prepare(folder, fixture, size):
    if fixture.startswith("demo"):
        skip = ["dist", ".servakov", "kova-out"]
        if fixture == "demo-static":
            skip.append("server")
        shutil.copytree(ROOT / "demo", folder, ignore=shutil.ignore_patterns(*skip))
        # Change only a translation so its stamped source remains valid.
        return folder / "generated/en/about/index.html.md", size, int(fixture == "demo")
    pages = folder / "pages"
    pages.mkdir(parents=True)
    (pages / "template.html.md").write_text(
        '<header>{{site}}</header>\n\n<main>\n\n{{content}}\n\n</main>\n')
    article = ARTICLE.partition("```text")[0] if fixture == "prose" else ARTICLE
    for number in range(size):
        (pages / f"day-{number}.html.md").write_text(article.format(i=number))
    return pages / "day-0.html.md", size, 0


def measure(binary, folder, expected):
    start = time.perf_counter_ns()
    run = subprocess.run([binary, "build", folder, "--strict"], capture_output=True)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    match = COUNTS.search(run.stdout.decode())
    if run.returncode or not match or tuple(map(int, match.groups())) != expected:
        raise RuntimeError((run.stdout, run.stderr, expected))
    return round(elapsed, 3)


def benchmark(binary, fixture, count, repeats, work):
    results = {"clean": [], "cached": [], "one_edit": []}
    for iteration in range(repeats + 1):
        with tempfile.TemporaryDirectory(dir=work) as directory:
            folder = Path(directory) / "site"
            edited, n, api = prepare(folder, fixture, count)
            clean = measure(binary, folder, (n, 0, api, 0))
            cached = measure(binary, folder, (0, n, 0, api))
            edited.write_text(edited.read_text() + "\nПравка текста.\n")
            changed = measure(binary, folder, (1, n - 1, 0, api))
            output = "en/about" if fixture.startswith("demo") else "day-0"
            target = folder / "dist/public" / output
            for ext in ("html", "md"):
                if "Правка текста." not in (target / f"index.{ext}").read_text():
                    raise RuntimeError("The changed page was not updated")
            if iteration:  # one unreported warm-up triplet for the OS page cache
                for key, elapsed in zip(results, (clean, cached, changed)):
                    results[key].append(elapsed)
    return results


def measure_compilation(work, runs):
    samples = []
    for iteration in range(runs + 1):
        with tempfile.TemporaryDirectory(dir=work) as directory:
            start = time.perf_counter_ns()
            subprocess.run(["kova", "build", "--release", "--no-cache",
                            f"--out-dir={directory}"], cwd=ROOT, check=True,
                           stdout=subprocess.DEVNULL)
            elapsed = (time.perf_counter_ns() - start) / 1e6
            if iteration:
                samples.append(round(elapsed, 3))
    return samples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, default=ROOT / "kova-out/release/servakov")
    parser.add_argument("--pages", type=int, default=100)
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--compile", action="store_true",
                        help="also measure compiling this checkout's CLI with Kova")
    fixtures = ("demo", "demo-static", "article", "journal", "prose")
    parser.add_argument("--only", choices=fixtures, nargs="+")
    args = parser.parse_args()
    if args.runs < 1 or args.pages < 1:
        parser.error("runs and pages must be positive")
    binary = args.binary.resolve()
    version = subprocess.check_output([binary, "version"], text=True).strip()
    work = ROOT / "kova-out"
    work.mkdir(exist_ok=True)
    report = {"version": version, "unit": "ms", "runs": args.runs, "samples": {}}
    print(version, "median ms (clean, cached, one edit)", flush=True)
    demo = ROOT / "demo"
    languages = json.loads((demo / "servakov.json").read_text())["languages"]
    pages = sum(p.name != "template.html.md" for p in (demo / "pages").rglob("*.html.md"))
    for fixture in args.only or fixtures:
        count = pages * (1 + len(languages)) if fixture.startswith("demo") else (
            1 if fixture == "article" else args.pages)
        samples = benchmark(binary, fixture, count, args.runs, work)
        label = f"{fixture}-{count}"
        report["samples"][label] = samples
        print(label, *(round(statistics.median(v), 3) for v in samples.values()), flush=True)
    if args.compile:
        report["compile_cli"] = measure_compilation(work, args.runs)
        print("compile CLI", statistics.median(report["compile_cli"]), flush=True)
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
