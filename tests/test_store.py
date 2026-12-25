"""Store checks: accounts, bag and orders."""
import json
import os
import tempfile

os.environ.setdefault("DATABASE_URL", "sqlite:///" + tempfile.mkdtemp().replace("\\", "/") + "/test.db")

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app import main
from app.db import Product, SessionLocal, User

ADDRESS = {"recipient": "Test Guest", "phone": "9876543210", "address": "12 Rose Garden Road", "city": "Hyderabad", "state": "Telangana", "pincode": "500032"}
SAREE = {"product_id": "aubergine-silk-saree", "size": "Free Size"}


@pytest.fixture
def client():
    main._hits.clear()
    with TestClient(main.app) as c:
        with SessionLocal() as db:
            db.execute(update(Product).values(stock=8))
            db.commit()
        yield c


def join(client, email=None):
    email = email or f"{uuid.uuid4().hex}@example.com"
    r = client.post("/api/signup", json={"name": "Test Guest", "email": email, "password": "a-long-password"})
    assert r.status_code == 201, r.text
    return email


def stock(product_id):
    with SessionLocal() as db:
        return db.get(Product, product_id).stock


def test_catalogue_and_images(client):
    products = client.get("/api/products").json()
    assert len(products) == len(main.PRODUCTS) == 80
    assert all(client.get(p["image"]).status_code == 200 for p in products)


def test_signup_login_and_logout(client):
    email = join(client)
    assert client.get("/api/me").json()["user"]["email"] == email
    assert client.post("/api/signup", json={"name": "Again", "email": email.upper(), "password": "a-long-password"}).status_code == 409
    client.post("/api/logout")
    assert client.get("/api/me").json()["user"] is None
    assert client.post("/api/login", json={"email": email, "password": "wrong"}).status_code == 401
    assert client.post("/api/login", json={"email": email, "password": "a-long-password"}).status_code == 200


def test_password_is_not_stored_in_plain_text(client):
    email = join(client)
    with SessionLocal() as db:
        assert "a-long-password" not in db.query(User).filter_by(email=email).one().password_hash


def test_account_locks_after_five_failures(client):
    email = join(client)
    client.post("/api/logout")
    for _ in range(5):
        assert client.post("/api/login", json={"email": email, "password": "wrong"}).status_code == 401
    assert client.post("/api/login", json={"email": email, "password": "a-long-password"}).status_code == 429


@pytest.mark.parametrize("change", [{"email": "nope"}, {"password": "short"}, {"name": " "}])
def test_signup_checks_input(client, change):
    data = {"name": "Test Guest", "email": "a@example.com", "password": "a-long-password", **change}
    assert client.post("/api/signup", json=data).status_code == 422


def test_guest_bag_moves_to_the_account(client):
    client.post("/api/bag", json=SAREE)
    join(client)
    assert client.get("/api/bag").json()["count"] == 1


def test_bag_rules(client):
    assert client.post("/api/bag", json={**SAREE, "size": "XXL"}).status_code == 422
    assert client.post("/api/bag", json={**SAREE, "product_id": "x"}).status_code == 404
    bag = client.post("/api/bag", json={**SAREE, "quantity": 5}).json()
    assert bag["total"] == 5 * 46500
    assert client.post("/api/bag", json=SAREE).status_code == 409
    item = f"/api/bag/{bag['items'][0]['id']}"
    assert client.patch(item, json={"quantity": 2}).json()["count"] == 2
    with TestClient(main.app) as stranger:
        assert stranger.patch(item, json={"quantity": 0}).status_code == 404
    assert client.patch(item, json={"quantity": 0}).json()["count"] == 0


def test_order_uses_server_prices_and_reduces_stock(client):
    join(client)
    client.post("/api/bag", json={**SAREE, "quantity": 2})
    order = client.post("/api/orders", json={**ADDRESS, "total": 1}).json()
    assert order["total"] == 93000 and stock(SAREE["product_id"]) == 6
    assert client.get("/api/bag").json()["count"] == 0
    assert client.post("/api/orders", json=ADDRESS).status_code == 400
    assert client.get("/api/orders").json()[0]["id"] == order["id"]


