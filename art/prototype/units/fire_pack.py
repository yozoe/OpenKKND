"""Makes bin/HD/flame_jet.hds and the explosions in bin/HD/explosions.hds from the frames of fire_sim.py.
Needs numpy and Pillow, not Blender:  python3 art/prototype/units/fire_pack.py jet|explosion|shell|building|small|scattered
"""
import json, math, os, random, struct, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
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


# table: in MOBD 22; width: of the fire where it is widest, in original pixels; down: from the point of the sprite to the ground below it;
# hot, yellow: see heat(); smoke: brightness and colour (B, G, R) of the smoke; fade: how strong the last pictures are
EXPLOSIONS = {
    "shell": dict(table=276, frames=12, width=44, down=8, hot=1.5, yellow=1.0, smoke=(1, 1.12, 1.22), fade=(.9, .8, .65, .45)),
    "small": dict(table=220, frames=12, width=40, down=6, hot=1.25, yellow=.95, smoke=(1, 1, 1), fade=(.9, .75, .6, .4)),
    "scattered": dict(table=72, frames=16, width=92, down=14, hot=1.2, yellow=.93, smoke=(1, 1.03, 1.06), fade=(.9, .8, .65, .5, .35)),
    "building": dict(table=0, frames=16, width=128, down=26, hot=1.2, yellow=.93, smoke=(1.1, 1.2, 1.28), fade=(.95, .85, .7, .55, .4)),
}


def over(a, b):
    """Picture b on top of a, both premultiplied"""
    return b + a * (1 - b[..., 3:])


def earth(size, x, y, times):
    """Earth thrown up by a shell: ragged plumes of dust and clods that fly in arcs, for each of the times (in seconds) a picture"""
    rng, clods, plumes, G = random.Random(5), [], [], 1500
    for _ in range(170):
        a, v = math.radians(min(max(rng.gauss(74, 34), 12), 168)), rng.uniform(.25, 1) * rng.choice((400, 480, 600))
        shade = rng.uniform(.6, 1.3)
        clods.append((v * math.cos(a), v * math.sin(a), 1.2 + 5.5 * rng.random() ** 2.5, rng.uniform(-10, 8), rng.uniform(0, 3), [int(c * shade) for c in (48, 74, 104)]))
    for i in range(17):
        a = math.radians(14 + i * 9.3 + rng.uniform(-5, 5))
        plumes.append((a, rng.uniform(250, 560) * (1.1 if a < 1.6 else .85), rng.uniform(9, 20), rng.uniform(.75, 1.2)))
    pictures = []
    for t in times:
        sharp, dust = Image.new("RGBA", (size * 2, size * 2)), Image.new("RGBA", (size, size))
        d, e = ImageDraw.Draw(sharp), ImageDraw.Draw(dust)
        strength = max(0, 1 - t / .55)
        for a, v, wide, shade in plumes:         # lumps along an arc, wide at the foot and torn at the tip
            for k in range(26):
                late = t * (1 - k / 26)
                fade = 1 - (k / 26) * .2
                px, py = x + v * math.cos(a) * late, y - max(v * math.sin(a) * late - G * late * late / 2 * .8, -4)
                r = wide * (.25 + .75 * k / 26) * (1 + t * 1.5) * rng.uniform(.45, 1)
                px, py, tone = px + rng.uniform(-.5, .5) * r, py + rng.uniform(-.5, .5) * r, shade * rng.uniform(.5, 1.05)
                e.ellipse([px - r, py - r, px + r, py + r], fill=(int(72 * tone), int(101 * tone), int(133 * tone), int(215 * strength * fade)))
        for vx, vy, r, depth, turn, color in clods:
            if vy * t - G * t * t / 2 < 0: continue
            px, py = 2 * (x + vx * t), 2 * (y + depth - (vy * t - G * t * t / 2))
            corners = [(px + r * m * math.cos(turn + t * 9 + n * 1.257), py + r * m * math.sin(turn + t * 9 + n * 1.257)) for n, m in enumerate((1.2, .7, 1.1, .8, 1))]
            d.polygon(corners, fill=(*color, 255))
        layers = []
        for im in (dust.filter(ImageFilter.GaussianBlur(1.3 + t * 9)), sharp.resize((size, size), Image.LANCZOS)):
            a = np.asarray(im, np.float32) / 255
            layers.append(np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1))
        pictures.append(over(*layers))
    return pictures


