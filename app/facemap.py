"""A picture of where one person's own face leans golden and where it leans rosy.

Every pixel is compared with the rest of the same face, never with a "perfect" skin or with
anyone else. Only a small overlay leaves this module; the photo is not kept.

Pigmentation is deliberately not searched for. In our tests an automatic search marked smile lines
and shadows on clear skin, most of all on deeper skin, so the page lets people tap a place instead."""
import base64
import math

import cv2
import numpy as np

HUES = 40  # degrees of colour angle that still count as skin
WIDTH = 160  # pixels across the face; enough for soft patches, too few to show anything else


def _soft(values, mask, sigma):
    """A blur that ignores everything outside the skin."""
    weight = cv2.GaussianBlur(mask, (0, 0), sigma)
    return cv2.GaussianBlur(values * mask, (0, 0), sigma) / np.maximum(weight, 1e-3), weight


def _picture(rgb, alpha) -> str:
    bgra = np.dstack([np.broadcast_to(np.float32(rgb)[..., ::-1], (*alpha.shape, 3)), np.clip(alpha, 0, 1) * 255]).round().astype(np.uint8)
    return "data:image/png;base64," + base64.b64encode(cv2.imencode(".png", bgra)[1]).decode()


def read(image, oval, points, skin) -> dict | None:
    """Skin maps in the upright face oval. `skin` is the person's own measured colour in Lab."""
    h, w = image.shape[:2]
    cx, cy, rx, ry, turn = oval
    size = WIDTH / 2 / (rx * w)
    high = int(round(WIDTH * ry / rx))
    a = math.radians(-turn)
    move = np.float32([[math.cos(a) * size, -math.sin(a) * size, 0], [math.sin(a) * size, math.cos(a) * size, 0]])
    move[:, 2] = np.float32([WIDTH / 2, high / 2]) - move[:, :2] @ np.float32([cx * w, cy * h])
    small = cv2.warpAffine(cv2.GaussianBlur(image, (0, 0), max(.3, .4 / size)), move, (WIDTH, high), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    lab = cv2.cvtColor(small.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    L, hue = lab[..., 0], np.degrees(np.arctan2(lab[..., 2], lab[..., 1]))
    chroma, own_hue = np.hypot(lab[..., 1], lab[..., 2]), math.degrees(math.atan2(skin[2], skin[1]))
    right, left, mouth = (move[:, :2] @ np.float32(p) + move[:, 2] for p in points)
    gap = float(np.linalg.norm(left - right))
    mask = np.zeros((high, WIDTH), np.uint8)
    cv2.ellipse(mask, (WIDTH // 2, high // 2), (int(WIDTH * .45), int(high * .45)), 0, 0, 360, 1, -1)
    # Eyes, eyebrows, nostrils and mouth are features, not skin tone.
    for eye in (right, left):
        cv2.ellipse(mask, (int(eye[0]), int(eye[1] - gap * .13)), (int(gap * .37), int(gap * .29)), 0, 0, 360, 0, -1)
    cv2.ellipse(mask, (int(mouth[0]), int(mouth[1])), (int(gap * .50), int(gap * .25)), 0, 0, 360, 0, -1)
    nose = (right + left) / 2 * .42 + mouth * .58
    cv2.ellipse(mask, (int(nose[0]), int(nose[1])), (int(gap * .27), int(gap * .16)), 0, 0, 360, 0, -1)
    like = (np.abs(hue - own_hue) < HUES) & (chroma > 5) & (L > skin[0] - 44) & (L < skin[0] + 24)
    mask = cv2.erode(cv2.morphologyEx((mask & like).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8)).astype(np.float32)
    if mask.sum() < .16 * WIDTH * high:
        return None  # hair, a beard or a scarf covers too much to draw an honest map
    inside = cv2.GaussianBlur(mask, (0, 0), WIDTH * .012)
    keep = (mask > 0) & (inside > .62)
    side, _ = _soft(hue, mask, WIDTH * .035)
    own = float(np.median(side[keep]))
    turnby = np.where(keep, side - own, 0)
    strength = cv2.GaussianBlur(np.float32(np.clip((np.abs(turnby) - 1.8) / 13, 0, .55) * keep), (0, 0), 1.6)
    colour = np.where(turnby[..., None] > 0, np.float32([255, 190, 40]), np.float32([255, 70, 130]))
    golden, rosy = float((turnby > 2.5)[keep].mean()), float((turnby < -2.5)[keep].mean())

    if golden + rosy > .62:
        return None  # two colours of light on one face, not two undertones
    return {"picture": _picture(colour, strength),
            **{name: _where(np.where(keep, turnby * way, 0) > 3, right, left, mouth, gap) for name, way in (("golden", 1), ("rosy", -1))}}


def _where(found, right, left, mouth, gap) -> list[str]:
    """The parts of the face that hold most of what was found."""
    rows, cols = np.nonzero(found)
    if not len(rows):
        return []
    eyes = (right + left) / 2
    down, off = (rows - eyes[1]) / gap, np.abs(cols - eyes[0]) / gap
    parts = {"on your forehead": down < -.35, "under your eyes": (down >= -.35) & (down < .45), "on your cheeks": (down >= .45) & (off >= .3) & (rows < mouth[1] + gap * .1),
             "around your nose": (down >= .45) & (off < .3) & (rows < mouth[1] - gap * .1), "along your jaw and chin": rows >= mouth[1] + gap * .1}
    share = {k: float(v.mean()) for k, v in parts.items()}
    return [k for k in sorted(share, key=share.get, reverse=True) if share[k] > .2][:2]


def describe(maps: dict) -> dict:
    """The picture with one short sentence."""
    gold = maps["golden"][:1]
    rose = [p for p in maps["rosy"] if p not in gold][:1]
    said = " and ".join([f"gold gathers most {gold[0]}"] * bool(gold) + [f"rose {rose[0]}"] * bool(rose))
    return {"picture": maps["picture"], "text": f"In this photo, {said}." if said else "Your undertone is very even from place to place."}
