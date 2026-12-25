"""The Stardust 2000 edit, the Wardrobe Mirror, the face map and Sol's second model."""
import time

import pytest
from fastapi.testclient import TestClient

from app import main, mirror, stylist
from app.catalogue import PRODUCTS
from app.db import Product

ITEMS = [Product(**p).public() for p in PRODUCTS]
EDIT = [p for p in ITEMS if "/y2k/" in p["image"]]


def test_the_edit_is_complete():
    assert len(EDIT) == 39 and len({p["id"] for p in ITEMS}) == len(ITEMS)
    for p in EDIT:
        assert p["colour"].lower() in stylist.COLOURS and set(p["occasions"]) <= set(stylist.OCCASIONS), p["name"]


@pytest.mark.parametrize("message, name", [
    ("do you have a corset?", "Corset"), ("cargo pants", "Parachute Pants"), ("heart sunglasses", "Shades"), ("rings please", "Rings"),
    ("baby tee", "Baby Tee"), ("a choker for a date", "Choker"), ("cute skirt for brunch", "Skirt"), ("bubble dress", "Bubble Dress"),
])
def test_sol_finds_the_new_pieces(message, name):
    picks = stylist.reply(message, {}, ITEMS)["products"]
    assert picks and name in picks[0]["name"]


@pytest.mark.parametrize("message", ["show me something y2k", "gen z party outfit", "stardust 2000"])
def test_y2k_means_the_edit(message):
    picks = stylist.reply(message, {}, ITEMS)["products"]
    assert picks and all("/y2k/" in p["image"] for p in picks)


@pytest.mark.parametrize("season", stylist.SEASONS)
def test_the_mirror_agrees_with_the_palette(season):
    warm = season.split()[1] in ("Spring", "Autumn")
    person = {"undertone": "Warm" if warm else "Cool", "contrast": "Medium", "clarity": .5}
    grades = [mirror.check(h, "#C68E6A", person, season)["grade"] for h in stylist.SEASONS[season][1]]
    assert min(grades) >= 2, grades


def test_colour_check_refuses_nonsense():
    client = TestClient(main.app)
    good = {"hex": "#3E2557", "skin_hex": "#C68E6A", "undertone": "Warm", "contrast": "Medium", "clarity": .5, "season": "Deep Autumn"}
    answer = client.post("/api/colour-check", json=good)
    assert answer.status_code == 200 and answer.json()["verdict"]
    for wrong in ({"hex": "red"}, {"season": "Monsoon"}, {"skin_hex": "<script>"}):
        assert client.post("/api/colour-check", json=good | wrong).status_code == 422


def _gemini(monkeypatch, act):
    monkeypatch.setenv("GEMINI_API_KEY", "test-value"); monkeypatch.setenv("GEMINI_MODEL", "first,second")
    monkeypatch.setattr(stylist, "SLOW", .1); asked = []

    def post(url, **kwargs):
        model = "first" if "first" in url else "second"
        asked.append((model, kwargs["json"])); status = act(model)
        body = {"candidates": [{"content": {"parts": [{"text": stylist.json.dumps({"reply": f"Hello from {model}", "product_ids": [], "colours": []})}]}}]}
        return stylist.httpx.Response(status, json=body, request=stylist.httpx.Request("POST", url))
    monkeypatch.setattr(stylist.WEB, "post", post)
    return asked


def test_a_slow_model_does_not_keep_people_waiting(monkeypatch):
    _gemini(monkeypatch, lambda m: time.sleep(1.5) or 200 if m == "first" else 200)
    start = time.time()
    assert stylist.reply("tell me about velvet", {}, ITEMS)["text"] == "Hello from second" and time.time() - start < 1.2


def test_a_failing_model_is_replaced(monkeypatch):
    asked = _gemini(monkeypatch, lambda m: 503 if m == "first" else 200)
    assert stylist.reply("tell me about velvet", {}, ITEMS)["text"] == "Hello from second" and len(asked) == 2


def test_the_tone_of_voice_reaches_sol(monkeypatch):
    asked = _gemini(monkeypatch, lambda m: 200)
    stylist.reply("tell me about velvet", {}, ITEMS, mood="sad")
    assert "sad" in asked[0][1]["systemInstruction"]["parts"][0]["text"]


def test_every_picture_the_shop_names_exists():
    import re
    from pathlib import Path
    static = Path(main.__file__).with_name("static") if "main" in globals() else Path(__file__).parents[1] / "app" / "static"
    script = (static / "app.js").read_text(encoding="utf-8")
    studio = re.findall(r'"([^"]+)"', re.search(r"const STUDIO = new Set\(\[(.*?)\]", script)[1])
    turns = re.findall(r'"([^"]+)"', re.search(r"const TURNS = new Set\(\[(.*?)\]", script)[1])
    ids = {p["id"] for p in ITEMS}
    assert len(studio) == 28 and all(i in ids and (static / "img/studio" / f"{i}.jpg").exists() for i in studio)
    assert all((static / "img/y2k" / f"{name}.webp").exists() for name in turns)
    shades = re.search(r"const SHADES = \{(.*?)\};", script, re.S)[1]
    assert {p["colour"] for p in ITEMS} <= set(re.findall(r'"([^"]+)"', shades))  # every colour can be found with the colour filter
