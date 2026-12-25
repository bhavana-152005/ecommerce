"""Deeper insights made from one person's own measurements: how any colour sits beside
them, how their palette changes under different lights, and nudes mixed from their skin.

These are colour calculations in CIELAB, offered as styling guidance."""
import math

import cv2
import numpy as np

from .guide import _nature, lab_of, named

VERDICTS = ["Best away from your face", "Lovely with a little help", "A happy match", "Made for you"]


def _hex(lab) -> str:
    b, g, r = cv2.cvtColor(np.float32([[lab]]), cv2.COLOR_LAB2BGR)[0, 0] * 255
    return "#%02X%02X%02X" % tuple(int(np.clip(round(float(v)), 0, 255)) for v in (r, g, b))


def _undertone(c: dict, under: str, side: str) -> tuple[int, str]:
    if c["warmth"] == "plain":
        return 2, "It has almost no undertone, so it leaves yours alone."
    if c["warmth"] == "balanced":
        return 2, "It sits between warm and cool, so it agrees with most skin."
    if under == "Neutral":
        return ((2, f"It leans {c['warmth']}, like your season, and your balanced undertone enjoys that.") if side == c["warmth"] else
                (1, f"It leans {c['warmth']}, while your season leans {side}. Your balanced undertone can manage it, with care."))
    if under.lower() == c["warmth"]:
        return 2, f"It leans {c['warmth']}, just as you do."
    return (1 if c["chroma"] < 18 else 0), f"It leans {c['warmth']} and you lean {under.lower()}, so the two pull in different directions."


def _step(c: dict, skin, contrast: str) -> tuple[int, str]:
    lift = c["L"] - float(skin[0])
    way, gap = ("lighter" if lift > 0 else "deeper"), abs(lift)
    if gap < 9 and c["chroma"] < 30:
        return 0, "It is almost the same depth as your skin, so the two can blur together."
    low, high, most = {"High": (26, 100, 100), "Medium": (10, 50, 66), "Soft": (0, 34, 50)}[contrast]
    if low <= gap <= high:
        return 2, f"It is {'much' if gap > 42 else 'clearly' if gap > 22 else 'a little'} {way} than your skin, which suits your {contrast.lower()} natural contrast."
    if gap < low:
        return 1, "It is close to your own depth. Your strong features can carry a bolder step."
    return (1 if gap <= most else 0), f"It is much {way} than your skin, a bigger step than your {contrast.lower()} natural contrast."


def _strength(c: dict, clarity: float) -> tuple[int, str]:
    chroma = c["chroma"]
    if c["warmth"] == "plain":
        return 2, "It is quiet, so your face stays the brightest thing in the picture."
    if clarity > .6:
        return (2, "It is clear and lively, like your colouring.") if chroma >= 30 else (1 if chroma >= 18 else 0, "It is softer than your clear colouring, and can look a little dusty beside it.")
    if clarity > .35:
        return (1, "It is very bright, so it may be noticed before you are.") if chroma > 75 else (2, "Its brightness is a comfortable match for your colouring.")
    return (2, "It is gentle enough to let your face lead.") if chroma <= 45 else (1 if chroma <= 62 else 0, "It is a strong colour beside your softer skin tone, so it may be noticed before you are.")


