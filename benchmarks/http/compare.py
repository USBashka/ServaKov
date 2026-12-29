"""Local ServaKov / FastAPI / Axum comparison. Linux, no external traffic."""
import argparse
import contextlib
import hashlib
import http.client
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import tomllib

HERE = Path(__file__).resolve().parent
STACKS = ["ServaKov", "FastAPI", "0.2.0", "Axum", "NoCache"]
CASES = {"html": ("GET", "/"), "md": ("GET", "/index.md"),
         "read": ("GET", "/api/views?id=16"), "write": ("POST", "/api/views?id=16")}


def request(port, method, path):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
    try:
        conn.request(method, path)
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def verify_count(port, dist, value):
    status, data = request(port, *CASES["read"])
    require(status == 200 and json.loads(data) == {"views": value}, "wrong counter response")
    require((dist / "data/views/16.txt").read_text() == str(value), "lost counter update")


def fresh(port, case, dist, n):
    if case in ("html", "md"):
        expected = (dist / f"public/index.{case}").read_bytes()
    samples = []
    for i in range(10 + n):
        start = time.perf_counter_ns()
        status, body = request(port, *CASES[case])
        elapsed = (time.perf_counter_ns() - start) / 1000
        require(status == 200, f"HTTP {status}")
        if case in ("read", "write"):
            value = i + 1 if case == "write" else 0
            require(json.loads(body) == {"views": value}, "wrong count")
        else:
            require(body == expected, "wrong file")
        if i >= 10:
            samples.append(elapsed)
    return dict(n=n, warmup=10, p50_us=round(statistics.median(samples), 3),
                p95_us=sorted(samples)[math.ceil(.95 * n) - 1])


@contextlib.contextmanager
def serve(stack, server_cpu, dist, args):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = {
        "ServaKov": [args.cli, "serve", dist, "--host", "127.0.0.1", "--port", str(port)],
        "0.2.0": [args.old_cli, "serve", dist, "--port", str(port)],
        "NoCache": [args.cli, "serve", dist, "--cache-mb", "0", "--port", str(port)],
        "FastAPI": [sys.executable, HERE / "fastapi_app.py", str(port)],
        "Axum": [args.axum, str(port)]
    }[stack]
    with subprocess.Popen(["taskset", "-c", str(server_cpu), *command], cwd=dist,
                          stdout=subprocess.DEVNULL) as proc:
        try:
            for _ in range(300):
                require(proc.poll() is None, f"{stack} exited early")
                try:
                    status, data = request(port, *CASES["html"])
                    require(status == 200 and data == (dist / "public/index.html").read_bytes(),
                            "startup mismatch")
                    break
                except ConnectionRefusedError:
                    time.sleep(.025)
            else:
                raise RuntimeError("server failed to start")
            yield port
        finally:
            proc.terminate()
            proc.wait(timeout=12)


def run(stack, dist, report, args, index):
    with serve(stack, report["server_cpu"], dist, args) as port:
        count = 0
        verify_count(port, dist, count)
        results = {}
        for case in CASES:
            if stack == "NoCache" and case in ("read", "write"):
                continue
            item = results[case] = {}
            item["fresh"] = fresh(port, case, dist, args.fresh)
            if case == "write":
                count += args.fresh + 10
                verify_count(port, dist, count)
            for clients, seconds in [(1, args.single), (16, args.parallel)]:
                cmd = [args.load, str(port), case, str(clients),
                       str(args.warmup), str(seconds), str(count)]
                stat = json.loads(subprocess.check_output(cmd, cwd=dist, timeout=seconds + 15))
                item[f"c{clients}"] = stat
                if case == "write":
                    count += stat["warmup"] + stat["n"]
                    verify_count(port, dist, count)
            print(f'{index} {stack:<9} {case:<5} fresh {item["fresh"]["p50_us"]:6.1f} µs '
                  f'c1 {item["c1"]["p50_us"]:6.1f} µs '
                  f'c16 {item["c16"]["rps"]:7.0f} rps '
                  f'client {item["c16"]["client_cpu"]:4.0%}', flush=True)
        return results


def metadata(args):
    with (HERE / "rust/Cargo.lock").open("rb") as file:
        crates = {p["name"]: p["version"] for p in tomllib.load(file)["package"]}
    cpu = next(l.split(":")[-1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines()
               if l.startswith("model name"))
    packages = ("fastapi", "starlette", "uvicorn", "uvloop", "httptools")
    cpus = sorted(os.sched_getaffinity(0))
    require(len(cpus) >= 2, "need two logical CPUs")
    output = lambda *cmd: subprocess.check_output(cmd, text=True).strip()
    return dict(cpu=cpu, system=platform.platform(), server_cpu=cpus[0], client_cpu=cpus[1],
                version=dict(old_cli=output(args.old_cli, "version"), cli=output(args.cli, "version"), python=platform.python_version(),
                             rustc=output("rustc", "-V"), cc=output("cc", "-dumpfullversion"),
                             **{p: version(p) for p in packages},
                             **{p: crates[p] for p in ["axum", "tokio", "tower-http"]}),
                files={p.name: dict(bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                       for p in [args.dist / "public/index.html", args.dist / "public/index.md"]},
                warmup_seconds=args.warmup, single_seconds=args.single, parallel_seconds=args.parallel,
                trials=[])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", type=Path, default=shutil.which("servakov"))
    parser.add_argument("--dist", type=Path, default=HERE.parents[1] / "demo/dist")
    parser.add_argument("--old-cli", type=Path, required=True)
    parser.add_argument("--old-dist", type=Path, required=True)
    parser.add_argument("--axum", type=Path, default=HERE / "rust/target/release/axum-site")
    parser.add_argument("--load", type=Path, default=HERE / "load")
    parser.add_argument("--fresh", type=int, default=200)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--warmup", type=float, default=.3)
    parser.add_argument("--single", type=float, default=1)
    parser.add_argument("--parallel", type=float, default=2)
    parser.add_argument("--json", type=Path, default=HERE / "results.json")
    args = parser.parse_args()
    require(args.cli, "set --cli to the path to servakov")
    for field in ("cli", "dist", "axum", "load", "old_cli", "old_dist"):
        setattr(args, field, getattr(args, field).resolve(strict=True))
    report = metadata(args)
    os.sched_setaffinity(0, {report["client_cpu"]})
    for i in range(args.runs):
        offset = i % len(STACKS)
        for stack in STACKS[offset:] + STACKS[:offset]:
            with tempfile.TemporaryDirectory(dir=HERE) as folder:
                dist = Path(folder)
                shutil.copytree(args.dist / "public", dist / "public")
                shutil.copytree((args.old_dist if stack == "0.2.0" else args.dist) / "api", dist / "api")
                (dist / "data/views").mkdir(parents=True)
                (dist / "data/views/16.txt").write_text("0")
                result = run(stack, dist, report, args, i + 1)
                report["trials"].append(dict(round=i + 1, stack=stack, results=result))
                args.json.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
