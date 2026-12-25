"""Train the part of Sol that works out what a message is about.

    python training/train_sol.py <data folder> <app/models/sol.npz>

The data folder holds clinc/data_full.json (CLINC150, CC BY 3.0), bitext/bitext.csv (Bitext customer
support, CDLA-Sharing 1.0) and potion/ (Model2Vec potion-base-8M, MIT). The phrases about fashion and
this shop come from app/intents.py and app/topics.py. Neither dataset is copied into this repository.
"""
import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from safetensors.numpy import load_file
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import mind  # noqa: E402
from app.intents import INTENTS  # noqa: E402
from app.topics import EVERYDAY  # noqa: E402

DATA, OUT = Path(sys.argv[1]), Path(sys.argv[2])
rng = random.Random(3)

CLINC = {
    "who": "are_you_a_bot what_is_your_name", "age": "how_old_are_you", "origin": "where_are_you_from", "maker": "who_made_you who_do_you_work_for", "help": "what_can_i_ask_you",
    "pets": "do_you_have_pets", "hobbies": "what_are_your_hobbies", "life": "meaning_of_life", "fact": "fun_fact", "joke": "tell_joke", "thanks": "thank_you", "bye": "goodbye", "how": "greeting",
    "nickname": "change_ai_name", "myname": "user_name change_user_name", "language": "change_language", "voice": "whisper_mode change_accent change_speed change_volume",
    "translate": "translate", "spelling": "spelling definition", "weather": "weather", "holiday": "next_holiday", "exact": "calculator measurement_conversion time date timezone flip_coin roll_dice",
    "device": "alarm timer reminder reminder_update calendar calendar_update todo_list todo_list_update shopping_list shopping_list_update make_call text find_phone smart_home play_music next_song "
              "update_playlist sync_device reset_settings share_location meeting_schedule schedule_meeting", "music": "what_song",
    "cooking": "recipe cook_time ingredients_list ingredient_substitution food_last calories nutrition_info meal_suggestion",
    "places": "restaurant_reservation restaurant_reviews restaurant_suggestion accept_reservations cancel_reservation confirm_reservation how_busy",
    "travel": "book_flight book_hotel car_rental uber directions distance traffic current_location flight_status lost_luggage carry_on international_visa vaccines plug_type travel_suggestion travel_alert travel_notification",
    "cars": "oil_change_how oil_change_when tire_change tire_pressure jump_start gas gas_type mpg last_maintenance schedule_maintenance",
    "money": "account_blocked apr balance bill_balance bill_due credit_limit credit_limit_change credit_score improve_credit_score damaged_card direct_deposit exchange_rate expiration_date freeze_account income "
             "insurance insurance_change interest_rate international_fees min_payment new_card order_checks pay_bill pin_change redeem_rewards replacement_card_duration report_fraud report_lost_card "
             "rewards_balance rollover_401k routing spending_history taxes transactions transfer w2 card_declined application_status",
    "work": "payday pto_balance pto_request pto_request_status pto_used", "order": "order_status"}
BITEXT = {"returns": "cancel_order get_refund check_refund_policy track_refund check_cancellation_fee", "order": "track_order", "delivery": "delivery_options delivery_period",
          "payment": "check_payment_methods payment_issue", "person": "contact_customer_service contact_human_agent complaint", "account": "create_account delete_account edit_account recover_password "
          "registration_problems switch_account", "buy": "place_order", "change": "change_order", "address": "change_shipping_address set_up_shipping_address", "invoice": "check_invoice get_invoice",
          "newsletter": "newsletter_subscription", "feedback": "review"}
BORROWED = {"money": .5, "travel": .7, "device": .7}  # everyday banking and travel questions matter less in a shop