def test_express_delivery_is_priced_by_the_server(client):
    join(client)
    client.post("/api/bag", json=SAREE)
    order = client.post("/api/orders", json={**ADDRESS, "landmark": "Near the lake", "delivery": "express", "delivery_fee": 0}).json()
    assert order["total"] == 46500 + 499 and "Near the lake, Hyderabad, Telangana 500032" in order["address"]
    client.post("/api/bag", json=SAREE)
    assert client.post("/api/orders", json={**ADDRESS, "delivery": "teleport"}).status_code == 422


@pytest.fixture
def post_office(monkeypatch):
    monkeypatch.setenv("BREVO_API_KEY", "test-value")
    monkeypatch.setenv("MAIL_FROM", "shop@example.com")
    sent, status = [], [201]

    def post(url, **kwargs):
        sent.append(kwargs["json"])
        return main.mailer.httpx.Response(status[0], request=main.mailer.httpx.Request("POST", url))
    monkeypatch.setattr(main.mailer.httpx, "post", post)
    return sent, status


def test_one_email_lists_the_whole_order(client, post_office):
    email = join(client)
    client.post("/api/bag", json=SAREE)
    client.post("/api/bag", json={"product_id": "ruby-siren-gown", "size": "M", "quantity": 2})
    order = client.post("/api/orders", json={**ADDRESS, "recipient": "<b>Asha</b> Rao"}).json()
    sent, _ = post_office
    assert order["email_sent"] is True and len(sent) == 1
    mail = sent[0]
    assert mail["to"][0]["email"] == email and order["id"] in mail["subject"]
    for words in ("Aubergine Silk Saree", "Ruby Siren Gown, M × 2", "₹1,69,500", "Thank you for shopping with"):
        assert words in mail["htmlContent"] and words in mail["textContent"]
    assert "<b>Asha" not in mail["htmlContent"]


def test_order_stands_when_the_email_fails(client, post_office):
    sent, status = post_office
    status[0] = 500
    join(client)
    client.post("/api/bag", json=SAREE)
    order = client.post("/api/orders", json=ADDRESS).json()
    assert order["email_sent"] is False and order["status"] == "Confirmed"


def test_no_email_for_a_failed_order(client, post_office):
    join(client)
    assert client.post("/api/orders", json=ADDRESS).status_code == 400
    assert post_office[0] == []


def test_too_many_orders_are_refused(client):
    join(client)
    for expected in [201] * 10 + [429]:
        client.post("/api/bag", json={"product_id": "twisted-gold-hoops", "size": "One Size"})
        with SessionLocal() as db:
            db.execute(update(Product).values(stock=8))
            db.commit()
        assert client.post("/api/orders", json=ADDRESS).status_code == expected


def test_failed_order_changes_nothing(client):
    join(client)
    client.post("/api/bag", json={"product_id": "amethyst-off-shoulder-gown", "size": "S"})
    client.post("/api/bag", json=SAREE)
    with SessionLocal() as db:  # someone else buys the last saree
        db.execute(update(Product).where(Product.id == SAREE["product_id"]).values(stock=0))
        db.commit()
    assert client.post("/api/orders", json=ADDRESS).status_code == 409
    assert stock("amethyst-off-shoulder-gown") == 8
    assert client.get("/api/orders").json() == []
    assert client.get("/api/bag").json()["count"] == 2


def test_cancel_restores_stock_once_and_only_for_the_owner(client):
    join(client)
    client.post("/api/bag", json=SAREE)
    url = f"/api/orders/{client.post('/api/orders', json=ADDRESS).json()['id']}/cancel"
    with TestClient(main.app) as stranger:
        assert stranger.post(url).status_code == 401
        join(stranger)
        assert stranger.post(url).status_code == 404
        assert stranger.get("/api/orders").json() == []
    assert client.post(url).json()["status"] == "Cancelled"
    assert client.post(url).status_code == 404
    assert stock(SAREE["product_id"]) == 8


