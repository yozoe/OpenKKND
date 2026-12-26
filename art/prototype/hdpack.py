"""Turns rendered sheets into packs of high resolution sprites, bin/HD/*.hds.

Pack layout (little endian), read by src/HdSprites.cpp:
  "KHDS", version, scale, sprite count, team colour (0xRRGGBB)
  per sprite: hash of the original pixels, original width, height, mirrored,
              x, y (in HD pixels, from the original top left), width, height, data offset
  pixels: B, G, R (premultiplied), A, then one team colour mask byte per pixel
"""
import struct
from common import *
import kknd_assets as K

SCALE, TEAM_INDEX = 4, 10


def load(path, vivid=1.40, contrast=1.3, blue=1.0):
    """B, G, R (premultiplied), A, team colour mask; `blue` is how pure the team colour is painted."""
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1].copy()
    a[..., 3] = np.clip((a[..., 3] - 0.07) / 0.93, 0, 1)       # the shadow catcher is never quite empty
    r, b = a[..., 0], a[..., 2]
    mask = np.clip((b - r) / np.maximum(b, 0.02) * 5 - blue, 0, 1) * (b > 0.06)
    # the original colours are vivid: without this the unit looks grey on the sand
    grey = a[..., :3].mean(-1, keepdims=True)
    a[..., :3] = np.clip(np.clip(grey + (a[..., :3] - grey) * vivid, 0, 1) ** contrast * contrast, 0, 1)
    px = np.concatenate([a[..., 2::-1] * a[..., 3:], a[..., 3:], mask[..., None]], -1)
    return np.round(px * 255).astype(np.uint8)


def raw_hash(l, image):
    """FNV-1a over the run-length encoded pixels, exactly as stored."""
    p = l.u(image + 8)
    w, h, t = struct.unpack_from("<iib", l.d, p)
    p, v = p + 9, 0x811C9DC5
    e = p + w * h
    if t:
        e = p
        for _ in range(h):
            e += l.d[e]
    for c in l.d[p:e]:
        v = (v ^ c) * 0x01000193 & 0xFFFFFFFF
    return w, h, v


class Pack:
    def __init__(s):
        s.L = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
        s.pal = K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1]
        s.found, s.blob, s.mine = {}, bytearray(), set()

    def add(s, name, mobd, table, d, f, sheet, col, row, cell, anchor):
        """Replaces frame f of direction d in a frame table by one cell of a sheet."""
        L, (CW, CH), (AX, AY) = s.L, cell, anchor
        frame = L.u(L.u(L.tab("MOBD")[mobd] + table) + 4 + 4 * f)
        ox, oy = struct.unpack_from("<ii", L.d, frame)
        image = L.u(frame + 12)
        ow, oh, v = raw_hash(L, image)
        key = (v, ow, oh, L.u(image + 4) & 1)
        s.mine.add(L.u(image + 8))
        y, x = row * CH * SCALE, col * CW * SCALE
        c = sheet[y:y + CH * SCALE, x:x + CW * SCALE]
        ys, xs = np.nonzero(c[..., 3] > 6)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        assert x0 > 0 and y0 > 0 and x1 < CW * SCALE and y1 < CH * SCALE, ("cut off", name, d, f)
        if key in s.found:
            if s.found[key][-1] != (name, d, row):
                print("shared original image:", name, d, f)
            return
        c = c[y0:y1, x0:x1]
        s.found[key] = (int(x0) + (ox - AX) * SCALE, int(y0) + (oy - AY) * SCALE, int(x1 - x0), int(y1 - y0), len(s.blob), (name, d, row))
        s.blob += c[..., :4].tobytes() + c[..., 4].tobytes()

    def save(s, name, also=()):
        """`also`: (mobd, table) of other units known to use the same pictures."""
        L = s.L
        for mobd, table in also:
            for d in range(16):
                s.mine.add(L.u(L.u(L.u(L.u(L.tab("MOBD")[mobd] + table + 4 * d) + 4) + 12) + 8))
        # another unit with identical pixels would turn into this one
        for o, k in L.h.items():
            if k == b"TRPS" and L.u(o + 8) not in s.mine:
                ow, oh, v = raw_hash(L, o)
                assert not any(key[:3] == (v, ow, oh) for key in s.found), "hash collision"
        head = 20 + 36 * len(s.found)
        c = s.pal[TEAM_INDEX]
        out = struct.pack("<4s4I", b"KHDS", 1, SCALE, len(s.found), c[0] << 16 | c[1] << 8 | c[2])
        for (v, ow, oh, m), (x, y, cw, ch, o, _) in s.found.items():
            out += struct.pack("<4I4iI", v, ow, oh, m, x, y, cw, ch, head + o)
        os.makedirs(K.R + "bin/HD", exist_ok=True)
        open(K.R + "bin/HD/%s.hds" % name, "wb").write(out + s.blob)
        print(name, "sprites", len(s.found), "bytes", len(out + s.blob))
