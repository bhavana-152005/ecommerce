"""Turns a colour season into a full personal guide: named colours, neutrals,
evening shades, make-up, jewellery, fabrics, prints, outfits and swaps.

The season chooses the lists. The person's own skin colour then decides what is
said about each shade, by measuring how far apart the two are in CIELAB.
"""
import math

import cv2
import numpy as np

from .skin import story

NAMES = {
    "Black": "#141216", "Charcoal": "#3A3A42", "Slate": "#5B6275", "Dove grey": "#93A3B8", "Silver mist": "#C9CDD6",
    "Icy blue": "#B8C4E0", "Pure white": "#FFFFFF", "Soft white": "#ECE9EF", "Ivory": "#F8E6C4", "Cream": "#EFE2CC",
    "Champagne": "#E9D3A8", "Sand": "#D9C08C", "Camel": "#B98B6B", "Honey": "#C9A36A", "Taupe": "#8E7F78",
    "Mocha": "#8A6D5D", "Chocolate": "#5B2A1A", "Espresso": "#2A1C1A", "Peach": "#F9C6B8", "Apricot": "#F4A88A",
    "Salmon": "#F28C6B", "Coral": "#FF7F51", "Tangerine": "#E8743B", "Burnt orange": "#D9782D", "Rust": "#B5521F",
    "Terracotta": "#A56F5A", "Brick": "#A63D2F", "Cinnamon": "#8C3B24", "Butter": "#F5E08A", "Lemon": "#FFE14D",
    "Sunflower": "#F7B801", "Marigold": "#F2B632", "Mustard": "#C8902E", "Antique gold": "#C28A2B", "Bronze": "#8A5A1E",
    "Pistachio": "#B7DDB0", "Fresh green": "#9CCB9A", "Leaf green": "#6FA84F", "Lime": "#8BC53F", "Olive": "#6B7A34",
    "Moss": "#7C8A5C", "Sage": "#A3A37A", "Eucalyptus": "#7F9A8C", "Forest": "#3E4A24", "Bottle green": "#2F5D3A",
    "Emerald": "#0B6B4F", "Jade": "#00A676", "Mint": "#A7D0C8", "Seafoam": "#96B0AE", "Aqua": "#7CC4C4",
    "Turquoise": "#35C2C9", "Teal": "#00796B", "Deep teal": "#0F3D3E", "Lagoon": "#4F8A8B", "Sky blue": "#8FD0E0",
    "Powder blue": "#B9CDE8", "Cornflower": "#8FA6C6", "Denim": "#54749E", "Periwinkle": "#6D83B5", "Azure": "#1E88C7",
    "Electric blue": "#00A3E0", "Cobalt": "#1447C4", "Royal blue": "#22409A", "Sapphire": "#0E4DA4", "Navy": "#1B2A5B",
    "Indigo": "#2D2F8F", "Lavender": "#C5B8DE", "Wisteria": "#A89BB0", "Violet": "#5B3CC4", "Amethyst": "#7A1FA2",
    "Royal purple": "#5B2A86", "Aubergine": "#3E2557", "Plum": "#4A1746", "Mauve": "#8C77AC", "Heather": "#C7A6C4",
    "Dusty mauve": "#8D7B94", "Blush": "#F0D3DB", "Rose pink": "#E3B7C8", "Dusty rose": "#B08A95", "Raspberry": "#A24D6E",
    "Orchid": "#B5547C", "Hot pink": "#FF2E88", "Watermelon": "#FF5C8A", "Magenta": "#C2185B", "Fuchsia": "#A3195B",
    "Cherry": "#D1124F", "Scarlet": "#E63946", "Crimson": "#B3003B", "Ruby": "#7B1034", "Oxblood": "#6E1F23",
}