def check(value: str, skin_hex: str, person: dict, season: str) -> dict:
    """How one colour, from a wardrobe or a shop window, sits beside this person."""
    from .colour import SEASONS
    from .guide import GUIDE, OPPOSITE
    _, palette, care, metal = SEASONS[season]
    c, skin, point = _nature(value), lab_of(skin_hex), lab_of(value)
    away = lambda shades: min(math.dist(point, lab_of(s)) for s in shades)
    parts = {"Undertone": _undertone(c, person["undertone"], "warm" if season.endswith(("Spring", "Autumn")) else "cool"), "Depth": _step(c, skin, person["contrast"]), "Strength": _strength(c, person["clarity"])}
    total, own = sum(p for p, _ in parts.values()), away([*palette, *GUIDE[season][0], *GUIDE[season][1]])
    across = min(away(care), away(SEASONS[OPPOSITE[season]][1]))  # the same shades the result page asks for care with
    if own < 12 and own <= across:
        parts["Palette"] = 2, f"It is very close to a shade already in your {season} palette."
        grade = 3
    elif across < 12:
        parts["Palette"] = 0, f"It belongs to {OPPOSITE[season]}, the season across the wheel from yours."
        grade = 1 if total >= 2 else 0
    else:
        parts["Palette"] = 1, f"It isn't one of your {season} shades, so the three points above decide."
        grade = 3 if total >= 5 and parts["Undertone"][0] == 2 else 2 if total >= 4 else 1 if total >= 2 else 0
    friends = sorted(named(palette), key=lambda s: abs(math.dist(lab_of(s["hex"]), point) - 45))[:3]
    first = friends[0]["name"].lower()
    weak = "Palette" if parts["Palette"][0] == 0 and parts["Undertone"][0] == 2 else min(list(parts)[:3], key=lambda k: parts[k][0])
    if grade == 3:
        how = f"Wear it right up to your face. {metal} jewellery finishes it, and {first} is a beautiful partner."
    elif weak in ("Undertone", "Palette"):
        how = f"Put something of yours between it and your face: a scarf or dupatta in {first}, or {metal.lower()} jewellery at the neck."
    elif weak == "Depth" and c["L"] < skin[0] and parts["Depth"][0] < 2 and abs(c["L"] - skin[0]) > 12:
        how = f"Open the neckline so your skin shows, choose a fabric with shine, or add {first} near your face."
    elif weak == "Depth":
        how = f"Give your features a clear edge: a stronger lip, {metal.lower()} earrings, or a layer in {first}."
    elif c["chroma"] > 45:
        how = f"Let it be the skirt, the bag or the border, and keep {first} near your face."
    else:
        how = f"Choose it in satin or silk, because shine wakes a quiet colour up, and add a little {first}."
    return {**named([value])[0], "verdict": VERDICTS[grade], "grade": grade, "how": how, "friends": friends,
            "in_palette": parts["Palette"][0] == 2, "parts": [{"name": k, "points": p, "text": t} for k, (p, t) in parts.items()]}


# Each light as red, green and blue strengths, after our eyes have partly adjusted to it.
LIGHTS = [("Morning daylight", (1.0, 1.0, 1.0), "Clear, even light shows every colour as it is."),
          ("Office lights", (.95, 1.03, .98), "Cool white lamps add a faint green and flatten the skin a little."),
          ("Golden hour", (1.1, .98, .8), "Low sun pours gold over everything."),
          ("Candles and wedding halls", (1.1, .9, .62), "Warm, dim light feeds reds and golds and quietens blues.")]


def _lit(value: str, light) -> str:
    rgb = np.array([int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]) ** 2.2 * light
    return "#%02X%02X%02X" % tuple(int(round(255 * min(1, float(v)) ** (1 / 2.2))) for v in rgb)


def lights(skin_hex: str, best: list[dict]) -> list[dict]:
    """The palette shade that does most for this person in each light, and the one that fades most."""
    out, used = [], set()
    for name, light, about in LIGHTS:
        skin, scored = lab_of(_lit(skin_hex, light)), []
        for c in best:
            seen = _lit(c["hex"], light)
            before, after = _nature(c["hex"])["chroma"], _nature(seen)["chroma"]
            kept = after / before if before > 12 else 1.0
            scored.append((min(math.dist(lab_of(seen), skin), 70) / 70 + min(kept, 1.4) + min(after, 60) / 120, kept, c, seen))
        fresh = [s for s in scored if s[2]["name"] not in used] or scored
        _, kept, c, seen = max(fresh, key=lambda s: s[0])
        used.add(c["name"])
        text = about + (f" Your {c['name'].lower()} grows richer here." if kept > 1.06 else f" Your {c['name'].lower()} keeps its strength and stands out clearly from your skin.")
        fades = min(scored, key=lambda s: s[1])
        if fades[1] < .85 and fades[2]["name"] != c["name"]:
            text += f" {fades[2]['name']} turns {'much' if fades[1] < .5 else 'a little'} quieter, so enjoy it by day."
        out.append({"name": name, "colour": {"name": c["name"], "hex": c["hex"]}, "seen": seen, "skin": _lit(skin_hex, light), "text": text})
    return out


