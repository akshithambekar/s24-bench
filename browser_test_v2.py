from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_test import server

if __name__ == "__main__":
    url = server()
    Path("work").mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (1280, 390, 320):
            page = b.new_page(viewport={"width": width, "height": 860}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.wait_for_selector("#summary-rows tr")
            assert len(page.locator("#summary-rows tr").all()) == 13
            assert len(page.locator("#runs option").all()) == 99
            assert len(page.locator("#result-rows tr").all()) == 33
            assert "No model beat all cash" in page.locator("#overall-finding").inner_text()
            assert page.locator("#window-wins strong").all_text_contents() == [
                "May / 3 of 10", "June / 1 of 10", "July / 10 of 10"
            ]
            page.locator("#result-market").select_option("2026-06")
            assert "Gemma 4" in page.locator("#summary-rows tr").first.inner_text()
            page.locator("#trial-market").select_option("2026-07")
            page.locator("#result-rows a").first.click()
            assert "#replay" in page.url
            assert "Day 21 / 21" in page.locator("#day").inner_text()
            page.locator("#chart").click()
            assert "Day 11 / 21" in page.locator("#day").inner_text()
            page.locator("#inputDetails summary").click()
            assert page.locator("#candles tr").count() == 7
            page.locator("#link").click()
            page.reload()
            page.wait_for_selector("#chart polyline", state="attached", timeout=5000)
            assert "Day 11 / 21" in page.locator("#day").inner_text()
            assert page.locator("#chart").is_visible()
            with page.expect_download() as d:
                page.locator("#download").click()
            assert d.value.suggested_filename.endswith(".json")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            page.goto(url)
            page.wait_for_selector("#summary-rows tr")
            page.screenshot(path=f"work/v2-{width}.png")
            page.locator('a[href="/v1.html"]').first.click()
            page.wait_for_selector("#chart polyline", state="attached", timeout=5000)
            assert page.title() != "s24 Bench v2 | Evaluating AI traders on Solana"
            print(width, "v2 plus archive passed")
            page.close()
        b.close()
