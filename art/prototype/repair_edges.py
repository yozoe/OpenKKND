"""Removes thin straight lines at the borders of tiles in finished maps.

    python repair_edges.py mute_21 ...         changes bin/HD/<level>.hdm and map.jpg
    python repair_edges.py water mute_21 ...   only slivers of rock in open water, which the repair above can leave: see slivers()
    python repair_edges.py look mute_21 ...    only writes <level>_edges.npy to the output folder; also "look water"

A tile painted beside a road can keep a little of its edge, which shows as a line where the tile is used again. clean_joints.py exchanges plain
tiles; this is for the others, with a crack or some stones, for which there is no other tile. A line counts when the original has none there.
The map gets a repaired copy of such a tile as a small picture of its own, so the pictures it came from and other maps stay as they are.
"""
import os, struct, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K
import repaint_map as R
import reuse_map as U
import clean_joints as C

EDGE = 12       # HD pixels at the border that are replaced


def sides(c, H, W):
    result = []
    for a, rows, columns, turn in ((c, H, W, False), (c.transpose(1, 0, 2), W, H, True)):
        t = C.lines(a).reshape(rows, C.h, columns, C.h).max(1)
        for part in (t[:, :, :4], t[:, :, C.h - 4:]): result.append(part.max(2).T if turn else part.max(2))
    return np.stack(result, -1)     # left, right, top, bottom


def without_line(p, side):
    """The border is replaced by the mirrored part beside it, with a soft transition."""
    a = p.astype(np.float32)
    a = [a, a[:, ::-1], a.transpose(1, 0, 2), a.transpose(1, 0, 2)[:, ::-1]][side].copy()
    w = np.clip((EDGE - np.arange(EDGE)) / 4, 0, 1)[None, :, None]
    a[:, :EDGE] = a[:, :EDGE] * (1 - w) + a[:, 2 * EDGE - 1:EDGE - 1:-1] * w
    return [a, a[:, ::-1], a[:, ::-1].transpose(1, 0, 2) if side == 3 else a.transpose(1, 0, 2), a[:, ::-1].transpose(1, 0, 2)][side]


def find(m, canvas):
    """y, x, side of every line that the original does not have."""
    H, W = m.ny, m.nx
    new = sides(canvas.reshape(H * C.h, 2, W * C.h, 2, 3).mean((1, 3), dtype=np.float32), H, W)
    old = sides(R.resize(R.blur(m.rgb, .8), H * C.h, W * C.h), H, W)
    tiles = m.rgb.reshape(H, 32, W, 32, 3).transpose(0, 2, 1, 3, 4)
    calm = np.stack([a.std((2, 3)).max(-1) for a in (tiles[:, :, :, :6], tiles[:, :, :, 26:], tiles[:, :, :6], tiles[:, :, 26:])], -1) < 24
    # only soil and water: on a road, thin lines belong to the picture
    hue = np.stack([(a[..., 0] - a[..., 2]).mean((2, 3)) for a in (tiles[:, :, :, :6], tiles[:, :, :, 26:], tiles[:, :, :6], tiles[:, :, 26:])], -1)
    return np.argwhere((new > 9) & (new > old + 4) & calm & ((hue > 60) | (hue < -5))).tolist()


