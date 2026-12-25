"""Step 2 of the light model: learn which light is falling on a face, from the face alone.

    python training/train_light.py <faces.npz> <app/models/light.npz>

Each face is relit at random, and the model learns to name the light that was added. It is judged on
faces it never saw, by how close the corrected skin comes to that person's own skin in the original
photo. "Average skin" is the check against cheating: a model that simply paints everyone the same
colour would look steady, but could not beat that line.
"""
import sys
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA
from sklearn.neural_network import MLPRegressor

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.light import features  # noqa: E402

rng = np.random.default_rng(7)
data = np.load(sys.argv[1])
grids = data["grids"]
order = rng.permutation(len(grids))
a, b = int(len(order) * .75), int(len(order) * .85)
train, tune, test = order[:a], order[a:b], order[b:]


def lights(n, strength=.3):
    """Warm to cool, a little green or pink, and darker to brighter."""
    t, g, e = rng.uniform(-strength, strength, n), rng.uniform(-.06, .06, n), rng.uniform(.6, 1.3, n)
    return (np.stack([1 - t, 1 + g, 1 + t], 1) * e[:, None]).astype(np.float32)


def relight(faces, gains):
    lit = np.clip(faces * gains[:, None, None], 0, 1)
    return (np.round(lit ** (1 / 2.2) * 255) / 255) ** 2.2  # stored as 8-bit, like a real photo


def target(gains):
    """The light's colour: red and blue compared with green, as logs."""
    return np.log(gains[:, [0, 2]] / gains[:, 1:2])


def skin(faces):
    """Median log colour of the cheeks and forehead."""
    spots = np.concatenate([faces[:, 10:13, 3:6], faces[:, 10:13, 10:13], faces[:, 2:4, 5:11].reshape(len(faces), 3, 4, 3)], 2)
    logs = np.log(np.median(spots.reshape(len(faces), -1, 3), 1) + 1e-3)
    return logs[:, [0, 2]] - logs[:, 1:2]


copies = 10
X, Y = [], []
for _ in range(copies):
    g = lights(len(train))
    faces = grids[train][:, :, ::-1] if len(X) % 2 else grids[train]  # mirrored every other time
    X.append(features(relight(faces, g)))
    Y.append(target(g))
X, Y = np.concatenate(X), np.concatenate(Y)
mean, spread = X.mean(0), X.std(0) + 1e-3
pca = PCA(120, random_state=1).fit((X - mean) / spread)
net = MLPRegressor(hidden_layer_sizes=(96, 48), alpha=3e-3, batch_size=1024, learning_rate_init=1e-3, max_iter=60, early_stopping=True, random_state=1)
Z = pca.transform((X - mean) / spread)
scale = Z[:, 0].std()
net.fit(Z / scale, Y / .2)
layers = [(w.astype(np.float32), b.astype(np.float32)) for w, b in zip(net.coefs_, net.intercepts_)]


def predict(faces):
    h = pca.transform((features(faces) - mean) / spread) / scale
    for i, (w, b) in enumerate(layers):
        h = h @ w + b
        if i < len(layers) - 1:
            h = np.maximum(h, 0)
    return h * .2


def soften(light, floor, share):
    """Leave ordinary light alone and only take away what goes clearly beyond it."""
    size = np.linalg.norm(light, axis=1, keepdims=True)
    return light * share * np.maximum(0, 1 - floor / np.maximum(size, 1e-6))


# How careful to be is chosen on a separate group of faces, never on the final test faces.
own = skin(grids[tune])
trials = [(lit, predict(lit)) for lit in (relight(grids[tune], lights(len(tune), s)) for s in (.02, .12, .3))]
best = min(((sum(float(np.mean(np.linalg.norm(skin(lit) - soften(light, floor, share) - own, axis=1))) for lit, light in trials), floor, share)
            for floor in (0, .05, .1, .15, .2, .25, .3, .35, .4) for share in (.6, .7, .8, .9, 1, 1.1)))
floor, share = best[1:]
print(f"chosen on {len(tune)} tuning faces: ignore light below {floor}, then remove {share:.0%} of the rest")

true = skin(grids[test])
average = skin(grids[train]).mean(0)
print(f"{len(train)} faces to learn from, {len(test)} unseen faces to judge on")
print("distance from the person's own skin colour (lower is better)")
for name, strength in (("plain daylight", .02), ("mild light", .12), ("strong lamp", .3)):
    g = lights(len(test), strength)
    lit = relight(grids[test], g)
    seen, light = skin(lit), predict(lit)
    dist = lambda v: float(np.median(np.linalg.norm(v - true, axis=1)))
    line = {"no correction": dist(seen), "average skin": dist(np.tile(average, (len(true), 1)))}
    light = soften(light, floor, share)
    line["studio light"] = dist(seen - light)
    worst = lambda v: float(np.quantile(np.linalg.norm(v - true, axis=1), .9))
    line["worst tenth before"], line["worst tenth after"] = worst(seen), worst(seen - light)
    print(f"  {name}: " + ", ".join(f"{k} {v:.3f}" for k, v in line.items()))
    own = lambda v: np.corrcoef((v - v.mean(0))[:, 0], (true - true.mean(0))[:, 0])[0, 1]
    print(f"    people stay different from each other (1 is perfect): before {own(seen):.2f}, after {own(seen - light):.2f}")
clean = predict(grids[test])
print(f"  original photos: the model still sees a light of {np.median(np.linalg.norm(clean, axis=1)):.3f}, spread {clean.std(0).round(3)}")

Path(sys.argv[2]).parent.mkdir(exist_ok=True)
np.savez_compressed(sys.argv[2], mean=mean.astype(np.float32), spread=spread.astype(np.float32), centre=pca.mean_.astype(np.float32),
                    axes=pca.components_.astype(np.float32), scale=np.float32(scale), floor=np.float32(floor), share=np.float32(share),
                    **{f"w{i}": w for i, (w, _) in enumerate(layers)}, **{f"b{i}": b for i, (_, b) in enumerate(layers)})
