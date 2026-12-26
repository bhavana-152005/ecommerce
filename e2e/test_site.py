"""Browser checks of the shop, Sol and the owner's settings."""
import secrets

import pytest
from selenium.webdriver.support.ui import Select

from .conftest import ADMIN_PASSWORD
from .pages import Account, Owner, Page, Piece, Shop, Sol


# ---------- smoke ----------
@pytest.mark.smoke
def test_the_opening_shows(browser, site):
    page = Page(browser, site).open()
    assert page.get(".first h1").text
    assert page.get("#atelier").get_attribute("poster").endswith(".jpg")


@pytest.mark.smoke
def test_the_collection_loads(browser, site):
    assert Shop(browser, site).open().count() >= 80


@pytest.mark.smoke
def test_sol_answers(browser, site):
    page = Sol(browser, site).open("/about")
    page.ask("What should I wear to a wedding?")
    page.wait(lambda b: len(page.all("#sol-log a[href^='/piece/']")) >= 1, 20)


@pytest.mark.smoke
def test_the_owner_portal_asks_for_a_password(browser, site):
    page = Owner(browser, site).open()
    page.get("#password")
    assert not page.get("body").find_element("css selector", "#tabs").is_displayed()


# ---------- functional ----------
@pytest.mark.functional
def test_filters_and_sorting_work_together(browser, site):
    page = Shop(browser, site).open()
    everything = page.count()
    page.choose("occasion", "wedding")
    page.choose("sort", "low")
    assert 0 < page.count() < everything
    columns = page.prices()  # pieces are laid out like pins, so each column runs from low to high
    assert sum(map(len, columns)) > 2 and all(c == sorted(c) for c in columns)
    browser.refresh()  # the address remembers the choices
    assert Select(page.get("[data-filter=occasion]")).first_selected_option.get_attribute("value") == "wedding"


@pytest.mark.functional
def test_bag_quantity_and_remove(browser, site):
    page = Piece(browser, site).open("aubergine-silk-saree")
    page.add_to_bag("Free Size")
    page.click("#cart [data-q='2']")
    page.wait(lambda b: page.get("#bag-count").text == "2")
    page.click("#cart .item button.text")
    page.text("#cart .cart-items", "Nothing here yet")


@pytest.mark.functional
def test_a_wrong_password_is_explained(browser, site):
    page = Account(browser, site).open()
    page.sign_in("nobody@example.com", secrets.token_urlsafe(12))
    assert "incorrect" in page.text("#sign .error", "incorrect")


@pytest.mark.functional
def test_the_owner_changes_the_theme_and_the_shop_follows(browser, site):
    page = Owner(browser, site).open()
    page.sign_in(ADMIN_PASSWORD)
    page.click(".themes label:has(input[value=emerald])")
    page.type("[name=headline]", "Dressed in light")
    page.click("#site button.gold")
    page.text("#toast", "Settings saved")
    page.open("/")
    assert browser.find_element("css selector", "html").get_attribute("data-theme") == "emerald"
    page.text(".first h1", "")
    assert page.get(".first h1").get_attribute("textContent") == "Dressed in light"
    page.open("/settings")
    page.click("#reset")
    page.click("#site button.gold")
    page.text("#toast", "Settings saved")


@pytest.mark.functional
def test_a_visitor_can_tour_the_admin_but_not_change_it(browser, site):
    page = Owner(browser, site).open("/")
    page.click("footer a[href='/admin?tour']")
    page.text("#tour", "View-only tour")
    page.get(".stats")
    page.click("[data-tab=orders]")
    page.text("main .ticket", "Sample customer")
    page.click("[data-tab=inventory]")
    before = page.get("tbody [data-field=price]").get_attribute("value")
    page.get("tbody [data-field=price]").send_keys("1\n")  # not cleared first: that alone redraws the row
    page.text("#toast", "nothing was changed")
    assert page.get("tbody [data-field=price]").get_attribute("value") == before
    page.click("[data-tab=settings]")
    page.get("#site")
    assert not page.all("#secret")
    page.click("#site button.gold")
    page.text("#site .error", "nothing was changed")
    page.click("#out")
    page.get("#password")


# ---------- regression ----------
@pytest.mark.regression
@pytest.mark.parametrize("path", ["/", "/shop", "/colours", "/account", "/settings", "/admin?tour"])
def test_no_sideways_scroll_on_a_phone(browser, site, path):
    browser.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True})
    try:
        page = Page(browser, site).open(path)
        page.get("main h1, main h2")
        assert browser.execute_script("return document.documentElement.scrollWidth - innerWidth") <= 0
    finally:
        browser.execute_cdp_cmd("Emulation.clearDeviceMetricsOverride", {})


@pytest.mark.regression
def test_sol_answers_in_the_language_he_is_asked_in(browser, site):
    page = Sol(browser, site).open("/about")
    page.ask("నాకు పెళ్లికి ఏమి వేసుకోవాలి?")
    page.wait(lambda b: any("\u0c00" <= c <= "\u0c7f" for c in page.all("#sol-log .sol")[-1].get_attribute("textContent")), 20)


@pytest.mark.regression
def test_pages_have_no_script_errors(browser, site):
    page = Page(browser, site)
    browser.get_log("browser")
    for path in ("/", "/shop", "/about", "/colours", "/wishlist"):
        page.open(path)
        page.get("main h1, main h2, main .script")
    assert [e["message"] for e in browser.get_log("browser") if e["source"] == "javascript"] == []
