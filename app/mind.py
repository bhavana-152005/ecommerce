"""Works out what a message is about.

A small classifier trained by training/train_sol.py. It reads a message in two ways: the average
meaning of its words (word vectors from Model2Vec's potion-base-8M, MIT licence) and its letters
(three to five at a time, which survives typos). It runs on NumPy alone.
"""
import re
import unicodedata
import zlib
from pathlib import Path

import numpy as np

MODEL = Path(__file__).parent / "models" / "sol.npz"
LETTERS = 8192  # buckets for the letter pieces
SHORT = {"u": "you", "ur": "your", "r": "are", "im": "i am", "i'm": "i am", "dont": "don't", "cant": "can't", "wat": "what", "wht": "what", "pls": "please", "plz": "please",
         "wanna": "want to", "gonna": "going to", "whats": "what is", "what's": "what is", "hows": "how is", "how's": "how is", "thx": "thanks", "ty": "thank you", "abt": "about",
         "color": "colour", "colors": "colours", "pic": "photo", "pics": "photos", "selfie": "photo", "upi": "payment", "cod": "cash on delivery", "yr": "your", "btw": "by the way"}


def tidy(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower().replace("’", "'"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(SHORT.get(w, w) for w in re.findall(r"[a-z']+|\d+|[^\sa-z\d']", text))


def pieces(text: str, words: dict) -> list[int]:
    """Split words into the pieces the word vectors know (WordPiece)."""
    out = []
    for word in re.findall(r"[a-z]+|\d+|[^\sa-z\d]", text):
        start, found = 0, []
        while start < len(word):
            end = len(word)
            while end > start and ("##" if start else "") + word[start:end] not in words:
                end -= 1
            if end == start:
                found = []
                break
            found.append(words[("##" if start else "") + word[start:end]])
            start = end
        out += found
    return out


def letters(text: str) -> np.ndarray:
    out = np.zeros(LETTERS, np.float32)
    line = f" {re.sub(r'[^a-z0-9 ]', '', text)} "
    for n in (3, 4, 5):
        for i in range(len(line) - n + 1):
            out[zlib.crc32(line[i:i + n].encode()) % LETTERS] += 1
    spaced = re.findall(r"[a-z0-9]+", line)
    for pair in [*spaced, *(f"{a}_{b}" for a, b in zip(spaced, spaced[1:]))]:
        out[zlib.crc32(b"w" + pair.encode()) % LETTERS] += 2
    out = np.log1p(out)
    return out / (np.linalg.norm(out) or 1)


def meaning(text: str, words: dict, vectors: np.ndarray) -> np.ndarray:
    ids = pieces(text, words)
    if not ids:
        return np.zeros(vectors.shape[1], np.float32)
    v = vectors[ids].astype(np.float32).mean(0)
    return v / (np.linalg.norm(v) or 1)


if MODEL.exists():
    _m = np.load(MODEL)
    _names = [str(n) for n in _m["names"]]
    _words = {w: i for i, w in enumerate(str(_m["words"]).split("\n"))}
    _vectors, _w1, _w2, _b = (_m[k] for k in ("vectors", "w1", "w2", "b"))
    _s1, _s2, _blend = float(_m["s1"]), float(_m["s2"]), float(_m["blend"])
else:
    _names = []


def guess(message: str, count: int = 3) -> list[tuple[str, float]]:
    """The likeliest subjects, best first, each with a confidence from 0 to 1."""
    if not _names:
        return []
    text = tidy(message[:400])
    score = meaning(text, _words, _vectors) @ (_w1 * _s1) + (letters(text) * _blend) @ (_w2 * _s2) + _b
    score = np.exp(score - score.max())
    score /= score.sum()
    return [(_names[i], float(score[i])) for i in np.argsort(-score)[:count]]
