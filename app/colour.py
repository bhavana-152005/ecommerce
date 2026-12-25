"""Personal colour analysis from one face photo.

1. YuNet (a small neural network) finds the face and its eyes, nose and mouth.
2. The face is cut out as an oval and everything behind it is replaced with white,
   so any background gives the same reading.
   Skin is sampled at up to seven places on the cheeks and forehead; shine and
   shadow are dropped, and so is any place that disagrees with the cheeks.
   Hair, clothes, make-up on the lips and the background are never read.
3. The median skin colour is measured in CIELAB:
     depth     = individual typology angle, ITA = atan((L - 50) / b)
     undertone = hue angle, atan2(b, a): a higher angle is more golden
4. Undertone, depth and contrast choose one of twelve colour seasons. The choice is
   repeated for 45 small changes in light to see how firmly it holds.
5. guide.py turns the season and the skin colour into a personal guide.

The undertone cut-offs are styling guidance, not a medical or scientific result.
Lighting changes skin colour in a photo, so each result carries a confidence
and people can mark something white to correct the light.
"""
import math
import threading
from pathlib import Path

import cv2
import numpy as np

from . import facemap, guide, light, mirror, skin as own_skin

MODEL = str(Path(__file__).parent / "models" / "face_detection_yunet_2023mar.onnx")
_detector = cv2.FaceDetectorYN.create(MODEL, "", (320, 320), 0.8, 0.3, 50)
_lock = threading.Lock()  # the detector is not safe to share between threads


class PhotoProblem(ValueError):
    """The photo cannot give a fair result; the message says how to fix it."""


# season: (summary, palette, colours to treat with care, metal)
SEASONS = {
    "Light Spring": ("Fresh, warm and delicate", ["#F6D7B0", "#F4A88A", "#F2C94C", "#9CCB9A", "#7CC4C4", "#F7EBD3", "#F9C6B8", "#B7DDB0", "#F5E08A", "#8FD0E0"], ["#1B1B1F", "#4A1C40"], "Light gold"),
    "Warm Spring": ("Golden, clear and sunny", ["#E8743B", "#F2B632", "#6FA84F", "#2FA39A", "#C8963E", "#F8E6C4", "#F28C6B", "#D9B44A", "#3F8F6B", "#B5482A"], ["#7A7F8C", "#C9A7C7"], "Yellow gold"),
    "Bright Spring": ("Warm, vivid and high contrast", ["#E63946", "#FF7F51", "#F7B801", "#00A676", "#1E88C7", "#FFF3DC", "#FF5C8A", "#35C2C9", "#8BC53F", "#5B3CC4"], ["#A89F91", "#8E7F86"], "Polished gold"),
    "Light Summer": ("Cool, soft and airy", ["#B9CDE8", "#E3B7C8", "#C5B8DE", "#A7D0C8", "#8FA6C6", "#F1EEF2", "#D9BFD3", "#9FB8D9", "#F0D3DB", "#7FB0A8"], ["#D2691E", "#1B1B1F"], "Silver"),
    "Cool Summer": ("Cool, calm and rosy", ["#6D83B5", "#B5547C", "#8C77AC", "#4F8A8B", "#93A3B8", "#ECE9EF", "#A24D6E", "#54749E", "#C7A6C4", "#3F6F73"], ["#E8743B", "#C8963E"], "Silver or platinum"),
    "Soft Summer": ("Cool, muted and gentle", ["#8D7B94", "#7D94A1", "#B08A95", "#7F9A8C", "#5B6275", "#E4DEDC", "#A89BB0", "#96B0AE", "#C4A5A8", "#6E7F92"], ["#FF7F51", "#F7B801"], "Brushed silver"),
    "Soft Autumn": ("Warm, muted and earthy", ["#B98B6B", "#A3A37A", "#C9A36A", "#8A6D5D", "#7F9080", "#EFE2CC", "#D4A98A", "#7C8A5C", "#A56F5A", "#D9C08C"], ["#1E88C7", "#D81B60"], "Antique gold"),
    "Warm Autumn": ("Rich, golden and spiced", ["#B5521F", "#C8902E", "#6B7A34", "#8C3B24", "#2F6F62", "#F0DFBF", "#D9782D", "#A63D2F", "#4F5D2A", "#E0B04A"], ["#B9CDE8", "#D9A5C0"], "Antique gold"),
    "Deep Autumn": ("Warm, dark and opulent", ["#6E1F23", "#8A5A1E", "#3E4A24", "#1F4E4A", "#1E1716", "#E9D3A8", "#A3431F", "#5B2A1A", "#2F5D3A", "#C28A2B"], ["#C5B8DE", "#E3B7C8"], "Antique gold or bronze"),
    "Deep Winter": ("Cool, dark and dramatic", ["#4A1746", "#7B1034", "#0F3D3E", "#1B2A5B", "#141216", "#F4F4F6", "#B3003B", "#0B6B4F", "#3E2557", "#2D2F8F"], ["#C9A36A", "#E8743B"], "Silver or white gold"),
    "Cool Winter": ("Icy, crisp and jewel-toned", ["#22409A", "#A3195B", "#5B2A86", "#00796B", "#16161A", "#EEF1F7", "#C2185B", "#0E4DA4", "#3B1C6E", "#B8C4E0"], ["#B5521F", "#C8902E"], "Silver or platinum"),
    "Bright Winter": ("Cool, vivid and striking", ["#D1124F", "#1447C4", "#7A1FA2", "#009688", "#121214", "#FFFFFF", "#FF2E88", "#00A3E0", "#FFE14D", "#0B6B4F"], ["#A3A37A", "#B98B6B"], "Polished silver"),
}


