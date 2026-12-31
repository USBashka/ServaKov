"""Headless end-to-end checks for the example and the reload client."""

import os
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import expect, sync_playwright
from integration import ROOT, cli, demo, request, server, write


def check_transition(panel):
    """Sample an actual frame, independent of the test runner's frame rate."""
    assert panel.evaluate("""async el => {
        el.querySelector('.next').click();
        const deadline = performance.now() + 3500;
        do {
            await new Promise(requestAnimationFrame);
            const motion = el.getAnimations({subtree:true}).find(a =>
                a.effect.target.matches('.strip, .zoom img, .scenes img'));
            if (!motion) continue;
            motion.pause();
            motion.currentTime = 75;
            const photos = [...el.querySelectorAll('img')];
            const ready = photos.length === 2 && photos.every(img => img.naturalWidth);
            const moving = getComputedStyle(motion.effect.target).transform !== 'none';
            const [a,b] = photos.map(img => img.getBoundingClientRect());
            const adjacent = !el.matches('.slides') ||
                (a.left < el.getBoundingClientRect().left && Math.abs(a.right-b.left) < 1);
            motion.finish();
            return ready && moving && adjacent;
        } while (performance.now() < deadline);
        return false;
    }""")
    expect(panel.locator("img")).to_have_count(1)


def gallery(browser, temp):
    deployment = demo(temp / "site")
    with server(deployment) as port:
        origin = f"http://127.0.0.1:{port}"
        page = browser.new_page(locale="ru-RU", viewport={"width": 1366, "height": 900}, reduced_motion="reduce")
        errors, external = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: None if r.url.startswith(origin) else external.append(r.url))
        page.set_default_timeout(4000)
        page.goto(origin)
        page.evaluate("document.fonts.ready")
        expect(page.locator(".card:visible")).to_have_count(12)
        expect(page.locator(".feature h1")).to_have_text("Озеро Морейн")
        page.emulate_media(reduced_motion="no-preference")
        check_transition(page.locator(".feature"))
        expect(page.locator(".feature h1")).to_have_text("Остров Скай")
        page.locator(".feature .prev").click()
        expect(page.locator(".feature h1")).to_have_text("Озеро Морейн")
        page.get_by_text("Смотреть фото").click()
        expect(page.locator("dialog")).to_be_visible()
        expect(page.locator(".views span")).to_have_text("1")
        expect(page.locator("#photo-title")).to_have_text("Озеро Морейн")
        page.locator("dialog .love").click()
        check_transition(page.locator(".stage"))
        expect(page.locator("#photo-title")).to_have_text("Остров Скай")
        page.emulate_media(reduced_motion="reduce")
        page.keyboard.press("ArrowLeft")
        expect(page.locator(".views span")).to_have_text("2")
        expect(page.locator("dialog .love")).to_have_attribute("aria-pressed", "true")
        page.keyboard.press("Escape")
        page.locator(".saved-link").click()
        expect(page.locator(".card:visible")).to_have_count(1)
        page.reload()
        expect(page.locator(".card:visible")).to_have_count(1)
        page.locator(".language > button").click()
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
        page.locator(".language > button").click()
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
        page = browser.new_page(locale="ru-RU")
        page.goto(f"http://127.0.0.1:{port}")
        expect(page.locator("h1")).to_have_text("Привет, мир!")
        write(site / "pages/index.html.md", "# Правка из редактора")
        expect(page.locator("h1")).to_have_text("Правка из редактора", timeout=8000)
        assert page.evaluate("performance.getEntriesByType('navigation')[0].type") == "reload"
        page.close()
        print("PASS  automatic browser reload after source change")


