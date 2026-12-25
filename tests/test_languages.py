"""Sol in thirteen languages, and voice messages."""
import pytest
from fastapi.testclient import TestClient

from app import languages, stylist
from app.catalogue import PRODUCTS
from app.main import app

ITEMS = [{**p, "in_stock": True, "occasions": p["occasions"].split(","), "sizes": p["sizes"].split(",")} for p in PRODUCTS]
SAREE = {"te": ["నాకు పెళ్లికి చీర కావాలి", "naaku pelliki cheera kavali"], "hi": ["मुझे शादी के लिए साड़ी चाहिए", "mujhe shaadi ke liye saree chahiye"],
         "mr": ["मला लग्नासाठी साडी पाहिजे", "mala lagnasathi saree pahije"], "ta": ["எனக்கு திருமணத்திற்கு புடவை வேண்டும்", "enakku kalyanathukku pudavai venum"],
         "kn": ["ನನಗೆ ಮದುವೆಗೆ ಸೀರೆ ಬೇಕು", "nanage maduvege seere beku"], "ml": ["എനിക്ക് കല്യാണത്തിന് സാരി വേണം", "enikku kalyanathinu saree venam"],
         "bn": ["আমার বিয়ের জন্য শাড়ি চাই", "amar biyer jonno shari lagbe"], "gu": ["મારે લગ્ન માટે સાડી જોઈએ છે", "mane lagna mate saree joie chhe"],
         "pa": ["ਮੈਨੂੰ ਵਿਆਹ ਲਈ ਸਾੜੀ ਚਾਹੀਦੀ ਹੈ", "mainu viah layi saree chahidi"],
         "fr": ["Je cherche un sari pour un mariage", "bonjour, je voudrais un sari pour le mariage de ma soeur"],
         "es": ["Quiero un sari para una boda", "Hola, necesito un sari para la boda de mi hermana"],
         "de": ["Ich suche einen Sari für eine Hochzeit", "Hallo, ich brauche einen Sari fuer die Hochzeit"]}


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def test_there_are_thirteen_languages_and_none_misses_a_sentence():
    assert len(languages.LANGUAGES) == 13
    for code in languages.LANGUAGES:
        if code != "en":
            assert languages.SAY[code].keys() == languages.SAY["te"].keys() and len(languages.SAY[code]["chips"]) == 4


@pytest.mark.parametrize("code,message", [(c, m) for c, ms in SAREE.items() for m in ms])
def test_a_wedding_saree_can_be_asked_for_in_every_language(code, message):
    answer = stylist.reply(message, {}, ITEMS)
    assert answer["context"]["lang"] == code and answer["lang"] == languages.LANGUAGES[code][2]
    assert answer["products"] and all("Saree" in p["name"] for p in answer["products"])
    assert languages.detect(answer["text"]) == code


@pytest.mark.parametrize("code", SAREE)
def test_every_suggested_button_is_understood(code):
    for chip in languages.SAY[code]["chips"]:
        answer = stylist.reply(chip, {"lang": code}, ITEMS)
        assert answer["context"]["lang"] == code and answer["text"] != languages.SAY[code]["lost"], chip


@pytest.mark.parametrize("message", ["show me a red saree for a wedding", "how are you", "hi", "I need a lehenga for my sister's shaadi", "what do you do", "can I pay with UPI",
                                     "I want a dress for the fest", "what was the die hard film", "a la mode", "red rose brooch", "show me a robe", "merry christmas"])
def test_english_stays_english(message):
    assert stylist.reply(message, {}, ITEMS)["lang"] == "en-IN"


def test_the_language_can_be_changed_and_is_remembered():
    telugu = stylist.reply("can you speak in telugu", {}, ITEMS)
    assert telugu["lang"] == "te-IN"
    assert stylist.reply("ok", telugu["context"], ITEMS)["lang"] == "te-IN"
    assert stylist.reply("please speak in english", telugu["context"], ITEMS)["lang"] == "en-IN"
    assert stylist.reply("hello", {}, ITEMS, lang="mr")["lang"] == "mr-IN"
    assert stylist.reply("hello", {"lang": "xx"}, ITEMS, lang="zz")["lang"] == "en-IN"


def test_hindi_and_marathi_are_told_apart():
    assert stylist.reply("लाल साडी", {"lang": "mr"}, ITEMS)["lang"] == "mr-IN"
    assert stylist.reply("मुझे लाल साड़ी चाहिए", {"lang": "mr"}, ITEMS)["lang"] == "hi-IN"
    assert stylist.reply("लाल साड़ी", {}, ITEMS)["lang"] == "hi-IN"


def test_budget_in_native_numbers():
    assert languages.subjects("৫০ হাজার টাকার মধ্যে শাড়ি")[2] == 50000
    assert all(p["price"] <= 40000 for p in stylist.reply("40 వేల లోపు చీర కావాలి", {}, ITEMS)["products"])


