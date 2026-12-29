"""A river with ruined bridges for landmark_map.py. Water and the rocks of the banks are cut from the finished map mlti_05, so they look like the rest of the game.

    python art/prototype/river.py mlti_19 preview.png     only the river on plain ground, at a quarter of the size
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K
import make_map as M
import repaint_map as R
import reuse_map as U

DECK = (.33, .358, .293, .315, .515, .381)       # where the middle of the road is on the drawings of bridges.png, from the top
DECKS = {"common/bridges": (.32, .308, .396, .308, .392, .282)}        # the same for other sheets, by the white line
Z, Q = 256, 32            # pixels of a cell in the picture and in the field of distances
SOURCE = "mlti_05"
# places in SOURCE, in cells: left, top, right, bottom. The side is where the land lies
BANKS = {"north": [(19.2, 20.6, 25.4, 22.6), (29.8, 4.2, 33.4, 6)], "south": [(27.2, 14.8, 30.6, 16.2), (28.4, 23, 31.6, 24.4)],
         "west": [(11.2, 11.2, 12.4, 15), (15.6, .1, 16.45, 2.8)], "east": [(14.9, 11.2, 16.05, 15), (19.9, .1, 21, 2.8)]}
WATER = [(41.8, 29.6, 44.9, 32.6)]


def noise(r, h, w, size):
    return R.resize(r.random((h // size + 2, w // size + 2, 3)).astype(np.float32), h, w)[..., 0]


class River:
    def __init__(s, plan, p, h, w):
        s.plan, s.p, s.h, s.w = plan, p, h, w
        r = np.random.default_rng(p["seed"])
        y, x = (np.mgrid[:h * Q, :w * Q].astype(np.float32) + .5) / Q
        d = np.full(y.shape, -99, np.float32)           # cells to the bank, positive in the water
        for kind, wide, points in plan["line"]:
            if kind != "water": continue
            points = [tuple(q) for q in points]
            for i, at in ((0, 1), (-1, -2)):            # on beyond the border of the map
                (a, b), (c, e) = points[i], points[at]
                points.insert(0 if i == 0 else len(points), (a + (a - c) * .5, b + (b - e) * .5))
            for (a, b), (c, e) in zip(points, points[1:]):
                t = np.clip(((x - a) * (c - a) + (y - b) * (e - b)) / ((c - a) ** 2 + (e - b) ** 2), 0, 1)
                d = np.maximum(d, wide / 2 - np.hypot(x - a - t * (c - a), y - b - t * (e - b)))
        def oval(a, b, rx, ry):
            u, v = (x - a) / rx, (y - b) / ry
            q = np.hypot(u, v) + 1e-3
            return (1 - q) * q / np.hypot(u / rx, v / ry).clip(1e-3)
        for kind, *q in plan["blob"]:
            if kind == "water": d = np.maximum(d, oval(*q))
        for q in plan["island"]: d = np.minimum(d, -oval(*q))
        s.d = d + (noise(r, h * Q, w * Q, 40) - .5) * .5 + (noise(r, h * Q, w * Q, 12) - .5) * .22
        cell = lambda m: m.reshape(h, Q, w, Q).mean((1, 3))
        s.wet = cell(s.d > (0 if p.get("beach") else -.3)) > .45
        s.shore = cell(s.d > -.7) > .02
        s.near = s.shore.copy()
        for _, x0, y0, wide in p["bridges"]:
            a, b = int(np.floor(x0 - wide / 2 + .4)), int(np.ceil(x0 + wide / 2 - .4))
            s.wet[y0 - 1:y0 + 1, a:b] = False
            s.near[y0 - 1:y0 + 2, a:b] = True
        for _, x0, y0, long in p.get("crossings", ()):
            a, b = int(np.floor(y0 - long / 2 + .4)), int(np.ceil(y0 + long / 2 - .4))
            s.wet[a:b, x0 - 1:x0 + 1] = False
            s.near[a:b, x0 - 1:x0 + 1] = True

    def paint(s, canvas, r):
        pieces, water = cut()
        H, W = s.h, s.w
        n = water.shape[0]
        if s.p.get("beach"):
            low = R.blur(water, 24).mean(-1, keepdims=True) - water.mean(-1, keepdims=True)
            water = water * (1 + np.clip(low - 7, 0, None) / water.mean(-1, keepdims=True).clip(8))       # the source has small dark reeds, the open sea has none
            land = R.blur((s.d < 0).astype(np.float32)[..., None], Q * .55)      # not from s.d: where two lines of water meet that is small far from the coast
        fine = (noise(r, n, n, 26) - .5) * .5 + (noise(r, n, n, 7) - .5) * .5
        # the water, and a darker strip under the northern bank
        for y in range(H):
            row = slice(max(y * Q - 1, 0), min(y * Q + Q + 1, H * Q))
            if not (s.d[row] > -.6).any(): continue
            cols = np.flatnonzero((s.d[row] > -.6).any(0))
            x0, x1 = cols[0] // Q, cols[-1] // Q + 1
            big = lambda f: R.resize(np.repeat(f[y * Q:y * Q + Q, x0 * Q:x1 * Q, None], 3, 2).astype(np.float32), Z, (x1 - x0) * Z)[..., :1]
            above = np.roll(s.d, Q // 2, 0)
            above[:Q // 2] = s.d[:Q // 2]
            m, dark = np.clip(big(s.d) * 7 + 2.4, 0, 1), np.clip(big(-above) * 2.5, 0, 1) * .3
            tex = water[np.arange(y * Z, y * Z + Z) % n][:, np.arange(x0 * Z, x1 * Z) % n]
            part = canvas[y * Z:y * Z + Z, x0 * Z:x1 * Z]
            if s.p.get("beach"):
                part[:] = s.beach(part.astype(np.float32), tex.astype(np.float32), big(s.d), big(land[..., 0]), fine[np.arange(y * Z, y * Z + Z) % n][:, np.arange(x0 * Z, x1 * Z) % n, None])
                continue
            part[:] = np.clip(part * (1 - m) + tex * (1 - dark) * m + .5, 0, 255)
        if s.p.get("beach"):
            for only in (False, True):
                for q in s.p["bridges"]: s.bridge(canvas, *q, deck_only=only)
            for q in s.p.get("crossings", ()): s.crossing(canvas, *q)
            return
        # rocks along the bank
        gy, gx = np.gradient(R.blur(np.repeat(s.d[..., None], 3, 2), 6)[..., 0])
        edge = (s.d > 0) != np.roll(s.d > 0, 1, 1)
        edge |= (s.d > 0) != np.roll(s.d > 0, 1, 0)
        edge[0] = edge[:, 0] = False
        places = []
        for y, x in np.argwhere(edge):
            v, u = gy[y, x], gx[y, x]               # towards the water
            side = ("north" if v > 0 else "south") if abs(v) > abs(u) * (.75 if v > 0 else .9) else ("west" if u > 0 else "east")
            places.append((y / Q, x / Q, side))
        r.shuffle(places)
        chosen, grid = [], {}
        lines = [(min(a, c), min(b, d), max(a, c), max(b, d)) for line in s.p.get("road", s.plan["road"]) for (a, b), (c, d) in zip(line, line[1:])]
        for y, x, side in places:
            y, x = float(y), float(x)
            if any(np.hypot(max(a - x, 0, x - c), max(b - y, 0, y - d)) < 1.05 for a, b, c, d in lines): continue       # none on a road
            i, j = int(y), int(x)
            if any(np.hypot(y - a, x - b) < .4 for u in (i - 1, i, i + 1) for v in (j - 1, j, j + 1) for a, b in grid.get((u, v), ())): continue
            grid.setdefault((i, j), []).append((y, x))
            chosen.append((y, x, side))
        bridges = sorted(s.p["bridges"], key=lambda q: q[2])
        for y, x, side in sorted(chosen):
            while bridges and y > bridges[0][2] + .75: s.bridge(canvas, *bridges.pop(0))       # the bank in front of a bridge covers its foot
            picture, alpha = pieces[side][r.integers(len(pieces[side]))]
            h, w = alpha.shape
            along = int(.95 * Z)
            if side in ("north", "south"):
                b = r.integers(0, w - along)
                picture, alpha = picture[:, b:b + along], alpha[:, b:b + along]
                top = y * Z - (h * .7 if side == "north" else h * .4)
                left = x * Z - along / 2
            else:
                a = r.integers(0, h - along)
                picture, alpha = picture[a:a + along], alpha[a:a + along]
                top, left = y * Z - along / 2, x * Z - w * (.65 if side == "west" else .35)
            top, left = beside(lines, y, x, top / Z, left / Z, alpha.shape[0] / Z, alpha.shape[1] / Z)
            stamp(canvas, picture, alpha * ends(along, side in ("north", "south"))[:alpha.shape[0], :alpha.shape[1]], top, left)
        for q in bridges: s.bridge(canvas, *q)
        for q in s.p["bridges"]: s.bridge(canvas, *q, deck_only=True)       # no rocks on the road

    def beach(s, sand, tex, d, land, fine):
        """A flat coast of sand: wet and darker towards the water, which is shallow and lighter at first, with remains of foam. d: cells to the bank, positive in the water; land: share of land around."""
        e = d + fine * .16
        wet = np.clip(1 - np.abs(e + .02) / .42, 0, 1) * (e < .1)
        sand = sand * (1 - .34 * wet)
        grey = tex.mean(-1, keepdims=True)
        tex = (grey + (tex - grey) * .62) * np.array([.72, .74, .72], np.float32)        # dull like the ruins
        shallow = np.clip(land * 2 + fine * .1, 0, 1) ** 1.2
        tex = tex * (1 - .42 * shallow) + np.array([116, 104, 82], np.float32) * .42 * shallow
        foam = np.clip(1 - np.abs(e - .07) / .05, 0, 1) * np.clip((fine + .05) * 6, 0, 1) * .4
        tex = tex * (1 - foam) + np.array([168, 166, 150], np.float32) * foam
        m = np.clip(e * 14 + .5, 0, 1)
        return np.clip(sand * (1 - m) + tex * m + .5, 0, 255)

    def tone(s, canvas, x, y, wide):
        """Colour of the road beside a bridge."""
        found = []
        for side in (-1, 1):
            for k in range(3):
                a, b = int((y - .3) * Z), int((x + side * (wide / 2 + .5 + k * .5)) * Z)
                q = canvas[a:a + int(.6 * Z), max(b - 40, 0):b + 40].reshape(-1, 3).astype(np.float32)
                if not q.size: continue
                grey = q[np.ptp(q, axis=1) < 34]
                if len(grey) > len(q) * .4: found.append(np.median(grey, 0))
        return np.mean(found, 0) if found else None

    def bridge(s, canvas, i, x, y, wide, deck_only=False):
        path = K.R + "art/design/scenery/%s.png" % (s.p.get("sheet") or s.p["plan"] + "/bridges")
        if not os.path.exists(path): return print("  no bridges.png yet")
        sheet = R.read_image(path)[..., :3]
        h, w = sheet.shape[:2]
        q = sheet[h * (i // 3) // 2:h * (i // 3 + 1) // 2, w * (i % 3) // 3:w * (i % 3 + 1) // 3].astype(np.float32)
        green = q[..., 1] - np.maximum(q[..., 0], q[..., 2])
        a = 1 - np.clip((green - 12) / 50, 0, 1)
        q[..., 1] = np.minimum(q[..., 1], np.maximum(q[..., 0], q[..., 2]) + 4)
        if i == 5 and not s.p.get("sheet"):              # embers of the drawing: burnt black, nothing still glows after decades
            glow = np.clip((q[..., 0] - q[..., 2] - 45) / 30, 0, 1)[..., None]
            q = q * (1 - glow) + q.min(-1, keepdims=True) * np.array([1.05, 1, .95], np.float32) * glow
        solid = a > .5
        rows, cols = np.flatnonzero(solid.mean(1) > .04), np.flatnonzero(solid.mean(0) > .04)
        q, a = q[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1], a[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
        k = wide * Z / a.shape[1]
        hh, ww = int(a.shape[0] * k), int(wide * Z)
        q, a = R.resize(q, hh, ww), R.resize(np.repeat(a[..., None], 3, 2), hh, ww)[..., 0]
        deck = DECKS.get(s.p.get("sheet"), DECK)[i] * hh
        # the deck takes the colour of the road; its ends are worn off unevenly and lie under earth, the parapets break off before
        rr = np.random.default_rng(31 + i)
        road = s.tone(canvas, x, y, wide)
        middle = np.abs(np.arange(hh) - deck)[:, None] / Z
        face = q[int(deck - .25 * Z):int(deck + .25 * Z), ww // 4:-ww // 4].reshape(-1, 3)
        if road is not None: q = q * (1 + (road / np.median(face, 0) - 1) * .8)
        if s.p.get("sheet") and road is not None:       # parapets and sand of the modern bridges muted
            grey = q.mean(-1, keepdims=True)
            m = np.clip((grey - np.mean(road) * 1.15) / 40, 0, 1)
            q = q * (1 - m) + (grey + (q - grey) * .75) * np.array([.76, .75, .7], np.float32) * m
        along = np.minimum(np.arange(ww), np.arange(ww)[::-1])[None] / Z
        wear = np.clip((R.resize(rr.random((hh // 60 + 3, ww // 60 + 3, 3)).astype(np.float32), hh, ww)[..., 0] - .5) * .75
                       + (R.resize(rr.random((hh // 14 + 3, ww // 14 + 3, 3)).astype(np.float32), hh, ww)[..., 0] - .5) * .35, -.6, .6)
        outer = np.clip((middle - .36) / .12, 0, 1)
        fade = np.clip((along - .28 - .22 * outer + wear * .7) * (2.6 + 5 * outer), 0, 1)
        dust = np.clip(1 - (along - .3 + wear) / .85, 0, 1) * np.clip(.35 + wear, 0, 1)
        top, left = y * Z - deck, x * Z - ww / 2
        # nothing below the deck stands on dry land
        v = np.clip((np.arange(hh) / Z + (top / Z)) * Q, 0, s.h * Q - 1).astype(int)
        u = np.clip((np.arange(ww) / Z + (left / Z)) * Q, 0, s.w * Q - 1).astype(int)
        over = R.resize(np.repeat(np.clip(s.d[np.ix_(v[::8], u[::8])] * 5 + 3, 0, 1)[..., None], 3, 2), hh, ww)[..., 0]
        modern = bool(s.p.get("sheet"))
        under = np.arange(hh)[:, None] > deck + (.2 if modern and i == 2 else .17) * ww
        if modern:      # what is wider than the road breaks off unevenly on the bank: no step beside the road, no straight end of a parapet on the grass
            near = R.resize(np.repeat(np.clip(s.d[np.ix_(v[::8], u[::8])] * 4 + 1.4 + wear[::8, ::8] * 2.2, 0, 1)[..., None], 3, 2), hh, ww)[..., 0]
            wider = np.clip((middle - .38 + wear * .12) / .06, 0, 1)
            fade, over = fade * (1 - wider) + np.minimum(fade, near) * wider, over * (1 - wider) + near * wider
        fade, dust = np.maximum(fade, over), dust * (1 - over)       # over the water the deck is whole
        a = np.where(under, a * np.clip(over, 0, 1), a)
        if modern:      # piers stand in the water, not on the bank, and their feet vanish under it along an uneven line
            wet = R.resize(np.repeat(np.clip(s.d[np.ix_(v[::8], u[::8])] * 6 + 1, 0, 1)[..., None], 3, 2), hh, ww)[..., 0]
            foot = np.where((a > .5).any(0), hh - 1 - (a > .5)[::-1].argmax(0), 0)
            a = np.where(under, a * wet * np.clip((foot[None] - np.arange(hh)[:, None]) / Z / .24 + wear * .9, 0, 1), a)
        if deck_only: a = np.where(np.arange(hh)[:, None] < deck + .12 * ww, a, 0)
        else: stamp(canvas, np.zeros_like(q), np.clip(a, 0, 1) * fade * (np.where(np.arange(hh)[:, None] > deck + .1 * ww, .3 * wet, .35) if modern else .35), top + 45 * Z / 256, left + 25 * Z / 256)
        stamp(canvas, q, np.clip(a, 0, 1) * fade * (1 - dust * .75), top, left)
        if deck_only and Z > 100:       # small rubble of the parapets at the ends
            for _ in range(80 if modern else 46):
                side = rr.integers(2)
                u = rr.uniform(-.25, .75) * Z
                b = left + (u if side else ww - u)
                a = top + deck + rr.choice([-1, 1]) * rr.uniform(.4, .72) * Z
                if modern: a, b = top + deck + (rr.uniform(.44, .2 * wide) if rr.random() < .6 else -rr.uniform(.44, .13 * wide)) * Z, left + (rr.uniform(-.1, .24 * wide) * Z if side else ww - rr.uniform(-.1, .24 * wide) * Z)
                if modern and s.d[min(int(a / Z * Q), s.h * Q - 1), min(int(b / Z * Q), s.w * Q - 1)] > -.05: continue       # not in the water
                n = int(rr.uniform(.035, .1) * Z)
                yy, xx = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
                t = rr.uniform(0, 3.1)
                m = np.clip((1 - np.maximum(np.abs(xx * np.cos(t) + yy * np.sin(t)) * 1.3, np.abs(yy * np.cos(t) - xx * np.sin(t)) * 1.7)) * n / 3, 0, 1)
                stone = np.array([116, 106, 90], np.float32) * rr.uniform(.6, 1.05) * (1.1 - .35 * (xx + yy))[..., None]
                stamp(canvas, np.zeros((n, n, 3), np.float32), m * .5, a + n * .3, b + n * .3)
                stamp(canvas, stone, m, a, b)


    def crossing(s, canvas, i, x, y, long):
        """A bridge that runs north to south, only for maps with a flat bank (beach). One sees the deck, both parapets and the heads of the piers, no arches. x: middle of the road, y: middle, long: length in cells."""
        sheet = R.read_image(K.R + "art/design/scenery/common/bridges-ns.png")[..., :3]
        w = sheet.shape[1]
        q = sheet[:, w * i // 4:w * (i + 1) // 4].astype(np.float32)
        a = 1 - np.clip((q[..., 1] - np.maximum(q[..., 0], q[..., 2]) - 12) / 50, 0, 1)
        q[..., 1] = np.minimum(q[..., 1], np.maximum(q[..., 0], q[..., 2]) + 4)
        rows, cols = np.flatnonzero((a > .5).mean(1) > .1), np.flatnonzero((a > .5).mean(0) > .04)
        cut = (rows[-1] - rows[0]) // 25                  # without the row of stones across both ends
        q, a = q[rows[0] + cut:rows[-1] + 1 - cut, cols[0]:cols[-1] + 1], a[rows[0] + cut:rows[-1] + 1 - cut, cols[0]:cols[-1] + 1]
        hh, ww = int(long * Z), int(1.82 * Z)
        q, a = R.resize(q, hh, ww), R.resize(np.repeat(a[..., None], 3, 2), hh, ww)[..., 0]
        third = slice(int(ww * .4), int(ww * .6))
        line = third.start + int(q[:, third].mean((0, 2)).argmax())        # the white line lies on that of the road
        rr = np.random.default_rng(61 + i)
        top, left = y * Z - hh / 2, x * Z - line
        found = []                                   # colour of the road at both ends
        for side in (-1, 1):
            b = int((y + side * (long / 2 + .8)) * Z)
            part = canvas[max(b - Z // 3, 0):b + Z // 3, int((x - .3) * Z):int((x + .3) * Z)].reshape(-1, 3).astype(np.float32)
            grey = part[np.ptp(part, axis=1) < 34]
            if len(grey) > len(part) * .4: found.append(np.median(grey, 0))
        middle = np.abs(np.arange(ww) - line)[None] / Z
        if found:
            road, grey = np.mean(found, 0), q.mean(-1, keepdims=True)
            q = q * (1 + (road / np.median(q[hh // 4:-hh // 4, int(line - .3 * Z):int(line + .3 * Z)].reshape(-1, 3), 0) - 1) * .8)
            m = np.clip((grey - road.mean() * 1.15) / 40, 0, 1) * (middle > .4)[..., None]
            q = q * (1 - m) + (grey + (q - grey) * .75) * np.array([.76, .75, .7], np.float32) * m
        rough = lambda n, k: (R.resize(rr.random((hh // n + 3, ww // n + 3, 3)).astype(np.float32), hh, ww)[..., 0] - .5) * k
        wear = np.clip(rough(60, .75) + rough(14, .35), -.6, .6)
        v = np.clip((np.arange(hh) / Z + top / Z) * Q, 0, s.h * Q - 1).astype(int)
        u = np.clip((np.arange(ww) / Z + left / Z) * Q, 0, s.w * Q - 1).astype(int)
        water = lambda k, c: R.resize(np.repeat(np.clip(s.d[np.ix_(v[::8], u[::8])] * k + c + wear[::8, ::8] * 2.2, 0, 1)[..., None], 3, 2), hh, ww)[..., 0]
        along = np.minimum(np.arange(hh), np.arange(hh)[::-1])[:, None] / Z
        fade = np.clip((along - .28 + wear * .7) * 2.6, 0, 1)
        dust = np.clip(1 - (along - .3 + wear) / .85, 0, 1) * np.clip(.35 + wear, 0, 1)
        over = water(5, 3)
        fade, dust = np.maximum(fade, over), dust * (1 - over)               # over the water the deck is whole
        wider = np.clip((middle - .47 + wear * .1) / .06, 0, 1)               # the parapets break off on the bank, the heads of the piers stand in the water
        heads = np.clip((middle - .68) / .05, 0, 1)
        fade = fade * (1 - wider) + np.minimum(fade, water(3.5, 1.15)) * wider * (1 - heads) + water(6, -.6) * wider * heads
        a = np.clip(a, 0, 1) * fade
        stamp(canvas, np.zeros_like(q), a * water(6, 0) * .42, top + .2 * Z, left + .2 * Z)
        stamp(canvas, q, a * (1 - dust * .75), top, left)
        for _ in range(130 if Z > 100 else 0):       # rubble of the parapets on the banks
            u, side = rr.choice([-1, 1]) * rr.uniform(.44, .95), rr.integers(2)
            b, c = (x + u) * Z, top + (rr.uniform(-.1, 1.3) * Z if side else hh - rr.uniform(-.1, 1.3) * Z)
            if s.d[min(max(int(c / Z * Q), 0), s.h * Q - 1), min(int(b / Z * Q), s.w * Q - 1)] > -.05: continue
            n = int(rr.uniform(.035, .1) * Z)
            yy, xx = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
            t = rr.uniform(0, 3.1)
            m = np.clip((1 - np.maximum(np.abs(xx * np.cos(t) + yy * np.sin(t)) * 1.3, np.abs(yy * np.cos(t) - xx * np.sin(t)) * 1.7)) * n / 3, 0, 1)
            stamp(canvas, np.zeros((n, n, 3), np.float32), m * .5, c + n * .3, b + n * .3)
            stamp(canvas, np.array([116, 106, 90], np.float32) * rr.uniform(.6, 1.05) * (1.1 - .35 * (xx + yy))[..., None], m, c, b)


def beside(lines, y, x, top, left, h, w, room=.62):
    """A rock that stands beside a road but whose picture reaches over it is moved off the road. In cells, the result in pixels."""
    for a, b, c, d in lines:
        if left + w < a - room or left > c + room or top + h < b - room or top > d + room: continue
        if b == d: top = b + room if y > b else b - room - h
        else: left = a + room if x > a else a - room - w
    return top * Z, left * Z


def whole(a):
    """Without the small separate bits, such as stones in the water."""
    t = 8
    h, w = -(-a.shape[0] // t), -(-a.shape[1] // t)
    m = np.pad(a, ((0, h * t - a.shape[0]), (0, w * t - a.shape[1]))).reshape(h, t, w, t).mean((1, 3)) > .25
    keep = np.zeros((h, w), bool)
    while m.any():
        todo = [tuple(np.argwhere(m)[0])]
        m[todo[0]] = False
        for y, x in todo:
            for i in range(max(y - 1, 0), min(y + 2, h)):
                for j in range(max(x - 1, 0), min(x + 2, w)):
                    if m[i, j]:
                        m[i, j] = False
                        todo.append((i, j))
        if len(todo) > 60: keep[tuple(np.array(todo).T)] = True
    grown = keep.copy()
    for i in (-1, 0, 1):
        for j in (-1, 0, 1): grown |= np.roll(keep, (i, j), (0, 1))
    return np.repeat(np.repeat(grown, t, 0), t, 1)[:a.shape[0], :a.shape[1]]


def ends(n, across):
    e = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / (Z * .12), 0, 1)
    return e[None] if across else e[:, None]


def stamp(canvas, picture, alpha, top, left):
    top, left = int(top), int(left)
    h, w = alpha.shape
    a, b, c, d = max(-top, 0), max(-left, 0), min(h, canvas.shape[0] - top), min(w, canvas.shape[1] - left)
    if c <= a or d <= b: return
    part, m = canvas[top + a:top + c, left + b:left + d], alpha[a:c, b:d, None]
    part[:] = np.clip(part * (1 - m) + picture[a:c, b:d] * m + .5, 0, 255)


packs_of = {}


def region_of(name, x0, y0, x1, y1):
    """A part of a finished map, in cells."""
    if name not in packs_of:
        files, refs = M.read_refs(name)[:2]
        packs_of[name] = refs, [[q.pixels for q in U.read_pack(f)] for f in files]
    refs, packs = packs_of[name]
    a, b, c, d = int(y0 * 2), int(x0 * 2), int(np.ceil(y1 * 2)), int(np.ceil(x1 * 2))
    library, src, first = [], refs[a:c, b:d].copy(), {}
    for f in np.unique(src[..., 0]):
        first[f] = len(library)
        library += packs[f]
    at = np.stack([np.vectorize(first.get)(src[..., 0]) + src[..., 1], src[..., 2], src[..., 3]], -1)
    out = U.paste(np.zeros(((c - a) * U.HT, (d - b) * U.HT, 3), np.uint8), at, library, True)
    return out[int(y0 * Z) - a * U.HT:int(y1 * Z) - a * U.HT, int(x0 * Z) - b * U.HT:int(x1 * Z) - b * U.HT].astype(np.float32)


def cut():
    """The rocks of the banks with their transparency, and water that can be repeated."""
    region = lambda *box: region_of(SOURCE, *box)
    pieces = {}
    for side, boxes in BANKS.items():
        pieces[side] = []
        for box in boxes:
            q = region(*box)
            s = R.blur(q, 2)
            red, green, blue = s[..., 0], s[..., 1], s[..., 2]
            dark = s.mean(-1) < 42
            rock = ((green > red * .68) & (blue < green * .9)) | dark
            a = np.clip(R.blur(np.repeat(rock[..., None].astype(np.float32), 3, 2), 5)[..., 0] * 2.2 - .5, 0, 1)
            # only the band of the bank
            axis = 1 if side in ("north", "south") else 0
            band = np.flatnonzero((a > .5).mean(axis) > .12)
            lo, hi = band[0], band[-1] + 1
            q, a = (q[lo:hi], a[lo:hi]) if axis == 1 else (q[:, lo:hi], a[:, lo:hi])
            a = a * whole(a)
            e = np.clip(np.minimum(np.arange(hi - lo) + 1, np.arange(hi - lo)[::-1] + 1) / 14, 0, 1)
            a = a * (e[:, None] if axis == 1 else e[None])
            pieces[side].append((q, a))
    r, n = np.random.default_rng(5), 10 * Z
    total, weight, b = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 1), np.float32), int(1.7 * Z)
    source = [region(*q) for q in WATER]
    v = np.clip(np.minimum(np.arange(b), np.arange(b)[::-1]) / (Z * .3), 0, 1) ** 2 + 1e-4
    for y in range(0, n, Z):
        for x in range(0, n, Z):
            q = source[r.integers(len(source))]
            i, j = r.integers(q.shape[0] - b), r.integers(q.shape[1] - b)
            ys, xs = np.arange(y, y + b) % n, np.arange(x, x + b) % n
            m = (v[:, None] * v[None])[..., None]
            total[np.ix_(ys, xs)] += q[i:i + b, j:j + b] * m
            weight[np.ix_(ys, xs)] += m
    return pieces, total / weight


if __name__ == "__main__":
    import landmark_map as L
    p = L.MAPS[sys.argv[1]]
    plan = json.load(open(L.PLANS + p["plan"] + ".json"))
    canvas = np.empty((50 * Z, 50 * Z, 3), np.uint8)
    canvas[:] = 117, 66, 30
    s = River(plan, p, 50, 50)
    s.paint(canvas, np.random.default_rng(1))
    small = canvas[::4, ::4].copy()
    for y, x in np.argwhere(s.wet): small[y * 64 + 28:y * 64 + 36, x * 64 + 28:x * 64 + 36] = 255, 0, 0
    R.write_image(sys.argv[2], small)
    if len(sys.argv) > 3: R.write_image(sys.argv[3], canvas[12 * Z:20 * Z, 23 * Z:33 * Z])
