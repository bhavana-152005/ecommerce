"""Colour advice for the skin people really have: under-eyes, pigmentation, marks, rosiness, freckles, vitiligo.

Nothing here is a diagnosis, and nothing here is a flaw. Only the under-eye tone is read from the photo, always
against the person's own cheek. Spots and marks are NOT read from the photo: in tests, beards, smile lines and
shadows looked the same as pigmentation. People choose for themselves what they would like advice on.
"""
import math

import cv2
import numpy as np

EYES, MOUTH, CHEEKS = ((100, 150), (220, 150)), (160, 280), ((84, 222), (236, 222))


def undereyes(image, points) -> np.ndarray | None:
    """How far the under-eyes are from the cheeks (L, a, b), or None when shadow makes it a guess."""
    move = cv2.getAffineTransform(np.float32(points), np.float32([*EYES, MOUTH]))
    face = cv2.warpAffine(image, move, (320, 400), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    lab = cv2.cvtColor(cv2.GaussianBlur(face, (0, 0), 1.4).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)

    def tone(centre, axes):
        mask = np.zeros(lab.shape[:2], np.uint8)
        cv2.ellipse(mask, centre, axes, 0, 0, 360, 255, -1)
        return np.median(lab[mask > 0], axis=0)
    # each eye against the cheek below it, so light from one side cancels out
    each = [tone((x, y + 29), (20, 6)) - tone(cheek, (30, 34)) for (x, y), cheek in zip(EYES, CHEEKS)]
    if min(e[0] for e in each) < -20 or abs(each[0][0] - each[1][0]) > 9:
        return None
    return np.mean(each, axis=0)


# key: title, tone against the person's own skin (L, a, b)
TOPICS = {
    "undereyes": ("Under-eyes", (-10, 1, -6)),
    "pigmentation": ("Pigmentation and melasma", (-14, 3, 2)),
    "marks": ("Acne and marks", (-6, 11, 1)),
    "rosiness": ("Rosiness", (-3, 10, -1)),
    "freckles": ("Freckles and moles", (-16, 5, 7)),
    "vitiligo": ("Vitiligo", (20, -5, -6)),
}
ABOUT = {
    "undereyes": "The skin under the eyes is thinner than anywhere else on the face, so more of what lies beneath shows through. For many people, and very often on Indian skin, "
                 "it is simply how the face is made. It gives your eyes depth, the way kohl does.",
    "pigmentation": "These are places where your skin made more of its own colour, from sun, hormones, family or time. They sit on the surface. Your undertone underneath is the same everywhere, "
                    "so your season doesn't change.",
    "marks": "Skin is alive, and it keeps a record for a while. Breakouts and the marks they leave are pinker or deeper on the surface only. Your undertone, and your best colours, stay exactly the same.",
    "rosiness": "Your skin shows its warmth easily. That flush is on the surface, so it can make you look cooler in a photo than you really are. Trust the jewellery that flatters you as much as the camera.",
    "freckles": "Freckles and moles are your own pattern, and no one else has it. They usually carry a little gold or brown, which gives you extra colours to dress with.",
    "vitiligo": "Two tones, one undertone. Lighter areas have less pigment, so they pick up reflected colour more strongly than the rest of your skin. That makes you a wonderful canvas for colour.",
}
CELEBRATE = {
    "undereyes": "Frame your eyes on purpose. {a} or {b} close to your face echoes that depth, so your gaze looks deliberate and a little mysterious.",
    "pigmentation": "Dress in your skin's own colours. {a} and {b} pick up those deeper tones, so everything looks like one palette, chosen by you.",
    "marks": "Let your colouring be lively. {a} and {b} carry the same warmth, so your face and your clothes look like they belong together.",
    "rosiness": "Wear the flush as your blush. {a} and {b} repeat it, and it looks like the finishing touch to the outfit.",
    "freckles": "Echo them. {a} and {b} repeat their tone, and small prints, gold dots or scattered embroidery feel like part of you.",
    "vitiligo": "Go for contrast. {a} and {b} make both of your tones look vivid and intentional, like a two-tone silk.",
}
SOFTEN = {
    "undereyes": "Light travels upwards from what you wear. {a} or {b} at the neckline works like a photographer's reflector and fills in the under-eyes. Very dark, matt collars give back less light.",
    "pigmentation": "Choose colours with a gentle step from your skin, such as {a} or {b}. Icy pastels and pure white make a sharper contrast, so deeper areas are noticed first.",
    "marks": "Calm, quiet colours such as {a} or {b} keep the eye moving. Bright green sits opposite pink on the colour wheel, so it makes pink tones look stronger.",
    "rosiness": "Reach for {a} or {b}. Bright green beside the face makes pink look pinker, because the two are opposites.",
    "freckles": "Plain, softly coloured cloth such as {a} or {b} keeps things quiet. Busy small prints join in the conversation.",
    "vitiligo": "Colours between your two tones, such as {a} or {b}, bring them closer together. Brightly coloured collars reflect onto lighter areas, so soft shades are the quietest.",
}


def _lch(lab):
    return float(lab[0]), math.hypot(lab[1], lab[2]), math.degrees(math.atan2(lab[2], lab[1])) % 360


def story(skin, best: list[dict], calm: list[dict], under=None, touches: list[dict] = ()) -> list[dict]:
    """For every topic: what it is, colours that celebrate it and colours that let it rest. They come from the person's
    own guide, its make-up shades (touches), and three quiet neutrals of the same temperature."""
    from .guide import lab_of
    skin = np.array(skin, float)
    warm = sum(lab_of(c["hex"])[2] for c in best) > 0
    basics = [("Champagne", "#E9D3A8"), ("Ivory", "#F8E6C4"), ("Camel", "#B98B6B"), ("Taupe", "#8E7F78")] if warm else [("Silver mist", "#C9CDD6"), ("Dove grey", "#93A3B8"), ("Taupe", "#8E7F78")]

    def pool(*lists):
        return [(c, lab_of(c["hex"])) for c in {c["name"]: c for li in reversed(lists) for c in li}.values()]
    shades, extra = pool(best, calm, [{"name": n, "hex": h} for n, h in basics]), pool(best, calm, touches)
    everything = {c["name"]: c for c, _ in extra + shades}
    seen = under is not None and under[0] < -5.5
    out, used = [], {}
    for key, (title, tone) in TOPICS.items():
        place = skin + (np.array(under, float) if key == "undereyes" and seen else np.array(tone, float))
        again = lambda c, much: much * used.get(c["name"], 0)  # so the six topics don't all name the same two shades
        coloured = [s for s in extra if _lch(s[1])[1] > 14]
        turn = lambda s, low, high: low <= (_lch(s[1])[2] + 180) % 360 - 180 <= high
        if key in ("marks", "rosiness"):  # only shades that really share the flush
            near = [s for s in coloured if turn(s, -35, 45)]
            coloured = near if len(near) > 1 else sorted((s for s in coloured if turn(s, -35, 75)), key=lambda s: _lch(s[1])[2])[:2]
        elif key in ("pigmentation", "freckles"):  # only browns, golds, berries and roses
            coloured = [s for s in coloured if turn(s, -25, 88) and s[1][0] < 76]

        def loudness(shade):
            L, chroma, _ = _lch(shade)
            if key == "vitiligo":
                return -.8 * chroma
            if key == "undereyes":
                return abs(L - 28) + .2 * chroma
            return .7 * math.dist(shade, place)
        loud = [c["name"] for c, _ in sorted(coloured, key=lambda s: loudness(s[1]) + again(s[0], 5))[:2]]

        def quiet(shade):
            L, chroma, hue = _lch(shade)
            if key == "undereyes":
                return abs(L - 86) + .3 * chroma + (60 if L < 72 else 0)
            step = abs(L - (skin[0] + (10 if key == "vitiligo" else 0)))
            if key in ("marks", "rosiness"):  # neither pink nor its opposite, bright green
                step += (40 if 110 < hue < 200 and chroma > 14 else 0) + (45 if (hue < 45 or hue > 325) and chroma > 9 else 0)
            icy = 60 if key == "pigmentation" and (L - skin[0] > 17 or L > 93 or (L > 80 and shade[2] < -3)) else 0
            return step + icy + (.35 if key == "pigmentation" else .6) * chroma
        calmest = [s for s in shades if not (key == "pigmentation" and s[0]["name"] in ("Pure white", "Icy blue", "Icy pink"))]  # the tip itself warns about these
        rest = sorted((s for s in calmest if s[0]["name"] not in loud), key=lambda s: quiet(s[1]) + again(s[0], 4))[:2]
        for n in loud + [c["name"] for c, _ in rest]:
            used[n] = used.get(n, 0) + 1
        pick = lambda names: [{"hex": everything[n]["hex"], "name": n} for n in names]
        first, second = pick(loud), pick([c["name"] for c, _ in rest])
        words = lambda text, two: text.format(a=two[0]["name"], b=two[1]["name"].lower())
        note = ""
        if key == "undereyes" and under is not None:
            cast = "a cool, violet" if under[2] < -4 else "a rosy" if under[1] > 2.5 else "a soft brown"
            note = (f"In this photo they are a little deeper than your cheeks, with {cast} tone. Light from above does the same, so another photo may differ." if seen else
                    "In this photo they are close to the colour of your cheeks.")
        out.append({"key": key, "title": title, "about": ABOUT[key], "note": note,
                    "celebrate": {"text": words(CELEBRATE[key], first), "colours": first},
                    "soften": {"text": words(SOFTEN[key], second), "colours": second}})
    return out
