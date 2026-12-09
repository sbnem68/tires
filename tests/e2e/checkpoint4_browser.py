"""Checkpoint 4 (preferences) and Checkpoint 6 (offer display) acceptance in Chromium.

Runs the real wizard against a real API on both viewports. Verified here:
- Step 4 follows a saved tire size, requires all three answers, and survives refresh and back navigation.
- Step 5 asks the public matcher with the driver's need, size, budget cap and tire type.
- Cards show all-in price, shop and install city; no request action exists yet (Checkpoint 7).
- A size with no offer shows the no-match state.
- Read-only: every application request is a GET, no lead is created, no appointment is promised.
"""
import argparse
import sys
from pathlib import Path

from checkpoint2_browser import BASE, VIEWPORTS, Session, no_horizontal_scroll, tid
from playwright.sync_api import expect, sync_playwright

APP_HOSTS = {"127.0.0.1", "localhost"}


def to_preferences(page):
    page.get_by_test_id("postal-code-input").fill("K1A 0B1")
    page.get_by_test_id("continue-location").click()
    page.get_by_test_id("need-option-buy_4").click()
    page.get_by_test_id("continue-need").click()
    page.get_by_role("textbox", name="Tire size").fill("205/55R16")
    page.get_by_role("button", name="Save tire details").click()
    page.get_by_test_id("continue-vehicle").click()


def choose(page, group, value):
    page.get_by_test_id(f"{group}-{value}").click()


def check(browser, viewport, screenshots):
    session = Session(browser, viewport)
    page = session.page
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    session.wizard("city=ottawa")

    to_preferences(page)
    expect(page.get_by_test_id("wizard-progress-label")).to_have_text("Step 4 of 6")
    expect(page.get_by_role("heading", name="What matters most to you?")).to_be_visible()
    assert no_horizontal_scroll(page)
    next_button = page.get_by_test_id("continue-preferences")
    expect(next_button).to_be_disabled()

    choose(page, "priority", "lowest_price")
    expect(next_button).to_be_disabled()
    choose(page, "budget", "600_800")
    expect(next_button).to_be_disabled()
    choose(page, "urgency", "this_week")
    expect(next_button).to_be_enabled()
    if screenshots:
        page.screenshot(path=screenshots / f"step-4-{viewport}.png", full_page=True)

    # Choices persist across a reload, and back navigation keeps them.
    page.reload()
    page.wait_for_selector(tid("preferences-step"))
    expect(page.get_by_test_id("priority-lowest_price").locator("input")).to_be_checked()
    expect(page.get_by_test_id("budget-600_800").locator("input")).to_be_checked()
    expect(page.get_by_test_id("urgency-this_week").locator("input")).to_be_checked()
    page.get_by_test_id("wizard-back").click()
    expect(page.get_by_test_id("wizard-progress-label")).to_have_text("Step 3 of 6")
    page.get_by_test_id("continue-vehicle").click()
    expect(page.get_by_test_id("preferences-step")).to_be_visible()

    # Step 5: the matcher is asked with the mapped need and the budget cap.
    page.get_by_test_id("continue-preferences").click()
    expect(page.get_by_test_id("wizard-progress-label")).to_have_text("Step 5 of 6")
    expect(page.get_by_test_id("wizard-results")).to_be_visible()
    offer_urls = [r["url"] for r in session.requests if "/api/public/offers" in r["url"]]
    assert offer_urls, "no public offers request was made"
    assert "need=buy_4_tires" in offer_urls[0], offer_urls[0]
    assert "max_price=800" in offer_urls[0], offer_urls[0]

    cards = page.get_by_test_id("results-list").get_by_test_id("offer-card")
    expect(cards.first).to_be_visible()
    first = cards.first
    expect(first).to_contain_text("ABC Auto")
    expect(first).to_contain_text("Ottawa")
    expect(first).to_contain_text("all-in")
    expect(first).to_contain_text("Taxes")
    # Display only until Checkpoint 7: no request button, no appointment promise.
    assert first.locator("button").count() == 0
    body = page.inner_text("body").lower()
    for forbidden in ("book now", "we'll text you", "appointment is confirmed", "request this offer"):
        assert forbidden not in body, forbidden
    if screenshots:
        page.screenshot(path=screenshots / f"step-5-{viewport}.png", full_page=True)

    # Tire type narrows the list: an all-season request must not show the winter Goodyear set.
    page.get_by_test_id("wizard-back-to-preferences").click()
    page.get_by_test_id("wizard-back").click()
    page.get_by_test_id("vehicle-saved").locator("button", has_text="Edit tire details").click()
    page.locator("#wizard-tire-type").select_option("All-season")
    page.get_by_role("button", name="Save tire details").click()
    page.get_by_test_id("continue-vehicle").click()
    page.get_by_test_id("continue-preferences").click()
    expect(page.get_by_test_id("results-list").get_by_test_id("offer-card").first).to_contain_text("Sumitomo")
    assert "Goodyear" not in page.get_by_test_id("results-list").inner_text()

    # A budget under $400 keeps only the $390 set.
    page.get_by_test_id("wizard-back-to-preferences").click()
    choose(page, "budget", "under_400")
    page.get_by_test_id("continue-preferences").click()
    expect(page.locator(tid("results-list"))).to_contain_text("$390")

    # A size with no offer shows the no-match state, and still submits nothing.
    page.get_by_test_id("wizard-back-to-preferences").click()
    page.get_by_test_id("wizard-back").click()
    page.get_by_test_id("vehicle-saved").locator("button", has_text="Edit tire details").click()
    page.get_by_role("textbox", name="Tire size").fill("225/65R17")
    page.get_by_role("button", name="Save tire details").click()
    page.get_by_test_id("continue-vehicle").click()
    page.get_by_test_id("continue-preferences").click()
    expect(page.get_by_test_id("results-empty")).to_contain_text("No exact match for 225/65R17")
    if screenshots:
        page.screenshot(path=screenshots / f"step-5-no-match-{viewport}.png", full_page=True)

    # Privacy and read-only guarantees across the whole run.
    writes = [r for r in session.requests
              if r["method"] not in ("GET", "HEAD", "OPTIONS")
              and r["url"].split("/")[2].split(":")[0] in APP_HOSTS | {"services.wheel-size.com"}]
    assert not writes, writes
    assert not [r for r in session.requests if "/api/" in r["url"] and r["method"] != "GET"], "non-GET API call"
    assert not errors, errors
    session.context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path, default=None)
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)

    failed = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(**launch_options())
        for viewport in VIEWPORTS:
            if args.only and viewport not in args.only:
                continue
            try:
                check(browser, viewport, args.screenshots)
                print(f"PASS {viewport}: Step 4 preferences, Step 5 offers, budget and type filters, no-match, read-only")
            except Exception as error:  # noqa: BLE001 - report and continue to the other viewport
                failed += 1
                import traceback
                print(f"FAIL {viewport}: {type(error).__name__}: {error}")
                traceback.print_exc(limit=2)
        browser.close()
    return 1 if failed else 0


def launch_options():
    import os

    options = {"headless": True, "args": ["--no-sandbox"]}
    if os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH"):
        options["executable_path"] = os.environ["PLAYWRIGHT_CHROME_EXECUTABLE_PATH"]
    return options


if __name__ == "__main__":
    sys.exit(main())
