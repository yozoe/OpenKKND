"""Measures the team colour of packs: how bright and saturated it is and how much relief it shows.

Run: <python with numpy> art/queue/blue.py pack.hds [more.hds ...]
Columns: mean red, green, blue of the masked pixels; brightness at 10, 50 and 90 % of them; grain, the mean difference
between neighbouring pixels (smooth plastic is low, worn cloth or paint high).
"""
import struct, sys
import numpy as np

for path in sys.argv[1:]:
    d = open(path, "rb").read()
    n = struct.unpack_from("<4s4I", d)[3]
    colours, grain = [], []
    for i in range(n):
        w, h, at = struct.unpack_from("<2iI", d, 20 + 36 * i + 24)
        p = np.frombuffer(d, np.uint8, w * h * 5, at)
        rgb, a = p[:w * h * 4].reshape(h, w, 4)[..., 2::-1].astype(float), p[:w * h * 4].reshape(h, w, 4)[..., 3]
        m = (p[w * h * 4:].reshape(h, w) > 128) & (a > 242)
        colours.append(rgb[m])
        v = rgb.mean(-1)
        both = m[:, 1:] & m[:, :-1]
        grain.append(np.abs(np.diff(v, axis=1))[both])
    c, g = np.concatenate(colours), np.concatenate(grain).mean()
    q = np.percentile(c.mean(-1), [10, 50, 90])
    print("%-34s rgb %3.0f %3.0f %3.0f   brightness %3.0f %3.0f %3.0f   grain %.1f" % (path.split("/")[-1], *c.mean(0), *q, g))
