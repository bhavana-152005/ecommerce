"""Stylist and colour-analysis checks. No outside service is called."""
import cv2
import numpy as np
import pytest

from app import colour, stylist
from app.catalogue import PRODUCTS
from app.db import Product

ITEMS = [Product(**p).public() for p in PRODUCTS]


def chat(*messages):
    context = {}
    for message in messages:
        answer = stylist.reply(message, context, ITEMS)
        context = answer["context"]
    return answer


@pytest.mark.parametrize("message, expected", [
    ("I need a dress for a cocktail evening under 50k", {"occasion": "cocktail", "budget": 50000}),
    ("something in emerald green for my cousin's shaadi", {"occasion": "wedding", "colour": "emerald"}),
    ("a red gown below ₹40,000", {"colour": "red", "budget": 40000, "category": "Gowns"}),
    ("lehenga within 1 lakh", {"piece": "lehenga", "budget": 100000}),
    ("weding guest outfit in maroon", {"occasion": "wedding", "colour": "burgundy"}),
    ("mehndi look, not black", {"occasion": "mehendi", "avoid": ["black"]}),
    ("earrings to work with plum", {"colour": "plum", "piece": "earring|hoop"}),
])
def test_understands_messages(message, expected):
    found = stylist.understand(message)
    assert {k: found.get(k) for k in expected} == expected


def test_work_with_is_not_the_office():
    assert "occasion" not in stylist.understand("what colours work with plum?")


@pytest.mark.parametrize("occasion", stylist.OCCASIONS)
def test_every_occasion_gets_suitable_pieces(occasion):
    answer = stylist.reply(stylist.OCCASIONS[occasion][0], {}, ITEMS)
    assert answer["products"]
    assert all(occasion in p["occasions"] for p in answer["products"])


def test_every_occasion_in_the_catalogue_is_known():
    assert {o for p in ITEMS for o in p["occasions"]} <= set(stylist.OCCASIONS)


def test_budget_and_avoided_colours_are_never_broken():
    for occasion in stylist.OCCASIONS:
        for p in stylist.reply(f"{occasion} outfit under 40000, not black", {}, ITEMS)["products"]:
            assert p["price"] <= 40000 and p["colour"] != "Black"


def test_colour_advice_names_pairings():
    answer = chat("what goes with emerald?")
    assert "gold" in answer["text"] and len(answer["swatches"]) == 6


def test_asked_colour_comes_first():
    assert chat("plum gown for a cocktail evening")["products"][0]["id"] == "amethyst-off-shoulder-gown"


def test_follow_ups_remember_the_conversation():
    first = chat("cocktail evening")
    more = chat("cocktail evening", "show me more")
    assert not {p["id"] for p in first["products"]} & {p["id"] for p in more["products"]}
    cheaper = chat("cocktail evening", "something cheaper")
    assert max(p["price"] for p in cheaper["products"]) < min(p["price"] for p in first["products"])


def test_says_so_when_nothing_fits():
    answer = chat("gown under 5000")
    assert answer["products"] == [] and "₹5,000" in answer["text"]


def test_sold_out_pieces_are_not_suggested():
    items = [{**p, "in_stock": False} for p in ITEMS]
    assert stylist.reply("party", {}, items)["products"] == []


def test_untrusted_context_is_cleaned():
    bad = {"occasion": "<script>", "budget": "x", "shown": [1, "a" * 99], "avoid": ["nope"], "piece": "(", "x": 1}
    assert stylist._clean(bad) == {"shown": [], "avoid": []}
    assert stylist.reply("hello", bad, ITEMS)["text"]


@pytest.mark.parametrize("value, text", [(500, "₹500"), (64900, "₹64,900"), (100000, "₹1,00,000"), (12345678, "₹1,23,45,678")])
def test_rupees(value, text):
    assert stylist.rupees(value) == text


# ---------- colour analysis ----------
def face():
    frame = cv2.imread(str(colour.Path(colour.__file__).parent / "static/img/film-last.jpg"))
    h, w = frame.shape[:2]
    return cv2.resize(frame[0:int(h * .40), int(w * .625):int(w * .76)], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)


def jpg(image):
    return cv2.imencode(".jpg", image, [1, 95])[1].tobytes()


def with_white(image):
    image = image.copy()
    image[:90, :90] = 235
    return image


