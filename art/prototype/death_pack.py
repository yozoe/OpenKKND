"""Pack of the pictures of a dying soldier, for hd_begin_death() and hd_death_image() in src/.

save(unit, number, frames): frames[direction 0..7][frame 0..11] = (pixels, x, y)
  pixels: uint8, height x width x 5: B, G, R (premultiplied), A, team colour mask, as hdpack.load() returns them
  x, y:   where its top left corner is, in HD pixels relative to the place the soldier stands on (the anchor of his other tables)
A direction is that of the other tables: the pictures of direction d there begin at entry 2 * d of 16.
Every picture is shown for 3 ticks, the last one stays until the soldier is taken away after 60 ticks.
"""
import os, struct
import numpy as np

HD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/bin/HD/"
DIRECTIONS, FRAMES, TEAM = 8, 12, 0x4263A4
LIFT = 64 * 4     # added to y in the file: the game draws the picture that much higher, see HD_DEATH_LIFT in src/HdSprites.h


def save(unit, number, frames):
    found, blob = [], bytearray()
    assert len(frames) == DIRECTIONS
    for d, row in enumerate(frames):
        assert len(row) == FRAMES
        for f, (px, x, y) in enumerate(row):
            ys, xs = np.nonzero(px[..., 3] > 6)
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            assert x0 > 0 and y0 > 0 and x1 < px.shape[1] and y1 < px.shape[0], ("cut off", d, f)
            c = np.ascontiguousarray(px[y0:y1, x0:x1])
            key = 0x811C9DC5
            for b in (b"#die_%02d%d%02d" % (number, d, f)).ljust(32, b"\0"):
                key = (key ^ b) * 0x01000193 & 0xFFFFFFFF
            found.append((key, 32, 1, 0, int(x + x0), int(y + y0) + LIFT, int(x1 - x0), int(y1 - y0), len(blob)))
            blob += c[..., :4].tobytes() + c[..., 4].tobytes()
    head = 20 + 36 * len(found)
    out = struct.pack("<4s4I", b"KHDS", 1, 4, len(found), TEAM)
    for *k, offset in found:
        out += struct.pack("<4I4iI", *k, head + offset)
    open(HD + unit + "_death.hds", "wb").write(out + blob)
    print(unit + "_death", len(found), "pictures", len(out + blob), "bytes")
