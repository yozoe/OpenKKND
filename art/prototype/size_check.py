"""Compares the size of HD vehicles with the original sprites and shows their guns turned over the hull.

Run: <Blender's python> art/prototype/size_check.py     prints the table, writes art/prototype/out/gun_<unit>.png
Numbers are original pixels. The shadow is left out on both sides: index 177 in the original, half transparent pixels in the pack.
"""
import os, struct, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K

# MOBD, table of the standing body, table of the gun and its MOBD
UNITS = dict(dirtbike=(0x07, 1024, None), pickup=(0x36, 896, (0x2F, 704)), atv=(0x01, 896, (0x01, 768)), atv_flamethrower=(0x18, 896, (0x18, 768)),
             anaconda_tank=(0x4D, 1088, (0x4D, 960)), barrage_craft=(0x02, 832, (0x02, 704)), autocannon_tank=(0x0B, 1280, (0x0B, 1152)),
             oil_tanker=(0x49, 704, None), mobile_derrick=(0x41, 732, None), mobile_outpost=(0x35, 832, None))
L = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
DIRS = 16


def frame(mobd, table, d):
    return L.u(L.u(L.tab("MOBD")[mobd] + table + 4 * d) + 4)


def original(mobd, table, d):
    x, y, _, image = struct.unpack_from("<4i", L.d, frame(mobd, table, d))
    w, h, raw, flags, _ = L.sprite(image)
    a = np.frombuffer(raw, np.uint8).reshape(h, w)
    return x, y, a, (K.raw_hash(L, image), flags & 1)


class Pack:
    def __init__(s, path):
        s.b = open(path, "rb").read()
        s.at = {}
        for i in range(struct.unpack_from("<I", s.b, 12)[0]):
            r = struct.unpack_from("<4I4iI", s.b, 20 + 36 * i)
            s.at[r[:4]] = r[4:]

    def get(s, key):
        """x and y of the picture from the original's top left in HD pixels, B G R (premultiplied) A"""
        if key not in s.at: return None
        x, y, w, h, o = s.at[key]
        head = 20 + 36 * len(s.at)
        for start in (o, head + o):
            if start + w * h * 5 <= len(s.b) and start >= head:
                return x, y, np.frombuffer(s.b, np.uint8, w * h * 4, start).reshape(h, w, 4)


def key(found):
    (w, h, v), mirrored = found
    return v, w, h, mirrored


def text_key(text):
    v = 0x811C9DC5
    for c in text.encode().ljust(32, b"\0"): v = (v ^ c) * 0x01000193 & 0xFFFFFFFF
    return v, 32, 1, 0


def box(mask):
    ys, xs = np.nonzero(mask)
    return np.array([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], float)


def main():
    pack_dir = K.R + "bin/HD/"
    print("%-18s %-22s %-22s %s" % ("", "width HD/original", "height HD/original", "centre off by (x, y), largest"))
    for name, (mobd, table, gun) in UNITS.items():
        pack = Pack(pack_dir + name + ".hds")
        wide, high, off = [], [], []
        cells = []
        for d in range(DIRS):
            x, y, a, k = original(mobd, table, d)
            hd = pack.get(key(k))
            if hd is None:
                print(name, "direction", d, "not in the pack"); continue
            o = box((a > 0) & (a != 177))
            m = box(hd[2][..., 3] > 215) / 4 + np.array([hd[0], hd[1]] * 2) / 4
            wide.append((m[2] - m[0]) / (o[2] - o[0])); high.append((m[3] - m[1]) / (o[3] - o[1]))
            off.append((m[:2] + m[2:] - o[:2] - o[2:]) / 2)
            cells.append((x, y, hd))
        if not wide: continue
        off = np.array(off)
        print("%-18s %.2f (%.2f to %.2f)    %.2f (%.2f to %.2f)    %.1f %.1f" % (
            name, np.mean(wide), min(wide), max(wide), np.mean(high), min(high), max(high), *off[np.abs(off).argmax(0), (0, 1)]))
        if not gun: continue
        # rows: the hull in 4 directions; columns: the gun in 8
        W, H = 440, 400
        sheet = np.full((4 * H, 8 * W, 3), (120, 167, 198), np.uint8)
        for r, d in enumerate((0, 4, 6, 8)):
            p = L.u(frame(mobd, table, d) + 24)
            mx, my = np.array(struct.unpack_from("<ii", L.d, p + 4)) / 256
            for c in range(8):
                gx, gy, _, gk = original(*gun, 2 * c)
                g = pack.get(key(gk))
                if name == "pickup": g = pack.get(text_key("#gun_28_%08x%d" % (gk[0][2], gk[1]))) or g
                for (x, y, hd), sx, sy in ((cells[d], 0, 0), ((gx, gy, g), mx, my)):
                    px = hd[2]
                    X = int(c * W + W / 2 + (sx - x) * 4 + hd[0]); Y = int(r * H + H / 2 + 20 + (sy - y) * 4 + hd[1])
                    x0, y0 = max(X, c * W), max(Y, r * H); x1, y1 = min(X + px.shape[1], c * W + W), min(Y + px.shape[0], r * H + H)
                    q = px[y0 - Y:y1 - Y, x0 - X:x1 - X].astype(float); t = sheet[y0:y1, x0:x1]
                    t[:] = np.clip(q[..., :3] + t * (1 - q[..., 3:] / 255), 0, 255)
        raw = b"".join(b"\0" + row.tobytes() for row in sheet[..., ::-1])
        c = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
        open(K.R + "art/prototype/out/gun_%s.png" % name, "wb").write(
            b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", 8 * W, 4 * H, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw, 3)) + c(b"IEND", b""))


main()
