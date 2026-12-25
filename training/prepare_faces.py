"""Step 1 of the light model: find each face and save a small, aligned, linear-light copy of it.

    python training/prepare_faces.py <fairface parquet> <output.npz>

Data: FairFace validation split (Karkkainen and Joo, CC BY 4.0). No photo is kept in this repository.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def one(raw: bytes):
    from app import colour
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    try:
        read = colour._read(image, True)
    except colour.PhotoProblem:
        return None
    return colour.face_grid(image, read["points"]), read["skin"]


if __name__ == "__main__":
    import pyarrow.parquet as pq
    table = pq.read_table(sys.argv[1])
    photos = [row["bytes"] for row in table.column("image").to_pylist()]
    race = table.column("race").to_pylist()
    grids, skins, races, index = [], [], [], []
    with ProcessPoolExecutor(8) as pool:
        for i, found in enumerate(pool.map(one, photos, chunksize=64)):
            if found:
                grids.append(found[0]); skins.append(found[1]); races.append(race[i]); index.append(i)
    np.savez_compressed(sys.argv[2], grids=np.array(grids, np.float32), skins=np.array(skins, np.float32), race=races, index=index)
    print(f"{len(grids)} of {len(photos)} faces were clear enough to use")