@pytest.mark.parametrize("change", [{"phone": "abc"}, {"pincode": "123"}, {"address": "short"}])
def test_checkout_checks_input(client, change):
    join(client)
    client.post("/api/bag", json=SAREE)
    assert client.post("/api/orders", json={**ADDRESS, **change}).status_code == 422


def test_checkout_needs_an_account(client):
    client.post("/api/bag", json=SAREE)
    assert client.post("/api/orders", json=ADDRESS).status_code == 401


def test_stylist_endpoint_and_rate_limit(client):
    assert client.post("/api/stylist", json={"message": "gala"}).json()["products"]
    codes = [client.post("/api/stylist", json={"message": "gala"}).status_code for _ in range(30)]
    assert codes[-1] == 429


def test_voice_only_says_sols_own_words(client, monkeypatch):
    said = client.post("/api/stylist", json={"message": "tell me a joke"}).json()
    assert client.post("/api/voice", json={"text": "Read my essay", "voice": said["voice"]}).status_code == 403
    monkeypatch.setattr(main.stylist, "speak", lambda text: iter([4, b"so", b"und"]))
    r = client.post("/api/voice", json={"text": said["text"], "voice": said["voice"]})
    assert [json.loads(line) for line in r.text.splitlines()] == [{"to": 4}, {"sound": "c28="}, {"sound": "dW5k"}]
    monkeypatch.setattr(main.stylist, "speak", lambda text: iter(()))
    assert client.post("/api/voice", json={"text": said["text"], "voice": said["voice"]}).status_code == 503


def test_photo_needs_consent_and_is_checked(client):
    assert client.post("/api/colour-analysis", content=b"nope").status_code == 403
    r = client.post("/api/colour-analysis?consent=true", content=b"nope")
    assert r.status_code == 422 and "couldn't be read" in r.json()["detail"]
    assert client.post("/api/colour-analysis?consent=true", content=b"0" * (main.MAX_PHOTO + 1)).status_code == 413
    assert client.post("/api/colour-analysis?consent=true&sizes=3,9", content=b"nope").status_code == 422  # sizes don't add up
    assert client.post("/api/colour-analysis?consent=true&sizes=1,1,1,1", content=b"nope").status_code == 422  # three at most


def test_photo_is_never_written_to_disk(client, monkeypatch):
    import builtins
    import tempfile as tf
    opened, real = [], builtins.open
    monkeypatch.setattr(builtins, "open", lambda f, mode="r", *a, **k: (opened.append(mode), real(f, mode, *a, **k))[1])
    monkeypatch.setattr(tf, "SpooledTemporaryFile", lambda *a, **k: pytest.fail("photo was spooled"))
    client.post("/api/colour-analysis?consent=true", content=b"1" * 3_000_000)
    assert not [m for m in opened if set(m) & set("wax+")]


def test_unknown_api_path_is_404_and_health_is_ok(client):
    assert client.get("/api/nothing").status_code == 404
    assert client.get("/api/health").json() == {"ok": True}


def test_front_end_uses_no_missing_names_or_pictures():
    """The thank-you page once broke because a constant it used had been removed."""
    import pathlib
    import re
    static = pathlib.Path(main.__file__).parent / "static"
    code = (static / "app.js").read_text(encoding="utf-8") + (static / "stage.js").read_text(encoding="utf-8")
    used = set(re.findall(r"\$\{(?:[^{}`]*?[^\w.'\"`])?([A-Z][A-Z_]{2,})\b", code)) | set(re.findall(r"\b([A-Z][A-Z_]{2,})\.(?:map|filter|find)", code))
    assert used and not [name for name in used if not re.search(rf"\b(?:const|let)\s+{name}\b", code)]
    for sheet in (code, (static / "style.css").read_text(encoding="utf-8")):
        for path in re.findall(r"img/[\w/-]+\.(?:jpg|webp|png|svg)", sheet):
            assert (static / path).is_file(), path
