"""The four deposits at the size they have in the game, on the ground of two maps, without and with a drill rig: preview.jpg.

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B art/design/oil_patch/preview.py
"""
import os, struct, subprocess, sys
import numpy as np
D = os.path.dirname(os.path.abspath(__file__)) + "/"
sys.path.insert(0, D + "../../prototype")
import repaint_map as R

Z = 2                                           # pixels of the preview per original pixel, as map.jpg
sheet = R.read_image(D + "sheet.png"); H, W = sheet.shape[:2]
CUT = [(0, 0, .626, .58), (.626, 0, 1, .58), (0, .6, .44, 1), (.44, .6, 1, 1)]
WIDE = [94, 54, 46, 54]                         # with the rim, original pixels; the pool of today is 51


def soft(a, n):
    k = np.ones(2 * n + 1) / (2 * n + 1)
    for axis in (0, 1): a = np.apply_along_axis(np.convolve, axis, a, k, "same")
    return a


def cut(box, wide):
    x0, y0, x1, y1 = (int(v * s) for v, s in zip(box, (W, H, W, H)))
    c = sheet[y0:y1, x0:x1].copy(); green = c[..., 1] - np.maximum(c[..., 0], c[..., 2])
    a = np.clip((90 - green) / 60, 0, 1); c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]))
    a = np.minimum(a, np.clip(soft(np.pad(a, 9), 9)[9:-9, 9:-9] * 1.9 - .95, 0, 1))      # the rim fades into the ground
    ys, xs = np.nonzero(a > .03); c, a = (v[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for v in (c, a))
    w = wide * Z; h = round(w * a.shape[0] / a.shape[1])
    return R.resize(c * a[..., None], h, w), R.resize(np.repeat(a[..., None], 3, 2), h, w).clip(0, 1)


def rig():
    b = open(D + "../../../bin/HD/drillrig.hds", "rb").read(); n = struct.unpack_from("<I", b, 12)[0]
    v = max((struct.unpack_from("<4I4iI", b, 20 + 36 * i) for i in range(n)), key=lambda v: v[6] * v[7]); w, h, at = v[6:]
    p = np.frombuffer(b, np.uint8, w * h * 4, at).reshape(h, w, 4).astype(np.float32); h2, w2 = h * Z // 4, w * Z // 4
    return R.resize(p[..., 2::-1], h2, w2), R.resize(np.repeat(p[..., 3:], 3, 2), h2, w2).clip(0, 255) / 255


def put(ground, picture, x, y):                 # x, y: the middle
    c, a = picture; h, w = c.shape[:2]; x, y = int(x - w / 2), int(y - h / 2)
    ground[y:y + h, x:x + w] = ground[y:y + h, x:x + w] * (1 - a) + c


def plain(name, h, w):                          # the calmest piece of ground of a map
    m = R.read_image(D + "../maps/%s/map.jpg" % name); best = None
    for y in range(0, m.shape[0] - h, 64):
        for x in range(0, m.shape[1] - w, 64):
            q = m[y:y + h, x:x + w][::8, ::8]; v = q.std((0, 1)).sum() + (1e3 if q.mean() < 25 else 0)
            if best is None or v < best[0]: best = v, y, x
    return m[best[1]:best[1] + h, best[2]:best[2] + w].copy()


rows = []
for name in ("surv_01", "mlti_18"):
    g = plain(name, 480, 1200)
    for i, (box, wide) in enumerate(zip(CUT, WIDE)):
        x = 150 + 295 * i
        put(g, cut(box, wide), x, 100); put(g, cut(box, wide), x, 350)
        r = rig(); put(g, r, x, 350 - r[0].shape[0] * .28)
    rows.append(g)
R.write_image(sys.argv[1] if len(sys.argv) > 1 else D + "preview.png", np.concatenate(rows, 0))
