"""Page objects: where things are on each page, so the tests only say what they check."""
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as see
from selenium.webdriver.support.ui import Select, WebDriverWait


class Page:
    path = "/"

    def __init__(self, browser, site):
        self.browser, self.site = browser, site

    def open(self, path=None):
        self.browser.get(self.site + (path or self.path))
        return self

    def wait(self, condition, seconds=10):
        return WebDriverWait(self.browser, seconds).until(condition)

    def get(self, css):
        return self.wait(see.visibility_of_element_located((By.CSS_SELECTOR, css)))

    def all(self, css):
        return self.browser.find_elements(By.CSS_SELECTOR, css)

    def click(self, css):
        element = self.wait(see.element_to_be_clickable((By.CSS_SELECTOR, css)))
        self.browser.execute_script("arguments[0].scrollIntoView({block: 'center'})", element)
        element.click()

    def type(self, css, text):
        box = self.get(css)
        box.clear()
        box.send_keys(text)

    def text(self, css, expected):
        self.wait(see.text_to_be_present_in_element((By.CSS_SELECTOR, css), expected))
        return self.get(css).text

    def at(self, path):
        self.wait(see.url_contains(path))


class Shop(Page):
    path = "/shop"

    def choose(self, name, value):
        self.get("#found")
        Select(self.get(f"[data-filter={name}]")).select_by_value(value)

    def count(self):
        return int(self.get("#found").text.split()[0])

    def prices(self):
        number = lambda e: int("".join(c for c in e.get_attribute("textContent") if c.isdigit()) or 0)
        return [[number(e) for e in column.find_elements(By.CSS_SELECTOR, ".pin b + span") if number(e)] for column in self.all("#grid > *")]


class Piece(Page):
    def open(self, piece):
        return super().open("/piece/" + piece)

    def add_to_bag(self, size):
        self.click(f".sizes label:has(input[value='{size}'])")
        self.click("#add button.gold")
        self.text("#cart-title", "Added to your bag")


class Account(Page):
    path = "/account"

    def join(self, name, email, password):
        self.click("#swap")
        self.type("#name", name)
        self.type("#email", email)
        self.type("#password", password)
        self.click("#agree-join")
        self.click("#sign button.gold")

    def sign_in(self, email, password):
        self.type("#email", email)
        self.type("#password", password)
        self.click("#sign button.gold")


class Checkout(Page):
    path = "/checkout"
    ADDRESS = {"address": "12 Lake View Road", "city": "Hyderabad", "state": "Telangana", "pincode": "500032"}

    def details(self, phone):
        self.type("#phone", phone)
        self.click("#next")

    def delivery(self, **changes):
        for name, value in {**self.ADDRESS, **changes}.items():
            self.type("#" + name, value)
        self.click("#next")


class Sol(Page):
    def ask(self, words):
        self.click("#sol-open")
        self.type("#sol-text", words)
        self.click("#sol-form button.gold")


class Owner(Page):
    path = "/settings"

    def sign_in(self, password):
        self.type("#password", password)
        self.click(".signin button.gold")
