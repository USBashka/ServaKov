"""Exercise the actual CLI, compiler, HTTP server and a source-free deployment."""

import concurrent.futures
import contextlib
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SUFFIX = ".exe" if os.name == "nt" else ""
CLI = ROOT / ("kova-out/release/servakov" + SUFFIX)


def cli(action, folder, *options, succeeds=True, isolated=False):
    process = subprocess.run(
        [CLI, action, folder, *options], text=True, capture_output=True, timeout=40,
        env={"PATH": ""} if isolated else None,
    )
    if (process.returncode == 0) != succeeds:
        raise AssertionError(f"{process.args}\n{process.stdout}\n{process.stderr}")
    return process.stdout if succeeds else process.stderr


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def fingerprint(folder):
    return {f.relative_to(folder): hashlib.sha256(f.read_bytes()).digest()
            for f in folder.rglob("*") if f.is_file()}


def wait_for(predicate, seconds=8):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if predicate():
                return
        except ConnectionRefusedError:
            pass
        time.sleep(0.08)
    raise AssertionError("Timed out waiting for server state")


def request(port, path, method="GET", headers=None, body=None):
    con = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
    try:
        con.request(method, path, body=body, headers=headers or {})
        response = con.getresponse()
        return response.status, response.headers, response.read()
    finally:
        con.close()


@contextlib.contextmanager
def server(folder, dev=False, static=False, options=()):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    # Neither the production server nor the static development server needs tools.
    env = {"PATH": ""}
    if os.name == "nt":
        env.update(SystemRoot=os.environ["SystemRoot"], TEMP=tempfile.gettempdir(), TMP=tempfile.gettempdir())
    args = [CLI, "dev" if dev else "serve", folder, "--port", str(port)]
    if static:
        args.append("--static")
    args.extend(options)
    with subprocess.Popen(
        args,
        cwd=folder.parent, env=env, stdout=subprocess.DEVNULL,
    ) as process:
        try:
            wait_for(lambda: request(port, "/")[0] == 200)
            yield port
        finally:
            process.terminate()
            process.wait(timeout=12)
            if os.name == "nt":
                # TerminateProcess returns before all child image handles close.
                time.sleep(0.2)


def demo(folder):
    shutil.copytree(ROOT / "demo", folder, ignore=shutil.ignore_patterns("dist", ".servakov", "kova-out"))
    before = fingerprint(folder / "pages"), fingerprint(folder / "generated")
    assert "api 1 built" in cli("build", folder, "--strict")
    assert "pages 0 built, 6 cached   api 0 built, 1 cached" in cli("build", folder, "--strict")
    assert before == (fingerprint(folder / "pages"), fingerprint(folder / "generated"))
    return folder / "dist"