def in_light(image, gains):
    linear = (image / 255.0) ** 2.2 * gains
    return (np.clip(linear, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def test_reads_a_face():
    result = colour.analyse(jpg(face()))
    assert result["season"] in colour.SEASONS and len(result["palette"]) == 10
    assert result["confidence"] != "High"  # never fully sure of the light


@pytest.mark.parametrize("gains", [[.75, .95, 1.1], [1.1, .95, .8], [.7, .7, .7]])
def test_marking_white_corrects_the_light(gains):
    photo, spot = with_white(face()), (.03, .03)
    true, corrected = (colour.analyse(jpg(p), white=spot) for p in (photo, in_light(photo, gains)))
    assert colour._distance_hex(true["skin_hex"], corrected["skin_hex"]) < 4
    # On the warm/cool border the two seasons may swap, but both are always named.
    assert {true["season"], true["also"]} & {corrected["season"], corrected["also"]} - {None}


@pytest.mark.parametrize("raw, message", [
    (b"not a photo", "couldn't be read"), (b"", "couldn't be read"),
    (jpg(np.full((400, 400, 3), 128, np.uint8)), "couldn't find a face"),
])
def test_unusable_photos_get_a_helpful_message(raw, message):
    with pytest.raises(colour.PhotoProblem, match=message):
        colour.analyse(raw)


def test_neutral_undertone_names_both_seasons():
    result = colour.classify((60, 13, 19.6), 12)
    assert result["undertone"] == "Neutral" and result["also"] not in (None, result["season"])


def test_dark_spot_is_not_accepted_as_white():
    photo = face()
    photo[:90, :90] = 20
    with pytest.raises(colour.PhotoProblem, match="doesn't look white"):
        colour.analyse(jpg(photo), white=(.03, .03))


@pytest.mark.parametrize("skin, hair, season", [
    ((78, 10, 21), 60, "Light Spring"), ((78, 14, 14), 60, "Light Summer"),
    ((60, 12, 21), 12, "Warm Autumn"), ((60, 16, 17), 12, "Cool Winter"),
    ((38, 12, 20), 8, "Deep Autumn"), ((38, 16, 14), 8, "Deep Winter"),
])
def test_known_colours_map_to_the_expected_season(skin, hair, season):
    assert colour.classify(skin, hair)["season"] == season


# ---------- Gemini, with a stand-in for the network ----------
@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-value")
    sent = {}

    def use(reply=None, ids=(), status=200, colours=()):
        def post(url, **kwargs):
            sent.update(kwargs["json"])
            body = {"candidates": [{"content": {"parts": [{"text": stylist.json.dumps({"reply": reply, "product_ids": list(ids), "colours": list(colours)})}]}}]}
            return stylist.httpx.Response(status, json=body, request=stylist.httpx.Request("POST", url))
        monkeypatch.setattr(stylist.httpx, "post", post)
        return sent
    return use


def test_gemini_speaks_but_only_shows_real_pieces(gemini):
    gemini("Oh, how lovely!", ["aubergine-silk-saree", "made-up-dress", "aubergine-silk-saree"])
    answer = stylist.reply("my sister's wedding", {}, ITEMS)
    assert answer["text"] == "Oh, how lovely!"
    assert [p["id"] for p in answer["products"]] == ["aubergine-silk-saree"]


def test_gemini_cannot_break_the_budget_or_quote_prices(gemini):
    gemini("Try this.", ["midnight-train-gown"])
    assert stylist.reply("gala gown under 60k", {}, ITEMS)["products"] == []
    gemini("Only ₹999 today!", [])
    assert "999" not in stylist.reply("gala gown", {}, ITEMS)["text"]


def test_engine_answers_when_gemini_fails(gemini):
    gemini(status=500)
    assert stylist.reply("cocktail evening", {}, ITEMS)["products"]


def test_gemini_gets_the_conversation(gemini):
    sent = gemini("Yes!", [])
    stylist.reply("and shoes?", {}, ITEMS, [{"role": "sol", "text": "Hello"}, {"role": "you", "text": "a gala"}, {"role": "sol", "text": "Lovely"}])
    assert [c["role"] for c in sent["contents"]] == ["user", "model", "user"]


def test_gemini_colours_are_checked(gemini):
    gemini("Pretty!", [], colours=["gold", "glitterfish", "emerald"])
    assert [s["name"] for s in stylist.reply("hi there", {}, ITEMS)["swatches"]] == ["Gold", "Emerald"]


def test_voice_request_and_reply(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-value")
    sent, sound = {}, stylist.base64.b64encode(b"RIFFdata").decode()

    def post(url, **kwargs):
        sent.update(kwargs["json"])
        body = {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": sound}]}]}
        return stylist.httpx.Response(200, json=body, request=stylist.httpx.Request("POST", url))
    monkeypatch.setattr(stylist.httpx, "post", post)
    assert stylist.speak("Hello!") == b"RIFFdata"
    assert sent["input"][0]["content"][0]["text"] == "Hello!"


@pytest.mark.parametrize("message", ["how are you?", "tell me a joke", "I had a bad day", "what movie do you like?", "are you real?"])
def test_small_talk_does_not_push_clothes(message):
    answer = stylist.reply(message, {}, ITEMS)
    assert answer["products"] == [] and "occasion, and is there" not in answer["text"]


def test_hollywood_glam_edit():
    assert {p["category"] for p in stylist.reply("old hollywood glam", {}, ITEMS)["products"]} == {"Hollywood Glam"}


def test_only_the_face_is_read():
    """Changing everything outside the face must not change the result."""
    photo = face()
    before = colour.analyse(jpg(photo))
    h, w = photo.shape[:2]
    cx, cy, half = before["face"]
    mask = np.zeros((h, w), np.uint8)
    cv2.ellipse(mask, (int(cx * w), int(cy * h)), (int(half * w * .78), int(half * w * 1.0)), 0, 0, 360, 255, -1)
    changed = photo.copy()
    changed[mask == 0] = (40, 200, 60)
    after = colour.analyse(jpg(changed))
    assert colour._distance_hex(before["skin_hex"], after["skin_hex"]) < 2
    assert {before["season"], before["also"]} & {after["season"], after["also"]} - {None}
    for x, y in before["spots"]:
        assert mask[int(y * h), int(x * w)] == 255


def test_season_guides_suggestions():
    assert stylist.reply("what do you recommend for me?", {"season": "Deep Winter"}, ITEMS)["products"]


def test_sideways_face_is_refused(monkeypatch):
    row = np.array([[100, 60, 200, 260, 160, 160, 240, 160, 275, 210, 165, 260, 235, 260, .95]], np.float32)

    class Detector:
        def setInputSize(self, _): pass
        def detect(self, _): return 1, row
    monkeypatch.setattr(colour, "_detector", Detector())
    with pytest.raises(colour.PhotoProblem, match="turned to the side"):
        colour.analyse(jpg(np.full((400, 400, 3), 150, np.uint8)))