def carousel(browser):
    with server(ROOT / "site/dist") as port:
        page = browser.new_page(locale="ru-RU", viewport={"width":390, "height":844},
                                has_touch=True, reduced_motion="no-preference")
        photos, errors = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: photos.append(r.url.split("/")[-1])
                if r.url.endswith(".webp") else None)
        page.goto(f"http://127.0.0.1:{port}/#example")
        slides = page.locator(".slides")
        slides.scroll_into_view_if_needed()
        page.wait_for_function("""() => performance.getEntriesByType('resource')
            .filter(r => r.name.endsWith('.webp')).length === 3""", timeout=4000)
        assert sorted(photos) == ["lake.webp", "pass.webp", "valley.webp"]
        check_transition(slides)
        expect(slides.locator("img")).to_have_attribute("src", "/pass.webp")
        slides.locator(".prev").focus()
        page.keyboard.press("ArrowLeft")
        expect(slides.locator("span")).to_have_text("1 / 3")
        expect(slides.locator("img")).to_have_count(1)
        # Wrap around, then change direction during the transition.
        assert slides.evaluate("""async el => {
            const strip = el.querySelector('.strip');
            el.querySelector('.prev').click();
            await new Promise(requestAnimationFrame);
            const motion = strip.getAnimations()[0];
            motion.pause();
            motion.currentTime = 100;
            const wrapped = el.querySelector('span').textContent === '3 / 3';
            el.querySelector('.next').click();
            await new Promise(requestAnimationFrame);
            return wrapped && strip.getAnimations()[0] === motion;
        }""")
        expect(slides.locator("img")).to_have_count(1)
        expect(slides.locator("img")).to_have_attribute("src", "/lake.webp")
        # A burst of clicks should resolve to exactly the requested slide.
        slides.evaluate("el => {for (let i=0;i<8;i++) el.querySelector('.next').click()}")
        expect(slides.locator("span")).to_have_text("3 / 3")
        expect(slides.locator("img")).to_have_count(1)
        expect(slides.locator("img")).to_have_attribute("src", "/valley.webp")
        # Trigger the same pointer handlers as a swipe, away from either control.
        box = slides.bounding_box()
        y = box["y"] + box["height"]/2
        page.mouse.move(box["x"] + box["width"]*.7, y)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"]*.3, y, steps=4)
        page.mouse.up()
        expect(slides.locator("span")).to_have_text("1 / 3")
        expect(slides.locator("img")).to_have_count(1)
        assert len(photos) == 3 and not errors, (photos, errors)
        page.close()
        print("PASS  decoded carousel, slide animation, reversal, wrap, bursts and swipe")


def framework(browser):
    with server(ROOT / "site/dist") as port:
        origin = f"http://127.0.0.1:{port}"
        page = browser.new_page(locale="ru-RU", viewport={"width": 1366, "height": 940}, reduced_motion="reduce")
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
        assert page.locator(".strip").evaluate("el => el.getAnimations().length") == 0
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
        expect(page.locator('.bench a').last).to_have_attribute(
            "href", "https://github.com/USBashka/ServaKov/tree/master/benchmarks/http")
        status, _, data = request(port, "/SKILL.md")
        assert status == 200 and data == (ROOT / ".agents/skills/servakov/SKILL.md").read_bytes()
        assert not errors and not external, (errors, external)
        page.close()
        print("PASS  framework website, offline WASM editor, docs, benchmark, mobile menu and downloads")


def github_pages(browser, temp):
    deployment = temp / "pages"
    public = deployment / "public"
    write(public / "llms.txt", "# Host\n")
    write(public / "index.html", "<title>Host</title>")
    shutil.copytree(ROOT / "kova-out/pages", public / "ServaKov")
    assert (public / "ServaKov/.nojekyll").is_file()
    with server(deployment, static=True) as port:
        base = f"http://127.0.0.1:{port}/ServaKov/"
        page = browser.new_page(locale="ru-RU", reduced_motion="reduce")
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.on("request", lambda r: errors.append(r.url)
                if r.method != "GET" or not r.url.startswith(base) else None)
        page.goto(base)
        expect(page.locator(".output h1")).to_have_text("Путешествие в горы")
        page.locator(".slides .next").click()
        expect(page.locator(".slides img")).to_have_attribute("src", "/ServaKov/pass.webp")
        assert page.get_by_alt_text("Kova 0.4.0").evaluate("img => img.naturalWidth === 93")
        for width in (320, 390, 820, 830, 1024, 1366):
            page.set_viewport_size({"width":width, "height":920})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        page.locator("#nav").get_by_text("Скорость").click()
        expect(page.locator(".charts section")).to_have_count(4)
        page.locator("#nav").get_by_text("Документация").click()
        expect(page.locator(".manual nav a")).to_have_count(5)
        page.locator("#nav").get_by_text("Галерея").click()
        expect(page).to_have_url(base + "demo/")
        page.get_by_text("Смотреть фото").click()
        page.locator("dialog .next").click()
        expect(page.locator("#photo-title")).to_have_text("Остров Скай")
        expect(page.locator(".views")).to_be_hidden()
        page.keyboard.press("Escape")
        page.locator(".language > button").click()
        page.get_by_text("English").click()
        expect(page).to_have_url(base + "demo/en/")
        page.locator("#links").get_by_text("About").click()
        expect(page).to_have_url(base + "demo/en/about/")
        page.locator("footer").get_by_role("link", name="ServaKov", exact=True).click()
        expect(page).to_have_url(base + "en/")
        assert not errors, errors
        page.close()
        print("PASS  Pages subdirectory, badge, gallery, WASM and navigation without API")
        preferences(browser, base)


