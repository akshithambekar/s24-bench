"""Browser smoke tests for the fixture and independently verified pilot report."""
import json
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def server():
    http = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory="site/public"))
    Thread(target=http.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{http.server_port}/pilot/"


if __name__ == "__main__":
    url = server()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (1280, 390, 320):
            page = browser.new_page(viewport={"width": width, "height": 860})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url + "?report=verified-2026-05.json")
            page.wait_for_selector("#detail h3")
            report = json.loads(Path("site/public/pilot/verified-2026-05.json").read_text())
            assert page.locator("#summary").inner_text() == "fixed-entry-25 · 2026-05 · 1 trial · 1 period"
            assert page.locator("#metrics dd").all_text_contents() == [
                f"{report['metrics']['net_return'] * 100:+.2f}%",
                f"{report['metrics']['max_drawdown'] * 100:.2f}%",
                f"{report['metrics']['final_equity']:,.4f} USDC",
                f"{report['metrics']['fees']:,.4f} USDC",
                str(report["metrics"]["rejected"]),
            ]
            assert page.locator("#events li").count() == len(report["events"])
            event = report["events"][1]
            page.locator(f'a[href="#event-{event["request_id"]}"]').click()
            expect(page.locator("#detail h3")).to_contain_text(f"Event {event['request_id']}")
            page.go_back()
            expect(page.locator("#detail h3")).to_contain_text(
                f"Event {report['events'][0]['request_id']}"
            )
            page.go_forward()
            expect(page.locator("#detail h3")).to_contain_text(f"Event {event['request_id']}")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            page.screenshot(path=f"/tmp/pilot-{width}.png")
            print(width, "pilot passed")
            page.close()
        browser.close()
