"""The steps behind checkout.feature."""
import secrets

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from .pages import Account, Checkout, Page, Piece

pytestmark = pytest.mark.functional
scenarios("checkout.feature")


@given(parsers.parse('a guest has added "{piece}" in size "{size}" to the bag'))
def fill_bag(browser, site, piece, size):
    Piece(browser, site).open(piece).add_to_bag(size)


@when("they go to the checkout")
def to_checkout(browser, site):
    page = Page(browser, site)
    page.click("#cart .cart-foot a.gold")
    page.at("/account")


@when("they create an account")
def create_account(browser, site):
    page = Account(browser, site)
    page.join("Asha Rao", f"asha{secrets.token_hex(4)}@example.com", secrets.token_urlsafe(12))
    page.at("/checkout")


@when("they enter their phone number and address")
def enter_details(browser, site):
    page = Checkout(browser, site)
    page.details("9876543210")
    page.delivery()


@when(parsers.parse('they enter the phone number "{phone}" and PIN code "{pin}"'))
def enter_wrong_details(browser, site, phone, pin):
    page = Checkout(browser, site)
    page.details(phone)
    if page.get("[aria-current=step]").text == "Delivery":
        page.delivery(pincode=pin)


@when("they place the order")
def place_order(browser, site):
    page = Checkout(browser, site)
    page.text("#next", "Place demo order")
    page.click("#next")


@then("the order is confirmed")
def confirmed(browser, site):
    page = Page(browser, site)
    page.at("/thanks/")
    assert "is confirmed" in page.text(".thanks .lede", "Asha")


@then("the bag is empty")
def bag_is_empty(browser, site):
    page = Page(browser, site).open("/bag")
    page.text("main .lede", "Nothing here yet")


@then(parsers.parse("the checkout stays on step {step:d}"))
def stays(browser, site, step):
    steps = Checkout(browser, site).all("[data-step]")
    assert [s.get_attribute("aria-current") for s in steps].index("step") == step - 1