# neutrals, evening shades, lips, cheeks, eyes, gems, fabrics, prints
GUIDE = {
    "Light Spring": (["#EFE2CC", "#D9C08C", "#B98B6B", "#93A3B8", "#8A6D5D"], ["#F4A88A", "#7CC4C4", "#E9D3A8", "#FF5C8A"],
                     ["#F28C6B", "#E3879A", "#FF7F6E"], ["#F9B8A4", "#F4A88A"], ["#C9A36A", "#B98B6B", "#9CCB9A"],
                     "citrine, peach moonstone and creamy pearls", "chiffon, organza, light silk and fine cotton", "small florals and soft, watery prints"),
    "Warm Spring": (["#F8E6C4", "#D9C08C", "#B98B6B", "#8A5A1E", "#54749E"], ["#E8743B", "#2FA39A", "#C28A2B", "#B5482A"],
                    ["#E8743B", "#D9574A", "#C8604A"], ["#F28C6B", "#E8956B"], ["#C28A2B", "#6B7A34", "#8A5A1E"],
                    "citrine, turquoise and coral", "raw silk, georgette, linen and crisp cotton", "sunny florals, bandhani and paisley"),
    "Bright Spring": (["#FFF3DC", "#D9C08C", "#3A3A42", "#1B2A5B", "#B98B6B"], ["#E63946", "#00A676", "#5B3CC4", "#F7B801"],
                      ["#E63946", "#FF5C5C", "#E8457A"], ["#FF7F6E", "#FF8FA0"], ["#C28A2B", "#00796B", "#5B2A1A"],
                      "emerald, turquoise and bright gold", "satin, taffeta and anything with a crisp shine", "bold, clean prints with clear edges"),
    "Light Summer": (["#F1EEF2", "#C9CDD6", "#93A3B8", "#A89BB0", "#54749E"], ["#C5B8DE", "#8FA6C6", "#E3B7C8", "#A7D0C8"],
                     ["#D98CA0", "#C97F95", "#E3A0AE"], ["#EDB5C2", "#E3B7C8"], ["#A89BB0", "#93A3B8", "#C9B5B0"],
                     "rose quartz, aquamarine and white pearls", "chiffon, tulle, fine lace and soft silk", "watercolour florals and delicate lace"),
    "Cool Summer": (["#ECE9EF", "#C9CDD6", "#5B6275", "#54749E", "#8E7F78"], ["#B5547C", "#6D83B5", "#3F6F73", "#8C77AC"],
                    ["#B5547C", "#C0607F", "#A24D6E"], ["#D98CA8", "#C97F95"], ["#8C77AC", "#5B6275", "#A89BB0"],
                    "amethyst, sapphire and silver-grey pearls", "crepe, matte silk, velvet and soft wool", "tonal florals and misty stripes"),
    "Soft Summer": (["#E4DEDC", "#A89F9B", "#5B6275", "#8E7F78", "#6E7F92"], ["#8D7B94", "#7F9A8C", "#B08A95", "#54749E"],
                    ["#B07A85", "#A86A78", "#C08F92"], ["#D0A0A4", "#C4A5A8"], ["#8D7B94", "#8E7F78", "#7D94A1"],
                    "moonstone, labradorite and smoky quartz", "brushed silk, crepe, suede and fine knits", "blurred, low-contrast prints and tonal embroidery"),
    "Soft Autumn": (["#EFE2CC", "#C9A36A", "#8A6D5D", "#7F9080", "#5B4A40"], ["#A56F5A", "#7C8A5C", "#C9A36A", "#8C3B24"],
                    ["#B5705A", "#A8625A", "#C08068"], ["#D4A98A", "#C98F78"], ["#8A6D5D", "#7C8A5C", "#C9A36A"],
                    "tiger's eye, jasper and warm pearls", "suede, matte silk, linen and soft wool", "ikat, block prints and tonal zari"),
    "Warm Autumn": (["#F0DFBF", "#B98B6B", "#5B2A1A", "#4F5D2A", "#8A5A1E"], ["#B5521F", "#2F6F62", "#C8902E", "#8C3B24"],
                    ["#A63D2F", "#B5521F", "#9C4A3C"], ["#C9785A", "#B8694E"], ["#8A5A1E", "#6B7A34", "#5B2A1A"],
                    "amber, garnet and carnelian", "raw silk, velvet, brocade and suede", "paisley, kalamkari and rich brocade"),
    "Deep Autumn": (["#E9D3A8", "#1E1716", "#5B2A1A", "#3E4A24", "#8A5A1E"], ["#6E1F23", "#1F4E4A", "#C28A2B", "#A3431F"],
                    ["#8C2F2A", "#6E1F23", "#A3431F"], ["#A8553E", "#93402F"], ["#8A5A1E", "#2A1C1A", "#3E4A24"],
                    "garnet, amber and smoky topaz", "velvet, brocade, heavy silk and leather", "zardozi, animal print and dark florals"),
    "Deep Winter": (["#F4F4F6", "#141216", "#3A3A42", "#1B2A5B", "#4A1746"], ["#7B1034", "#0B6B4F", "#3E2557", "#2D2F8F"],
                    ["#7B1034", "#A3123F", "#5E1238"], ["#A83E5B", "#8F2F50"], ["#3A3A42", "#4A1746", "#1B2A5B"],
                    "ruby, emerald and black onyx", "velvet, satin, heavy crepe and sequins", "bold black-and-white and jewel-toned zardozi"),
    "Cool Winter": (["#EEF1F7", "#16161A", "#3A3A42", "#1B2A5B", "#93A3B8"], ["#22409A", "#A3195B", "#00796B", "#5B2A86"],
                    ["#B3174F", "#A3195B", "#C2185B"], ["#D0587F", "#B8486F"], ["#3A3A42", "#5B2A86", "#93A3B8"],
                    "sapphire, diamond and bright white pearls", "satin, crisp silk and smooth crepe", "graphic prints and silver thread work"),
    "Bright Winter": (["#FFFFFF", "#121214", "#3A3A42", "#1B2A5B", "#C9CDD6"], ["#D1124F", "#1447C4", "#7A1FA2", "#0B6B4F"],
                      ["#D1124F", "#E0246E", "#B3003B"], ["#EE6A92", "#E0587F"], ["#121214", "#1447C4", "#7A1FA2"],
                      "diamond, ruby and bright sapphire", "satin, sequins, patent and lacquered silk", "high-contrast graphics and mirror work"),
}