def preferences(browser, base):
    page = browser.new_page(locale="es-MX", color_scheme="dark", reduced_motion="reduce")
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.goto(base + "?test=1#example")
    expect(page).to_have_url(base + "es-AR/?test=1#example")
    expect(page.locator("html")).to_have_attribute("lang", "es-AR")
    expect(page.locator(".output h1")).to_have_text("Viaje a la montaña")
    page.locator("[data-view=html]").click()
    expect(page.locator(".output pre")).to_contain_text('<html lang="es-AR">')
    page.locator("[data-view=preview]").click()
    page.get_by_role("button", name="Foto siguiente").click()
    expect(page.locator(".slides img")).to_have_attribute("alt", "En el paso de montaña")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.emulate_media(color_scheme="light")
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    page.locator("#theme").click()
    page.locator(".hint a").click()
    expect(page).to_have_url(base + "es-AR/docs/#componentes-y-traducciones")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.locator(".language > button").click()
    page.locator("#lang-list [hreflang=en]").click()
    expect(page).to_have_url(base + "en/docs/#components-and-translations")
    page.goto(base + "bench/")
    expect(page).to_have_url(base + "en/bench/")
    expect(page.locator(".charts h3").last).to_have_text("API writes")
    page.locator("#nav").get_by_text("Gallery").click()
    expect(page).to_have_url(base + "demo/en/")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    page.locator(".language > button").click()
    page.locator("#system-theme").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    page.locator(".actions .love").click()
    page.locator(".saved-link").click()
    page.locator(".language > button").click()
    page.locator("#auto-lang").click()
    expect(page).to_have_url(base + "demo/es-AR/#favorites")
    expect(page.locator(".card:visible strong")).to_have_text("Lago Moraine")
    page.locator(".card:visible .show").click()
    expect(page.locator("#photo-title")).to_have_text("Lago Moraine")
    page.keyboard.press("Escape")
    page.locator(".language > button").click()
    page.locator("#lang-list [hreflang=ru]").click()
    expect(page).to_have_url(base + "demo/#favorites")
    page.reload()
    expect(page.locator(".card:visible strong")).to_have_text("Озеро Морейн")
    page.goto(base + "es-AR/")
    expect(page.locator(".output h1")).to_have_text("Viaje a la montaña")
    for path in ("es-AR/", "es-AR/docs/", "es-AR/bench/", "demo/es-AR/", "en/", "demo/en/"):
        page.goto(base + path)
        page.evaluate("document.fonts.ready")
        for width in (320, 390, 768, 1051, 1280):
            page.set_viewport_size({"width":width, "height":880})
            page.wait_for_function("document.documentElement.scrollWidth <= innerWidth", timeout=1500)
            assert page.evaluate("""() => {
                const bar = document.querySelector('.bar, .masthead');
                return [...bar.children].every(el => el.getBoundingClientRect().right <= innerWidth);
            }"""), (path, width)
    assert not errors, errors
    page.close()
    page = browser.new_page(locale="en-GB")
    page.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw Error('disabled')}})")
    page.goto(base + "demo/about/")
    expect(page).to_have_url(base + "demo/en/about/")
    page.locator(".language > button").click()
    page.locator("#lang-list [hreflang=ru]").click()
    expect(page.locator("article h1")).to_have_text("О проекте")
    page.close()
    print("PASS  language and theme detection, overrides, translated links, dark mode and storage fallback")


if __name__ == "__main__":
    with sync_playwright() as driver, tempfile.TemporaryDirectory() as work:
        executable = os.getenv("CHROMIUM") or shutil.which("chromium")
        chrome = driver.chromium.launch(executable_path=executable)
        gallery(chrome, Path(work))
        reload_page(chrome, Path(work))
        carousel(chrome)
        framework(chrome)
        github_pages(chrome, Path(work))
        chrome.close()
