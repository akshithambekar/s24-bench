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
            page = b.new_page(viewport={"width": width, "height": 860})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.wait_for_selector("#chart polyline", timeout=5000)
            page.screenshot(path=f"work/{width}.png")
            assert page.evaluate("document.body.scrollWidth<=innerWidth")
            page.locator("#markets button").nth(1).click()
            assert page.locator("#filter").input_value() == "Falling"
            page.locator("tbody button").first.click()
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
