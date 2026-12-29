"""Headless end-to-end checks for the example and the reload client."""

import os
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import expect, sync_playwright
from integration import ROOT, cli, demo, request, server, write


def gallery(browser, temp):
    deployment = demo(temp / "site")
    with server(deployment) as port:
        origin = f"http://127.0.0.1:{port}"
        page = browser.new_page(viewport={"width": 1366, "height": 900}, reduced_motion="reduce")
        errors, external = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: None if r.url.startswith(origin) else external.append(r.url))
        page.set_default_timeout(4000)
        page.goto(origin)
        page.evaluate("document.fonts.ready")
        expect(page.locator(".card:visible")).to_have_count(12)
        expect(page.locator(".feature h1")).to_have_text("Озеро Морейн")
        page.locator(".feature .next").click()
        expect(page.locator(".feature h1")).to_have_text("Остров Скай")
        page.locator(".feature .prev").click()
        page.get_by_text("Смотреть фото").click()
        expect(page.locator("dialog")).to_be_visible()
        expect(page.locator(".views span")).to_have_text("1")
        expect(page.locator("#photo-title")).to_have_text("Озеро Морейн")
        page.locator("dialog .love").click()
        page.keyboard.press("ArrowRight")
        expect(page.locator("#photo-title")).to_have_text("Остров Скай")
        page.keyboard.press("ArrowLeft")
        expect(page.locator(".views span")).to_have_text("2")
        expect(page.locator("dialog .love")).to_have_attribute("aria-pressed", "true")
        page.keyboard.press("Escape")
        page.locator(".saved-link").click()
        expect(page.locator(".card:visible")).to_have_count(1)
        page.reload()
        expect(page.locator(".card:visible")).to_have_count(1)
        page.locator(".language button").click()
        page.get_by_text("English").click()
        expect(page.locator(".card:visible strong")).to_have_text("Moraine Lake")
        page.locator(".card:visible .love").click()
        expect(page.locator(".empty")).to_be_visible()
        page.get_by_text("All photos").click()
        page.locator(".categories").get_by_text("Lakes").click()
        expect(page.locator(".card:visible")).to_have_count(3)
        page.locator(".find").click()
        page.locator("input").fill("italy")
        expect(page.locator(".card:visible")).to_have_count(2)
        page.locator(".card:visible .show").first.click()
        expect(page.locator("#photo-title")).to_have_text("Lake Braies")
        page.locator("dialog .next").click()
        expect(page.locator("#photo-title")).to_have_text("Lake Dobbiaco")
        page.locator("dialog .close").click()
        page.locator("#links").get_by_text("About").click()
        expect(page.locator("article.story h1")).to_have_text("About the project")
        page.locator(".language button").click()
        page.get_by_text("Русский").click()
        expect(page.locator("article.story h1")).to_have_text("О проекте")
        page.locator(".wordmark").click()
        expect(page.locator(".feature h1")).to_have_text("Озеро Морейн")
        for width in [320, 360, 375, 390, 430, 768, 1024, 1152, 1440]:
            page.set_viewport_size({"width":width, "height":840})
            page.evaluate("document.fonts.ready")
            # Resize and the responsive style pass can complete on different frames.
            page.wait_for_function("document.documentElement.scrollWidth <= innerWidth", timeout=1500)
            a = page.locator(".actions .love").bounding_box()
            b = page.locator(".slide-controls").bounding_box()
            assert a["x"] + a["width"] + 3 <= b["x"], (width, a, b)
        page.set_viewport_size({"width":390, "height":844})
        page.locator(".menu-button").click()
        page.locator("#links").get_by_text("Галерея").click()
        page.locator(".card:visible .show").first.click()
        expect(page.locator(".views")).to_be_visible()
        assert not errors, errors
        assert not external, external
        page.close()
        print("PASS  gallery, keyboard, counter, favorites, localization, search, filters, mobile layout")