def lab_of(value: str) -> np.ndarray:
    pixel = np.float32([[[int(value[i:i + 2], 16) / 255 for i in (5, 3, 1)]]])
    return cv2.cvtColor(pixel, cv2.COLOR_BGR2LAB)[0, 0]


_NAME_LABS = {name: lab_of(value) for name, value in NAMES.items()}


def named(colours: list[str]) -> list[dict]:
    """Give each colour its closest name, never using a name twice in one list."""
    used, out = set(), []
    for value in colours:
        point = lab_of(value)
        name = min((n for n in NAMES if n not in used), key=lambda n: math.dist(point, _NAME_LABS[n]))
        used.add(name)
        out.append({"hex": value, "name": name})
    return out


# The season that sits across the wheel: its colours ask the most of this one.
OPPOSITE = {"Light Spring": "Deep Winter", "Warm Spring": "Cool Summer", "Bright Spring": "Soft Summer", "Light Summer": "Deep Autumn",
            "Cool Summer": "Warm Spring", "Soft Summer": "Bright Spring", "Soft Autumn": "Bright Winter", "Warm Autumn": "Cool Winter",
            "Deep Autumn": "Light Summer", "Deep Winter": "Light Spring", "Cool Winter": "Warm Autumn", "Bright Winter": "Soft Autumn"}


def _nature(value: str) -> dict:
    """Temperature, lightness and strength of a colour, measured in CIELAB."""
    L, a, b = (float(v) for v in lab_of(value))
    chroma, hue = math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360
    if chroma < 7:
        warmth = "plain"
    else:
        warmth = "warm" if 35 <= hue <= 118 else "cool" if 150 <= hue <= 355 else "balanced"
    return {"L": L, "chroma": chroma, "warmth": warmth}


