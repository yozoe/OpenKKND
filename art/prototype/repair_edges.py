"""Removes thin straight lines at the borders of tiles in finished maps.

    python repair_edges.py mute_21 ...         changes bin/HD/<level>.hdm and map.jpg
    python repair_edges.py look mute_21 ...    only writes <level>_edges.npy to the output folder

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


def repair(name, write=True):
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
    for step in range(3):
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
    print(name, "lines", *count, flush=True)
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
    look = sys.argv[1] == "look"
    for name in sys.argv[2 if look else 1:]: repair(name, not look)
