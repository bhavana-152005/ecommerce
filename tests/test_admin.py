"""Admin portal checks."""
import secrets

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from tests.test_store import ADDRESS, SAREE, client, join  # noqa: F401  (client is a fixture)
from app import admin, main

PASSWORD = secrets.token_urlsafe(16)
ROSE = {"name": "Midnight Rose Gown", "category": "Gowns", "colour": "Pink", "hex": "#E27AA0", "price": 45500, "stock": 3,
        "occasions": ["date", "party"], "sizes": ["S", "M"], "description": "A soft rose gown made for testing the portal."}


def picture(w=900, h=1200):
    return cv2.imencode(".png", np.full((h, w, 3), (120, 90, 200), np.uint8))[1].tobytes()


@pytest.fixture
def owner(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    admin._failures.clear()
    with TestClient(main.app) as c:
        assert c.post("/api/admin/login", json={"password": PASSWORD}).status_code == 204
        yield c


def add(owner):
    image = owner.post("/api/admin/photos", content=picture()).json()["image"]
    r = owner.post("/api/admin/pieces", json={**ROSE, "image": image})
    assert r.status_code == 201, r.text
    return r.json()


def test_closed_without_a_proper_password(client, monkeypatch):
    for value in ("", "short"):
        monkeypatch.setenv("ADMIN_PASSWORD", value)
        assert client.get("/api/admin/session").json() == {"open": False, "signed_in": False}
        assert client.post("/api/admin/login", json={"password": value}).status_code == 503


def test_every_admin_action_needs_the_owner(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    join(client)  # a signed-in customer is not the owner
    client.cookies.set(admin.COOKIE, "99999999999." + "0" * 64, path="/api/admin")
    for method, path in (("GET", "/sales"), ("GET", "/pieces"), ("POST", "/pieces"), ("PATCH", "/pieces/ruby-siren-gown"),
                         ("DELETE", "/pieces/ruby-siren-gown"), ("POST", "/photos"), ("GET", "/orders"), ("PATCH", "/orders/BLV1")):
        assert client.request(method, "/api/admin" + path, json={}).status_code == 401, path


def test_wrong_passwords_are_limited(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    admin._failures.clear()
    answers = [client.post("/api/admin/login", json={"password": "wrong"}).status_code for _ in range(11)]
    admin._failures.clear()
    assert answers == [401] * 10 + [429]


def test_new_piece_shows_in_the_shop_and_can_be_bought(owner, client):
    piece = add(owner)
    shop = client.get("/api/products").json()
    assert shop[0]["id"] == piece["id"] and "stock" not in shop[0]
    photo = client.get(piece["image"])
    assert photo.headers["content-type"] == "image/jpeg" and photo.content[:2] == b"\xff\xd8"
    join(client)
    assert client.post("/api/bag", json={"product_id": piece["id"], "size": "M"}).status_code == 201
    order = client.post("/api/orders", json=ADDRESS).json()
    assert order["total"] == 45500
    assert client.post("/api/stylist", json={"message": "a pink gown for a date"}).json()["products"][0]["id"] == piece["id"]
    assert owner.patch(f"/api/admin/orders/{order['id']}", json={"status": "Shipped"}).json()["status"] == "Shipped"
    assert client.get("/api/orders").json()[0]["status"] == "Shipped"
    assert owner.delete(f"/api/admin/pieces/{piece['id']}").status_code == 409  # it has been ordered
    owner.patch(f"/api/admin/pieces/{piece['id']}", json={"hidden": True})


def test_sales_add_up(owner, client):
    before = owner.get("/api/admin/sales?days=7").json()
    join(client)
    for quantity in (2, 1):
        client.post("/api/bag", json={**SAREE, "quantity": quantity})
        last = client.post("/api/orders", json={**ADDRESS, "delivery": "express"}).json()
    after = owner.get("/api/admin/sales?days=7").json()
    assert after["orders"] - before["orders"] == 2 and after["items"] - before["items"] == 3
    assert after["sales"] - before["sales"] == 3 * 46500 + 2 * 499
    assert len(after["daily"]) == 7 and sum(d["sales"] for d in after["daily"]) == after["sales"]
    client.post(f"/api/orders/{last['id']}/cancel")
    cancelled = owner.get("/api/admin/sales?days=7").json()
    assert cancelled["orders"] == after["orders"] - 1 and cancelled["cancelled"] == after["cancelled"] + 1
    assert owner.get("/api/admin/sales?days=12").status_code == 422


def test_price_change_survives_a_restart(owner):
    assert owner.patch("/api/admin/pieces/ruby-siren-gown", json={"price": 59999}).json()["price"] == 59999
    with TestClient(main.app) as again:  # runs the start-up code once more
        assert next(p for p in again.get("/api/products").json() if p["id"] == "ruby-siren-gown")["price"] == 59999
    owner.patch("/api/admin/pieces/ruby-siren-gown", json={"price": 61500})


def test_old_orders_keep_their_price(owner, client):
    join(client)
    client.post("/api/bag", json=SAREE)
    client.post("/api/orders", json=ADDRESS)
    owner.patch("/api/admin/pieces/aubergine-silk-saree", json={"price": 99999})
    total = client.get("/api/orders").json()[0]["total"]
    owner.patch("/api/admin/pieces/aubergine-silk-saree", json={"price": 46500})
    assert total == 46500


def test_hidden_pieces_cannot_be_seen_or_bought(owner, client):
    join(client)
    client.post("/api/bag", json=SAREE)
    owner.patch("/api/admin/pieces/aubergine-silk-saree", json={"hidden": True})
    try:
        assert "aubergine-silk-saree" not in {p["id"] for p in client.get("/api/products").json()}
        assert client.post("/api/orders", json=ADDRESS).status_code == 409
        assert client.post("/api/bag", json=SAREE).status_code == 404
    finally:
        owner.patch("/api/admin/pieces/aubergine-silk-saree", json={"hidden": False})


def test_delete_removes_the_photo_too(owner):
    piece = add(owner)
    assert owner.delete(f"/api/admin/pieces/{piece['id']}").status_code == 204
    assert owner.get(piece["image"]).status_code == 404
    assert owner.delete("/api/admin/pieces/ruby-siren-gown").status_code == 409  # original pieces are only hidden


@pytest.mark.parametrize("changes", [{"price": 0}, {"price": "free"}, {"price": None}, {"stock": -1}, {"category": "Shoes"}, {"hex": "red"},
                                     {"occasions": []}, {"sizes": ["<b>"]}, {"sizes": ["S,M"]}, {"name": " "}, {"image": "https://example.com/x.jpg"},
                                     {"image": "/photos/" + "0" * 32 + ".jpg"}])
def test_bad_details_are_refused(owner, changes):
    assert owner.patch("/api/admin/pieces/ruby-siren-gown", json=changes).status_code == 422


@pytest.mark.parametrize("raw", [b"", b"<svg onload=alert(1)>", picture(200, 300)])
def test_bad_photos_are_refused(owner, raw):
    assert owner.post("/api/admin/photos", content=raw).status_code == 422


def test_huge_pictures_are_refused(owner):
    """A small file that would unpack to an enormous picture."""
    bomb = cv2.imencode(".png", np.zeros((9000, 9000), np.uint8))[1].tobytes()
    assert len(bomb) < 1_000_000
    assert owner.post("/api/admin/photos", content=bomb).status_code == 422
    assert owner.post("/api/colour-analysis?consent=true", content=bomb).status_code == 422


def test_sign_out(owner):
    owner.post("/api/admin/logout")
    assert owner.get("/api/admin/pieces").status_code == 401
    assert "Bellevoix admin" in owner.get("/admin").text
