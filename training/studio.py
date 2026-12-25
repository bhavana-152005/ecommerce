"""The regular photographs on Stardust pastel studio backdrops. Only the background changes.
python studio.py APP CUTOUT_MODEL OUT part parts"""
import sys, glob, os
import cv2, numpy as np, onnxruntime as ort
app, model, out, part, parts = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
os.makedirs(out, exist_ok=True); o = ort.SessionOptions(); o.intra_op_num_threads = 4
net = ort.InferenceSession(model, o, providers=["CPUExecutionProvider"])
TONES = ["#ff9fc6", "#b79df0", "#a3c1fa", "#a6dcc8", "#f7b8d2", "#c5aef6"]
W, H = 900, 1260
def mask(img):
    x = cv2.resize(img, (1024, 1024)).astype(np.float32)[..., ::-1] / 255 - .5
    y = net.run(None, {net.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    y = (y - y.min()) / (y.max() - y.min()); y = cv2.resize(y, img.shape[1::-1], interpolation=cv2.INTER_CUBIC)
    y = np.clip((y - .12) / .80, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((y > .4).astype(np.uint8)); keep = np.zeros(n, bool)
    if n > 1: keep[1:] = st[1:, 4] > .06 * st[1:, 4].max()
    return (y * cv2.dilate(keep[lab].astype(np.uint8), np.ones((9, 9))))[..., None]
def clean(img, a):  # takes the old background's colour out of hair and soft edges
    i = img.astype(np.float32) / 255; F = i; B = i
    for r in (91, 7):
        b = lambda q: cv2.blur(q, (r, r)).reshape(q.shape)
        fa = b(a); f = b(F * a) / (fa + 1e-5); g = b(B * (1 - a)) / (1 - fa + 1e-5); F = np.clip(f + a * (i - a * f - (1 - a) * g), 0, 1); B = g
    return F
def wall(tone):
    c = np.array([int(tone[k:k+2], 16) for k in (5, 3, 1)], np.float32) / 255; y, x = np.mgrid[0:H, 0:W].astype(np.float32); y /= H; x /= W
    light = 1.03 + .13 * np.exp(-(((x-.42)/.5)**2 + ((y-.42)/.45)**2)) - .16 * np.clip(y-.55, 0, 1) - .12 * np.exp(-((y-.80)/.05)**2) * .5 - .10 * ((x-.5)*2)**2
    return np.clip(c * light[..., None] + .02 * light[..., None], 0, 1)
files = sorted(glob.glob(app + "/app/static/img/*.jpg")); ids = [l.split('"')[1] for l in open(app + "/app/catalogue.py", encoding="utf-8") if l.startswith('    ("')]
for k, name in enumerate(ids):
    f = f"{app}/app/static/img/{name}.jpg"
    if k % parts != part or not os.path.exists(f): continue
    img = cv2.imread(f); a = mask(img); F = clean(img, a); solid = a[..., 0] > .5; ys, xs = np.where(solid)
    y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1; h, w = img.shape[:2]
    low = solid[-4:].any(); left = solid[:, :4].any(); right = solid[:, -4:].any()
    F = F[y0:y1, x0:x1]; A = a[y0:y1, x0:x1]; s = min(W * (1 if left and right else .90) / (x1-x0), H * (.90 if low else .84) / (y1-y0))
    size = (round((x1-x0)*s), round((y1-y0)*s)); F = cv2.resize(F, size, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); A = cv2.resize(A, size)[..., None]
    X = 0 if left and not right else W-size[0] if right and not left else (W-size[0])//2; Y = H-size[1] if low else round(H*.93)-size[1]
    page = wall(TONES[k % 6]); L = np.zeros((H, W, 1), np.float32); P = np.zeros((H, W, 3), np.float32); L[Y:Y+size[1], X:X+size[0]] = A; P[Y:Y+size[1], X:X+size[0]] = F
    sh = cv2.GaussianBlur(cv2.warpAffine(L[..., 0], np.float32([[1, 0, 34], [0, 1, 20]]), (W, H)), (0, 0), 34)[..., None]; dark = .20 * sh
    if not low:
        e = np.zeros((H, W), np.float32); feet = np.where(L[Y+int(size[1]*.93):Y+size[1], :, 0].max(0) > .5)[0]; cx, rx = (feet.min()+feet.max())//2, max(40, (feet.max()-feet.min())//2)
        cv2.ellipse(e, (int(cx), Y+size[1]-10), (int(rx*1.12), 20), 0, 0, 360, 1, -1); dark = np.maximum(dark, .5 * cv2.GaussianBlur(e, (0, 0), 13)[..., None])
    page = page * (1 - dark * np.array([.75, 1, .85], np.float32)); page = page * (1 - L) + P * L
    cv2.imwrite(f"{out}/{name}.jpg", (np.clip(page, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 86, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