def nudes(skin_hex: str) -> list[dict]:
    """Shades mixed from the person's own skin, because 'nude' on a label is somebody else's."""
    L, a, b = (float(v) for v in lab_of(skin_hex))
    deep = 1 if L > 45 else .6
    mixes = [("Second skin", (L, a, b), "Slips, blouse linings and invisible straps."),
             ("Heels", (L - 5 * deep, a + 1, b + 1), "Shoes this close to your skin can make your legs look longer."),
             ("Lip nude", (L - 14 * deep, a + 11, b + 1), "A little rosier and deeper than your skin, so your mouth keeps its shape."),
             ("Soft shadow", (L - 24 * deep, a + 3, b), "For eyelids, or a bag that goes with everything.")]
    return [{"name": n, "hex": _hex(np.clip(v, (4, -60, -60), (97, 70, 80))), "text": t} for n, v, t in mixes]


def face_map(marks: list[tuple], book: dict, metal: str) -> dict | None:
    """Each measured place on the face, compared with the person's own average and never with anyone else's."""
    if len(marks) < 3:
        return None
    shades = np.array([value for *_, value in marks])
    own = np.median(shades, axis=0)
    angle = lambda lab: math.degrees(math.atan2(lab[2], lab[1]))
    blush, best = book["makeup"]["Cheeks"][0]["name"].lower(), book["best"]
    wear = {"Forehead": f"Closest to a maang tikka, a parting or a hairband. {metal} belongs here.",
            "Temple": f"Hair falls here, so this is the place for flowers or clips in {best[1]['name'].lower()}.",
            "Cheek": f"Earrings throw their colour here. For blush, look for {blush}.",
            "Lower cheek": f"A neckline or dupatta reflects up to here. Try {best[0]['name'].lower()}."}
    places = []
    for name, x, y, value in marks:
        light, turn = float(value[0] - own[0]), float(angle(value) - angle(own))
        said = []
        if abs(turn) > 2.5:
            said.append("more golden" if turn > 0 else "rosier")
        if abs(light) > 2:
            said.append("lighter" if light > 0 else "deeper")
        why = ("This is your true shade: it matches the middle of your whole face." if not said else
               "Blood sits close to the surface here, which gives a natural flush." if "rosier" in said else
               "Natural pigment and a little sun both add gold." if "more golden" in said else
               "This part of your face catches the light first." if "lighter" in said else
               "It curves away from the light, or has seen a little more sun.")
        twice = sum(m[0] == name for m in marks) > 1
        side = (", left of photo" if x < np.mean([m[1] for m in marks if m[0] == name]) else ", right of photo") if twice else ""
        places.append({"name": name + side, "x": round(x, 4), "y": round(y, 4), "hex": _hex(value),
                       "is": " and ".join(said).capitalize() if said else "Your true shade", "why": why, "wear": wear[name]})
    spread = float(shades[:, 0].max() - shades[:, 0].min())
    golden, rosy = max(marks, key=lambda m: angle(m[3])), min(marks, key=lambda m: angle(m[3]))
    gap = angle(golden[3]) - angle(rosy[3])
    text = (f"Your {golden[0].lower()} is the most golden part of your face, and your {rosy[0].lower()} the rosiest." if gap > 4 and golden[0] != rosy[0] else
            "Your face carries one steady undertone from place to place.")
    text += (" There is very little light and dark between them, so colour near your face looks even." if spread < 5 else
             " There is soft light and shade between them, which gives your face its shape.")
    return {"text": text, "places": places}