COLOURS = "red blue green emerald navy black white ivory gold silver pink purple plum burgundy wine teal mint yellow orange coral peach lavender beige grey brown maroon".split()
THINGS = "dress gown saree lehenga blazer coat anarkali outfit skirt bag necklace earrings bangles jacket suit handbag clutch".split()
EVENTS = ["wedding", "my sister's wedding", "a friend's reception", "sangeet", "mehendi", "haldi", "diwali", "a gala", "a cocktail party", "the office", "an interview", "a date", "brunch", "a beach holiday", "eid",
          "christmas", "a birthday party", "my anniversary", "a farewell party", "a formal dinner", "a puja", "an engagement", "graduation", "a concert", "a business meeting", "new year's eve", "winter", "a temple visit"]
SHOP = ["i need a {c} {t}", "show me a {c} {t}", "what should i wear to {e}", "what should i wear for {e}", "outfit for {e}", "i need something for {e}", "{t} for {e}", "do you have a {c} {t}", "{c} {t}", "{t} under {n}",
        "something for {e} below {n}", "suggest a {t} for {e}", "i am invited to {e}, help me choose", "looking for a {t} in {c}", "{e} outfit ideas", "can you find me a {t}", "i want to buy a {c} {t}", "anything in {c}",
        "not {c} please", "don't show me {c}", "show me something elegant for {e}", "{c} {t} for {e} within {n}", "my budget is {n}", "show me more", "something cheaper", "other options", "a {t} please",
        "show me {t}s", "i have {e} coming up", "{e} is next week, what do i wear", "any {t} for {e}", "everything except {c}"]
PAIR = ["what goes with {c}", "does {c} go with {d}", "which colours match {c}", "what matches a {c} {t}", "can i wear {c} with {d}", "what colour jewellery with a {c} {t}", "is {c} and {d} a good combination",
        "what can i pair with a {c} {t}", "colours that go with {c}", "which bag suits a {c} {t}", "how do i style a {c} {t}", "best colour combination for {c}"]
SKIN = ["does {c} suit me", "will {c} look good on me", "is {c} good for {s} skin", "what colours suit {s} skin", "best colours for {s} skin", "i have {s} skin what should i wear", "can i wear {c} with my skin tone",
        "would {c} work on me", "which shades suit a {s} complexion", "am i a {z}", "do {z} colours suit me"]
MEAN = ["what is {g}", "what does {g} mean", "explain {g}", "tell me about {g}", "who is {p}", "who was {p}", "difference between {g} and {h}", "what is a {g}", "how do i know if it is real {g}", "define {g}"]
TERMS = ["zari", "chiffon", "georgette", "velvet", "a banarasi saree", "chikankari", "cocktail attire", "smart casual", "haute couture", "an a-line dress", "a mermaid gown", "organza", "polki", "meenakari", "a halter neck",
         "bandhani", "brocade", "tulle", "crepe", "a potli", "an anarkali", "bias cut", "silk", "linen", "cotton", "a boat neck", "fast fashion", "white tie"]
# Questions about the wider world, so that "how tall is..." is never mistaken for a sizing or a travel question.
WORLD = ["what is the capital of {k}", "who invented the {o}", "when was {f} born", "how old is {f}", "who is {f}", "how tall is {f}", "why is the {n} so big", "how does a {o} work", "what is the population of {k}",
         "who won the {w}", "when did the {w} start", "what language do they speak in {k}", "how many people live in {k}", "what is {s}", "explain {s} to me", "who discovered {s}", "why do {a} {v}", "how long do {a} live",
         "what do {a} eat", "how fast can {a} run", "is {k} bigger than {l}", "what is the tallest building in {k}", "how far away is the {n}", "what year was {o} invented", "who wrote {b}", "what is the plot of {b}",
         "who directed {b}", "how is {m} made", "what is {m} made of", "where does {m} come from", "what is the largest {x} in the world", "how deep is the ocean", "what causes {q}", "how do {q} happen", "who is the president of {k}",
         "who is the ceo of {c}", "when was {c} founded", "where is {k} on the map", "what is the national animal of {k}", "how many {x}s are there in {k}", "are {a} dangerous", "what is the history of {k}", "do aliens exist",
         "how much does a {o} cost", "why do people {v}", "what happens when you {v}", "how do i {v} better", "is it bad to {v}", "how many bones are in the body", "what does {f} do for a living", "what is the richest country"]
