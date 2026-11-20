"""Smoke-test the review site in Chromium using Playwright (optional dev tool)."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765"
PAGES = ("index", "organism", "evidence", "replays", "roadmap", "reproduce", "exp-006")


def check(binary=None, screenshots=None):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=binary)
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("requestfailed", lambda request: errors.append(request.url))
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            for name in PAGES:
                response = page.goto(f"{BASE}/site/{name}.html")
                assert response.ok, name
                assert page.locator("html").get_attribute("lang") == "en"
                assert page.locator("h1").count() == 1, name
                assert page.locator("nav [aria-current]").count() == 1
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), (width, name)
                for anchor in page.locator("a").all():
                    href = anchor.get_attribute("href")
                    assert href and anchor.inner_text().strip()
                    if href.startswith("#"):
                        assert page.locator(href).count() == 1
                page.keyboard.press("Tab")
                assert page.locator(":focus").get_attribute("href") == "#main"
                page.keyboard.press("Enter")
                assert page.locator(":focus").get_attribute("id") == "main"
        assert page.request.get(BASE + "/docs/FRAMING.md").status == 404

        page.goto(BASE + "/site/")
        figures = page.locator(".view-pair img")
        assert figures.count() == 2
        trace = page.locator(".field-figure img")
        assert trace.evaluate("(img) => img.naturalWidth > 0")
        assert page.get_by_role("link", name="Open the original replay").get_attribute("href") == "../web/index.html"
        assert all(image.evaluate("(img) => img.naturalWidth > 0") for image in figures.all())
        page.get_by_role("link", name="Open the experiment record").click()
        assert page.url.endswith("exp-006.html")
        assert page.get_by_role("heading", name="Feeding and conditioning", exact=True).is_visible()
        assert page.get_by_text("v0.4 remains open", exact=True).is_visible()
        page.get_by_role("link", name="What failed", exact=True).click()
        assert page.url.endswith("exp-006.html#failure")
        page.get_by_role("link", name="Back to the experiment index").click()
        assert page.url.endswith("evidence.html#exp-006")
        assert page.locator("#exp-006").count() == 1
        page.get_by_role("link", name="Replays", exact=True).click()
        page.get_by_role("link", name="Open the recorded replay").click()
        assert page.title() == "Seed World Model — v0.1 replay"
        page.wait_for_function(
            """Number(document.querySelector('#scrub').max) > 1 &&
                document.querySelector('#latent-stats').textContent.trim().length > 0"""
        )
        assert page.locator("#error-banner").is_hidden()
        start = page.locator("#readout").inner_text()
        page.locator("#scrub").focus()
        page.keyboard.press("ArrowRight")
        assert page.locator("#readout").inner_text() != start
        assert not errors, errors
        if screenshots:
            screenshots.mkdir(parents=True, exist_ok=True)
            for page_name, width, height, filename in (
                ("index", 1440, 1024, "home-desktop.jpg"),
                ("index", 390, 844, "home-mobile.jpg"),
                ("evidence", 390, 844, "evidence-mobile.jpg"),
                ("exp-006", 390, 844, "exp-006-mobile.jpg"),
                ("exp-006", 1440, 1024, "exp-006-desktop.jpg"),
            ):
                page.set_viewport_size({"width": width, "height": height})
                page.goto(f"{BASE}/site/{page_name}.html")
                page.screenshot(
                    path=str(screenshots / filename), type="jpeg", quality=82
                )
        browser.close()
    print("PASS: seven pages, four viewport widths, keyboard, replay and preview bounds.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--chromium", help="Path to an installed Chromium binary")
    parser.add_argument("--screenshots", type=Path)
    options = parser.parse_args()
    check(options.chromium, options.screenshots)