def slivers(m, canvas):
    """The map with small separate spots of rock taken out of the water where the original has none, and the tiles that changed.
    What is joined to a real rock or a shore stays. The water comes from a clean tile of the same map, as bright as the place."""
    H, W, h = m.ny, m.nx, C.h
    small = canvas.reshape(H * h, 2, W * h, 2, 3).mean((1, 3), dtype=np.float32)
    old = R.resize(R.blur(m.rgb, .8), H * h, W * h)
    def grow(a, n):
        for k in (0, 1):
            b = a.copy()
            for i in range(-n, n + 1): np.maximum(b, np.roll(a, i, k), out=b)
            a = b
        return a
    cold = ~grow(old[..., 0] - old[..., 2] > -4, 2)
    warm = small[..., 0] - small[..., 2] > -8
    seen, spots = np.zeros_like(warm), []
    for y, x in np.argwhere(warm & cold):
        if seen[y, x]: continue
        todo, spot, real = [(y, x)], [], False
        seen[y, x] = True
        while todo:
            v, u = todo.pop()
            spot.append((v, u))
            real |= not cold[v, u]
            for b in range(max(v - 2, 0), min(v + 3, H * h)):
                for a in range(max(u - 2, 0), min(u + 3, W * h)):
                    if warm[b, a] and not seen[b, a]: seen[b, a] = True; todo.append((b, a))
        if not real and 6 <= len(spot) <= 600 and max(small[q][0] - small[q][2] for q in spot) > 22: spots.append(np.array(spot))
    if not spots: return canvas, []
    sea = (old[..., 0] - old[..., 2]).reshape(H, h, W, h).max((1, 3)) < -4
    clean = np.argwhere(sea & ~warm.reshape(H, h, W, h).any((1, 3)))
    if not len(clean): return canvas, []        # only ponds, nothing to copy from
    flat = small.reshape(H, h, W, h, 3).std((1, 3)).max(-1)[tuple(clean.T)]
    clean = clean[flat <= np.median(flat)]
    bright = small.reshape(H, h, W, h, 3).mean((1, 3))[tuple(clean.T)]
    usual, done = np.median(bright, 0), []
    result, tiles = canvas.copy(), set()
    for spot in spots:
        y0, x0 = np.maximum(spot.min(0) - 10, 0); y1, x1 = np.minimum(spot.max(0) + 11, (H * h, W * h))
        mask = np.zeros((y1 - y0 + 20, x1 - x0 + 20), np.float32); mask[spot[:, 0] - y0 + 10, spot[:, 1] - x0 + 10] = 1
        mask = R.blur(np.repeat(grow(mask, 4)[..., None], 3, -1), 1.5)[10:-10, 10:-10, :1]
        near = small[y0:y1, x0:x1][(mask[..., 0] < .02) & ~warm[y0:y1, x0:x1] & cold[y0:y1, x0:x1]]
        if len(near) < 20 or np.abs(near.mean(0) - usual).max() > 14: continue       # light streaks in the reflection of a cliff belong there
        done.append(spot)
        n = clean[np.abs(bright - near.mean(0)).max(-1).argmin()]
        water = canvas[n[0] * U.HT:(n[0] + 1) * U.HT, n[1] * U.HT:(n[1] + 1) * U.HT].astype(np.float32)
        water += near.mean(0) - water.mean((0, 1))
        ys, xs = np.arange(2 * y0, 2 * y1), np.arange(2 * x0, 2 * x1)
        a = mask.repeat(2, 0).repeat(2, 1).clip(0, 1)
        q = np.s_[2 * y0:2 * y1, 2 * x0:2 * x1]
        result[q] = np.clip(result[q] * (1 - a) + water[ys % U.HT][:, xs % U.HT] * a + .5, 0, 255)
        # a neighbour lies over the border of a tile
        ys, xs = np.nonzero(a[..., 0] > .02)
        for v in range((2 * y0 + ys.min() - U.M) // U.HT, (2 * y0 + ys.max() + U.M) // U.HT + 1):
            for u in range((2 * x0 + xs.min() - U.M) // U.HT, (2 * x0 + xs.max() + U.M) // U.HT + 1):
                if 0 <= v < H and 0 <= u < W: tiles.add((v, u))
    print(m.dir.rsplit("/", 1)[-1], "slivers", len(done), [(int(s[:, 1].mean() / h), int(s[:, 0].mean() / h)) for s in done][:12], flush=True)
    return result, sorted(tiles)


def repair(name, write=True, water=False):
    m, path = R.Map(name), K.R + "bin/HD/%s.hdm" % name
    H, W = m.ny, m.nx
    data = open(path, "rb").read()
    header = list(struct.unpack_from("<10I", data, 4))
    files, pictures = header[7:9]
    others = [data[44 + 16 * i:60 + 16 * i].rstrip(b"\0").decode() for i in range(files)]
    a = 44 + 16 * files
    places = np.frombuffer(data, "<u4", 4 * pictures, a).reshape(-1, 4)
    b = a + 16 * pictures
    c = b + 64 * int((places[:, 2] * places[:, 3]).sum())
    refs = np.frombuffer(data, "<u2", H * W * 4, c).reshape(H, W, 4).astype(int)
    library, first = [], []
    for n in [name] + others:
        first.append(len(library))
        library += [p.pixels for p in U.read_pack(n)]
    src = np.stack([np.array(first)[refs[..., 0]] + refs[..., 1], refs[..., 2], refs[..., 3]], -1)
    canvas = U.paste(np.zeros((H * U.HT, W * U.HT, 3), np.uint8), src, library, True)
    new, count = {}, []         # what a tile shows and which borders are repaired: number of the picture
    marks = {}
    if water:
        fixed, tiles = slivers(m, canvas)
        now = src.copy()
        for y, x in tiles:
            marks[y, x] = ()
            now[y, x] = len(library), 0, 0
            library.append(fixed[y * U.HT:(y + 1) * U.HT, x * U.HT:(x + 1) * U.HT].copy())
        canvas = fixed
    for step in range(0 if water else 3):
        found = find(m, canvas)
        count.append(len(found))
        if not found: break
        for y, x, side in found:
            marks.setdefault((y, x), set()).add(side)
            v, u = y + (side == 3) - (side == 2), x + (side == 1) - (side == 0)
            # the border of the neighbour lies over this one, too
            if step and 0 <= v < H and 0 <= u < W: marks.setdefault((v, u), set()).add(side ^ 1)
        now = src.copy()
        for (y, x), borders in marks.items():
            key = (*src[y, x].tolist(), *sorted(borders))
            if key not in new:
                n, v, u = src[y, x]
                p = library[n][v * U.HT:(v + 1) * U.HT, u * U.HT:(u + 1) * U.HT]
                for side in sorted(borders): p = without_line(p, side)
                new[key] = len(library), y, x
                library.append(np.clip(p, 0, 255).astype(np.uint8))
            now[y, x] = new[key][0], 0, 0
        canvas = U.paste(canvas, now, library, True)
    if not water: print(name, "lines", *count, flush=True)
    os.makedirs(U.OUT, exist_ok=True)
    if not write: return np.save(U.OUT + name + "_edges.npy", canvas)
    if not marks: return
    used, more, grids, cells = {}, [], [], []
    for (y, x) in marks:
        n = int(now[y, x, 0])
        if n not in used:
            used[n] = pictures + len(more)
            more.append(struct.pack("<4I", y, x, 1, 1))
            grids.append((np.arange(1, 17, dtype="<u4") + header[9] + 16 * len(grids)).astype("<u4").tobytes())
            blocks = R.encode_blocks(library[n].astype(np.float32)).reshape(4, U.CELL, 4, U.CELL, U.B)
            cells.append(blocks.transpose(0, 2, 1, 3, 4).tobytes())
        refs[y, x] = 0, used[n], 0, 0
    header[8] += len(more); header[9] += 16 * len(more)
    with open(path + ".part", "wb") as f:
        f.write(b"KHDM" + struct.pack("<10I", *header) + data[44:b] + b"".join(more) + data[b:c] + b"".join(grids))
        f.write(refs.astype("<u2").tobytes() + data[c + H * W * 8:] + b"".join(cells))
    os.replace(path + ".part", path)
    png = U.OUT + name + "_edges.png"
    R.write_image(png, canvas[::2, ::2].astype(np.float32))
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", png, "--out", m.dir + "/map.jpg"], check=True, capture_output=True)
    os.remove(png)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a not in ("look", "water")]
    for name in names: repair(name, "look" not in sys.argv[1:3], "water" in sys.argv[1:3])