def other(kind):
    o, folder = EXPLOSIONS[kind], IN + kind + "/"
    place = json.load(open(folder + "place.json"))
    pictures = [Image.open(folder + f"{f:02d}.png").convert("RGBA") for f in range(o["frames"])]
    size, widest = pictures[0].width, 0
    for im in pictures:
        a = np.asarray(im, np.int32)
        columns = np.nonzero(((a[..., 0] - a[..., 2] > 70) & (a[..., 3] > 90)).sum(0) > 2)[0]
        if len(columns): widest = max(widest, columns.max() + 1 - columns.min())
    scale = o["width"] * 4 / widest
    SIZE, x0, y0 = round(size * scale), place["x"] * scale, place["y"] * scale
    print(kind, "scaled by", round(scale, 2), "DRAFT" if place["draft"] else "")
    clods = earth(SIZE, x0, y0, [.02, .045, .08, .12, .17, .23, .3, .38, .46, .55, .64, .74]) if kind == "shell" else None
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    edge = np.minimum(np.minimum(x, SIZE - 1 - x), np.minimum(y, SIZE - 1 - y)) / (SIZE * .14)      # the box of the simulation cuts the smoke
    result = []
    for f in range(o["frames"]):
        a = heat(load(folder + f"{f:02d}.png", (SIZE, SIZE)), o["hot"], o["yellow"])
        fire = np.clip((a[..., 2:3] - a[..., :1]) / np.maximum(a[..., 3:], 1e-4) * 3 - .3, 0, 1)
        a[..., :3] = np.minimum(a[..., :3] * (fire + (1 - fire) * np.array(o["smoke"])), a[..., 3:])
        last = f - o["frames"] + len(o["fade"])
        a = a * (np.clip(edge, 0, 1) ** .7)[..., None] * (o["fade"][last] if last >= 0 else 1)
        if clods: a = over(clods[f], a) if f < 4 else over(a, clods[f])      # first behind the fire
        result.append(a)
    replace(o["table"], result, x0, y0 - o["down"] * 4)


def explosion():
    SIZE, pictures = 512, []
    for f in range(13):
        a = heat(load(IN + f"explosion/{f:02d}.png", (SIZE, SIZE)), 1.15, .92) * (1, 1, 1, 1, 1, 1, 1, 1, .95, .9, .8, .65, .5)[f]
        y, x = np.mgrid[0:SIZE, 0:SIZE]
        edge = np.minimum(np.minimum(x - 8, 500 - x), np.minimum(y - 4, SIZE - 1 - y))       # the box of the simulation cuts the smoke
        pictures.append(a * (np.clip(edge / 80, 0, 1) ** .7)[..., None])
    replace(144, pictures, 223, 336)


def replace(table, pictures, cx, cy):
    """Puts the pictures of a table of MOBD 22 into explosions.hds; cx, cy: the point of the sprite in them"""
    blob = open(K.R + "bin/HD/explosions.hds", "rb").read()
    sprites = {}
    for i in range(struct.unpack_from("<I", blob, 12)[0]):
        *key, x, y, w, h, p = struct.unpack_from("<4I4iI", blob, 20 + 36 * i)
        sprites[tuple(key)] = (x, y, np.frombuffer(blob, np.uint8, 4 * w * h, p).reshape(h, w, 4))
    L = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
    start = L.tab("MOBD")[22] + table
    for f, a in enumerate(pictures):
        frame = L.u(start + 4 + 4 * f)
        ox, oy = struct.unpack_from("<ii", L.d, frame)
        image = L.u(frame + 12)
        w, h, v = K.raw_hash(L, image)
        key = (v, w, h, L.u(image + 4) & 1)
        assert key in sprites
        a = finish(a)
        ys, xs = np.nonzero(a[..., 3])
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        sprites[key] = (round(x0 - cx) + ox * 4, round(y0 - cy) + oy * 4, a[y0:y1, x0:x1])
    write("explosions", sprites)


kind = sys.argv[1]
if kind in EXPLOSIONS: other(kind)
else: {"jet": jet, "explosion": explosion}[kind]()
