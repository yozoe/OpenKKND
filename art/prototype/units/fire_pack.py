"""Makes bin/HD/flame_jet.hds and the vehicle explosion in bin/HD/explosions.hds from the frames of fire_sim.py.
Needs numpy and Pillow, not Blender:  python3 art/prototype/units/fire_pack.py jet|explosion
"""
import os, struct, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

IN = K.R + "art/prototype/out/fire/"


def text_key(text):
    """Pictures without an original are found by a name, see hd_text_image() in src/HdSprites.cpp"""
    v = 2166136261
    for b in text.encode().ljust(32, b"\0"): v = (v ^ b) * 16777619 & 0xFFFFFFFF
    return v, 32, 1, 0


def load(path, size):
    """Premultiplied B, G, R, A as floats of 0 to 1"""
    a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
    a = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)
    layers = [np.asarray(Image.fromarray(a[..., i]).resize(size, Image.LANCZOS)) for i in (2, 1, 0, 3)]
    return np.clip(np.stack(layers, -1), 0, 1)


def heat(a, glow, yellow):
    """Brighter and more yellow where it burns; the smoke stays as it is"""
    c, alpha = a[..., :3], np.maximum(a[..., 3:], 1e-4)
    c = np.clip(c / alpha, 0, 1)
    fire = np.clip((c[..., 2:] - c[..., :1] - .15) * 2.5, 0, 1)
    hot = 1 - (1 - c) ** glow
    hot = hot * np.array([.55, yellow, 1.0])
    white = np.clip((c[..., 1:2] - .8) * 5, 0, 1)        # the core stays white
    hot = np.clip(hot + (c - hot) * white, 0, 1)
    return np.concatenate([(c + (hot - c) * fire) * alpha, a[..., 3:]], -1).astype(np.float32)


def finish(a):
    """Bytes with an empty team colour mask"""
    a = np.round(a * 255).astype(np.uint8)
    a[a[..., 3] < 7] = 0
    return a


def write(name, sprites):
    """sprites: {key: (x, y, B G R A)}"""
    head, blob, table = 20 + 36 * len(sprites), bytearray(), b""
    for (v, w, h, m), (x, y, px) in sprites.items():
        table += struct.pack("<4I4iI", v, w, h, m, x, y, px.shape[1], px.shape[0], head + len(blob))
        blob += px.tobytes() + bytes(px.shape[0] * px.shape[1])
    open(K.R + f"bin/HD/{name}.hds", "wb").write(struct.pack("<4s4I", b"KHDS", 1, 4, len(sprites), 0x0000FF) + table + blob)
    print(name, len(sprites), "pictures,", head + len(blob), "bytes")


def jet():
    sprites = {}
    for f in range(24):
        a = heat(load(IN + f"jet/{f:02d}.png", (640, 256))[68:256, 15:560], 1.9, 1.06)
        h, w = a.shape[:2]
        # it never ends at the edge of the picture
        y, x = np.mgrid[0:h, 0:w]
        a = a * (np.clip(np.minimum(y, h - 1 - y) / 14, 0, 1) * np.clip((w - 1 - x) / 50, 0, 1))[..., None]
        layers = [np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((400, 136), Image.LANCZOS)) for i in range(4)]
        sprites[text_key(f"#jet_{f:02d}")] = (0, 0, finish(np.clip(np.stack(layers, -1), 0, 1)))
    write("flame_jet", sprites)


def explosion():
    blob = open(K.R + "bin/HD/explosions.hds", "rb").read()
    sprites = {}
    for i in range(struct.unpack_from("<I", blob, 12)[0]):
        *key, x, y, w, h, p = struct.unpack_from("<4I4iI", blob, 20 + 36 * i)
        sprites[tuple(key)] = (x, y, np.frombuffer(blob, np.uint8, 4 * w * h, p).reshape(h, w, 4))
    L = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
    table = L.tab("MOBD")[22] + 144
    SIZE, CX, CY = 512, 223, 336          # the whole picture and where the vehicle stands in it
    for f in range(13):
        frame = L.u(table + 4 + 4 * f)
        ox, oy = struct.unpack_from("<ii", L.d, frame)
        image = L.u(frame + 12)
        w, h, v = K.raw_hash(L, image)
        key = (v, w, h, L.u(image + 4) & 1)
        assert key in sprites
        a = heat(load(IN + f"explosion/{f:02d}.png", (SIZE, SIZE)), 1.15, .92) * (1, 1, 1, 1, 1, 1, 1, 1, .95, .9, .8, .65, .5)[f]
        y, x = np.mgrid[0:SIZE, 0:SIZE]
        edge = np.minimum(np.minimum(x - 8, 500 - x), np.minimum(y - 4, SIZE - 1 - y))       # the box of the simulation cuts the smoke
        a = finish(a * (np.clip(edge / 80, 0, 1) ** .7)[..., None])
        ys, xs = np.nonzero(a[..., 3])
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        sprites[key] = (int(x0) - CX + ox * 4, int(y0) - CY + oy * 4, a[y0:y1, x0:x1])
    write("explosions", sprites)


{"jet": jet, "explosion": explosion}[sys.argv[1]]()
