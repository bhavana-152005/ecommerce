"""Store checks: accounts, bag and orders."""
import os
import tempfile

os.environ.setdefault("DATABASE_URL", "sqlite:///" + tempfile.mkdtemp().replace("\\", "/") + "/test.db")

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app import main
from app.db import Product, SessionLocal, User

ADDRESS = {"recipient": "Test Guest", "phone": "9876543210", "address": "12 Rose Garden Road", "city": "Hyderabad", "pincode": "500032"}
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
    assert len(products) == len(main.PRODUCTS) == 29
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
    monkeypatch.setattr(main.stylist, "speak", lambda text: b"RIFFsound")
    r = client.post("/api/voice", json={"text": said["text"], "voice": said["voice"]})
    assert r.content == b"RIFFsound" and r.headers["content-type"] == "audio/wav"
    monkeypatch.setattr(main.stylist, "speak", lambda text: None)
    assert client.post("/api/voice", json={"text": said["text"], "voice": said["voice"]}).status_code == 503


def test_photo_needs_consent_and_is_checked(client):
    assert client.post("/api/colour-analysis", content=b"nope").status_code == 403
    r = client.post("/api/colour-analysis?consent=true", content=b"nope")
    assert r.status_code == 422 and "couldn't be read" in r.json()["detail"]
    assert client.post("/api/colour-analysis?consent=true", content=b"0" * (main.MAX_PHOTO + 1)).status_code == 413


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
