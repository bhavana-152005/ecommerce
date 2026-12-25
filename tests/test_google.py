"""Google sign-in, tested with a pretend Google so no real account is needed."""
import base64
import json
import time
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from app import google, main


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "shop-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "shop-secret")
    main._hits.clear()
    with TestClient(main.app, follow_redirects=False) as c:
        yield c


def visit_google(client, monkeypatch, person, next="/account", **changes):
    """Go to Google and come back, with Google's answer made up here."""
    r = client.get("/api/google/start", params={"next": next})
    assert r.status_code == 303 and r.headers["location"].startswith(google.AUTHORISE)
    asked = {k: v[0] for k, v in parse_qs(urlparse(r.headers["location"]).query).items()}
    claims = {"iss": "https://accounts.google.com", "aud": "shop-id", "exp": time.time() + 600, "nonce": asked["nonce"],
              "email_verified": True, **person, **changes}

    def post(url, data, timeout):
        assert url == google.TOKEN and data["code"] == "one-time" and data["code_verifier"]
        body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
        return httpx.Response(200, json={"id_token": f"x.{body}.y"}, request=httpx.Request("POST", url))
    monkeypatch.setattr(google.httpx, "post", post)
    return client.get("/api/google/callback", params={"code": "one-time", "state": changes.get("state", asked["state"])})


def who(name):
    return {"sub": "id-" + name, "email": f"{name}@Example.com", "name": name.title()}


def test_new_visitor_gets_an_account_and_keeps_the_bag(client, monkeypatch):
    piece = client.get("/api/products").json()[0]
    client.post("/api/bag", json={"product_id": piece["id"], "size": piece["sizes"][0], "quantity": 1})
    r = visit_google(client, monkeypatch, who("asha"), next="/checkout")
    assert r.status_code == 303 and r.headers["location"] == "/checkout"
    assert client.get("/api/me").json()["user"] == {"name": "Asha", "email": "asha@example.com"}
    assert client.get("/api/bag").json()["count"] == 1
    client.post("/api/logout")
    visit_google(client, monkeypatch, who("asha"))
    assert client.get("/api/me").json()["user"]["name"] == "Asha"


def test_google_takes_over_an_account_made_with_only_a_typed_email(client, monkeypatch):
    client.post("/api/signup", json={"name": "Someone", "email": "ravi@example.com", "password": "typed-by-someone"})
    with TestClient(main.app, follow_redirects=False) as owner:
        visit_google(owner, monkeypatch, who("ravi"))
        assert owner.get("/api/me").json()["user"]["email"] == "ravi@example.com"
    assert client.get("/api/me").json()["user"] is None
    assert client.post("/api/login", json={"email": "ravi@example.com", "password": "typed-by-someone"}).status_code == 401


@pytest.mark.parametrize("wrong", [{"state": "forged"}, {"nonce": "old"}, {"aud": "another-app"}, {"iss": "https://evil.example"},
                                   {"exp": 1}, {"email_verified": False}])
def test_a_wrong_answer_is_refused(client, monkeypatch, wrong):
    r = visit_google(client, monkeypatch, who("mallory"), **wrong)
    assert r.headers["location"] == "/account?google=failed"
    assert client.get("/api/me").json()["user"] is None


def test_a_callback_that_did_not_start_here_is_refused(client):
    r = client.get("/api/google/callback", params={"code": "one-time", "state": "x"})
    assert r.headers["location"] == "/account?google=failed"


def test_the_button_is_hidden_until_it_is_set_up(client, monkeypatch):
    assert client.get("/api/config").json()["google"] is True
    monkeypatch.delenv("GOOGLE_CLIENT_ID")
    assert client.get("/api/config").json()["google"] is False
    assert client.get("/api/google/start").status_code == 404
