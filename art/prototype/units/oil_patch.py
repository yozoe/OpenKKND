"""Animates the four states of an oil deposit from the design sheet, art/design/oil_patch/sheet.png, and packs them.

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B art/prototype/units/oil_patch.py [preview.png]

The sheet was painted once; everything that moves is computed: bubbles that grow and burst, the spout, the sheen on the oil.
The engine asks for the pictures by name (hd_oil_image() in src/HdEffects.cpp): #oil_<state><rig><frame>, state r, n, l or e for
rich, normal, low and empty, rig 1 when a drill rig covers the pool: then the oil shows beside it.
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
import repaint_map as R

FRAMES, S, Z = 16, 4, 2                 # frames of the loop, HD pixels per original pixel, computed at twice that size
sheet = R.read_image(K.R + "art/design/oil_patch/sheet.png")
F = sheet.shape[1] / 1200               # the numbers below were measured on a picture 1200 pixels wide
TAU = 2 * np.pi


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, n):
    k = np.hanning(2 * n + 3)[1:-1]; k /= k.sum()
    for axis in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, "edge"), k, "valid"), axis, a)
    return a


def ellipse(shape, x, y, rx, ry):
    v, u = np.mgrid[:shape[0], :shape[1]]
    return np.hypot((u - x) / rx, (v - y) / ry)


class Pool:
    """One deposit of the sheet, cut out, without its bubbles. box and bubbles as measured, wide in original pixels."""
    def __init__(s, box, wide, bubbles, spout=None):
        x0, y0, x1, y1 = box; s.k = k = wide * S * Z / (x1 - x0)
        c = sheet[int(y0 * F):int(y1 * F), int(x0 * F):int(x1 * F)]
        a = np.clip((90 - (c[..., 1] - np.maximum(c[..., 0], c[..., 2]))) / 60, 0, 1)
        c = c.copy(); c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) + 2)
        h, w = round((y1 - y0) * k), round((x1 - x0) * k)
        a = R.resize(a[..., None].repeat(3, 2), h, w)[..., 0].clip(0, 1)
        c = (R.resize(c, h, w)).clip(0, 255)
        s.size, s.spout, s.bubbles, s.art = (h, w), None, [], []
        for x, y, rx, ry in bubbles:
            x, y, rx, ry = (x - x0) * k, (y - y0) * k, rx * k, ry * k
            q = int(max(rx, ry) * 1.12) + 2; v, u = int(y), int(x)
            part = np.s_[max(v - q, 0):v + q, max(u - q, 0):u + q]
            s.art.append((c[part].copy(), np.clip((1.06 - ellipse(a.shape, x, y, rx, ry)[part]) * 9, 0, 1), rx, ry))
            s.bubbles.append((x, y, rx, ry))
        if spout:
            (l, top, r, low), narrow = spout
            l, r, top, low = (l - x0) * k, (r - x0) * k, (top - y0) * k, (low - y0) * k
            v, u = np.mgrid[:h, :w]; t = np.clip((v - top) / (low - top), 0, 1); mid = (l + r) / 2
            half = (r - l) / 2 * (narrow + (1 - narrow) * smooth((t - .35) / .5))
            m = np.clip((half - abs(u - mid)) / (3 * k * F), 0, 1) * np.clip((low - v) / (18 * k), 0, 1) * (v >= top) * a
            m *= np.clip(1 - (c.max(-1) - c.min(-1) - 45) / 25, 0, 1)         # not the brown rim behind it
            s.spout = c.copy(), m, low
        # what was under bubbles and spout: the oil around them, and for the spout the rim beside it
        hole = np.zeros((h, w))
        for x, y, rx, ry in s.bubbles: hole = np.maximum(hole, ellipse(hole.shape, x, y, rx * 1.28, ry * 1.4) < 1)
        inside = blur(a * (c.max(-1) - c.min(-1) < 32), 4) > .8; hole *= inside
        if spout:
            hole = np.maximum(hole, blur((s.spout[1] > .02).astype(float), int(5 * k)) > .05)
            d = int(112 * k); y = slice(0, int((132 - y0) * k)); x = slice(int((300 - x0) * k), int((432 - x0) * k))
            c[y, x] = c[y, x.start + d:x.stop + d]; a[y, x] = a[y, x.start + d:x.stop + d]; hole[y, x] = 0
        known, fill, weight = 1 - hole, np.zeros_like(c), np.zeros((h, w))
        oil = known * a * (c.max(-1) < 95) * (c.max(-1) - c.min(-1) < 28)
        for n in (6, 14, 30, 70):
            q = blur(oil, n); left = np.maximum(1 - weight, 0) * np.clip(q * 6, 0, 1)
            for i in range(3): fill[..., i] += left * blur(c[..., i] * oil, n) / np.maximum(q, 1e-4)
            weight += left
        fill /= np.maximum(weight, 1e-3)[..., None]
        soft = blur(hole, max(2, int(4 * k)))[..., None].clip(0, 1) if hole.any() else hole[..., None]
        soft = np.maximum(soft, hole[..., None])
        s.c = c * (1 - soft) + fill * soft; s.a = np.where(hole > 0, np.maximum(a, hole), a)
        # the rim fades into the ground, the oil itself is where little may move
        s.a = np.minimum(s.a, np.clip(blur(np.pad(s.a, 20), 12)[20:-20, 20:-20] * 1.9 - .95, 0, 1))
        # the rim is painted for red-brown soil: darker and greyer it fits meadows and ruins as well
        grey = s.c.mean(-1, keepdims=True); brown = np.clip((s.c.max(-1) - s.c.min(-1) - 25) / 40, 0, 1)[..., None]
        s.c = s.c * (1 - brown) + ((s.c * .45 + grey * .55) * .62) * brown
        dark = blur(((s.c.max(-1) < 80) & (s.a > .9)).astype(float), 5)
        s.oil = smooth((dark - .55) / .4)

    def frame(s, n, beat=(0, .37, .7, .52), shine=1.0):
        """Premultiplied colour and alpha."""
        t = n / FRAMES; h, w = s.size; v, u = np.mgrid[:h, :w].astype(float)
        dx = s.oil * 5 * np.sin(TAU * (t + v / 70)); dy = s.oil * 3 * np.sin(TAU * (t + u / 95))
        c = s.c[np.clip(v + dy, 0, h - 1).astype(int), np.clip(u + dx, 0, w - 1).astype(int)].copy(); a = s.a.copy()
        band = np.maximum(0, np.sin(TAU * (t + (u + 2.2 * v) / 330 + .06 * np.sin(u / 37)))) ** 8
        c += (band * s.oil * 26 * shine)[..., None] * np.array([1, 1.03, 1.1])
        if s.spout:
            for ring in (0, .5):
                q = (t + ring) % 1; low = s.spout[2]; x = s.spout[1].sum(0) @ np.arange(w) / s.spout[1].sum()
                d = ellipse(c.shape, x, low - 30 * s.k, (70 + 90 * q) * s.k, (28 + 42 * q) * s.k)
                c += (np.exp(-((d - 1) / .06) ** 2) * s.oil * 34 * (1 - q) * np.minimum(1, q * 5))[..., None]
        order = sorted(range(len(s.bubbles)), key=lambda i: s.bubbles[i][1])
        for i in order:
            x, y, rx, ry = s.bubbles[i]; q = (t + beat[i]) % 1
            if q < .74:
                g = .18 + .82 * smooth(q / .62) ** .8 + .03 * np.sin(q * 40); art, m, _, _ = s.art[i]
                H, W = max(4, round(art.shape[0] * g)), max(4, round(art.shape[1] * g))
                art, m = R.resize(art, H, W), R.resize(m[..., None].repeat(3, 2), H, W)[..., :1].clip(0, 1) * min(1, q * 12)
                Y, X = int(y + ry * (1 - g) * .5 - H / 2), int(x - W / 2); Y0, X0 = max(Y, 0), max(X, 0)
                p = np.s_[Y0:min(Y + H, h), X0:min(X + W, w)]; z = np.s_[Y0 - Y:min(Y + H, h) - Y, X0 - X:min(X + W, w) - X]
                c[p] = c[p] * (1 - m[z]) + art[z] * m[z]
            else:
                q = (q - .74) / .26; d = ellipse(c.shape, x, y + ry * .4, rx * (.8 + .75 * q), ry * (.55 + .6 * q))
                c += (np.exp(-((d - 1) / .11) ** 2) * s.oil * 75 * (1 - q) ** 1.5)[..., None]
                for j in range(5):              # drops thrown up
                    e = TAU * (j + .3 * i) / 5; X = x + np.cos(e) * rx * (.4 + 1.1 * q); Y = y + np.sin(e) * ry * (.4 + .9 * q) - 3.2 * ry * q * (1 - q)
                    m = np.clip((1.4 - ellipse(c.shape, X, Y, 3.2, 3.2)) * 2, 0, 1) * (q < .85); m = m[..., None]
                    c = c * (1 - m) + np.array([26, 24, 25]) * m; a = np.maximum(a, m[..., 0])
        if s.spout:
            art, m, low = s.spout; g = .86 + .14 * np.sin(TAU * t) + .05 * np.sin(2 * TAU * t + 1)
            from_v = low - (low - v) / g; ok = from_v >= 0; from_v = np.clip(from_v, 0, h - 1.001); i = from_v.astype(int); f = from_v - i
            take = lambda q: q[i, u.astype(int)] * (1 - f if q.ndim == 2 else (1 - f)[..., None]) + q[np.minimum(i + 1, h - 1), u.astype(int)] * (f if q.ndim == 2 else f[..., None])
            m2 = take(m) * ok; art = take(art) + (np.maximum(0, np.sin(TAU * (2 * t - v / 60))) ** 6 * 30)[..., None]
            c = c * (1 - m2[..., None]) + art * m2[..., None]; a = np.maximum(a, m2)
        return c * a[..., None], a


def put(canvas, picture, x, y):
    """Over the canvas, the middle at x, y in original pixels from the middle of the canvas."""
    (C, A), (c, a) = canvas, picture; h, w = a.shape
    x, y = round(A.shape[1] / 2 + x * S * Z - w / 2), round(A.shape[0] / 2 + y * S * Z - h / 2); p = np.s_[y:y + h, x:x + w]
    C[p] = C[p] * (1 - a[..., None]) + c; A[p] = A[p] * (1 - a) + a


RICH = Pool((10, 74, 750, 376), 96, [(195, 188, 46, 26), (513, 170, 40, 24), (409, 255, 66, 38)], ((290, 78, 455, 212), .56))
NORMAL = Pool((762, 134, 1190, 340), 55, [(890, 218, 38, 23), (1041, 201, 21, 14), (1030, 255, 39, 25)])
LOW = Pool((94, 456, 460, 614), 47, [(289, 535, 14, 9)])
EMPTY = Pool((606, 428, 1144, 632), 54, [])
# beside a rig: smaller pools without spout; the ground of the rig hides everything up to about 50 pixels from its middle
SLICK = Pool((762, 134, 1190, 340), 46, [(890, 218, 38, 23), (1041, 201, 21, 14), (1030, 255, 39, 25)])
SMALL = Pool((762, 134, 1190, 340), 30, [(890, 218, 38, 23), (1030, 255, 39, 25)])
STAIN = Pool((94, 456, 460, 614), 32, [(289, 535, 14, 9)])


def picture(state, rig, n):
    size = (150 * S * Z, 190 * S * Z); canvas = np.zeros((*size, 3)), np.zeros(size); y = 6     # the middle of the original picture
    if not rig: put(canvas, {"r": RICH, "n": NORMAL, "l": LOW, "e": EMPTY}[state].frame(n), 0, y)
    elif state == "r":
        put(canvas, SLICK.frame(n), 53, 40); put(canvas, SMALL.frame((n + 7) % FRAMES), -50, 45)
    elif state == "n": put(canvas, SMALL.frame(n), 52, 40)
    elif state == "l": put(canvas, STAIN.frame(n), 52, 40)
    c, a = canvas; h, w = size[0] // Z, size[1] // Z
    c = c.reshape(h, Z, w, Z, 3).mean((1, 3)); a = a.reshape(h, Z, w, Z).mean((1, 3))
    return c.clip(0, 255), a.clip(0, 1)


def main():
    found, blob, show = [], bytearray(), {}
    for state in "rnle":
        for rig in (0, 1):
            if state == "e" and rig: continue           # nothing is left to show
            for n in range(FRAMES if state != "e" else 1):
                c, a = picture(state, rig, n); show[state, rig, n] = c, a
                ys, xs = np.nonzero(a > .02); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                px = np.concatenate([c[y0:y1, x0:x1, ::-1], a[y0:y1, x0:x1, None] * 255], -1)
                px[..., :3] = np.minimum(px[..., :3], px[..., 3:]); px = np.round(px).astype(np.uint8)
                key = ("#oil_%s%d%02d" % (state, rig, n)).encode().ljust(32, b"\0"); v = 0x811C9DC5
                for b in key: v = (v ^ b) * 0x01000193 & 0xFFFFFFFF
                # the original picture is 51 x 32 and has its hot spot at 26, 10
                found.append((v, 32, 1, 0, int(x0) - a.shape[1] // 2 + 26 * S, int(y0) - a.shape[0] // 2 + 10 * S, int(x1 - x0), int(y1 - y0), len(blob)))
                blob.extend(px.tobytes() + bytes(px.shape[0] * px.shape[1]))
    out = struct.pack("<4s4I", b"KHDS", 1, S, len(found), 0x4263A4); head = len(out) + 36 * len(found)
    for f in found: out += struct.pack("<4I4iI", *f[:8], head + f[8])
    open(K.R + "bin/HD/oil_patch.hds", "wb").write(out + blob)
    print("%d pictures, %.1f MB" % (len(found), (len(out) + len(blob)) / 1e6))
    if len(sys.argv) > 1:
        rows = []
        for state in "rnl":
            for rig in (0, 1):
                row = []
                for n in range(0, FRAMES, 4):
                    c, a = show[state, rig, n]; row.append((c + np.array([150, 95, 50]) * (1 - a[..., None]))[(190 if not rig else 380):(430 if not rig else 600), 160:-60])
                rows.append(np.concatenate(row, 1))
        R.write_image(sys.argv[1], np.concatenate(rows, 0))


main()
