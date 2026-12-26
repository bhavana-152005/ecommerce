"""The view-only tour of the owner's portal: open to all, changes nothing, shows nobody's details."""
import pytest
from sqlalchemy import delete, func, select

from tests.test_admin import PASSWORD, client  # noqa: F401  (fixture)
from app.db import Order, OrderItem, Product, SessionLocal, User, now

PAGES = ("/sales?days=30", "/pieces", "/orders", "/settings")


@pytest.mark.parametrize("password", ["", PASSWORD])
def test_anyone_can_look_even_when_the_portal_is_closed(client, monkeypatch, password):
    monkeypatch.setenv("ADMIN_PASSWORD", password)
    for path in PAGES:
        assert client.get("/api/demo" + path).status_code == 200, path
        assert client.get("/api/admin" + path).status_code == 401, path  # the real portal stays locked
    assert client.get("/api/demo/sales?days=12").status_code == 422


def test_real_customers_and_hidden_pieces_never_appear(client):
    with SessionLocal() as db:
        user = User(name="Private Person", email="private.person@real.test", password_hash="x")
        db.add(user)
        db.flush()
        db.add(Order(id="BLVPRIVATE", user_id=user.id, recipient="Private Person", phone="9876501234", address="9 Secret Lane", delivery="standard",
                     delivery_fee=0, total=77_777_777, items=[OrderItem(product_id="ruby-siren-gown", name="Private Gown", size="M", quantity=1, unit_price=77_777_777)]))
        piece = db.get(Product, "ruby-siren-gown")
        piece.hidden = True
        db.commit()
        try:
            seen = "".join(client.get("/api/demo" + path).text for path in PAGES)
            for secret in ("Private", "private.person", "9876501234", "Secret Lane", "BLVPRIVATE", "77777777", "password"):
                assert secret not in seen, secret
            assert "ruby-siren-gown" not in client.get("/api/demo/pieces").text
        finally:
            piece.hidden = False
            db.execute(delete(OrderItem).where(OrderItem.order_id == "BLVPRIVATE"))
            db.execute(delete(Order).where(Order.id == "BLVPRIVATE"))
            db.execute(delete(User).where(User.id == user.id))
            db.commit()


def test_the_tour_cannot_change_anything(client):
    def state():
        with SessionLocal() as db:
            return db.scalar(select(func.count()).select_from(Order)), [(p.id, p.price, p.stock, p.hidden) for p in db.scalars(select(Product).order_by(Product.id))]
    before = state()
    for method in ("POST", "PUT", "PATCH", "DELETE"):
        for path in ("/pieces", "/pieces/ruby-siren-gown", "/photos", "/orders/SAMPLE0001", "/settings", "/password"):
            assert client.request(method, "/api/demo" + path, json={"price": 1, "stock": 0}).status_code in (404, 405), (method, path)
    for path in PAGES:
        client.get("/api/demo" + path)
    assert state() == before


def test_sample_figures_add_up(client):
    orders = client.get("/api/demo/orders").json()["orders"]
    assert len(orders) == 30 and all(o["id"].startswith("SAMPLE") and o["email"].endswith("@example.com") for o in orders)
    assert all(o["created_at"] <= now().isoformat() for o in orders)
    assert len({o["status"] for o in orders}) >= 4
    for days in (7, 30, 90):
        s = client.get(f"/api/demo/sales?days={days}").json()
        assert s["orders"] > 0 and s["before"]["orders"] > 0 and len(s["daily"]) == days
        assert sum(d["sales"] for d in s["daily"]) == s["sales"] and sum(d["orders"] for d in s["daily"]) == s["orders"]


def test_the_shop_links_to_the_tour(client):
    assert 'href="/admin?tour"' in client.get("/").text