FILL = {"k": "india japan france brazil egypt canada germany kenya russia australia nepal texas".split(), "l": "spain china mexico italy".split(), "o": "telephone aeroplane fridge microwave radio battery telescope computer camera clock".split(),
        "f": ["albert einstein", "elon musk", "sachin tendulkar", "taylor swift", "narendra modi", "isaac newton", "virat kohli", "shah rukh khan", "obama", "gandhi"], "n": ["sun", "moon", "sky", "ocean", "universe"],
        "w": ["world cup", "election", "olympics", "second world war", "nobel prize", "super bowl"], "s": ["gravity", "photosynthesis", "inflation", "black holes", "evolution", "electricity", "democracy", "blockchain", "dna"],
        "a": "cats dogs elephants whales bees tigers birds snakes sharks".split(), "v": "sleep yawn sneeze purr swim fly dream snore study run".split(), "b": ["harry potter", "hamlet", "titanic", "the godfather", "sholay", "the bible"],
        "m": "glass paper cheese rubber steel plastic honey chocolate".split(), "x": "lake river desert island volcano mountain city airport".split(), "q": "earthquakes rainbows thunderstorms hiccups tides eclipses".split(), "c": "google apple tata amazon tesla infosys".split()}
PEOPLE = ["christian dior", "sabyasachi", "yves saint laurent", "manish malhotra", "audrey hepburn", "ritu kumar", "versace", "ralph lauren"]


def fill(line):
    c, d = rng.sample(COLOURS, 2)
    g, h = rng.sample(TERMS, 2)
    return line.format(c=c, d=d, t=rng.choice(THINGS), e=rng.choice(EVENTS), n=rng.choice(["30000", "50k", "60,000", "1 lakh", "25000 rupees"]), g=g, h=h, p=rng.choice(PEOPLE),
                       s=rng.choice(["brown", "dusky", "fair", "dark", "wheatish", "olive", "medium", "pale"]), z=rng.choice(["warm autumn", "cool summer", "bright winter", "spring", "warm", "cool"]))


def typo(line):
    if len(line) < 6:
        return line
    i = rng.randrange(1, len(line) - 2)
    return rng.choice([line[:i] + line[i + 1:], line[:i] + line[i + 1] + line[i] + line[i + 2:], line[:i] + line[i] + line[i:]])


def gather(split="train"):
    """(message, subject, weight). Hand-written phrases about this shop count for more than borrowed ones."""
    rows = []
    clinc = json.load(open(DATA / "clinc" / "data_full.json", encoding="utf-8"))
    by = {name: subject for subject, names in CLINC.items() for name in names.split()}
    rows += [(t, by[i], BORROWED.get(by[i], 1.0)) for t, i in clinc[split] if i in by]
    rows += [(t, "knowledge", 1.0) for t, _ in clinc["oos_train" if split == "train" else "oos_test"]]
    by = {name: subject for subject, names in BITEXT.items() for name in names.split()}
    found = defaultdict(set)
    for r in csv.DictReader(open(DATA / "bitext" / "bitext.csv", encoding="utf-8")):
        if r["intent"] in by:
            found[r["intent"]].add(re.sub(r"\{\{.*?\}\}", lambda _: str(rng.randint(1000, 99999)), r["instruction"]))
    for name, lines in found.items():
        lines = sorted(lines)
        random.Random(1).shuffle(lines)
        rows += [(t, by[name], 1.0) for t in (lines[:220] if split == "train" else lines[-60:])]
    if split == "train":
        rows += [(t, "knowledge", 1.5) for t, _ in clinc["oos_val"]]
        rows += [(t, "knowledge", .7) for t in sorted({re.sub(r"\{(\w)\}", lambda m: rng.choice(FILL[m[1]]), rng.choice(WORLD)) for _ in range(700)})]
        for source in (INTENTS, EVERYDAY):
            for name, (_, phrases) in source.items():
                for p in phrases:
                    rows += [(p, name, 5.0), (typo(p), name, 1.5), (rng.choice(["please ", "hi, ", "so ", "hey sol ", "umm "]) + p, name, 1.5)]
        for subject, lines, count in (("shop", SHOP, 900), ("pair", PAIR, 300), ("season", SKIN, 260), ("meaning", MEAN, 300)):
            made = {fill(rng.choice(lines)) for _ in range(count)}
            rows += [(t, subject, 1.0) for t in sorted(made)]
    return rows