def lab(bgr: np.ndarray) -> np.ndarray:
    """N BGR pixels (0-255) to N rows of L (0-100), a, b."""
    pixels = np.clip(bgr, 0, 255).astype(np.float32).reshape(-1, 1, 3) / 255
    return cv2.cvtColor(pixels, cv2.COLOR_BGR2LAB).reshape(-1, 3)


def hex_lab(value: str) -> np.ndarray:
    r, g, b = (int(value[i:i + 2], 16) for i in (1, 3, 5))
    return lab(np.array([[b, g, r]]))[0]


def _distance_hex(a: str, b: str) -> float:
    return math.dist(hex_lab(a), hex_lab(b))


def _patch(image, x, y, radius):
    h, w = image.shape[:2]
    x0, x1, y0, y1 = int(x - radius), int(x + radius), int(y - radius), int(y + radius)
    return image[max(0, y0):min(h, y1), max(0, x0):min(w, x1)].reshape(-1, 3)


def _skin(pixels):
    """Drop shine, shadow and stray hair, and return the median Lab colour."""
    if len(pixels) < 30:
        return None
    values = lab(pixels)
    low, high = np.percentile(values[:, 0], [25, 75])
    middle = values[(values[:, 0] >= low) & (values[:, 0] <= high)]
    return np.median(middle, axis=0)


