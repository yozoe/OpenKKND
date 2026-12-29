"""Different kinds of ground for landmark_map.py, so that a map is not one plain of sand: dry grass, meadow, bare earth and the paving of a city.

A plan says where: ground=dict(grass=[(x, y, rx, ry), ...], paving=[...], banks=4) in cells; banks is how far the grass reaches from the river.
As in the original maps, sand goes with the dry olive grass of the desert plateaus (grass), and bright meadow only with grey-brown earth.
Grass, meadow and earth come from finished maps, the paving from art/design/scenery/<plan>/paving.png. The textures repeat every six cells, so that whole
tiles of one kind are the same and are stored only once.
"""
import os
import numpy as np
import kknd_assets as K
import repaint_map as R

Z, Q, N = 256, 16, 6        # pixels of a cell, points of a cell in the fields, cells until a texture repeats


def textures(region, plan, spec):
    """region(name, x0, y0, x1, y1): a part of a finished map in cells."""
    r = np.random.default_rng(11)
    def woven(sources, size):
        n, b = N * Z, int(size * Z)
        total, weight = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 1), np.float32)
        v = np.clip(np.minimum(np.arange(b), np.arange(b)[::-1]) / (Z * .35), 0, 1) ** 2 + 1e-4
        m = (v[:, None] * v[None])[..., None]
        # only the plainest pieces: a stone or a bare spot would be repeated all over the map
        tries = [(q, r.integers(q.shape[0] - b + 1), r.integers(q.shape[1] - b + 1)) for q in sources for _ in range(150)]
        small = [q[i:i + b, j:j + b][:b // 16 * 16, :b // 16 * 16].reshape(b // 16, 16, b // 16, 16, 3).mean((1, 3)) for q, i, j in tries]
        usual = np.median(np.concatenate([s.reshape(-1, 3) for s in small]), 0)
        order = np.argsort([np.abs(s - usual).max() for s in small])
        clean = [tries[i] for i in order[:14]]
        for y in range(0, n, Z):
            for x in range(0, n, Z):
                q, i, j = clean[r.integers(len(clean))]
                at = np.ix_(np.arange(y, y + b) % n, np.arange(x, x + b) % n)
                total[at] += q[i:i + b, j:j + b] * m
                weight[at] += m
        return total / weight
    result = {kind: woven([region(*q) for q in boxes], 1.8) for kind, boxes in PLACES.items() if spec.get(kind)}
    if "grass" in result: result["grass"] *= .9        # stands out a little more from the red sand
    path = K.R + "art/design/scenery/%s/paving.png" % spec.get("slabs", plan)
    if os.path.exists(path):
        q = R.resize(R.read_image(path)[..., :3].astype(np.float32), N * Z, N * Z)
        # the opposite borders have to fit: a strip is blended with the other side
        for axis in (0, 1):
            q = np.swapaxes(q, 0, axis)
            e, half = Z // 2, np.roll(q, N * Z // 2, 0)
            w = np.clip(np.minimum(np.arange(N * Z), np.arange(N * Z)[::-1]) / e, 0, 1)[:, None, None]
            q = np.swapaxes(q * w + half * (1 - w), 0, axis)
        result["paving"] = q
    return {k: np.clip(v + .5, 0, 255).astype(np.uint8) for k, v in result.items()}


PLACES = {"sand": [("mlti_13", 18, 0, 21, 3), ("mlti_13", 25, 0, 28, 3), ("mlti_13", 46, 0, 49, 3), ("mlti_13", 3, 2, 6, 5), ("mlti_13", 16, 6, 19, 9), ("mlti_13", 2, 8, 5, 11)],
          "grass": [("mlti_11", 3, 7, 6, 10), ("mlti_11", 12, 11, 15, 14), ("mlti_08", 1, 5, 4, 8), ("mlti_02", 4, 17, 7, 20)],
          "meadow": [("surv_07", 37, 14.6, 41, 17), ("surv_07", 62, 18, 68, 21.6), ("surv_07", 83, 15.5, 88, 21)],
          "earth": [("surv_07", 56.5, 4.5, 60, 6.6), ("surv_07", 77.5, 4.6, 80.5, 7.4), ("surv_07", 30.4, 9.4, 33.6, 11.4)]}


def noise(r, h, w, size):
    return R.resize(r.random((h // size + 3, w // size + 3, 3)).astype(np.float32), h, w)[..., 0]


def sandy(before, busy, j, i, usual):
    """In a cell with a house, trees or a road: where its sand is, and how much light falls on it (their shadows). None for a plain cell."""
    if not busy[j, i]: return None, None
    e = 16
    a, b, c, d = max(j * Z - e, 0), max(i * Z - e, 0), min(j * Z + Z + e, before.shape[0]), min(i * Z + Z + e, before.shape[1])
    q = R.blur(before[a:c, b:d].astype(np.float32), 1.5)
    light = q.sum(-1) + 1
    away = np.hypot(q[..., 0] / light - usual[0] / usual.sum(), q[..., 2] / light - usual[2] / usual.sum())
    s = np.clip((.075 - away) / .03, 0, 1) * np.clip((light / usual.sum() - .16) / .1, 0, 1)
    s = np.clip(R.blur(np.repeat(s[..., None], 3, 2), 5)[..., :1] * 2.6 - 1.3, 0, 1)       # no single dots inside a house
    at = np.s_[j * Z - a:j * Z - a + Z, i * Z - b:i * Z - b + Z]
    return s[at], np.clip(R.blur(np.repeat(light[..., None], 3, 2), 3)[..., :1][at] / usual.sum(), .3, 1)


def tufts(tex):
    """-1 to 1: where the texture has grass or lumps, so that a border ends in them and not in a haze. Repeats like the texture."""
    q = tex.astype(np.float32)
    f = q[..., 1] - q[..., 0] * .9 + (q.mean() - q.mean(-1)) * .3
    f = np.pad(f, 16, mode="wrap")
    f = R.blur(np.repeat(f[..., None], 3, 2), 3)[..., 0] - R.blur(np.repeat(f[..., None], 3, 2), 60)[..., 0]
    f = f[16:-16, 16:-16]
    order = np.sort(f[::7, ::7].ravel())
    return (np.searchsorted(order, f) / len(order) * 2 - 1).astype(np.float32)


SLABS = 10      # in a side of the texture of the paving


def joints(tex):
    """Where the first joint of the slabs is, in pixels."""
    dark, step = tex.astype(np.float32).mean(-1), N * Z / SLABS
    return [min(range(int(step)), key=lambda o: dark.mean(axis)[(o + np.arange(SLABS) * step).astype(int) % (N * Z)].mean()) for axis in (1, 0)]


def slabs(big, t, d, j, i, phase, lost, sand, worn=0):
    """The paving ends with whole slabs: near the border some are missing, those left are chipped and partly under sand."""
    step = N * Z / SLABS
    # places within the whole picture; the grid begins anew with every repeat of the texture
    y, x = np.arange(j * Z, j * Z + Z), np.arange(i * Z, i * Z + Z)
    v, u = (y - phase[0]) / step, (x - phase[1]) / step
    a, b = np.floor(v).astype(int), np.floor(u).astype(int)
    row, col = (((a + .5) * step + phase[0]) / Z * Q).astype(int).clip(0, d.shape[0] - 1), (((b + .5) * step + phase[1]) / Z * Q).astype(int).clip(0, d.shape[1] - 1)
    inside = d[np.ix_(row, col)]                                            # of the middle of the slab
    chance = lost[np.ix_(a % lost.shape[0], b % lost.shape[1])]
    there = inside > (chance - .5) * .9
    v, u = (v - a)[:, None], (u - b)[None]
    rim = np.minimum(np.minimum(v, 1 - v), np.minimum(u, 1 - u)) * step     # from the edge of the slab, in pixels
    f = sand[(j % N) * Z:(j % N) * Z + Z, (i % N) * Z:(i % N) * Z + Z]      # 0 to 1
    # sand lies on it in patches with clear borders, more of them towards the border, where big in cells falls to 0; broken corners
    left = np.clip(.12 + np.clip(big, -.3, 1.2) * .85, 0, 1.1 - worn)       # worn: patches of sand in the middle as well
    m = np.clip((left - f) * 14 + .5, 0, 1) * np.clip((rim - 16 * np.clip(1 - left, 0, 1) * f) / 3 + .4, 0, 1) * there
    return np.where(there & (left > 1.04), 1, m)[..., None], t


def patches():
    """Noise from 0 to 1, evenly spread, that repeats like the textures."""
    r, total = np.random.default_rng(41), 0
    for size, weight in ((90, 1), (34, .7), (12, .4), (5, .2)):
        q = np.pad(r.random((N * Z // 8,) * 2).astype(np.float32), 64, mode="wrap")
        q = R.blur(np.repeat(q[..., None], 3, 2), size / 16)[64:-64, 64:-64, 0]
        q = np.pad(q, 2, mode="wrap")
        q = R.resize(np.repeat(q[..., None], 3, 2), (N * Z // 8 + 4) * 8, (N * Z // 8 + 4) * 8)[16:-16, 16:-16, 0]
        total = total + (q - q.mean()) / q.std() * weight
    return (np.searchsorted(np.sort(total[::5, ::5].ravel()), total) / total[::5, ::5].size).astype(np.float32)


def lay(canvas, spec, plan, busy, river, region, r):
    """Paints the kinds of ground over the plain sand. Returns the picture with nothing but the sand renewed. busy: cells with roads, trees and houses, where only the sand between them is replaced."""
    before = canvas.copy()
    usual = np.median(np.concatenate([before[y * Z:y * Z + Z:16, x * Z:x * Z + Z:16].reshape(-1, 3) for y, x in np.argwhere(~busy)[::7]]), 0).astype(np.float32)
    H, W = busy.shape
    y, x = (np.mgrid[:H * Q, :W * Q].astype(np.float32) + .5) / Q
    rough = (noise(r, H * Q, W * Q, 60) - .5) * 1.7 + (noise(r, H * Q, W * Q, 22) - .5) * 1.1 + (noise(r, H * Q, W * Q, 7) - .5) * .4
    kinds = textures(region, plan, spec)
    for kind in ("sand", "earth", "meadow", "grass", "paving"):
        if kind not in kinds: continue
        edge = tufts(kinds[kind]) if kind != "paving" else None
        phase = joints(kinds[kind]) if kind == "paving" else None
        over = patches() if kind == "paving" else None
        lost = np.random.default_rng(23).random((H * 2 + 2, W * 2 + 2))
        d = np.full(x.shape, -99, np.float32)          # cells to the border, positive inside
        for a, b, rx, ry, *corners in spec.get(kind, ()) if kind != "sand" else ():          # corners: 2 an ellipse, more towards a rectangle
            e = corners[0] if corners else 2
            q = (np.abs((x - a) / rx) ** e + np.abs((y - b) / ry) ** e) ** (1 / e)
            d = np.maximum(d, (1 - q) * min(rx, ry))
        if kind in ("meadow", "grass") and river is not None and spec.get("banks"):
            full = R.resize(np.repeat(river.d[..., None], 3, 2), H * Q, W * Q)[..., 0]
            d = np.maximum(d, spec["banks"] + full)
        if kind == "sand": d[:] = 99           # everywhere: one weave without the seams between the cells of the original
        else: d = d + rough * (.8 if kind == "paving" else 1.6)
        tex = kinds[kind]
        for j in range(H):
            row = d[max(j * Q - 1, 0):j * Q + Q + 1]
            cols = np.flatnonzero((row > -.85).any(0))
            if not len(cols): continue
            for i in range(cols[0] // Q, cols[-1] // Q + 1):
                part = d[j * Q:j * Q + Q, i * Q:i * Q + Q]
                if part.max() < -.85: continue
                at = np.s_[j * Z:j * Z + Z, i * Z:i * Z + Z]
                t = tex[(j % N) * Z:(j % N) * Z + Z, (i % N) * Z:(i % N) * Z + Z]
                sand, light = sandy(before, busy, j, i, usual)
                if part.min() > (.95 if kind != "paving" else 99 if spec.get("worn") else 1.15) and sand is None:
                    canvas[at] = t
                    continue
                a, b, c, e = max(j * Q - 4, 0), max(i * Q - 4, 0), min(j * Q + Q + 4, H * Q), min(i * Q + Q + 4, W * Q)
                big = R.resize(np.repeat(d[a:c, b:e, None], 3, 2), (c - a) * Z // Q, (e - b) * Z // Q)[..., :1]
                big = big[(j * Q - a) * Z // Q:, (i * Q - b) * Z // Q:][:Z, :Z]
                if kind == "paving": m, t = slabs(big[..., 0], t, d, j, i, phase, lost, over, spec.get("worn", 0))
                else:       # single tufts first, then more and more of them
                    m = np.clip((big + .1 + edge[(j % N) * Z:(j % N) * Z + Z, (i % N) * Z:(i % N) * Z + Z, None] * .62) * 5 + .5, 0, 1)
                if sand is not None: m, t = m * sand, t * light
                canvas[at] = np.clip(canvas[at] * (1 - m) + t * m + .5, 0, 255)
        if kind == "sand": bare = canvas.copy()
    return bare if "sand" in kinds else None
