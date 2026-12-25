"""Puts every moving frame into the still set: python compose.py show_folder plate.png out_folder [first last step]
Writes wide/0000.png (1920x1280) and phone/0000.png (720x1536), numbered from 0, and the two still pictures."""
import cv2, os, sys
from concurrent.futures import ThreadPoolExecutor
show, plate, out = sys.argv[1:4]; a, b, st = map(int, sys.argv[4:7] or (0, 450, 1))
X, Y, X2, Y2 = 1100, 290, 1980, 1240  # where the moving part sits in the 2400 x 1600 set
SET = cv2.imread(plate)
for n in ("wide", "phone"): os.makedirs(f"{out}/{n}", exist_ok=True)
def one(job):
    i, f = job; m = cv2.imread(f"{show}/{f:04d}.png"); s = SET.copy()
    s[Y:Y2, X:X2] = m
    w = cv2.resize(s, (1920, 1280), interpolation=cv2.INTER_AREA); p = cv2.resize(s[:, 1145:1895], (720, 1536), interpolation=cv2.INTER_AREA)
    if i == 0:
        cv2.imwrite(f"{out}/atelier.jpg", w, [1, 84]); cv2.imwrite(f"{out}/atelier-phone.jpg", p, [1, 84])
    cv2.imwrite(f"{out}/wide/{i:04d}.png", w, [16, 1]); cv2.imwrite(f"{out}/phone/{i:04d}.png", p, [16, 1])
with ThreadPoolExecutor(4) as pool: list(pool.map(one, enumerate(range(a, b, st))))
print("COMPOSED", len(range(a, b, st)))