class ServaKov(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "сайт с пробелами"

    def test_static_build_with_no_tools(self):
        root = self.root
        cli("init", root, isolated=True)
        write(root / "pages/index.html.md", """---
title: "Тропы: весна"
tags: [скалы, озёра]
---
# Дневник

| Тропа | Км |
|---|---:|
| **К реке** | 7 |

- [x] Кофе
- [ ] Карта
""")
        self.assertIn("1 built", cli("build", root, "--strict", isolated=True))
        page = (root / "dist/public/index.html").read_text()
        self.assertIn("<title>Тропы: весна</title>", page)
        self.assertNotIn("Тропы: весна", page.split("<body>")[1])
        self.assertEqual(page.count("<h1"), 1)
        self.assertIn(">Дневник</h1>", page)
        self.assertIn("<table>", page)
        self.assertIn("<strong>К реке</strong>", page)
        self.assertIn("checkbox", page)
        self.assertIn("0 built, 1 cached", cli("build", root, isolated=True))

    def test_gallery_line_instruction_and_page_title(self):
        root = self.root
        cli("init", root, isolated=True)
        source = root / "pages/index.html.md"
        # Exercise the actual editable example from the framework's homepage.
        home = (ROOT / "site/pages/index.html.md").read_text()
        example = home.split("```markdown\n", 1)[1].split("```", 1)[0]
        write(source, example)
        job = next(item for item in json.loads(cli("plan", root, isolated=True))
                   if item["source"] == "pages/index.html.md")
        self.assertEqual(job["instructions"], ["Сделай карусель со стрелками"])
        self.assertEqual(job["status"], "transform")
        self.assertEqual(job["missing_components"], ["gallery"])
        write(root / job["target"], job["stamp"] + "\n{{source}}\n")
        write(root / "generated/components/gallery.html", "<section>{{content}}</section>")
        cli("build", root, "--strict", isolated=True)
        self.assertEqual(source.read_text(), example)
        public = root / "dist/public"
        html = (public / "index.html").read_text()
        md = (public / "index.md").read_text()
        self.assertIn("<title>Путешествие в горы</title>", html)
        self.assertEqual(html.count("<h1"), 1)
        self.assertIn(">Путешествие в горы</h1>", html)
        self.assertEqual(html.count("<img "), 3)
        self.assertTrue(md.startswith("# Путешествие в горы\n"))
        self.assertEqual(md.count("!["), 3)
        for result in (html, md, (public / "llms.txt").read_text()):
            self.assertNotIn("Сделай карусель", result)
            self.assertNotIn("{gallery}", result)

    def test_worker_lifetime_failure_and_rebuild(self):
        root = self.root
        cli("init", root)
        handler = root / "generated/server/echo.kova"
        worker = '''// servakov: worker
import std
import std::process
import std::time

fn handle(line: String, io: std::Io) String!std::IoError {
    if line.contains("broken") { return "invalid" }
    if line.contains("exit") { return std::IoError.BadBody }
    if line.contains("delay") { try time::sleep(8s, io) }
    return """{"pid":${process::pid(io)},"version":1,"echo":${line}}"""
}
'''
        write(handler, worker)
        cli("build", root, "--strict")
        self.assertEqual(handler.read_text(), worker)
        endpoint = "/api/echo"
        with server(root) as port:
            def read():
                status, _, raw = request(port, endpoint)
                self.assertEqual(status, 200)
                return json.loads(raw)
            pid = read()["pid"]
            payload = 'строка\n"тест"\t' * 2600
            status, _, raw = request(port, endpoint + "?id=8", "POST", body=payload.encode())
            self.assertEqual(status, 200)
            data = json.loads(raw)
            self.assertEqual(data["pid"], pid)
            self.assertEqual(data["echo"], dict(method="POST", body=payload, query={"id": "8"}))
            for case, expected in [("broken", 502), ("exit", 502), ("delay", 504)]:
                self.assertEqual(request(port, endpoint, "POST", body=case)[0], expected)
                new_pid = read()["pid"]
                self.assertNotEqual(pid, new_pid)
                pid = new_pid
            write(handler, worker.replace('"version":1', '"version":2'))
            if os.name != "nt":
                cli("build", root)
                wait_for(lambda: read()["version"] == 2)
                self.assertNotEqual(read()["pid"], pid)
        if os.name == "nt":
            # Windows locks active executable images. Rebuild after the worker exits.
            cli("build", root)
            with server(root) as port:
                self.assertEqual(read()["version"], 2)
                self.assertNotEqual(read()["pid"], pid)
        with server(root, options=("--workers", "2")) as port:
            pool = [json.loads(request(port, endpoint)[2])["pid"] for _ in range(6)]
            self.assertEqual(len(set(pool)), 2)
            self.assertEqual(pool[:2], pool[-2:])
        if Path("/proc").exists():
            wait_for(lambda: all(not Path(f"/proc/{p}").exists() for p in set(pool)))

    def test_legacy_api_and_limits(self):
        root = self.root
        cli("init", root)
        write(root / "generated/server/old.kova", '''import std
import std::stdout
fn main(io: std::Io) !std::IoError { try stdout::print("42", io) }
''')
        cli("build", root)
        with server(root) as port:
            self.assertEqual(request(port, "/api/old")[2], b"42")
        for flag, value in [("--workers", "0"), ("--workers", "17"),
                            ("--cache-mb", "-1"), ("--cache-mb", "4097")]:
            self.assertIn(flag, cli("serve", root, flag, value, succeeds=False))

    def test_ram_cache_budget_and_publication(self):
        root = self.root
        cli("init", root)
        docs = root / "dist/public"
        write(root / "public/big.md", "x" * (1024 * 1024 + 1))
        cli("build", root)
        with server(root, options=("--cache-mb", "1")) as port:
            page = request(port, "/")[2]
            md = request(port, "/index.md")[2]
            write(docs / "index.html", "disk")
            write(docs / "index.md", "disk")
            write(docs / "big.md", "changed")
            self.assertEqual(request(port, "/")[2], page)
            self.assertEqual(request(port, "/", headers={"Accept": "text/markdown"})[2], md)
            self.assertEqual(request(port, "/big.md")[2], b"changed")
            write(root / "pages/index.html.md", "# Published")
            cli("build", root)
            wait_for(lambda: b"Published" in request(port, "/")[2])
            self.assertEqual(request(port, "/index.md")[2], b"# Published\n")
        with server(root, options=("--cache-mb", "0")) as port:
            write(docs / "index.html", "uncached")
            self.assertEqual(request(port, "/")[2], b"uncached")

    def test_static_export_of_dynamic_project(self):
        root = self.root
        shutil.copytree(ROOT / "demo", root, ignore=shutil.ignore_patterns("dist", ".servakov"))
        before = fingerprint(root / "pages"), fingerprint(root / "generated")
        self.assertIn("--static", cli("build", root, isolated=True, succeeds=False))
        self.assertIn("6 built", cli("build", root, "--static", "--strict", isolated=True))
        self.assertFalse((root / ("dist/api/views.worker" + SUFFIX)).exists())
        self.assertIn("Moraine Lake", (root / "dist/public/en/index.html").read_text())
        self.assertIn("Галерея", (root / "dist/public/index.md").read_text())
        self.assertIn("Lago Moraine", (root / "dist/public/es-AR/index.md").read_text())
        self.assertEqual(before, (fingerprint(root / "pages"), fingerprint(root / "generated")))
        with server(root) as port:
            self.assertEqual(request(port, "/api/views?id=16")[0], 404)
            self.assertEqual(request(port, "/_components/gallery.js")[0], 200)

    def test_static_switch_preserves_data_and_cached_handler(self):
        root = self.root
        dist = demo(root)
        endpoint = "/api/views?id=16"
        with server(dist) as port:
            self.assertEqual(json.loads(request(port, endpoint, "POST")[2]), {"views": 1})
        with server(dist, static=True) as port:
            self.assertEqual(request(port, endpoint)[0], 404)
        self.assertTrue((dist / ("api/views.worker" + SUFFIX)).is_file())
        self.assertIn("api 0 built, 0 cached", cli("build", root, "--static", isolated=True))
        self.assertFalse((dist / ("api/views.worker" + SUFFIX)).exists())
        self.assertIn("api 0 built, 1 cached", cli("build", root))
        with server(dist) as port:
            self.assertEqual(json.loads(request(port, endpoint)[2]), {"views": 1})

    def test_markdown_aliases_and_fallback(self):
        root = self.root
        cli("init", root)
        write(root / "pages/guides/start/index.html.md", "# Start")
        write(root / "pages/news.html.md", "# News")
        write(root / "public/news.md", "Handwritten")
        write(root / "servakov.json", '{"lang":"de","languages":["en"]}')
        cli("build", root)
        public = root / "dist/public"
        self.assertEqual((public / "news.md").read_text(), "Handwritten")
        self.assertEqual((public / "guides/start.md").read_bytes(),
                         (public / "guides/start/index.md").read_bytes())
        index = (public / "llms.txt").read_text()
        self.assertIn("[Start](/guides/start.md)", index)
        self.assertIn("[News](/news/index.md)", index)
        self.assertNotIn("/en/", index)
        (root / "pages/guides/start/index.html.md").unlink()
        cli("build", root)
        self.assertFalse((public / "guides/start.md").exists())

    def test_build(self):
        root = self.root
        cli("init", root)
        cli("init", root, succeeds=False)
        pages = root / "pages"
        public = root / "dist/public"
        write(root / "servakov.json", '{"title":"Library","base_url":"https://example.org/"}')
        write(pages / "docs/template.html.md", "---\nunit: books\n---\n<section data-unit=\"{{meta.unit}}\">{{content}}</section>")
        note = pages / "docs/список.html.md"
        write(note, """---
title: "Мой <список>"
description: >-
  Первая строка
  и вторая
unit: page
---
<!-- ИИ: карточки -->
{card}{ярлык}**Вложен**{/ярлык}{/card}

{card}Второй{/card}

`{code}`
""")
        jobs = json.loads(cli("plan", root))
        job = next(item for item in jobs if item["source"] == "pages/docs/список.html.md")
        self.assertEqual(job["instructions"], ["ИИ: карточки"])
        self.assertEqual(job["missing_components"], ["card", "ярлык"])
        self.assertIn("unresolved", cli("build", root, "--strict", succeeds=False))
        self.assertFalse(public.exists())
        cli("build", root)
        md = public / "docs/список/index.md"
        self.assertEqual(md.read_text(), "**Вложен**\n\nВторой\n\n`{code}`\n")
        write(root / job["target"], job["stamp"] + "\n{{source}}")
        components = root / "generated/components"
        write(components / "card.html", "<article>{{content}}</article>")
        write(components / "card.css", "article { color: red }")
        write(components / "ярлык.html", "<aside>{{content}}</aside>")
        snapshot = fingerprint(pages)
        self.assertIn("1 built, 1 cached", cli("build", root, "--strict"))
        html = md.with_suffix(".html")
        page = html.read_text()
        self.assertEqual(page.count("<article>"), 2)
        self.assertIn('<section data-unit="page"><article>', page)
        self.assertIn("<aside><p><strong>Вложен</strong>", page)
        self.assertIn("<title>Мой &lt;список&gt;</title>", page)
        self.assertIn('content="Первая строка и вторая"', page)
        self.assertEqual(page.count("/_components/card.css"), 1)
        self.assertNotIn("ИИ:", page)
        self.assertIn("https://example.org/docs/%D1%81", (public / "llms.txt").read_text())
        self.assertEqual(snapshot, fingerprint(pages))
        unaffected = (public / "index.html").stat().st_mtime_ns
        self.assertIn("0 built, 2 cached", cli("build", root))
        write(components / "card.css", "article { color: blue }")
        self.assertIn("1 built, 1 cached", cli("build", root))
        write(pages / "docs/template.html.md", "## Глава\n\n{{content}}")
        self.assertIn("1 built, 1 cached", cli("build", root))
        self.assertIn("Глава", html.read_text())
        self.assertEqual(unaffected, (public / "index.html").stat().st_mtime_ns)
        html.unlink()
        self.assertIn("0 built, 2 cached", cli("build", root))
        self.assertTrue(html.exists())
        write(pages / "docs/список/index.html.md", "Collision")
        self.assertIn("duplicate output", cli("build", root, succeeds=False))
        self.assertIn("Глава", html.read_text())
        (pages / "docs/список/index.html.md").unlink()
        note.unlink()
        cli("build", root)
        self.assertFalse(md.exists())
        self.assertFalse(html.exists())
        self.assertFalse((public / "_components/card.css").exists())

    def test_sidecar(self):
        root = self.root
        write(root / "servakov.json", '{"languages":["de"]}')
        page = root / "pages/index.html.md"
        write(page, "# Мир\n<!-- Агент: поясни -->")
        for job in json.loads(cli("plan", root)):
            body = "# Welt" if job["lang"] == "de" else "# Мир\n\nПояснение."
            write(root / job["target"], job["stamp"] + "\n" + body)
        cli("build", root, "--strict")
        public = root / "dist/public"
        self.assertIn("Пояснение.", (public / "index.md").read_text())
        self.assertEqual((public / "de/index.md").read_text(), "# Welt\n")
        self.assertIn('hreflang="de"', (public / "index.html").read_text())
        write(page, "# Совсем другой текст")
        self.assertIn("stale", cli("build", root, "--strict", succeeds=False))
        self.assertTrue((public / "de/index.md").exists())
        cli("build", root)
        self.assertFalse((public / "de/index.md").exists())
        self.assertNotIn('hreflang="de"', (public / "index.html").read_text())
        self.assertEqual((public / "index.md").read_text(), "# Совсем другой текст\n")
        write(page, "---\nnot: [yaml\n---\nOops")
        self.assertIn("front matter", cli("build", root, succeeds=False))
        self.assertEqual((public / "index.md").read_text(), "# Совсем другой текст\n")

    def test_instruction_only_template(self):
        root = self.root
        write(root / "pages/index.html.md", "# Заметки")
        write(root / "pages/template.html.md", "<!-- Сделай страницу с шапкой -->")
        cli("build", root)
        html = root / "dist/public/index.html"
        self.assertIn("Заметки", html.read_text())
        self.assertNotIn("шапкой", html.read_text())
        plan = json.loads(cli("plan", root))
        job = next(item for item in plan if item["status"] == "transform")
        layout = "<header>Header</header>\n\n{{content}}"
        write(root / job["target"], job["stamp"] + "\n" + layout)
        cli("build", root, "--strict")
        self.assertIn("<header>Header</header>", html.read_text())

    def test_server_cache_and_failed_build(self):
        root = self.root
        cli("init", root)
        source = root / "generated/server/ping.kova"
        handler = 'import std\nimport std::stdout\nfn main(io: std::Io) !std::IoError {\ntry stdout::print("1", io)\n}'
        write(source, handler)
        self.assertIn("api 1 built", cli("build", root))
        self.assertEqual(source.read_text(), handler)
        self.assertIn("api 0 built, 1 cached", cli("build", root))
        write(source, handler.replace('"1"', '"2"'))
        self.assertIn("pages 0 built, 1 cached   api 1 built", cli("build", root))
        binary = root / ("dist/api/ping" + SUFFIX)
        self.assertEqual(subprocess.check_output([binary]), b"2")
        write(source, "bad Kova")
        write(root / "pages/index.html.md", "unpublished")
        cli("build", root, succeeds=False)
        self.assertEqual(subprocess.check_output([binary]), b"2")
        self.assertNotIn("unpublished", (root / "dist/public/index.html").read_text())

    def test_standalone(self):
        dist = demo(self.root)
        deployed = self.root.parent / "deployment"
        dist.rename(deployed)
        escape = deployed / "public/escape"
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(self.root / "pages"), str(escape))
        else:
            escape.symlink_to(self.root / "pages")
        with server(deployed) as port:
            status, headers, body = request(port, "/")
            self.assertEqual(status, 200)
            self.assertIn("Озеро Морейн".encode(), body)
            self.assertNotIn(b"__servakov", body)
            self.assertEqual(headers["vary"], "accept")
            self.assertIn(b"Moraine Lake", request(port, "/en/")[2])
            self.assertEqual(request(port, "/about")[0], 308)
            self.assertEqual(request(port, "/about/", "HEAD")[2], b"")
            self.assertEqual(request(port, "/img/16.webp")[1]["content-type"], "image/webp")
            md = request(port, "/en/", headers={"Accept": "text/markdown"})
            self.assertIn("text/markdown", md[1]["content-type"])
            self.assertEqual(md[2], request(port, "/en/index.md")[2])
            self.assertTrue(md[2].startswith(b"# Gallery"))
            self.assertNotIn(b"{gallery}", md[2])
            index = request(port, "/llms.txt")[2]
            self.assertIn(b"/en/about.md", index)
            self.assertEqual(index.count(b"\n- ["), 2)
            self.assertNotIn(b"/es-AR/", index)
            for prefix in ("", "/en", "/es-AR"):
                short = request(port, prefix + "/about.md")
                self.assertEqual(short[0], 200)
                self.assertIn("text/markdown", short[1]["content-type"])
                self.assertEqual(short[2], request(port, prefix + "/about/index.md")[2])
            for path in ["/__servakov/version", "/pages/index.html.md", "/escape/index.html.md",
                         "/%2E%2E/api/views", "/a%2f..%2fapi%2fviews", "/.servakov-files",
                         "/api/absent", "/data/views/16.txt", "/index.html.md"]:
                self.assertIn(request(port, path)[0], [400, 404], path)
            endpoint = "/api/views?id=16"
            self.assertEqual(json.loads(request(port, endpoint)[2]), {"views": 0})
            with concurrent.futures.ThreadPoolExecutor(5) as pool:
                results = pool.map(lambda _: json.loads(request(port, endpoint, "POST")[2])["views"], range(8))
                self.assertEqual(sorted(results), list(range(1, 9)))
            self.assertEqual(request(port, endpoint, "POST", body="x" * 66000)[0], 413)
            self.assertEqual(json.loads(request(port, endpoint)[2]), {"views": 8})
            self.assertIn("error", json.loads(request(port, "/api/views?id=hello", "POST")[2]))

    def test_live_reload(self):
        cli("init", self.root)
        with server(self.root, dev=True) as port:
            self.assertIn(b"data-servakov-live", request(port, "/")[2])
            revision = lambda: request(port, "/__servakov/version")[2]
            current = revision()
            source = self.root / "pages/index.html.md"
            write(source, "# New title")
            wait_for(lambda: current != revision())
            self.assertIn(b"New title", request(port, "/")[2])
            current = revision()
            write(self.root / "public/style.css", "h1{color:blue}")
            wait_for(lambda: current != revision())
            self.assertIn(b"/style.css", request(port, "/")[2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
