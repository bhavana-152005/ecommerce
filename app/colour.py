"""Personal colour analysis from one face photo.

1. YuNet (a small neural network) finds the face and its eyes, nose and mouth.
2. Skin is sampled only from the cheeks and forehead; shine and shadow are dropped.
   Hair, clothes, make-up on the lips and the background are never read.
3. The median skin colour is measured in CIELAB:
     depth     = individual typology angle, ITA = atan((L - 50) / b)
     undertone = hue angle, atan2(b, a): a higher angle is more golden
4. Undertone, depth and contrast choose one of twelve colour seasons.

The undertone cut-offs are styling guidance, not a medical or scientific result.
Lighting changes skin colour in a photo, so each result carries a confidence
and people can mark something white to correct the light.
"""
import math
import threading
from pathlib import Path

import cv2
import numpy as np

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


def classify(skin, brow_l, jewellery="unsure"):
    """Skin Lab and eyebrow lightness to season, undertone, depth and contrast."""
    L, a, b = (float(v) for v in skin)
    ita = math.degrees(math.atan2(L - 50, max(b, 0.1)))
    hue = math.degrees(math.atan2(b, max(a, 0.1)))
    # Deeper skin measures a lower hue angle at the same undertone.
    centre = 57 if ita > 28 else 55 if ita > 10 else 52
    warmth = (hue - centre) / 6 + {"gold": 0.6, "silver": -0.6}.get(jewellery, 0)
    contrast = abs(L - brow_l) if brow_l is not None else 35.0
    depth = ("Fair" if ita > 48 else "Light" if ita > 35 else "Medium" if ita > 22
             else "Tan" if ita > 5 else "Deep" if ita > -28 else "Rich")
    undertone = "Warm" if warmth > 0.5 else "Cool" if warmth < -0.5 else "Neutral"
    clear = math.hypot(a, b) > 24

    def season(warm):
        if ita <= 15:
            return "Deep Autumn" if warm else "Deep Winter"
        if contrast > 45 and ita > 30 and (clear or ita > 45):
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


def analyse(raw: bytes, jewellery: str = "unsure", white=None) -> dict:
    try:
        image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        image = None
    if image is None:
        raise PhotoProblem("This file couldn't be read. Please use a JPG, PNG or WebP photo.")
    scale = 1000 / max(image.shape[:2])
    if scale < 1:
        image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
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
    if white:
        image = _white_balance(image, white)

    right_eye, left_eye, nose, right_mouth, left_mouth = faces[0][4:14].reshape(5, 2)
    eyes, gap = (right_eye + left_eye) / 2, float(np.linalg.norm(left_eye - right_eye))
    middle, across = (eyes + (right_mouth + left_mouth) / 2) / 2, (left_eye - right_eye) / (gap or 1)
    if gap < fw * 0.25 or abs(np.dot(nose - middle, across)) > gap * 0.35:
        raise PhotoProblem("Your face is turned to the side. Please look straight at the camera.")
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
    if len(cheeks) == 2 and np.linalg.norm(cheeks[0][1:] - cheeks[1][1:]) > 14:
        raise PhotoProblem("Something is covering part of your face, or coloured light is falling on it. "
                           "Please try a clear photo in daylight.")
    eye_l = [float(np.median(lab(_patch(image, *(eye - up * gap * 0.14), radius))[:, 0])) for eye in (right_eye, left_eye)]
    if max(eye_l) < 22 and np.mean(cheeks, axis=0)[0] - max(eye_l) > 28:
        raise PhotoProblem("It looks like you're wearing sunglasses. Please take them off and try again.")
    samples = list(cheeks)
    # A fringe or headscarf covers the forehead: use it only if it matches the cheeks.
    if forehead is not None and np.linalg.norm(forehead - np.mean(cheeks, axis=0)) < 16:
        samples.append(forehead)
        spots.append(eyes + up * gap * 0.62)
    skin = np.median(samples, axis=0)

    if skin[0] < 14:
        raise PhotoProblem("This photo is too dark. Please try again facing a window in daylight.")
    if skin[0] > 93:
        raise PhotoProblem("This photo is too bright. Please avoid flash and direct sun.")
    hue = math.degrees(math.atan2(skin[2], skin[1]))
    if skin[1] < 1 or not 28 < hue < 86 or math.hypot(skin[1], skin[2]) > 46:
        raise PhotoProblem("The light or a filter is colouring your skin. Please use plain daylight and no filter.")

    # Contrast is skin against eyebrows, so nothing outside the face is ever read.
    brows = [lab(p)[:, 0] for p in (_patch(image, *(eye + up * gap * 0.32), gap * 0.13)
                                    for eye in (right_eye, left_eye)) if len(p) > 30]
    brow_l = float(np.mean([np.percentile(b, 12) for b in brows])) if brows else None

    tips, score = [], 0.62
    if white:
        score += 0.2
    else:
        tips.append("Mark something white in the photo for a truer result.")
    if jewellery in ("gold", "silver"):
        score += 0.08
    if len(cheeks) == 2 and abs(cheeks[0][0] - cheeks[1][0]) > 12:
        score -= 0.2
        tips.append("One side of your face is in shadow. Even daylight gives a better result.")
    if skin[0] < 28 or skin[0] > 86:
        score -= 0.12
        tips.append("Softer, brighter daylight would help.")
    if fw < 140:
        score -= 0.08
        tips.append("A closer photo would help.")

    result = classify(skin, brow_l, jewellery)
    if abs(result.pop("warmth")) < 0.35:
        score -= 0.1
    summary, palette, care, metal = SEASONS[result["season"]]
    b, g, r = cv2.cvtColor(np.float32([[skin]]), cv2.COLOR_LAB2BGR)[0, 0] * 255
    return {**result, "summary": summary, "palette": palette, "care": care, "metal": metal,
            "skin_hex": "#%02X%02X%02X" % tuple(int(np.clip(v, 0, 255)) for v in (r, g, b)),
            "confidence": "High" if score >= 0.78 else "Medium" if score >= 0.5 else "Low",
            "tips": tips,
            # where the face is, so the page can crop its own copy of the photo
            "spots": [[float(p[0] / w), float(p[1] / h)] for p in spots], "spot_size": float(radius / w),
            "face": [float((x + fw / 2) / w), float((y + fh * 0.45) / h), float(fh * 0.85 / w)]}
