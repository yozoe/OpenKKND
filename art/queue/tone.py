"""Compares the brightness of HD units with their originals.

Run: /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 art/queue/tone.py [unit ...]

Shadows and outlines are left out. Per unit: average brightness of the original and the HD version (0-1), their ratio,
share of HD pixels that are nearly white, average saturation of both, and the spread of brightness (a clean surface has
a low one).
"""
import glob, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "prototype"))
import kknd_assets as K


def numbers(rgb):
    lum = rgb @ np.array([.299, .587, .114])
    top = rgb.max(-1)
    return lum.mean(), ((top - rgb.min(-1)) / np.maximum(top, .02)).mean(), lum.std(), (lum > .75).mean()


def originals():
    L = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1], float)[:, :3] / 255
    found = {}
    for o, kind in L.h.items():
        if kind == b"TRPS":
            w, h, v = K.raw_hash(L, o)
            found.setdefault((v, w, h), o)
    return L, pal, found


if __name__ == "__main__":
    L, pal, found = originals()
    names = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(K.R + "bin/HD/*.hds") if "menu" not in p)
    print("%-18s %8s %5s %6s %6s %9s %11s" % ("unit", "original", "HD", "ratio", "white", "saturation", "spread"))
    for name in names:
        b = open(K.R + "bin/HD/%s.hds" % name, "rb").read()
        count = struct.unpack_from("<I", b, 12)[0]
        old, new = [], []
        for i in range(count):
            v, ow, oh, m, x, y, w, h, o = struct.unpack_from("<4I4iI", b, 20 + 36 * i)
            px = np.frombuffer(b, np.uint8, w * h * 4, o).reshape(-1, 4) / 255
            px = px[px[:, 3] > .95][:, 2::-1]
            new.append(px[px.max(-1) > .1])
            if (v, ow, oh) in found:
                q = pal[np.frombuffer(L.sprite(found[v, ow, oh])[2], np.uint8)]
                old.append(q[q.max(-1) > .1])
        a, c = numbers(np.concatenate(old)), numbers(np.concatenate(new))
        print("%-18s %8.2f %5.2f %6.2f %5.1f%% %4.2f %4.2f %5.2f %5.2f" % (
            name, a[0], c[0], c[0] / a[0], c[3] * 100, a[1], c[1], a[2], c[2]))