def test_gemini_is_told_which_language_to_use(monkeypatch):
    seen = {}

    class Done:

        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"candidates": [{"content": {"parts": [{"text": '{"reply": "సరే!", "product_ids": [], "colours": []}'}]}}]}

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(stylist.WEB, "post", lambda url, **k: seen.update(k["json"]) or Done())
    assert stylist.reply("నాకు ఒక కథ చెప్పు", {}, ITEMS)["text"] == "సరే!"
    assert "Telugu" in seen["systemInstruction"]["parts"][0]["text"]


# ---------- voice messages ----------
SOUND = {"headers": {"Content-Type": "audio/webm;codecs=opus"}, "content": b"sound"}


def test_a_recording_needs_consent_a_key_and_the_right_kind(monkeypatch):
    with TestClient(app) as web:
        assert web.post("/api/listen", **SOUND).status_code == 403
        assert web.post("/api/listen?consent=true", **SOUND).status_code == 503
        assert web.post("/api/listen?consent=true", content=b"x", headers={"Content-Type": "text/plain"}).status_code == 415
        monkeypatch.setenv("GEMINI_API_KEY", "test")
        assert web.post("/api/listen?consent=true", headers=SOUND["headers"], content=b"0" * (2 * 1024 * 1024 + 1)).status_code == 413


def test_a_recording_becomes_words(monkeypatch):
    seen = {}

    class Done:

        status_code = 200
        said = "నాకు చీర కావాలి"
        def raise_for_status(self): pass
        def json(self): return {"steps": [{"type": "model_output", "content": [{"type": "text", "text": self.said}]}]}

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(stylist.WEB, "post", lambda url, **k: seen.update(k["json"]) or Done())
    with TestClient(app) as web:
        assert web.post("/api/listen?consent=true&lang=te", **SOUND).json() == {"text": Done.said, "mood": None}
        assert seen["input"][1]["mime_type"] == "audio/webm" and "Telugu" in seen["input"][0]["text"] and seen["store"] is False
        Done.said = '```json\n{"words": "I need a saree, Sol", "mood": "tired"}\n```'
        assert web.post("/api/listen?consent=true", **SOUND).json() == {"text": "I need a saree, Sol", "mood": "tired"}
        Done.said = '{"words": "Hello", "mood": "<b>rich</b>"}'
        assert web.post("/api/listen?consent=true", **SOUND).json() == {"text": "Hello", "mood": None}
        Done.said = "[none]"
        assert web.post("/api/listen?consent=true", **SOUND).status_code == 422


def test_telugu_typed_in_english_letters():
    assert languages.detect("nenu chala tired ga unnanu") == "te"


LOVE = {"te": "నేను నిన్ను ప్రేమిస్తున్నాను", "hi": "मैं तुमसे प्यार करता हूँ", "mr": "मी तुझ्यावर प्रेम करतो", "ta": "நான் உன்னை காதலிக்கிறேன்", "kn": "ನಾನು ನಿನ್ನನ್ನು ಪ್ರೀತಿಸುತ್ತೇನೆ", "ml": "ഞാൻ നിന്നെ സ്നേഹിക്കുന്നു",
        "bn": "আমি তোমাকে ভালোবাসি", "gu": "હું તને પ્રેમ કરું છું", "pa": "ਮੈਂ ਤੈਨੂੰ ਪਿਆਰ ਕਰਦਾ ਹਾਂ", "fr": "je t’aime", "es": "te amo", "de": "ich liebe dich"}
ATE = {"te": "నువ్వు ఏం తిన్నావ్?", "hi": "आपने क्या खाया?", "mr": "तू काय खाल्लंस?", "ta": "நீங்க சாப்பிட்டீங்களா?", "kn": "ನೀವು ಏನು ತಿಂದ್ರಿ?", "ml": "നീ എന്താ കഴിച്ചേ?", "bn": "তুমি কী খেলে?", "gu": "તેં શું ખાધું?",
       "pa": "ਤੁਸੀਂ ਕੀ ਖਾਧਾ?", "fr": "Qu'est-ce que tu as mangé ?", "es": "¿Qué has comido hoy?", "de": "Was hast du heute gegessen?"}


@pytest.mark.parametrize("code", LOVE)
def test_friendly_questions_get_a_friendly_answer_without_gemini(code):
    assert stylist.reply(LOVE[code], {"lang": code}, ITEMS)["text"] == languages.SAY[code]["love"]
    assert stylist.reply(ATE[code], {"lang": code}, ITEMS)["text"] == languages.SAY[code]["ate"]
    assert stylist.reply("Merry Christmas", {"lang": code}, ITEMS)["text"] == languages.SAY[code]["christmas"]
