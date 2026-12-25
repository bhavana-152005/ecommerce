"""Stylist and colour-analysis checks. No outside service is called."""
import cv2
import numpy as np
import pytest

from app import colour, stylist
from app import guide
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
    assert 3 <= len(result["spots"]) <= 7 and result["closest"][0]["share"] >= 34
    assert all(0 < v < 1 for v in result["meters"].values())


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
        monkeypatch.setattr(stylist.WEB, "post", post)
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


def test_the_second_model_helps_when_the_first_is_busy(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-value")
    asked = []

    def post(url, **kwargs):
        asked.append(url)
        body = {"candidates": [{"content": {"parts": [{"text": '{"reply": "Hello from the second!", "product_ids": []}'}]}}]}
        return stylist.httpx.Response(429 if len(asked) == 1 else 200, json=body, request=stylist.httpx.Request("POST", url))
    monkeypatch.setattr(stylist.WEB, "post", post)
    assert stylist.reply("tell me about velvet", {}, ITEMS)["text"] == "Hello from the second!"
    assert len(set(asked)) == 2


def test_gemini_answers_undertone_questions_but_never_someone_at_risk(gemini):
    gemini("Skin tone is the surface; undertone lies beneath.")
    answer = stylist.reply("Is undertone the same as skin tone?", {}, ITEMS)
    assert "beneath" in answer["text"] and "Ask me a few questions" in answer["suggestions"]
    assert "14416" in stylist.reply("I don't want to live anymore", {}, ITEMS)["text"]


def test_prices_come_from_the_shop_and_names_are_written_properly(gemini):
    gemini("I love the peacock-saree.", ["peacock-saree"])
    assert "₹38,500" in stylist.reply("How much is the Peacock Saree?", {}, ITEMS)["text"]
    assert stylist.reply("a saree for diwali", {}, ITEMS)["text"] == "I love the Peacock Saree."


def test_a_reply_in_mixed_scripts_is_refused(gemini):
    gemini("எனக்கு बहुत மகிழ்ச்சி!")
    assert "बहुत" not in stylist.reply("எனக்கு ஒரு புடவை வேண்டும்", {}, ITEMS)["text"]


def test_gemini_is_told_when_nothing_fits_the_budget(gemini):
    sent = gemini("Nothing that low, sadly.")
    stylist.reply("Do you have anything under 1500", {}, ITEMS)
    assert "Nothing in the shop is within this budget" in sent["systemInstruction"]["parts"][0]["text"]


class Line:
    """Stands in for Google's live voice."""
    def __init__(self, news): self.news, self.sent = [stylist.json.dumps({"serverContent": n}) for n in news], []
    def send(self, words): self.sent.append(words)
    def recv(self, wait=None): return self.news.pop(0)
    def close(self): pass


def _says(words): return {"outputTranscription": {"text": words}}


def _sounds(data): return {"modelTurn": {"parts": [{"inlineData": {"data": stylist.base64.b64encode(data).decode()}}]}}


def test_voice_arrives_piece_by_piece_with_its_words(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-value")
    line = Line([_sounds(b"one!"), _says("Hello, "), _says("piece by"), _sounds(b"two!"), _says(" piece!"), {"generationComplete": True}])
    monkeypatch.setattr(stylist, "_ready", [])
    monkeypatch.setattr(stylist, "_open", lambda skip=(): (line, "live"))
    assert list(stylist.speak("Hello, piece by piece!")) == [b"one!", 7, 16, b"two!", 22]
    assert "Hello, piece by piece!" in line.sent[0]
    monkeypatch.setattr(stylist, "_open", None)  # the second time, the words are remembered
    assert list(stylist.speak("Hello, piece by piece!")) == [b"one!", 7, 16, b"two!", 22]


def test_a_voice_that_answers_instead_of_reading_is_never_heard(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-value")
    lines = {"first": Line([_sounds(b"bad!"), _says("Sure, I would be glad to do that")]), "second": Line([_says("What will you wear?"), _sounds(b"good"), {"turnComplete": True}])}
    monkeypatch.setattr(stylist, "_ready", [])
    monkeypatch.setattr(stylist, "_open", lambda skip=(): next(((lines[m], m) for m in lines if m not in skip), None))
    assert list(stylist.speak("What will you wear?")) == [19, b"good"]


@pytest.mark.parametrize("message,part", [
    ("Merry Christmas Sol!", "Merry Christmas"), ("happy diwali", "Happy Diwali"), ("I love you", "love you too"), ("what did you eat today?", "sunshine"), ("what did you have", "sunshine"),
    ("my dress is too tight at the waist, what should I wear with it", "tailor"), ("my gown is too long, what shoes should I wear with it", "hem"), ("the neckline of my dress is too deep, what do I wear with it", "camisole"),
    ("my saree is see-through, what should I wear with it", "slip"), ("I have a problem with my dress, it looks so plain. what do I wear with it?", "one star")])
def test_sol_is_a_friend_without_gemini(monkeypatch, message, part):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert part in stylist.reply(message, {}, ITEMS)["text"]


def test_personality_shapes_the_advice(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    shy = stylist.reply("which kind of dress goes well for a cocktail evening? I'm quiet and shy", {}, ITEMS)
    bold = stylist.reply("I'm bold and loud, what should I wear to a sangeet", {}, ITEMS)
    assert "quiet soul" in shy["text"] and "bold" in bold["text"] and shy["products"] and bold["products"]


def test_the_greeting_is_recorded_in_every_language(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    for code, say in stylist.languages.SAY.items():
        pieces = list(stylist.speak(say["hello"]))
        sound, reached = b"".join(p for p in pieces if isinstance(p, bytes)), [p for p in pieces if isinstance(p, int)]
        assert reached == sorted(reached) and len(reached) > 3 and reached[-1] > len(say["hello"]) - 4, code
        assert 3 < len(sound) / 2 / stylist.VOICE_RATE < 20, code


@pytest.mark.parametrize("message", ["how are you?", "hi how are you", "Hey Sol, how are you doing today?", "how r u", "whats up"])
def test_how_are_you_is_answered(message):
    text = stylist.reply(message, {}, ITEMS)["text"].lower()
    assert "thank you for asking" in text and "how are you" in text and "help" in text and "sunny side" not in text


@pytest.mark.parametrize("message, words", [
    ("I'm good, and you?", "happy to hear"), ("i am fine", "happy to hear"), ("great", "happy to hear"),
    ("not good", "sorry"), ("I had an awful day at work", "sorry"), ("what is your full form?", "sunshine, outfits and laughter"),
    ("My name is Asha", "asha"), ("no", "no problem"), ("what can you do?", "outfits"), ("which shoes should I wear with a red gown?", "heel"),
    ("How would you style the Ruby Siren Gown?", "ruby siren gown"), ("asdf qwerty", "didn't quite catch"), ("thank you so much", "else"),
    ("hello", "how are you"), ("I don't want to live anymore", "14416"),
])
def test_replies_land(message, words):
    assert words in stylist.reply(message, {}, ITEMS)["text"].lower()


def test_greeting_and_outfit_in_one_message():
    answer = stylist.reply("Hi, how are you? I need a dress for a wedding", {}, ITEMS)
    assert "thank you for asking" in answer["text"] and answer["products"]


def test_name_is_remembered():
    assert "Asha" in chat("My name is Asha", "how are you?")["text"]


def test_photo_is_optional():
    assert "photo needed" in stylist.GREETING
    answer = chat("Find my colours")
    assert "Ask me a few questions" in answer["suggestions"] and "up to you" in answer["text"]
    answer = chat("Find my colours", "Ask me a few questions", "Deep", "gold", "Greenish", "cream I think", "Very strongly")
    assert answer["profile"]["season"] == "Deep Autumn" == answer["context"]["season"] and answer["products"]
    assert "quiz" not in answer["context"] and answer["profile"]["confidence"] == "First guess"


@pytest.mark.parametrize("skin", range(5))
@pytest.mark.parametrize("lean", range(3))
def test_every_set_of_answers_gives_a_full_guide(skin, lean):
    labels = [q[1][min(a, len(q[1]) - 1)][0] for q, a in zip(stylist.QUIZ, [skin, lean, lean, lean, lean])]
    profile = chat("quiz", *labels)["profile"]
    assert profile["undertone"] == ["Warm", "Cool", "Neutral"][lean]
    assert len(profile["guide"]["best"]) == 10 and len(profile["guide"]["looks"]) == 4


def test_every_colour_is_explained_and_pieces_follow():
    for ita, warmth, contrast in ((52, -1.6, 20), (41, 1.6, 52), (28, 0, 36), (12, 1.6, 36), (-32, -1.6, 52), (-32, 1.6, 36)):
        r = colour.from_answers(ita, warmth, contrast)
        g = r["guide"]
        assert len(g["hard"]) == 6 and len(g["reading"]) == 6
        assert not {c["hex"] for c in g["best"]} & {c["hex"] for c in g["hard"]}
        assert all(len(c["why"]) > 70 for c in g["best"] + g["hard"])
        for c in g["hard"]:  # the reason given must be true of the colour
            nature = colour.guide._nature(c["hex"])
            assert c["effect"] != "Too icy" or (r["undertone"] == "Warm" and nature["warmth"] == "cool")
            assert c["effect"] != "Too golden" or (r["undertone"] == "Cool" and nature["warmth"] == "warm")
        pieces = stylist.pieces_for(r, ITEMS)
        assert len(pieces) >= 3 and all(p["reason"] and p["in_stock"] for p in pieces)


def test_questions_can_be_left_at_any_time():
    assert chat("quiz", "Fair", "Show me red gowns please")["products"]
    assert "quiz" not in chat("quiz", "Stop the questions")["context"]


@pytest.mark.parametrize("season", colour.SEASONS)
def test_every_season_has_a_guide_and_answers(season):
    summary, palette, care, metal = colour.SEASONS[season]
    g = colour.guide.build(season, palette, care, metal, "#A9745A")
    for shades in (g["best"], g["neutrals"], g["evening"], *g["makeup"].values()):
        assert len({c["name"] for c in shades}) == len(shades)
    for question in ("Which make-up suits me?", "Which jewellery suits me?", "Colours to avoid", "What should I wear?"):
        answer = stylist.reply(question, {"season": season}, ITEMS)
        assert "photo" not in answer["text"] and "catch" not in answer["text"]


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


@pytest.mark.parametrize("message, words", [
    ("hiya sol", "how are you"), ("good evening", "how are you"), ("how have you been?", "how"), ("pretty good thanks, yourself?", "happy to hear"),
    ("who made you", "bellevoix"), ("tell me who you are", "sol"), ("can i use my debit card", "no payment"), ("would orange suit me", "questions"), ("I feel really low today", "sorry"), ("not feeling great", "sorry"), ("are you a human?", "automated"), ("find my season", "questions"), ("where is my order", "account"),
    ("any discounts?", "discounts"), ("is my photo safe with you", "never saved"), ("do you save my selfie", "never saved"),
    ("is this website real?", "demonstration"), ("you're funny", "petals"), ("which lipstick suits me", "questions"), ("I'm plus size", "neckline"),
])
def test_everyday_phrases(message, words):
    """Phrases that were missed in a dry run."""
    assert words in stylist.reply(message, {}, PRODUCTS)["text"].lower()


def test_do_not_show_me_red():
    assert all(p["colour"].lower() != "red" for p in stylist.reply("don't show me red, party dress", {}, ITEMS)["products"])


def test_anything_but_black():
    picks = stylist.reply("anything but black for a gala", {}, ITEMS)["products"]
    assert picks and all(p["colour"].lower() != "black" for p in picks)


def test_emerald_gown_is_found_in_any_collection():
    picks = stylist.reply("emerald gown under 90000", {}, ITEMS)["products"]
    assert picks and picks[0]["colour"] == "Emerald" and "Gown" in picks[0]["name"]


def test_cheapest_really_is_cheapest():
    assert min(p["price"] for p in ITEMS) == stylist.reply("cheapest thing you have", {}, ITEMS)["products"][0]["price"]


@pytest.mark.parametrize("season", colour.SEASONS)
def test_an_outfit_never_repeats_a_colour(season):
    _, palette, care, metal = colour.SEASONS[season]
    for skin in ("#F1D3BF", "#C08E6B", "#5B3A29"):
        for look in guide.build(season, palette, care, metal, skin)["looks"]:
            names = [c["name"] for c in look["colours"][:2 if look["name"] == "Evening" else 3]]
            assert len(set(names)) == len(names), look["text"]


def test_every_intent_is_answered():
    for name, (route, phrases) in stylist.INTENTS.items():
        if not route.startswith("="):
            assert "didn't quite catch" not in stylist.reply(route, {}, ITEMS)["text"], name
        missed = [p for p in phrases if "didn't quite catch" in stylist.reply(p, {}, ITEMS)["text"]]
        assert not missed, name


@pytest.mark.parametrize("message", ["asdf qwerty", "zxcv", "12345"])
def test_nonsense_is_not_guessed(message):
    assert "didn't quite catch" in stylist.reply(message, {}, ITEMS)["text"]


# ---------- any background ----------
def drawn_face(back):
    """The test face, with everything outside the face oval replaced."""
    image = face()
    read = colour._read(image)
    h, w = image.shape[:2]
    cx, cy, rx, ry, turn = read["oval"]
    mask = np.zeros((h, w), np.uint8)
    cv2.ellipse(mask, (round(cx * w), round(cy * h)), (round(rx * w * 1.15), round(ry * w * 1.15)), turn, 0, 360, 255, -1)
    return cv2.imencode(".png", np.where(mask[..., None] > 0, image, np.uint8(back)))[1].tobytes()


@pytest.mark.parametrize("back", [(255, 255, 255), (0, 0, 0), (40, 30, 200), (60, 160, 40), (200, 90, 20), (60, 220, 245)])
def test_background_does_not_change_the_season(back):
    assert colour.analyse(drawn_face(back))["season"] == colour.analyse(drawn_face((128, 128, 128)))["season"]


def test_only_the_face_goes_on():
    image = face()
    cut = colour.cut_out(image, colour._read(image))
    h, w = cut.shape[:2]
    assert all((cut[y, x] == 255).all() for y, x in ((0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1), (h // 2, 3), (3, w // 2)))
    assert (cut[h // 2, w // 2] != 255).any()


def test_answers_steer_an_uncertain_photo():
    warm = colour.analyse(jpg(face()), "gold", skin_is="medium", veins="green", cloth="cream")
    cool = colour.analyse(jpg(face()), "silver", skin_is="medium", veins="blue", cloth="white")
    assert warm["undertone"] == "Warm" and cool["undertone"] == "Cool"


def test_brightness_does_not_change_contrast():
    bright, dark = colour._contrast(70, 25), colour._contrast(70 * .87 - 16 * .13, 25 * .87 - 16 * .13)
    assert abs(bright - dark) < .5


def test_a_white_patch_does_not_outweigh_the_answers():
    photo, spot = with_white(face()), (.03, .03)
    said = dict(jewellery="silver", skin_is="medium", veins="blue", cloth="white")
    assert colour.analyse(jpg(photo), white=spot, **said)["undertone"] == colour.analyse(jpg(photo), **said)["undertone"] == "Cool"


# ---------- subjects that used to be confused ----------
@pytest.mark.parametrize("message,expected", [
    ("good evening sol, hope you're well", "how are you"), ("i'm getting married in march!!", "congratulations"), ("can i order without signing up", "account"),
    ("how do i reset my password", "account"), ("how do i check out", "bag"), ("say thank you in french", "translation"), ("find me a hotel in goa", "packing"),
    ("which laptop is best", "gadgets"), ("what does semi formal mean", "semi-formal"), ("does burgundy go with gold", "yes"), ("i'm 5 foot 1, what looks good", "one long line")])
def test_the_answer_fits_the_question(message, expected):
    assert expected in stylist.reply(message, {}, ITEMS)["text"].lower()


def test_the_studio_light_is_reported():
    result = colour.analyse(jpg(face()))
    assert len(result["light"]) == 3 and all(0.4 < g < 2.5 for g in result["light"])


def test_skin_advice_is_kind_and_never_guesses_marks():
    import re
    from app import guide, skin
    unkind = r"\b(?:flaws?|imperfections?|ugly|sallow|tired|dull skin|blemish\w*|correct your|hide|fix|problem|unfortunately|worse|damage\w*)\b"
    for season, (_, palette, care, metal) in colour.SEASONS.items():
        for tone in ("#F0D2C0", "#C68F6F", "#8D5B3E", "#4A2F24"):
            made = guide.build(season, palette, care, metal, tone, {"undertone": "Warm", "contrast": "Medium", "depth": "Medium", "clarity": .5})
            topics = made["skin"]
            assert [t["key"] for t in topics] == list(skin.TOPICS)
            for t in topics:
                assert not re.search(unkind, " ".join([t["about"], t["celebrate"]["text"], t["soften"]["text"]]), re.I)
                names = [c["name"] for c in t["celebrate"]["colours"] + t["soften"]["colours"]]
                assert len(set(names)) == 4 and t["note"] == ""  # nothing is claimed without a photo
            assert not {"Pure white", "Icy blue"} & {c["name"] for c in topics[1]["soften"]["colours"]}
            by = {t["key"]: t for t in topics}
            lch = lambda c: skin._lch(guide.lab_of(c["hex"]))
            assert all(lch(c)[0] >= 72 for c in by["undereyes"]["soften"]["colours"])  # it promises shades that give back light
            for key in ("marks", "rosiness"):
                assert all((lch(c)[2] + 180) % 360 - 180 <= 62 for c in by[key]["celebrate"]["colours"])  # really repeats a flush
                assert not any(110 < lch(c)[2] < 200 and lch(c)[1] > 14 for c in by[key]["soften"]["colours"])  # never the green it warns about


def test_undereyes_are_left_alone_when_shadow_could_explain_them():
    import numpy as np
    from app import skin
    face = np.full((400, 320, 3), (120, 150, 200), np.uint8)
    points = [*skin.EYES, skin.MOUTH]
    assert abs(skin.undereyes(face, points)).max() < 1
    both = face.copy()
    both[170:190, 75:125] = both[170:190, 195:245] = (100, 125, 170)
    assert -15 < skin.undereyes(both, points)[0] < -5.5
    one = face.copy()
    one[170:190, 75:125] = (70, 85, 110)
    assert skin.undereyes(one, points) is None


def _chat(*lines):
    from app import stylist
    from app.catalogue import PRODUCTS
    listed = lambda v: v.split(",") if isinstance(v, str) else v
    pieces = [{**p, "image": "", "in_stock": True, "occasions": listed(p["occasions"]), "sizes": listed(p["sizes"])} for p in PRODUCTS]
    context, said = {}, []
    for line in lines:
        answer = stylist.reply(line, context, pieces)
        context = answer["context"]
        said.append(answer)
    return said


def test_sol_stays_with_someone_who_is_sad(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    low, story, lost, thanks = _chat("i feel really low today", "my manager shouted at me in front of everyone", "i don't know what to do", "thank you for listening")
    assert low["context"]["mood"] == 1 and "Nobody deserves" in story["text"] and "one small thing" in lost["text"]
    assert "glad you talked" in thanks["text"] and "mood" not in thanks["context"]
    assert not any(a["products"] for a in (low, story, lost, thanks))  # never sells to someone who is hurting


def test_sol_is_kind_about_skin(monkeypatch):
    from app import heart
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    for line, topic in (("i have melasma", "pigmentation"), ("so many pimples", "marks"), ("dark circles", "undereyes"), ("my cheeks go red", "rosiness"), ("i have freckles", "freckles"), ("vitiligo", "vitiligo")):
        assert _chat(line)[0]["text"] == heart.SKIN[topic][1]
    assert "dermatologist" in _chat("how do i get rid of my acne")[0]["text"]
    assert heart.about_skin("a silk scarf") is None and heart.about_skin("dark green dress") is None
    from app import stylist
    known = stylist.reply("i have pigmentation", {"season": "Warm Autumn"}, [])
    assert len(known["swatches"]) == 4 and known["swatches"][0]["name"].lower() in known["text"].lower()


def test_sol_small_talk_that_was_missed_in_the_exams(monkeypatch):
    from app import topics
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert topics.exact("convert 5 feet 4 inches to cm") == "5 feet 4 is 162.56 cm." and topics.exact("6 ft in cm") == "6 ft is 182.88 cm."
    for line, part in (("where did bellevoix get its name", "beautiful voice"), ("you're not helping", "didn't get that right"), ("do you have jeans", "don't have jeans"),
                       ("what's your favourite colour", "gold"), ("what's the meaning of life", "be kind"), ("i'm dusky, can i wear neon", "any colour you love")):
        assert part in _chat(line)[0]["text"], line
    first, funny = _chat("everything is going wrong", "i spilled coffee on my laptop")
    assert not funny["products"]


def test_more_photos_outvote_one_bad_lamp():
    good = colour.analyse(jpg(face()))
    lamp = in_light(face(), (1.2, 1.0, .8))
    three = colour.analyse(jpg(lamp), more=(jpg(face()), jpg(face())))
    assert three["photos"] == 3 and good["photos"] == 1
    far = lambda r: float(np.linalg.norm(colour.hex_lab(r["skin_hex"]) - np.array(colour.hex_lab(good["skin_hex"]))))
    assert far(three) < 1.5
    with pytest.raises(colour.PhotoProblem, match="Photo 2"):
        colour.analyse(jpg(face()), more=(b"not a photo",))


def test_depth_answers_do_not_sit_on_a_season_border():
    for depth in colour.SKIN.values():
        assert all(abs(depth - border) >= 4 for border in (15, 28, 30, 40, 45))


def test_fair_golden_skin_is_never_sent_to_a_deep_season():
    for contrast in range(5, 80, 5):
        skin = np.array([78., 9., 17.])  # fair and golden
        brow = (1 - contrast / 86) * (78 + 16) - 16
        assert colour.classify(skin, brow)["season"].split()[1] == "Spring" or contrast < 38


@pytest.mark.parametrize("message, word", [("How do I drape a dupatta with a lehenga?", "shoulder"), ("Is black flattering on everyone?", "contrast")])
def test_answers_that_once_missed(message, word):
    assert word in stylist.reply(message, {}, ITEMS)["text"]
