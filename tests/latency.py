"""Time complete localhost requests, one new TCP connection at a time."""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

from integration import CLI, ROOT, demo, request, server


def measure(port, method, path, expected, runs, warmup):
    times = []
    for i in range(warmup + runs):
        start = time.perf_counter_ns()
        status, _, body = request(port, path, method)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        if status != 200:
            raise RuntimeError(f"{method} {path}: HTTP {status}")
        if expected is not None:
            valid = body == expected
        else:
            valid = json.loads(body) == {"views": i + 1 if method == "POST" else 0}
        if not valid:
            raise RuntimeError(f"Incorrect response for {method} {path}")
        if i >= warmup:
            times.append(round(elapsed, 4))
    return times


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=200)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("runs must be positive")
    version = subprocess.check_output([CLI, "version"], text=True).strip()
    report = {"version": version, "unit": "ms", "runs": args.runs,
              "warmup": 10, "samples": {}}
    print(version, "localhost ms (median, p95)")
    with tempfile.TemporaryDirectory(dir=ROOT / "kova-out") as directory:
        dist = demo(Path(directory) / "site")
        cases = [
            ("GET", "/", (dist / "public/index.html").read_bytes()),
            ("GET", "/index.md", (dist / "public/index.md").read_bytes()),
            ("GET", "/api/views?id=16", None),
            ("POST", "/api/views?id=16", None),
        ]
        with server(dist) as port:
            for method, path, expected in cases:
                samples = measure(port, method, path, expected, args.runs, report["warmup"])
                report["samples"][f"{method} {path}"] = samples
                print(method, path, round(statistics.median(samples), 4),
                      sorted(samples)[math.ceil(args.runs * 0.95) - 1])
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