def embed(messages, words, vectors):
    tidy = [mind.tidy(m) for m in messages]
    return np.stack([mind.meaning(t, words, vectors) for t in tidy]), np.stack([mind.letters(t) for t in tidy])


if __name__ == "__main__":
    vocab = json.load(open(DATA / "potion" / "tokenizer.json", encoding="utf-8"))["model"]["vocab"]
    full = next(iter(load_file(DATA / "potion" / "model.safetensors").values())).astype(np.float32)
    keep = [w for w in sorted(vocab, key=vocab.get) if re.fullmatch(r"(##)?[a-z]+|(##)?\d+|[!-~]", w)]
    words, vectors = {w: i for i, w in enumerate(keep)}, full[[vocab[w] for w in keep]]
    top = np.abs(vectors).max(1, keepdims=True)
    rounded = np.round(vectors / top * 127).astype(np.int8)  # one byte a number, then half floats for the row sizes
    small = (rounded * (top / 127)).astype(np.float16)

    rows = gather()
    names = sorted({s for _, s, _ in rows})
    size = Counter()
    for _, s, w in rows:
        size[s] += w
    weight = np.array([w * (120 / size[s]) ** .5 * (2 if s == "knowledge" else 1) for _, s, w in rows])
    y = np.array([names.index(s) for _, s, _ in rows])
    A, B = embed([t for t, _, _ in rows], words, small)
    blend = .8
    net = LogisticRegression(C=12, max_iter=400).fit(np.hstack([A, B * blend]), y, sample_weight=weight)

    checks = [r for r in gather("test") if r[1] in names]
    a, b = embed([t for t, _, _ in checks], words, small)
    sure = net.predict_proba(np.hstack([a, b * blend]))
    right = np.array([names[i] == s for i, (_, s, _) in zip(sure.argmax(1), checks)])
    known = np.array([s != "knowledge" for _, s, _ in checks])
    print(f"{len(rows)} messages to learn from, {len(names)} subjects")
    print(f"unseen messages written by real people (CLINC150) and Bitext: {right[known].mean():.1%} of {known.sum()}; off-topic questions recognised: {right[~known].mean():.1%} of {(~known).sum()}")
    # When Sol isn't sure, he should say so. How sure is sure enough?
    top = sure.max(1)
    for t in (.3, .4, .5, .6, .7):
        print(f"  sure above {t}: answers {((top >= t) & known & right).sum() / known.sum():.1%} of known subjects rightly, {((top >= t) & known & ~right).sum() / known.sum():.1%} wrongly; "
              f"handles {(((top < t) | right) & ~known).sum() / (~known).sum():.1%} of off-topic questions honestly")
    for s in names:
        at = np.array([c[1] == s for c in checks])
        if at.any() and right[at].mean() < .9:
            print("  weaker:", s, f"{right[at].mean():.0%}", Counter(names[i] for i in sure.argmax(1)[at & ~right]).most_common(3))

    w1, w2 = net.coef_[:, :A.shape[1]].T, net.coef_[:, A.shape[1]:].T
    s1, s2 = np.abs(w1).max() / 127, np.abs(w2).max() / 127
    OUT.parent.mkdir(exist_ok=True)
    np.savez_compressed(OUT, names=names, words="\n".join(keep), vectors=small, w1=np.round(w1 / s1).astype(np.int8), w2=np.round(w2 / s2).astype(np.int8), b=net.intercept_.astype(np.float32),
                        s1=s1, s2=s2, blend=blend)
    print(f"saved {OUT.stat().st_size / 1e6:.1f} MB")
