"""Studio light: work out which light is falling on a face, so it can be taken away.

A small neural network, trained by training/train_light.py on faces relit at random. It sees only the
face. Its weights are in models/light.npz and it runs on NumPy alone.
"""
from pathlib import Path

import numpy as np

MODEL = Path(__file__).parent / "models" / "light.npz"


_y, _x = np.mgrid[0:20, 0:16]
INSIDE = ((_x + .5) / 16 - .5) ** 2 / .40 ** 2 + ((_y + .5) / 20 - .53) ** 2 / .43 ** 2 <= 1  # the face oval: corners show the background


def features(faces: np.ndarray) -> np.ndarray:
    """Colour of every square against green, and its brightness against the rest of the face."""
    logs = np.log(np.asarray(faces, np.float32)[:, INSIDE] + .004)  # faces, squares, colours
    green = logs[..., 1]
    level = green - green.mean(1, keepdims=True)
    out = np.stack([logs[..., 0] - green, logs[..., 2] - green, level * .5], -1).reshape(len(logs), -1)
    # the overall level matters too: noise and clipping differ in dark and bright photos
    return np.concatenate([out, green.mean(1)[:, None], logs.max(1)], 1)


_model = dict(np.load(MODEL)) if MODEL.exists() else None


def estimate(face: np.ndarray) -> np.ndarray:
    """The tint to take away, as log(red/green) and log(blue/green). Zero for ordinary light."""
    if _model is None:
        return np.zeros(2)
    m = _model
    h = ((features(face[None]) - m["mean"]) / m["spread"] - m["centre"]) @ m["axes"].T / m["scale"]
    count = sum(k[0] == "w" for k in m)
    for i in range(count):
        h = h @ m[f"w{i}"] + m[f"b{i}"]
        if i < count - 1:
            h = np.maximum(h, 0)
    light = h[0] * .2
    size = float(np.linalg.norm(light))
    return light * float(m["share"]) * max(0.0, 1 - float(m["floor"]) / max(size, 1e-6))