def _why_good(value: str, skin: np.ndarray, person: dict, turn: int) -> tuple[str, str]:
    """(effect, explanation) for a colour from the person's own palette."""
    c, under = _nature(value), person["undertone"]
    lift, apart = c["L"] - float(skin[0]), math.dist(lab_of(value), skin)
    effect = "Tonal" if apart < 24 else "Striking" if abs(lift) > 42 else "Vivid" if c["chroma"] > 45 else "Easy"
    if c["warmth"] == "plain":
        base = ("It has almost no undertone of its own, so your skin supplies all the warmth and colour.",
                "With no tint of its own, it stays out of the way and lets your colouring speak.")
    elif c["warmth"] == "balanced":
        base = ("It sits right on the line between warm and cool, so it brings colour to your face without tinting your skin.",
                "It is balanced between warm and cool, so your own undertone stays true beside it.")
    elif under == "Neutral":
        base = ("Your undertone is balanced, so it can take this colour without turning yellow or grey.",
                "Because your undertone sits near the middle, this base looks natural on you.")
    elif under.lower() == c["warmth"]:
        base = (("Its golden base repeats the gold in your skin, so the two look like they belong together.",
                 "It shares your golden undertone, which makes your skin look even and lit from within.") if under == "Warm" else
                ("Its blue base repeats the coolness in your skin, so your complexion looks clear and even.",
                 "It shares your cool undertone, so any redness settles and your skin looks fresh."))
    else:
        base = (("It is cooler than you are, and that contrast makes the gold in your skin look richer.",
                 "Beside this cooler shade your warmth stands out, as gold does on blue velvet.") if under == "Warm" else
                ("It is warmer than you are, so it adds a little life without fighting your coolness.",
                 "A touch of warmth here keeps your cool colouring from looking stark."))
    depth = {
        "Tonal": "It is very close to your skin, so it reads as soft and bare. Add jewellery or a contrasting layer so it doesn't disappear.",
        "Striking": ("It is much lighter than your skin, so it throws light up onto your face and brightens your eyes."
                     if lift > 0 else "It is much deeper than your skin, so it frames your face and sharpens your features."),
        "Vivid": ("The colour is strong but close to your own depth, so it brings freshness without overpowering you.",
                  "It is saturated enough to wake up your face, and near enough to your depth to stay wearable.",
                  "This much colour near your face puts life into your cheeks and lips.")[turn % 3],
        "Easy": ("It is a gentle step from your skin tone, so people see you first and the colour second.",
                 "Its depth is close to yours, so it blends in calmly and is easy to wear all day.")[turn % 2]}[effect]
    if person["contrast"] == "High" and effect == "Striking":
        depth += " Your brows and skin already have a strong step between them, and this repeats it."
    elif person["contrast"] == "Soft" and effect in ("Easy", "Tonal"):
        depth += " That suits the soft step between your brows and skin."
    return effect, f"{base[turn % 2]} {depth}"


def _why_hard(value: str, skin: np.ndarray, person: dict, near: str, turn: int) -> tuple[str, str]:
    """(what goes wrong, explanation) for a colour that works against the person."""
    c, under = _nature(value), person["undertone"]
    lift, reasons = c["L"] - float(skin[0]), []
    if under == "Warm" and c["warmth"] == "cool":
        reasons.append(("Too icy", ("Its blue base pulls the other way from the gold in your skin, so the two compete and your glow goes quiet.",
                                    "Something this cool asks your golden skin to do all the work. A warmer version lets it glow by itself.",
                                    "There is no warmth in it to answer yours, so people see the garment first and you second.")[turn % 3]))
    if under == "Cool" and c["warmth"] == "warm":
        reasons.append(("Too golden", ("Its golden base reflects yellow onto cool skin and hides your natural freshness.",
                                       "Beside this much yellow, the pink in your skin looks stronger than it is.",
                                       "Its earthy warmth has nothing to echo in your colouring, so it stands apart from you.")[turn % 3]))
    if lift < -38 and person["contrast"] != "High":
        reasons.append(("Too heavy", "It is far darker than your features and gives back very little light, so the eye goes to the clothes before your face."))
    if lift > 28 and c["chroma"] < 30 and skin[0] < 62:
        reasons.append(("Too chalky", "It is pale and powdery against your depth, so it looks separate from you instead of lighting you up."))
    if abs(lift) < 14 and c["chroma"] < 30:
        reasons.append(("Too flat", "It sits near your skin's own depth without adding colour, so your features have less to play against."))
    if c["chroma"] > 58 and person["clarity"] < 0.45:
        reasons.append(("Too loud", "Your colouring is softer than this, so the shade arrives before you do."))
    if c["chroma"] < 22 and person["clarity"] > 0.6:
        reasons.append(("Too dusty", "Your colouring is clear, and a greyed shade like this turns the brightness down."))
    if not reasons:
        reasons.append(("Off balance", "It belongs to the opposite end of the colour wheel from your palette, so it competes with your colouring instead of supporting it."))
    fix = f"If you love it, wear it as a skirt, shoes or a bag, and keep {near.lower()} near your face."
    return reasons[0][0], " ".join([r[1] for r in reasons[:2]] + [fix])


