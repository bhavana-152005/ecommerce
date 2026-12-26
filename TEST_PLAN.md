# Test plan

What is tested on Bellevoix Couture, how, and which faults the tests guard against.

## Levels

| Level | Tools | Where | When it runs |
|---|---|---|---|
| Unit and API | pytest, FastAPI TestClient | `tests/` | Every push, on SQLite and PostgreSQL |
| Browser, end to end | Selenium WebDriver, pytest, page objects | `e2e/` | Every push, in headless Chrome |
| Behaviour (BDD) | pytest-bdd, Gherkin | `e2e/checkout.feature` | Every push, in headless Chrome |
| Smoke | the browser tests marked `smoke` | `e2e/` | Every push, and by hand against the live site after a release |

## Run them

```
pip install -r requirements-e2e.txt
python -m pytest                       # unit and API
python -m pytest e2e                   # browser
python -m pytest e2e -m regression     # one kind: smoke, functional or regression
```

`SITE_URL=https://... python -m pytest e2e -m smoke` checks a running site. The other browser tests create accounts and
orders, so they start their own copy of the shop with an empty database.

## Browser test cases

| Case | Kind | Steps | Expected |
|---|---|---|---|
| TC-01 | Smoke | Open the home page | Headline and opening film are shown |
| TC-02 | Smoke | Open the collection | At least 80 pieces |
| TC-03 | Smoke | Ask Sol about a wedding outfit | An answer with at least one piece from the shop |
| TC-04 | Smoke | Open `/settings` signed out | Only a password box, no owner tabs |
| TC-05 | Functional | Filter by wedding, sort by price, refresh | Fewer pieces, low to high, choices remembered |
| TC-06 | Functional | Add a piece, raise it to 2, remove it | Count follows, then the bag is empty |
| TC-07 | Functional | Sign in with a wrong password | A clear message, no sign-in |
| TC-08 | Functional | Owner changes theme and headline | The shop shows both |
| TC-09 | Functional | Guest fills a bag, joins, checks out | Order confirmed, bag emptied |
| TC-10 | Functional | Checkout with a short phone number | Stays on step 1 |
| TC-11 | Functional | Checkout with a wrong PIN code (two values) | Stays on step 2 |
| TC-15 | Functional | Tour the admin without a password, try to change a price and the settings | Every page opens, nothing is saved, no password form |
| TC-12 | Regression | Six pages at 390 px wide | No sideways scroll |
| TC-13 | Regression | Ask Sol in Telugu | He answers in Telugu |
| TC-14 | Regression | Open five pages | No script errors |

## Faults found and fixed

| Fault | Cause | Guarded by |
|---|---|---|
| "Continue with Google" stopped with `redirect_uri_mismatch` | The return address was missing from the Google client | Setting up the client; `tests/test_google.py` covers the rest of the sign-in |
| Sol's words ran ahead of his voice in Indian languages | The old voice gave no word timing | The voice stream test in `tests/test_store.py` |
| Gold text on the emerald theme was slightly too faint (4.49 to 1) | Background a little too light | Contrast test for every theme in `tests/test_settings.py` |
| A returning visitor saw the old admin page after an update | The browser reused its saved copy of the script | The address check in `tests/test_settings.py` |

## Not covered

Real microphones and real speakers of each language, a delivered order email, and phones other than an emulated one.
