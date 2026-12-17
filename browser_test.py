from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def server():
    http = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(Handler, directory="site/public")
    )
    Thread(target=http.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{http.server_port}/"


if __name__ == "__main__":
    url = server()
    Path("work").mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in [1280, 390]:
            page = b.new_page(
                reduced_motion="reduce", viewport={"width": width, "height": 860}
            )
            errors = []
            page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
            page.goto(url + "v1.html")
            page.wait_for_selector("#chart polyline", timeout=5000)
            assert page.locator(".fig").count() == 4
            assert page.locator("#matrix svg, #bars svg").count() == 2
            assert page.locator("#toc").is_visible() == (width > 1180)
            assert page.locator("#mtoc").is_visible() == (width <= 1180)
            if width <= 1180:
                page.locator("#mtoc button").click()
                assert page.locator("#mtoc ol").is_visible()
                page.locator("#mtoc button").click()
            assert not page.locator("#data-2, #figure-2 button, video").count()
            assert page.locator("h1 img").evaluate("e=>e.naturalWidth>0")
            assert (
                page.locator("link[rel=icon]").get_attribute("href") == "/favicon.svg"
            )
            for n in [1, 3, 4]:
                toggle = page.locator(f"#figure-{n} .fig-tools button")
                toggle.click()
                assert page.locator(f"#data-{n} tbody tr").count() > 0
                toggle.click()
            page.screenshot(path=f"work/{width}.png")
            assert page.evaluate("document.body.scrollWidth<=innerWidth")
            with page.expect_download() as download:
                page.locator("#csv").click()
            assert "net_return_pct" in download.value.path().read_text()
            total = page.locator("#ranking tr").count()
            assert total == page.locator("#ranges g[role=button]").count()
            page.locator("#families button").nth(1).click()
            assert 0 < page.locator("#ranking tr").count() < total
            page.locator("#families button").first.click()
            assert page.locator("#ranking tr").count() == total
            page.locator("#markets button").nth(2).click()
            assert (
                page.locator("#markets button").nth(2).get_attribute("aria-pressed")
                == "true"
            )
            page.locator("#ranges g[role=button]").first.click()
            assert page.locator("#runs").input_value().startswith("Falling/")
            page.locator("#inputDetails summary").click()
            assert page.locator("#candles tr").count() == 7
            page.locator("#chart").click()
            assert 1 < int(page.locator("input").input_value()) < 21
            page.locator("#play").click()
            page.wait_for_timeout(950)
            page.locator("#play").click()
            assert int(page.locator("input").input_value()) < 21
            page.locator("#link").click()
            page.wait_for_timeout(200)
            page.reload()
            page.wait_for_selector("#chart polyline")
            assert int(page.locator("input").input_value()) < 21
            with page.expect_download():
                page.locator("#download").click()
            assert not errors, errors
            print(width, "passed")
            page.close()
        b.close()
