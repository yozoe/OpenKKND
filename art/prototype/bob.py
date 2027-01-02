"""Vehicles bob while they drive: in the original every second driving picture stands one pixel higher.

    python bob.py oil_tanker ...        (any Python with numpy; without names all that are listed here)

The renders of some units have both pictures at the same height, so they seem to slide. This raises the HD pictures in
bin/HD/<unit>.hds as the original does, measured for each direction. What is right already stays; run it after packing.
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K

UNITS = dict(oil_tanker=(0x49, 832), mute_oil_tanker=(0x30, 832), bike_sidecar=(0x46, 1024), mute_mobile_derrick=(0x27, 832))    # MOBD, table of the driving pictures
S = 4


def place(image, x, y, s):
    c = np.zeros((140 * s, 180 * s) + image.shape[2:], image.dtype)
    X, Y = 90 * s + x, 70 * s + y
    c[Y:Y + image.shape[0], X:X + image.shape[1]] = image
    return c


def shift(a, b, s):
    """How far b is lower than a, in original pixels."""
    a, b = a.astype(np.float32), b.astype(np.float32)
    return min(range(-2 * s, 2 * s + 1), key=lambda d: np.abs(np.roll(a, d, 0) - b).mean()) / s


def restore(name):
    L, (mobd, table) = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL"), UNITS[name]
    path = K.R + "bin/HD/%s.hds" % name
    data = open(path, "rb").read()
    count, team = struct.unpack_from("<2I", data, 12)
    order, packed = [], {}
    for i in range(count):
        v = struct.unpack_from("<4I4iI", data, 20 + 36 * i)
        w, h, o = v[6], v[7], v[8]
        bgra, mask = np.frombuffer(data, np.uint8, w * h * 4, o).reshape(h, w, 4), np.frombuffer(data, np.uint8, w * h, o + w * h * 4).reshape(h, w, 1)
        order.append(v[:4])
        packed[v[:4]] = (v[4], v[5], np.concatenate([bgra, mask], -1))
    raised, done = 0, set()
    for d in range(16):
        tab, frames = L.u(L.tab("MOBD")[mobd] + table + 4 * d), []
        while L.u(tab + 4 + 4 * len(frames)) not in (0, 0xffffffff):
            frames.append(L.u(tab + 4 + 4 * len(frames)))
        first = None
        for frame in frames:
            (ox, oy), image = struct.unpack_from("<ii", L.d, frame), L.u(frame + 12)
            w, h, px, flags, _ = L.sprite(image)
            ow, oh, v = K.raw_hash(L, image)
            key = (v, ow, oh, flags & 1)
            x, y, hd = packed[key]
            now = place(np.frombuffer(px, np.uint8).reshape(h, w), -ox, -oy, 1), place(hd, x - ox * S, y - oy * S, S)
            if first is None:
                first = now
                continue
            move = shift(first[0], now[0], 1) - round(shift(first[1][..., :4].mean(-1), now[1][..., :4].mean(-1), S))
            if not move or key in done:
                continue
            assert move == -1, (name, d, move)
            # the lower edge of wheels and shadow stays where it is, as in the original
            up = np.roll(now[1], -S, 0)
            new = np.where((up[..., 3:4] > 200) | (up[..., 3:4] >= now[1][..., 3:4]), up, now[1])
            ys, xs = np.nonzero(new[..., 3])
            x0, y0 = xs.min(), ys.min()
            packed[key] = (int(x0) - 90 * S + ox * S, int(y0) - 70 * S + oy * S, new[y0:ys.max() + 1, x0:xs.max() + 1])
            done.add(key)
            raised += 1
    head, blob = struct.pack("<4s4I", *struct.unpack_from("<4s4I", data)), bytearray()
    for key in order:
        x, y, hd = packed[key]
        h, w = hd.shape[:2]
        head += struct.pack("<4I4iI", *key, x, y, w, h, 20 + 36 * count + len(blob))
        blob += hd[..., :4].tobytes() + hd[..., 4].tobytes()
    if raised:
        open(path, "wb").write(head + blob)
    print(name, "pictures raised:", raised, "of", count)


if __name__ == "__main__":
    for name in sys.argv[1:] or UNITS:
        restore(name)
