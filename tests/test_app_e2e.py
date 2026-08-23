from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e


def wait_for_app(page: Page, url: str) -> None:
    page.goto(url, wait_until="domcontentloaded")
    page.get_by_text("Hong Kong rent vs buy").wait_for(timeout=20_000)
    page.wait_for_function(
        """() => {
            const status = document.querySelector('[data-testid="stStatusWidget"]');
            return !status || getComputedStyle(status).display === 'none'
                || status.offsetParent === null;
        }""",
        timeout=20_000,
    )


def number_input(page: Page, label_prefix: str):
    return page.locator('[data-testid="stNumberInput"]', has_text=label_prefix).locator(
        'input[data-testid="stNumberInputField"]'
    )


def fill_labeled_number(page: Page, label_prefix: str, value: str) -> None:
    box = number_input(page, label_prefix)
    box.click()
    box.fill(value)
    box.press("Enter")
    page.wait_for_function(
        """() => {
            const status = document.querySelector('[data-testid="stStatusWidget"]');
            return !status || getComputedStyle(status).display === 'none'
                || status.offsetParent === null;
        }""",
        timeout=20_000,
    )


def test_app_loads_without_exception(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    expect(page.get_by_text("Uncaught app exception")).to_have_count(0)
    expect(page.get_by_text("Hong Kong rent vs buy")).to_be_visible()


def test_default_verdict_and_compact_labels(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    expect(page.get_by_text(re.compile(r"Rent is better after 30 years"))).to_be_visible()
    expect(page.get_by_text("HK$10,000,000", exact=False).first).to_be_visible()
    expect(page.get_by_text("HK$30,000/mo", exact=False).first).to_be_visible()
    expect(page.get_by_text("27.8×")).to_be_visible()
    expect(page.locator(".js-plotly-plot")).to_be_visible()
    expect(page.get_by_text("Purchase price (HK$) · 10.00M")).to_be_visible()
    expect(page.get_by_text("Monthly rent (HK$) · 30.0K")).to_be_visible()
    price_box = page.locator('[data-testid="stNumberInput"]', has_text="Purchase price").bounding_box()
    minus = page.locator(
        '[data-testid="stNumberInput"]', has_text="Purchase price"
    ).locator('[data-testid="stNumberInputStepDown"]')
    expect(minus).to_be_visible()
    minus_box = minus.bounding_box()
    assert price_box and minus_box
    assert minus_box["width"] >= 12
    assert minus_box["height"] >= 12
    assert minus_box["x"] + minus_box["width"] <= price_box["x"] + price_box["width"] + 1


def test_changing_rent_reruns_without_breaking(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    fill_labeled_number(page, "Monthly rent", "45000")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    expect(page.get_by_text("HK$45,000/mo", exact=False).first).to_be_visible()
    expect(page.get_by_text("Monthly rent (HK$) · 45.0K")).to_be_visible()
    expect(page.get_by_text(re.compile(r"(Rent|Buy) is better after 30 years|Toss-up after 30 years"))).to_be_visible()


def test_changing_full_price_does_not_add_zeros(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    fill_labeled_number(page, "Purchase price", "10400000")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    expect(number_input(page, "Purchase price")).to_have_value("10400000")
    expect(page.get_by_text("Purchase price (HK$) · 10.40M")).to_be_visible()
    expect(page.get_by_text("HK$10,400,000", exact=False).first).to_be_visible()


def test_price_shorthand_100_adds_four_zeros(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    fill_labeled_number(page, "Purchase price", "100")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    expect(number_input(page, "Purchase price")).to_have_value("1000000")
    expect(page.get_by_text("Purchase price (HK$) · 1.00M")).to_be_visible()


def test_cleared_price_shorthand_adds_four_zeros(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    fill_labeled_number(page, "Purchase price", "1188")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    expect(number_input(page, "Purchase price")).to_have_value("11880000")
    expect(page.get_by_text("Purchase price (HK$) · 11.88M")).to_be_visible()


def test_cleared_rent_shorthand_adds_three_zeros(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    fill_labeled_number(page, "Monthly rent", "29")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    expect(number_input(page, "Monthly rent")).to_have_value("29000")
    expect(page.get_by_text("Monthly rent (HK$) · 29.0K")).to_be_visible()


def test_net_worth_toggle_changes_chart_title(page: Page, app_url: str) -> None:
    wait_for_app(page, app_url)
    page.get_by_text("Show net worth instead of cash spent").click()
    page.wait_for_function(
        """() => {
            const status = document.querySelector('[data-testid="stStatusWidget"]');
            return !status || getComputedStyle(status).display === 'none'
                || status.offsetParent === null;
        }""",
        timeout=20_000,
    )
    expect(page.get_by_text("Net worth if you rent vs buy")).to_be_visible()
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