def _white_balance(image, white):
    h, w = image.shape[:2]
    x, y = min(max(white[0], 0), 1) * (w - 1), min(max(white[1], 0), 1) * (h - 1)
    # Undo sRGB gamma: light has to be corrected in linear values.
    linear = (image.astype(np.float32) / 255) ** 2.2
    point = np.median(_patch(linear, x, y, max(4, w * 0.012)), axis=0)
    if point.min() < 0.12 or point.max() / point.min() > 3.2:
        raise PhotoProblem("That spot doesn't look white. Tap a white wall, paper or shirt in the photo.")
    if point.min() > 0.97:
        raise PhotoProblem("That white spot is too bright to use. Tap a slightly darker white area.")
    # Neutral in colour, and as bright as white should be, within reason.
    target = float(np.clip(0.8, point.mean() * 0.6, point.mean() * 2.2))
    return (np.clip(linear * (target / point), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def _contrast(skin_l, brow_l) -> float:
    """Skin against brows as a ratio, on a scale where typical light skin keeps its plain difference.
    Making a whole photo darker or brighter changes the difference, but hardly changes the ratio."""
    if brow_l is None:
        return 35.0
    return abs(1 - (float(brow_l) + 16) / (float(skin_l) + 16)) * 86


def classify(skin, brow_l, jewellery="unsure"):
    """Skin Lab and eyebrow lightness to season, undertone, depth and contrast."""
    L, a, b = (float(v) for v in skin)
    ita = math.degrees(math.atan2(L - 50, max(b, 0.1)))
    hue = min(88.0, math.degrees(math.atan2(b, max(a, 0.1))))
    # Deeper skin measures a lower hue angle at the same undertone.
    centre = 57 if ita > 28 else 55 if ita > 10 else 52
    warmth = (hue - centre) / 6 + {"gold": 0.6, "silver": -0.6}.get(jewellery, 0)
    contrast = _contrast(L, brow_l)
    depth = ("Fair" if ita > 48 else "Light" if ita > 35 else "Medium" if ita > 22
             else "Tan" if ita > 5 else "Deep" if ita > -28 else "Rich")
    undertone = "Warm" if warmth > 0.5 else "Cool" if warmth < -0.5 else "Neutral"
    clear = math.hypot(a, b) * 78 / (L + 16) > 24

    def season(warm):
        if ita <= 15:
            return "Deep Autumn" if warm else "Deep Winter"
        # fair golden skin has no quieter season above 40, so it is Bright from there
        if contrast > (40 if warm and ita > 45 else 45) and ita > 30 and (clear or ita > 45):
            return "Bright Spring" if warm else "Bright Winter"
        if undertone == "Neutral" and contrast < 38:
            return "Soft Autumn" if warm else "Soft Summer"
        if ita > 40 and contrast < 30:
            return "Light Spring" if warm else "Light Summer"
        if ita > 28 and contrast < 40:
            return "Warm Spring" if warm else "Cool Summer"
        return "Warm Autumn" if warm else "Cool Winter"

    # Close to neutral, a tiny change in the light would flip the answer,
    # so the season on the other side is named as well.
    return {"season": season(warmth >= 0), "also": season(warmth < 0) if undertone == "Neutral" else None,
            "undertone": undertone, "depth": depth, "warmth": warmth,
            "contrast": "High" if contrast > 45 else "Medium" if contrast > 28 else "Soft"}


def closest(skin, brow_l, jewellery="unsure") -> list[dict]:
    """Repeat the choice for 45 small changes in light: how often does each season win?"""
    L, a, b = (float(v) for v in skin)
    votes: dict[str, int] = {}
    for light in (-4, 0, 4):
        for turn in (-4, -2, 0, 2, 4):
            angle = math.atan2(b, a) + math.radians(turn)
            tinted = (L + light, math.hypot(a, b) * math.cos(angle), math.hypot(a, b) * math.sin(angle))
            for shift in (-6, 0, 6):
                brow = tinted[0] - max(0, abs(L - brow_l) + shift) if brow_l is not None else None
                season = classify(tinted, brow, jewellery)["season"]
                votes[season] = votes.get(season, 0) + 1
    ranked = sorted(votes.items(), key=lambda v: -v[1])[:3]
    return [{"season": s, "share": round(n / 45 * 100)} for s, n in ranked]


def _meters(skin, contrast_l, warmth) -> dict:
    """Where the person sits on each scale, from 0 to 1."""
    L, a, b = (float(v) for v in skin)
    ita = math.degrees(math.atan2(L - 50, max(b, 0.1)))
    scale = {"undertone": 0.5 + warmth / 5, "depth": (60 - ita) / 120,
             "contrast": contrast_l / 70, "clarity": (math.hypot(a, b) - 12) / 22}
    return {k: round(float(np.clip(v, 0.03, 0.97)), 3) for k, v in scale.items()}


def _hex(skin) -> str:
    b, g, r = cv2.cvtColor(np.float32([[skin]]), cv2.COLOR_LAB2BGR)[0, 0] * 255
    return "#%02X%02X%02X" % tuple(int(np.clip(v, 0, 255)) for v in (r, g, b))


def _profile(skin, brow_l, jewellery, places=None, under=None) -> dict:
    result, near = classify(skin, brow_l, jewellery), closest(skin, brow_l, jewellery)
    # The season that holds up best under changes in light wins, not one borderline reading.
    if near[0]["season"] != result["season"]:
        result["also"] = result["season"] if result["also"] in (None, near[0]["season"]) else result["also"]
        result["season"] = near[0]["season"]
    summary, palette, care, metal = SEASONS[result["season"]]
    skin_hex = _hex(skin)
    contrast = _contrast(skin[0], brow_l)
    meters = _meters(skin, contrast, result["warmth"])
    person = {k: result[k] for k in ("undertone", "contrast", "depth")} | {"clarity": meters["clarity"]}
    book = guide.build(result["season"], palette, care, metal, skin_hex, person, places, under)
    book.update(lights=mirror.lights(skin_hex, book["best"]), nudes=mirror.nudes(skin_hex))
    return {**result, "summary": summary, "palette": palette, "care": care, "metal": metal, "skin_hex": skin_hex,
            "meters": meters, "closest": near, "guide": book}


def from_answers(ita: float, warmth: float, contrast: float) -> dict:
    """A first guess from a few questions, for people who prefer not to share a photo."""
    b = 18.0
    L = 50 + b * math.tan(math.radians(ita))
    centre = 57 if ita > 28 else 55 if ita > 10 else 52
    skin = np.array([L, b / math.tan(math.radians(centre + 6 * warmth)), b])
    result = _profile(skin, (1 - contrast / 86) * (L + 16) - 16, "unsure")
    result.pop("warmth")
    return {**result, "closest": [], "confidence": "First guess", "source": "answers", "spots": [], "face": None,
            "tips": ["This comes from your answers, not a measurement. A daylight photo gives a closer reading, if you ever feel like it."]}


def _read(image, light_known=False, any_light=False) -> dict:
    """Find the face in one picture and measure its skin and eyebrows."""
    h, w = image.shape[:2]
    with _lock:
        _detector.setInputSize((w, h))
        faces = _detector.detect(image)[1]
    if faces is None:
        raise PhotoProblem("I couldn't find a face. Please face the camera in daylight, without sunglasses.")
    faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)
    if len(faces) > 1 and faces[1][2] > faces[0][2] * 0.5:
        raise PhotoProblem("I can see more than one face. Please use a photo with only you in it.")
    x, y, fw, fh = faces[0][:4]
    if fw < 80:
        raise PhotoProblem("Your face is too small in this photo. Please move closer or crop it.")

    right_eye, left_eye, nose, right_mouth, left_mouth = faces[0][4:14].reshape(5, 2)
    eyes, gap = (right_eye + left_eye) / 2, float(np.linalg.norm(left_eye - right_eye))
    middle, across = (eyes + (right_mouth + left_mouth) / 2) / 2, (left_eye - right_eye) / (gap or 1)
    if gap < fw * 0.25 or abs(np.dot(nose - middle, across)) > gap * 0.35:
        raise PhotoProblem("Your face is turned to the side. Please look straight at the camera.")
    # On a slightly turned face the far side is narrower, so the oval is trimmed there.
    lean = float(np.dot(nose - middle, across))
    trim = min(abs(lean) * 1.2, gap * 0.18)
    centre = middle - across * math.copysign(trim / 2, lean)
    up = eyes - (right_mouth + left_mouth) / 2
    up = up / (np.linalg.norm(up) or 1)
    radius = gap * 0.13
    spots = [eye * 0.52 + mouth * 0.48 + (eye - eyes) * 0.3 for eye, mouth in ((right_eye, right_mouth), (left_eye, left_mouth))]
    cheeks = [_skin(_patch(image, *(eye * 0.52 + mouth * 0.48 + (eye - eyes) * 0.3), radius))
              for eye, mouth in ((right_eye, right_mouth), (left_eye, left_mouth))]
    forehead = _skin(_patch(image, *(eyes + up * gap * 0.62), radius))
    cheeks = [c for c in cheeks if c is not None]
    if not cheeks:
        raise PhotoProblem("Part of your face is outside the photo. Please include your whole face.")
    if len(cheeks) == 2 and np.linalg.norm(cheeks[0][1:] - cheeks[1][1:]) > 14 and forehead is not None:
        # One side is oddly lit or covered: keep the cheek that the forehead agrees with.
        agree = [c for c in cheeks if np.linalg.norm(c[1:] - forehead[1:]) < 8]
        cheeks = agree if len(agree) == 1 else cheeks
    if len(cheeks) == 2 and np.linalg.norm(cheeks[0][1:] - cheeks[1][1:]) > 14:
        raise PhotoProblem("Something is covering part of your face, or coloured light is falling on it. "
                           "Please try a clear photo in daylight.")
    eye_l = [float(np.median(lab(_patch(image, *(eye - up * gap * 0.14), radius))[:, 0])) for eye in (right_eye, left_eye)]
    if max(eye_l) < 22 and np.mean(cheeks, axis=0)[0] - max(eye_l) > 28:
        raise PhotoProblem("It looks like you're wearing sunglasses. Please take them off and try again.")
    samples = list(cheeks)
    marks = [("Cheek", place, value) for place in spots for value in [_skin(_patch(image, *place, radius))]
             if value is not None and any(np.allclose(value, c) for c in cheeks)]
    # A fringe or headscarf covers the forehead: use it only if it matches the cheeks.
    if forehead is not None and np.linalg.norm(forehead - np.mean(cheeks, axis=0)) < 16:
        samples.append(forehead)
        spots.append(eyes + up * gap * 0.62)
        marks.append(("Forehead", spots[-1], forehead))
    # More places for a steadier reading. Beards, blush and shadow disagree with
    # the cheeks, so those places are left out.
    base = np.mean(cheeks, axis=0)
    extra = [eye * 0.38 + mouth * 0.62 + (eye - eyes) * 0.42 for eye, mouth in ((right_eye, right_mouth), (left_eye, left_mouth))]
    extra += [eyes + up * gap * 0.60 + side * across * gap * 0.30 for side in (-1, 1)]
    for name, place in zip(("Lower cheek", "Lower cheek", "Temple", "Temple"), extra):
        value = _skin(_patch(image, *place, radius))
        if value is not None and np.linalg.norm(value - base) < 9:
            samples.append(value)
            spots.append(place)
            marks.append((name, place, value))
    skin = np.median(samples, axis=0)
    uneven = float(np.mean([np.linalg.norm(s - skin) for s in samples]))

    if skin[0] < 14:
        raise PhotoProblem("This photo is too dark. Please try again facing a window in daylight.")
    if skin[0] > 93:
        raise PhotoProblem("This photo is too bright. Please avoid flash and direct sun.")
    hue = math.degrees(math.atan2(skin[2], skin[1]))
    if not any_light and (skin[1] < 1 or not (8 if light_known else 24) < hue < (92 if light_known else 86) or math.hypot(skin[1], skin[2]) > 46):
        raise PhotoProblem("The light or a filter is colouring your skin. Please use plain daylight and no filter.")

    # Contrast is skin against eyebrows, so nothing outside the face is ever read.
    brows = [lab(p)[:, 0] for p in (_patch(image, *(eye + up * gap * 0.32), gap * 0.13)
                                    for eye in (right_eye, left_eye)) if len(p) > 30]
    brow_l = float(np.mean([np.percentile(b, 12) for b in brows])) if brows else None
    return {"skin": skin, "samples": samples, "brow_l": brow_l, "uneven": uneven, "fw": float(fw),
            "sides": float(abs(cheeks[0][0] - cheeks[1][0])) if len(cheeks) == 2 else 0.0,
            "marks": [(name, float(p[0] / w), float(p[1] / h), value) for name, p, value in marks],
            # where the face is, so the page can crop its own copy of the photo
            "spots": [[float(p[0] / w), float(p[1] / h)] for p in spots], "spot_size": float(radius / w),
            "points": [right_eye, left_eye, (right_mouth + left_mouth) / 2],
            # the face oval: centre, half width and half height (shares of the width), tilt in degrees
            "oval": [float((centre[0] + up[0] * gap * 0.12) / w), float((centre[1] + up[1] * gap * 0.12) / h), float((gap * 0.98 - trim / 2) / w), float(gap * 1.42 / w),
                     float(math.degrees(math.atan2(across[1], across[0])))],
            "face": [float((x + fw / 2) / w), float((y + fh * 0.45) / h), float(fh * 0.85 / w)]}


GRID = (16, 20)  # columns and rows of the small face the light model looks at


def face_grid(image, points) -> np.ndarray:
    """The face alone, turned upright and shrunk to a small grid of linear light (R, G, B)."""
    right_eye, left_eye, mouth = (np.float32(p) for p in points)
    size = (GRID[0] * 6, GRID[1] * 6)
    # eyes and mouth always land on the same squares
    move = cv2.getAffineTransform(np.float32([right_eye, left_eye, mouth]),
                                  np.float32([[.27 * size[0], .36 * size[1]], [.73 * size[0], .36 * size[1]], [.5 * size[0], .74 * size[1]]]))
    face = cv2.warpAffine(image, move, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    linear = (face[:, :, ::-1].astype(np.float32) / 255) ** 2.2
    return cv2.resize(linear, GRID, interpolation=cv2.INTER_AREA)


def studio_light(image, read) -> tuple[np.ndarray, list[float]]:
    """Take a tinted light away, as if the photo had been taken in a neutral studio.
    Ordinary light is left alone. Also returns what each of red, green and blue was multiplied by."""
    red, blue = light.estimate(face_grid(image, read["points"]))
    gains = np.exp([-red, 0.0, -blue])
    gains /= gains @ [.2126, .7152, .0722]  # keep the photo as bright as it was
    if max(abs(red), abs(blue)) < .02:
        return image, [1.0, 1.0, 1.0]
    table = (np.arange(256) / 255) ** 2.2
    out = np.stack([np.round(np.clip(table * g, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[image[:, :, 2 - i]] for i, g in enumerate(gains)], -1)
    return out[:, :, ::-1].copy(), [round(float(g), 4) for g in gains]


def cut_out(image, read) -> np.ndarray:
    """Only the face, on plain white. The background, hair and clothes are gone after this."""
    h, w = image.shape[:2]
    cx, cy, rx, ry, turn = read["oval"]
    centre, axes = (round(cx * w), round(cy * h)), (round(rx * w), round(ry * w))
    mask = np.zeros((h, w), np.uint8)
    cv2.ellipse(mask, centre, axes, turn, 0, 360, 255, -1)
    out = np.where(mask[..., None] > 0, image, 255).astype(np.uint8)
    reach = round(max(axes) * 1.5)  # a white margin, so the detector still sees a face
    out = cv2.copyMakeBorder(out, reach, reach, reach, reach, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    return out[centre[1]:centre[1] + 2 * reach, centre[0]:centre[0] + 2 * reach]


# What people know about themselves doesn't change with the light in one photo.
# Each depth sits well inside its band, not on a border where a small change would flip the season.
SKIN = {"fair": 52, "light": 35, "medium": 24, "tan": 8, "deep": -32}
WARMTH = {"gold": 1.0, "silver": -1.0, "green": 1.0, "blue": -1.0, "cream": 1.0, "white": -1.0}


SKIN_TRUST = 0.7  # how much the photo counts against the answer about skin depth: people often misjudge their own shade by one step


def _with_answers(skin, brow_l, answers: dict):
    """Blend the measured colour with the person's own answers.
    A white patch is rarely lit exactly like the face, so marking one doesn't outweigh the answers."""
    L, a, b = (float(v) for v in skin)
    ita, hue, chroma = math.degrees(math.atan2(L - 50, max(b, 0.1))), math.degrees(math.atan2(b, max(a, 0.1))), math.hypot(a, b)
    if answers.get("skin") in SKIN:
        trust = SKIN_TRUST
        ita = trust * ita + (1 - trust) * SKIN[answers["skin"]]
    centre = 57 if ita > 28 else 55 if ita > 10 else 52
    warmth = (hue - centre) / 6
    said = [WARMTH[v] for k in ("jewellery", "veins", "cloth") if (v := answers.get(k)) in WARMTH]
    if said:
        trust = 1 / (1 + len(said))
        warmth = trust * float(np.clip(warmth, -2, 2)) + (1 - trust) * sum(said) / len(said)
    angle = math.radians(np.clip(centre + 6 * warmth, 15, 85))
    # Depth, lightness and colour strength move together when the light changes, so solve them together.
    new_l = L
    for _ in range(8):
        # a strong lamp can bleach or over-colour skin; real skin stays within this range
        strength = float(np.clip(chroma * 78 / (L + 16), 14, 28)) * (new_l + 16) / 78 if said or answers.get("skin") in SKIN else chroma
        a, b = strength * math.cos(angle), strength * math.sin(angle)
        new_l = float(np.clip(50 + b * math.tan(math.radians(ita)), 16, 92))
    # The step from skin to brow is a ratio, so it survives a darker or brighter photo.
    brow = None if brow_l is None else (brow_l + 16) / (L + 16) * (new_l + 16) - 16
    return np.array([new_l, a, b]), brow, said


def _together(measured: list[tuple]) -> tuple:
    """One skin colour and brow from up to three photos, so that no single lamp decides.
    The brow is kept as a ratio to the skin, because that survives a darker or brighter photo."""
    skin = np.median([m[0] for m in measured], axis=0)
    ratios = [(brow + 16) / (one[0] + 16) for one, brow in measured if brow is not None]
    return skin, float(np.median(ratios)) * (skin[0] + 16) - 16 if ratios else None


def analyse(raw: bytes, jewellery: str = "unsure", white=None, skin_is: str | None = None,
            veins: str | None = None, cloth: str | None = None, more: tuple[bytes, ...] = ()) -> dict:
    """The first photo is the one shown; `more` holds other photos of the same person in different light."""
    others = []
    for number, photo in enumerate(more[:2], 2):
        try:
            others.append(analyse(photo, jewellery, None, skin_is, veins, cloth)["measured"])
        except PhotoProblem as problem:
            raise PhotoProblem(f"Photo {number}: {problem}") from None
    answers = {"jewellery": jewellery, "skin": skin_is, "veins": veins, "cloth": cloth}
    helped = bool(white) or any(answers[k] in WARMTH for k in ("jewellery", "veins", "cloth"))
    try:
        image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        image = None
    if image is None:
        raise PhotoProblem("This file couldn't be read. Please use a JPG, PNG or WebP photo.")
    scale = 1000 / max(image.shape[:2])
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    if white:
        image = _white_balance(image, white)
    first, gains = _read(image, helped, True), [1.0, 1.0, 1.0]
    if not white:
        image, gains = studio_light(image, first)
    under = own_skin.undereyes(image, first["points"])
    lit = image
    try:  # the places shown on the page, in the light-corrected photo before it is cropped
        marks = _read(lit, helped, True)["marks"]
    except PhotoProblem:
        marks = []
    image = cut_out(image, first)  # nothing but the face goes any further
    # The same face is read at one standard size, then mirrored and a little smaller.
    # The middle value is steadier than any single reading.
    size = min(1, 260 / first["fw"])
    views = [image if size == 1 else cv2.resize(image, None, fx=size, fy=size, interpolation=cv2.INTER_AREA)]
    views += [views[0][:, ::-1].copy(), cv2.resize(views[0], None, fx=.85, fy=.85, interpolation=cv2.INTER_AREA)]
    views.append(views[2][:, ::-1].copy())  # so a mirrored selfie gives the same answer
    reads = []
    for view in views:
        try:
            reads.append(_read(view, helped))
        except PhotoProblem:
            pass
    if not reads:  # say what is wrong with it
        reads = [_read(views[0], helped)]
    skin = np.median([r["skin"] for r in reads], axis=0)
    brow_l = float(np.median(b)) if (b := [r["brow_l"] for r in reads if r["brow_l"] is not None]) else None
    uneven, uneven_light = (float(np.median([r[k] for r in reads])) for k in ("uneven", "sides"))
    fw = first["fw"]
    own = (skin, brow_l)
    apart = max((float(np.linalg.norm(skin - s)) for s, _ in others), default=0.0)
    if others:
        skin, brow_l = _together([own, *others])
    measured = classify(skin, brow_l)["warmth"]
    places = [classify(s, brow_l)["warmth"] for s in reads[0]["samples"]]
    skin, brow_l, said = _with_answers(skin, brow_l, answers)

    tips, score = [], 0.62
    if uneven > 7:
        score -= 0.08
        tips.append("Your skin reads a little differently from place to place. Even light and no blush would help.")
    if white:
        score += 0.2
    elif not said:
        tips.append("Answer the quick questions, or mark something white, for a steadier result.")
    if others and apart < 14:
        score += 0.12
    elif others:
        tips.append("The light in your photos is quite different, so we used the middle of them. One more photo by a window would settle it.")
    score += 0.08 * len(said) + (0.05 if skin_is in SKIN else 0)
    if said and abs(sum(said)) < len(said):
        score -= 0.1
        tips.append("Your answers point both ways, which often means a neutral undertone.")
    elif said and abs(measured) > 0.8 and measured * sum(said) < 0:
        score -= 0.15
        tips.append("Your photo and your answers disagree about your undertone. The light in the photo may be tinted, so we leaned on your answers.")
    if uneven_light > 12:
        score -= 0.2
        tips.append("One side of your face is in shadow. Even daylight gives a better result.")
    if skin[0] < 28 or skin[0] > 86:
        score -= 0.12
        tips.append("Softer, brighter daylight would help.")
    if fw < 140:
        score -= 0.08
        tips.append("A closer photo would help.")

    result = _profile(skin, brow_l, "unsure", places, under)  # the answers are already blended in
    maps = facemap.read(lit, first["oval"], first["points"], own[0]) if uneven_light <= 12 else None
    result["guide"]["undertones"] = maps and facemap.describe(maps)
    result["guide"]["map"] = mirror.face_map(marks, result["guide"], result["metal"])
    if result["closest"][0]["share"] < 55:
        score -= 0.08
    if abs(result.pop("warmth")) < 0.35:
        score -= 0.1
    return {**result, "source": "photo",
            "measured": own, "photos": 1 + len(others),
            "confidence": "High" if score >= 0.78 else "Medium" if score >= 0.5 else "Low",
            "tips": tips,
            **{k: first[k] for k in ("spots", "spot_size", "face", "oval")}, "light": gains}
