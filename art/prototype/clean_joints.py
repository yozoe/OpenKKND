"""Removes short thin lines at the borders of plain ground and water tiles in a finished map.

    python clean_joints.py mlti_05        after reuse_map.py; changes bin/HD/mlti_05.hdm and map.jpg

A tile that was painted beside a road or a shore can bring a little of it along where it is used again. Such a tile is exchanged
for another plain one of the same colour from the same map. Only the references in the pack change, not the painted pictures, so
other maps that use them are not affected.

    python clean_joints.py surv_04 shade  also exchanges tiles with a dark spot, such as the shadow of a cliff, which shows when it repeats
"""
import os, struct, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K
import repaint_map as R
import reuse_map as U

h = 64      # pixels of a tile at half the HD resolution, which is enough to see the lines


def lines(c):
    """How much every pixel belongs to a thin vertical line of at least 20 pixels."""
    grey = c @ np.array([1, 0, -1], np.float32)      # grey on red soil, yellow in blue water: the colour differs, not the brightness
    total = np.cumsum(np.pad(grey, ((1, 0), (0, 0))), 0, dtype=np.float64)
    v = np.pad((total[20:] - total[:-20]) / 20, ((10, 9), (0, 0)), mode="edge").astype(np.float32)
    p = np.pad(v, ((0, 0), (8, 8)), mode="edge")
    at = lambda *d: sum(p[:, 8 + i:p.shape[1] - 8 + i] for i in d) / len(d)
    near, a, b = at(-1, 0, 1), at(-7, -6, -5, -4), at(4, 5, 6, 7)
    return np.maximum(np.maximum(near - np.maximum(a, b), np.minimum(a, b) - near), 0)


def scores(c, H, W):
    """The strongest line at the four borders of every tile, and in its middle for comparison."""
    edge, middle = [], []
    for a, rows, columns, turn in ((c, H, W, False), (c.transpose(1, 0, 2), W, H, True)):
        t = lines(a).reshape(rows, h, columns, h).max(1)
        for part, result in ((t[:, :, :5], edge), (t[:, :, h - 5:], edge), (t[:, :, 30:35], middle)):
            result.append(part.max(2).T if turn else part.max(2))
    return np.max(edge, 0), np.max(middle, 0)


def shades(c, H, W):
    """How much darker than the rest of the tile its darkest part is, an eighth of the tile high and wide."""
    parts = c.mean(-1).reshape(H, 8, h // 8, W, 8, h // 8).mean((2, 5)).transpose(0, 2, 1, 3).reshape(H, W, 64)
    return np.median(parts, -1) - parts.min(-1)


def clean(name, shade=False):
    m, path = R.Map(name), K.R + "bin/HD/%s.hdm" % name
    H, W = m.ny, m.nx
    data = bytearray(open(path, "rb").read())
    files, pictures = struct.unpack_from("<10I", data, 4)[7:9]
    others = [bytes(data[44 + 16 * i:60 + 16 * i]).rstrip(b"\0").decode() for i in range(files)]
    places = np.frombuffer(data, "<u4", 4 * pictures, 44 + 16 * files).reshape(-1, 4)
    at = 44 + 16 * files + 16 * pictures + 64 * int((places[:, 2] * places[:, 3]).sum())
    refs = np.frombuffer(data, "<u2", H * W * 4, at).reshape(H, W, 4).astype(int)
    library, first = [], []
    for n in [name] + others:
        first.append(len(library))
        library += [p.pixels for p in U.read_pack(n)]
    first = np.array(first)

    def picture():
        src = np.stack([first[refs[..., 0]] + refs[..., 1], refs[..., 2], refs[..., 3]], -1)
        return U.paste(np.zeros((H * U.HT, W * U.HT, 3), np.uint8), src, library, True)

    original = m.rgb.astype(np.float32).reshape(H, 32, W, 32, 3).transpose(0, 2, 1, 3, 4)
    parts = original.reshape(H, W, 4, 8, 4, 8, 3).mean((3, 5))
    plain = ((parts.max((2, 3)) - parts.min((2, 3))).max(-1) < (19 if shade else 14)) & (original.std((2, 3)).max(-1) < 16)
    colour = original.mean((2, 3))
    random = np.random.default_rng(1)
    canvas = picture()
    for step in range(4):
        small = canvas.reshape(H * h, 2, W * h, 2, 3).mean((1, 3), dtype=np.float32)
        edge, middle = scores(small, H, W)
        dark = shades(small, H, W) if shade else np.zeros((H, W))
        if shade: print(name, "dark spots", np.percentile(dark[plain], [25, 50, 75, 90, 98]).round(1))
        changed = 0
        for y, x in np.argwhere(plain):
            like = plain & (np.abs(colour - colour[y, x]).max(-1) < 5)
            limit = np.percentile(dark[like], 40) if like.any() else 0
            if like.sum() < 12 or edge[y, x] <= 8 and dark[y, x] <= max(limit * 1.3, 9): continue
            good = np.argwhere(like & (np.maximum(edge, middle) <= max(np.percentile(np.maximum(edge, middle)[like], 25), 5)) & (dark <= limit))
            if not len(good): continue
            refs[y, x] = refs[tuple(random.choice(good))]
            changed += 1
        if not step: print(name, "edge", np.percentile(edge[plain], [50, 90, 95, 98]).round(1), "middle", np.percentile(middle[plain], [50, 90, 95, 98]).round(1))
        print(name, "step", step, changed, "of", int(plain.sum()), "plain tiles exchanged", flush=True)
        if not changed: break
        canvas = picture()
    data[at:at + H * W * 8] = refs.astype("<u2").tobytes()
    with open(path + ".part", "wb") as f: f.write(data)
    os.replace(path + ".part", path)
    np.save(U.OUT + name + ".npy", canvas)
    png = U.OUT + name + "_clean.png"
    R.write_image(png, canvas[::2, ::2].astype(np.float32))
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", png, "--out", m.dir + "/map.jpg"], check=True, capture_output=True)
    os.remove(png)


if __name__ == "__main__":
    clean(sys.argv[1], "shade" in sys.argv[2:])