def _and(words: list[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _reading(skin: np.ndarray, person: dict, season: str, metal: str, places: list[float] | None = None) -> list[dict]:
    """What an analyst would say about each measurement."""
    under, contrast, depth, clarity = person["undertone"], person["contrast"], person["depth"], person["clarity"]
    ground = {
        "Warm": "Under the surface, your skin leans golden. Colours with yellow, orange or red-brown in them echo that, so your skin looks smooth and glowing. "
                "Icy colours do the opposite: they compete with that gold.",
        "Cool": "Under the surface, your skin leans pink or blue. Colours with a blue base echo that, so your skin looks clear and rested. "
                "Very orange or mustard colours reflect yellow upwards and cover that freshness.",
        "Neutral": "Your skin sits close to the middle, neither clearly golden nor clearly pink. That is lucky: you can borrow from both sides. "
                   "What matters more for you is how deep and how bright a colour is.",
    }[under]
    level = {
        "Fair": "Your skin is very light, so colour shows up quickly on you. Pale and medium shades keep your features in charge.",
        "Light": "Your skin is light, so fresh, light-to-medium shades sit easily, and one deep shade adds definition.",
        "Medium": "Your skin is in the middle of the scale, which gives you the widest choice. Very pale, powdery shades are the ones to watch.",
        "Tan": "Your skin has real depth. Rich colours look luxurious on you, while washed-out pastels can look chalky.",
        "Deep": "Your skin is deep, so it can carry rich, saturated colour that would overwhelm others. Clean lights look brilliant beside it.",
        "Rich": "Your skin is wonderfully deep. Jewel tones, metallics and crisp lights glow against it, while mid-tone browns and greys can disappear.",
    }[depth]
    step = {
        "High": "There is a strong step from your brows to your skin. Outfits with a clear light and dark, such as ivory with a jewel tone, repeat that and look intentional.",
        "Medium": "There is a moderate step from your brows to your skin. Pair a light or mid shade with one deeper piece. All-over black or all-over pale is harder.",
        "Soft": "There is only a gentle step from your brows to your skin. Tone-on-tone outfits flatter you, and harsh black-and-white can take over.",
    }[contrast]
    bright = ("Your skin colour is clear and strong, so clean, saturated shades look alive on you. Dusty ones can look flat." if clarity > .6 else
              "Your skin colour is balanced: neither very bright nor very muted. Clean shades and softened ones can both work, as long as the depth is right." if clarity > .35 else
              "Your skin colour is soft and muted, so slightly greyed or earthy shades blend beautifully. Neon and very bright shades arrive before you do.")
    deeper = ("Your skin has two layers of colour. The surface changes: it tans, flushes, breaks out and marks. The undertone beneath it hardly changes in your whole life, "
              "which is why it decides your best colours, whatever your skin is doing this week.")
    if places:
        count = {n: sum(w > .5 if n == "golden" else w < -.5 if n == "rosy or blue" else abs(w) <= .5 for w in places) for n in ("golden", "balanced", "rosy or blue")}
        said = [f"{v} looked {n}" for n, v in count.items() if v]
        deeper += (f" We measured {len(places)} places on your face: {_and(said)}." +
                   (" They agree, so this is a steady reading." if len(said) == 1 else " A mix like this is normal, because sun, blush and circulation colour the surface. We use the middle of them all."))
    deeper += (" To check at home, hold gold and then silver beside your bare face in daylight. "
               + {"Warm": "Gold should melt into your skin, and silver should sit on top of it.", "Cool": "Silver should melt into your skin, and gold should sit on top of it.",
                  "Neutral": "If both look at home, that confirms you are close to neutral."}[under])
    return [{"name": "Undertone", "value": under, "text": ground}, {"name": "Why undertone matters", "value": "", "text": deeper}, {"name": "Depth", "value": depth, "text": level},
            {"name": "Contrast", "value": contrast, "text": step},
            {"name": "Clarity", "value": "Clear" if clarity > .6 else "Balanced" if clarity > .35 else "Soft", "text": bright},
            {"name": "Together", "value": season, "text": f"Put these together and {season} is the closest of the twelve seasons. {metal} jewellery follows the same logic: it repeats your undertone near your face."}]


def build(season: str, palette: list[str], care: list[str], metal: str, skin_hex: str,
          person: dict | None = None, places: list[float] | None = None, under=None) -> dict:
    neutrals, evening, lips, cheeks, eyes, gems, fabrics, prints = GUIDE[season]
    skin = lab_of(skin_hex)
    person = person or {"undertone": "Neutral", "contrast": "Medium", "depth": "Medium", "clarity": 0.5}
    best = [{**c, "effect": e, "why": w} for i, c in enumerate(named(palette)) for e, w in [_why_good(c["hex"], skin, person, i)]]
    order = {"Striking": 0, "Vivid": 1, "Easy": 2, "Tonal": 3}
    best.sort(key=lambda c: order[c["effect"]])
    calm, night = named(neutrals), named(evening)
    names = [c["name"] for c in best]

    def other(choices, *taken):  # an outfit never names the same colour twice
        return next((c for c in choices if c["name"] not in {t["name"] for t in taken}), choices[0])
    small, accent = other(best[::-1], calm[0], calm[2]), other(best[1:], calm[3], calm[0])
    festive = other(best, *calm)  # a real colour, never a white or beige
    detail, second = other([night[2], *night, *best], festive, calm[0]), other([night[1], *night, *best], night[0])
    looks = [
        ("Everyday", [calm[0], calm[2], small], f"{calm[0]['name']} near your face, {calm[2]['name'].lower()} below, and a little {small['name'].lower()}."),
        ("Work", [calm[3], calm[0], accent], f"{calm[3]['name']} tailoring over {calm[0]['name'].lower()}, with {accent['name'].lower()} as the accent."),
        ("Festive and weddings", [festive, detail, calm[0]], f"{festive['name']} silk with {detail['name'].lower()} details and {metal.lower()} jewellery."),
        ("Evening", [night[0], second, calm[1]], f"{night[0]['name']} or {second['name'].lower()} from head to toe. Let the colour do the talking."),
    ]
    # Colours to be careful with: the season's own two, then the opposite season's
    # shades that are furthest from anything in this palette.
    labs = [lab_of(c) for c in palette + neutrals]
    from .colour import SEASONS
    far = sorted(SEASONS[OPPOSITE[season]][1], key=lambda c: -min(math.dist(lab_of(c), x) for x in labs))
    hard_list = list(care)
    for apart in (24, 12, 0):  # a varied set, not six versions of one shade
        for c in far:
            if len(hard_list) < 6 and c not in hard_list and min(math.dist(lab_of(c), lab_of(h)) for h in hard_list) > apart:
                hard_list.append(c)
    hard = []
    for turn, c in enumerate(named(hard_list)):
        near = min(best, key=lambda x: math.dist(lab_of(x["hex"]), lab_of(c["hex"])))
        effect, why = _why_hard(c["hex"], skin, person, near["name"], turn)
        hard.append({**c, "effect": effect, "why": why, "instead": {"hex": near["hex"], "name": near["name"]}})
    # The palette shade nearest in feel to each of the first two.
    swaps = []
    for avoid, value in zip(named(care), care):
        free = [c for c in best if c["name"] not in {s["use"]["name"] for s in swaps}]
        use = min(free, key=lambda c: math.dist(lab_of(c["hex"]), lab_of(value)))
        swaps.append({"avoid": avoid, "use": {"hex": use["hex"], "name": use["name"]}})
    return {"best": best, "neutrals": calm, "evening": night, "stars": names[:3], "gems": gems, "fabrics": fabrics,
            "prints": prints, "makeup": {"Lips": named(lips), "Cheeks": named(cheeks), "Eyes": named(eyes)},
            "looks": [{"name": n, "colours": [{"hex": c["hex"], "name": c["name"]} for c in cs], "text": t} for n, cs, t in looks],
            "swaps": swaps, "hard": hard, "reading": _reading(skin, person, season, metal, places), "skin": story(skin, best, calm, under, named(lips + cheeks + eyes))}
