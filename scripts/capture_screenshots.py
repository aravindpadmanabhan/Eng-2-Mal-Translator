#!/usr/bin/env python3
"""Capture genuine screenshots from a running local Streamlit app."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[1]
SCREENSHOTS = ROOT / "docs" / "screenshots"
OUTPUTS = ROOT / "outputs"


def capture() -> None:
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.goto("http://127.0.0.1:8501", wait_until="domcontentloaded")
        page.get_by_text("English–Malayalam Translation & Information Extraction").wait_for()
        page.screenshot(path=SCREENSHOTS / "01-input-language-selection.png")
        print("captured input", flush=True)

        page.get_by_role("button", name="Translate and extract").click()
        page.get_by_text("Word alignment", exact=True).wait_for(timeout=15000)
        page.get_by_text("Word alignment", exact=True).scroll_into_view_if_needed()
        page.wait_for_timeout(1500)
        page.screenshot(path=SCREENSHOTS / "02-translation-alignment.png")
        print("captured alignment", flush=True)

        page.get_by_role("heading", name="Named entities", exact=True).scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        page.screenshot(path=SCREENSHOTS / "03-information-extraction.png")
        print("captured IE", flush=True)

        page.get_by_role("heading", name="Download knowledge base", exact=True).scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        page.screenshot(path=SCREENSHOTS / "04-downloads.png")
        print("captured downloads", flush=True)

        with page.expect_download() as json_download:
            page.get_by_text("Download JSON", exact=True).click()
        json_download.value.save_as(OUTPUTS / "nlpa_result.json")
        print("saved JSON", flush=True)
        with page.expect_download() as csv_download:
            page.get_by_text("Download CSV bundle", exact=True).click()
        csv_download.value.save_as(OUTPUTS / "nlpa_csv_tables.zip")
        print("saved CSV ZIP", flush=True)
        browser.close()


if __name__ == "__main__":
    capture()
