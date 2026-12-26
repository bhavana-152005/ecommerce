"""Owner settings: theme, words, contact email and the admin password."""
import re
import secrets
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from tests.test_admin import PASSWORD, client, owner  # noqa: F401  (fixtures)
from app import admin, main, settings
from app.db import SessionLocal, Setting

MINE = secrets.token_urlsafe(12)
GOOD = {**settings.DEFAULTS, "theme": "emerald", "headline": "Dressed in light", "contact_email": "hello@example.com"}


@pytest.fixture(autouse=True)
def clean():
    def wipe():
        with SessionLocal() as db:
            db.execute(delete(Setting))
            db.commit()
        admin._failures.clear()
    main.Base.metadata.create_all(main.engine)
    wipe()
    yield
    wipe()


def test_pages_start_with_the_defaults(client):
    home = client.get("/").text
    assert 'data-theme="aubergine"' in home and "mailto:bhvngadde15@gmail.com" in home and "{{" not in home
    for page, name in ((home, "app.js"), (home, "style.css"), (client.get("/admin").text, "admin.js")):
        link = re.search(rf"/static/{re.escape(name)}\?v=[0-9a-f]{{10}}", page)
        assert link and client.get(link[0]).status_code == 200  # a changed file gets a new address
    assert 'href="/settings"' in home and "{{" not in client.get("/settings").text


def test_saved_settings_show_on_every_page(owner, client):
    assert owner.put("/api/admin/settings", json=GOOD).json() == GOOD
    for path in ("/", "/shop", "/about"):
        page = client.get(path).text
        assert 'data-theme="emerald"' in page and 'data-headline="Dressed in light"' in page
        assert "mailto:hello@example.com" in page and "bhvngadde15" not in page
    assert 'data-theme="emerald"' in client.get("/admin").text
    owner.put("/api/admin/settings", json=settings.DEFAULTS)
    assert 'data-theme="aubergine"' in client.get("/").text


def test_only_the_owner_can_read_or_change_them(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    assert client.get("/api/admin/settings").status_code == 401
    assert client.put("/api/admin/settings", json=GOOD).status_code == 401
    assert client.put("/api/admin/password", json={"current": PASSWORD, "new": MINE}).status_code == 401


@pytest.mark.parametrize("change", [{"theme": "neon"}, {"headline": ""}, {"headline": "x" * 49}, {"contact_email": "not an email"},
                                    {"contact_email": 'a@b.co"onclick=x'}, {"contact_email": "a@b.com?bcc=x@y.com"}, {"contact_text": "  "}])
def test_wrong_values_are_refused(owner, client, change):
    assert owner.put("/api/admin/settings", json={**GOOD, **change}).status_code == 422
    assert 'data-theme="aubergine"' in client.get("/").text


def test_words_cannot_add_code_to_the_page(owner, client):
    owner.put("/api/admin/settings", json={**GOOD, "headline": '"><script>alert(1)</script>', "contact_text": "<img src=x> {{theme}}"})
    page = client.get("/").text
    assert "<script>alert" not in page and "<img src=x>" not in page and "{{theme}}" in page


def test_the_owner_can_choose_a_password(owner, client):
    old_cookie = owner.cookies.get(admin.COOKIE)
    assert owner.get("/api/admin/settings").json()["own_password"] is False
    assert owner.put("/api/admin/password", json={"current": PASSWORD, "new": MINE}).status_code == 204
    assert owner.get("/api/admin/settings").json()["own_password"] is True  # still signed in here
    client.cookies.set(admin.COOKIE, old_cookie, path="/api/admin")
    assert client.get("/api/admin/settings").status_code == 401  # but not on other devices
    assert client.post("/api/admin/login", json={"password": PASSWORD}).status_code == 401
    assert client.post("/api/admin/login", json={"password": MINE}).status_code == 204
    with SessionLocal() as db:
        assert MINE not in db.get(Setting, "admin_password").value


def test_a_new_admin_password_variable_lets_a_locked_out_owner_back_in(owner, monkeypatch):
    owner.put("/api/admin/password", json={"current": PASSWORD, "new": MINE})
    fresh = secrets.token_urlsafe(16)
    monkeypatch.setenv("ADMIN_PASSWORD", fresh)
    with TestClient(main.app) as c:
        assert c.post("/api/admin/login", json={"password": MINE}).status_code == 401
        assert c.post("/api/admin/login", json={"password": fresh}).status_code == 204
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    assert owner.get("/api/admin/session").json() == {"open": False, "signed_in": False}


def test_password_change_is_careful(owner):
    for body in ({"current": "wrong", "new": MINE}, {"current": PASSWORD, "new": "short"}, {"current": PASSWORD, "new": PASSWORD}):
        assert owner.put("/api/admin/password", json=body).status_code == 422
    answers = [owner.put("/api/admin/password", json={"current": "wrong", "new": MINE}).status_code for _ in range(10)]
    assert answers[-1] == 429
    admin._failures.clear()
    assert owner.get("/api/admin/settings").json()["own_password"] is False


def test_staying_signed_in_lasts_longer(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    ages = [int(re.search(r"Max-Age=(\d+)", client.post("/api/admin/login", json={"password": PASSWORD, "stay": s}).headers["set-cookie"])[1]) for s in (False, True)]
    assert ages == [8 * 3600, 30 * 24 * 3600]


def test_text_is_easy_to_read_in_every_theme():
    css = Path(settings.STATIC / "style.css").read_text(encoding="utf-8")
    base = dict(re.findall(r"--([\w-]+):(#[0-9a-f]{6})", css[:css.index("[data-theme")]))

    def light(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    for theme in settings.THEMES:
        found = re.search(rf"\[data-theme={theme}\]\{{(.*?)\}}", css)
        colours = {**base, **dict(re.findall(r"--([\w-]+):(#[0-9a-f]{6})", found[1] if found else ""))}
        assert (colours["aubergine"], colours["deep"]) == settings.THEMES[theme][1:]
        for ink in ("ivory", "soft", "gold"):
            for paper in ("aubergine", "deep", "night"):
                a, b = sorted((light(colours[ink]), light(colours[paper])))
                assert (b + .05) / (a + .05) >= 4.5, (theme, ink, paper)