def reload_page(browser, temp):
    site = temp / "plain"
    cli("init", site)
    with server(site, dev=True) as port:
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{port}")
        expect(page.locator("h1")).to_have_text("Привет, мир!")
        write(site / "pages/index.html.md", "# Правка из редактора")
        expect(page.locator("h1")).to_have_text("Правка из редактора", timeout=8000)
        assert page.evaluate("performance.getEntriesByType('navigation')[0].type") == "reload"
        page.close()
        print("PASS  automatic browser reload after source change")


def framework(browser):
    with server(ROOT / "site/dist") as port:
        origin = f"http://127.0.0.1:{port}"
        page = browser.new_page(viewport={"width": 1366, "height": 940}, reduced_motion="reduce")
        page.set_default_timeout(5000)
        errors, external = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: None if r.url.startswith(origin) else external.append(r.url))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.goto(origin)
        expect(page.locator(".output h1")).to_have_text("Путешествие в горы")
        expect(page.locator(".editor .comment")).to_have_text("// Сделай карусель со стрелками")
        expect(page.locator(".output")).not_to_contain_text("Сделай карусель")
        page.locator(".slides .next").click()
        expect(page.locator(".slides img")).to_have_attribute("src", "/pass.webp")
        page.locator("[data-view=html]").click()
        code = page.locator(".output pre")
        expect(code).to_contain_text('<div class="gallery">')
        expect(code).to_contain_text("<title>Путешествие в горы</title>")
        expect(code).not_to_contain_text("Сделай карусель")
        assert code.text_content().count("<h1") == 1
        page.locator("[data-view=md]").click()
        expect(code).to_contain_text("# Путешествие в горы")
        for marker in ("{gallery}", "Сделай карусель", "title:", "<!--"):
            expect(code).not_to_contain_text(marker)
        editor = page.locator(".editor textarea")
        editor.fill("---\ntitle: Горы & озёра\n---\n# У перевала")
        expect(code).to_have_text("# У перевала")
        page.locator("[data-view=html]").click()
        expect(code).to_contain_text("<title>Горы &amp; озёра</title>")
        expect(code).to_contain_text(">У перевала</h1>")
        page.locator("[data-view=preview]").click()
        expect(page.locator(".output")).to_have_text("У перевала")
        editor.fill("---\ntitle: Проверка\n---\n{note}**Пример**{/note}")
        expect(page.locator(".output aside strong")).to_have_text("Пример")
        expect(page.locator(".output h1")).to_have_count(0)
        expect(page.locator(".output")).not_to_contain_text("Проверка")
        editor.fill("{note}без конца")
        expect(page.locator(".live")).to_have_text("Ошибка")
        editor.fill('# Тест\n\n<img src="https://invalid.example/photo" onerror="alert(1)">')
        expect(page.locator(".output h1")).to_have_text("Тест")
        expect(page.locator(".output img")).to_have_count(0)
        page.locator("#reset").click()
        expect(page.locator(".slides img")).to_have_attribute("src", "/lake.webp")
        page.locator("#theme").click()
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        for width in (320, 375, 640, 760, 820, 920, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 860})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator("#menu").click()
        page.locator("#nav a[href='/docs/']").click()
        expect(page.locator(".manual nav a")).to_have_count(5)
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        page.goto(origin + "/bench/")
        expect(page.locator(".charts section")).to_have_count(4)
        page.locator("[data-key=p95_us]").click()
        page.locator("[data-mode=c1]").click()
        expect(page.locator("#plot p")).to_contain_text("миллисекундах")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for file in ("ServaKov-linux-x86_64.tar.gz", "ServaKov-source.zip", "benchmark.zip", "SKILL.md"):
            status, _, data = request(port, "/downloads/" + file)
            assert status == 200 and len(data) > 1024, file
        assert not errors and not external, (errors, external)
        page.close()
        print("PASS  framework website, offline WASM editor, docs, benchmark, mobile menu and downloads")


if __name__ == "__main__":
    with sync_playwright() as driver, tempfile.TemporaryDirectory() as work:
        executable = os.getenv("CHROMIUM") or shutil.which("chromium")
        chrome = driver.chromium.launch(executable_path=executable)
        gallery(chrome, Path(work))
        reload_page(chrome, Path(work))
        framework(chrome)
        chrome.close()
