"""Repaints a whole level map with Codex and packs it for the game (macOS, needs numpy).

    python repaint_map.py paint surv_01     pieces that are already there are kept
    python repaint_map.py pack surv_01      joins the pieces, writes bin/HD/surv_01.hdm

Blender's Python has numpy: Blender.app/Contents/Resources/5.3/python/bin/python3.13
"""
import os, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K

S, T = 4, 32                        # HD pixels per original pixel, tile size
PW, PH = 384, 256                   # one piece, in original pixels: 1536 x 1024 HD pixels
CODEX = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
JOBS = 5

PROMPT = """Use your built-in image generation tool to repaint original.png as high resolution game art.

original.png is a piece of terrain from an old real time strategy game, enlarged from pixel art. The camera looks
down at 50 degrees, light comes from the upper left. Edit this image: keep the exact composition. Every cliff edge,
road border, tree, rock and object must stay at the same position with the same size and outline, as the result will
be laid exactly over the original and joined with neighbouring pieces. Do not add, move, or remove objects. Do not
change the framing or zoom.
{neighbours}
Replace the blurry pixels by realistic, detailed, painterly-realistic surfaces: sandstone cliffs with layers
and cracks, dry packed desert soil with fine irregular grain, few small pebbles and subtle cracks, short dry olive
grass, worn asphalt with faded lane markings, real bark and leaves. The ground must not have a regular pattern: no
grid, no weave, no canvas or paper texture. Keep the original's warm orange-brown palette and the brightness of each
area; the shaded sides of cliffs stay dark. Even lighting, no vignette, no added text, no border, no people, no
additional vehicles. Landscape format 1536x1024.

Save the result as result.png in the current directory. Do nothing else.
"""
NEIGHBOURS = """
Parts of the image along its borders are already repainted: they are sharp. Leave those parts exactly as they are and
continue their style, colours, brightness and level of detail into the blurry rest, without any visible seam.
"""


def read_image(path):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["sips", "-s", "format", "bmp", path, "--out", d + "/i.bmp"], check=True, capture_output=True)
        b = open(d + "/i.bmp", "rb").read()
    start, w, h, bits = struct.unpack_from("<I", b, 10)[0], *struct.unpack_from("<ii", b, 18), struct.unpack_from("<H", b, 28)[0]
    n, stride = bits // 8, (w * bits // 8 + 3) // 4 * 4
    a = np.frombuffer(b, np.uint8, stride * abs(h), start).reshape(abs(h), stride)[:, :w * n].reshape(abs(h), w, n)
    return (a[::-1] if h > 0 else a)[..., 2::-1].astype(np.float32)


def write_image(path, a):
    a = np.clip(a + .5, 0, 255).astype(np.uint8)
    K.png(path, a.shape[1], a.shape[0], a.tobytes())


def resize(a, h, w):
    """Bicubic, along both axes; averages when making smaller."""
    def weights(n, m):
        s = max(1.0, m / n)
        x = np.abs(((np.arange(n) + .5) * m / n - .5)[:, None] - np.arange(-8, m + 8)[None]) / s
        k = np.where(x < 1, 1.5 * x ** 3 - 2.5 * x ** 2 + 1, np.where(x < 2, -.5 * x ** 3 + 2.5 * x ** 2 - 4 * x + 2, 0))
        k /= k.sum(1, keepdims=True)
        out = k[:, 8:-8].copy()
        out[:, 0] += k[:, :8].sum(1)
        out[:, -1] += k[:, -8:].sum(1)
        return out.astype(np.float32)
    a = np.tensordot(weights(h, a.shape[0]), a, (1, 0))
    return np.moveaxis(np.tensordot(weights(w, a.shape[1]), a, (1, 1)), 0, 1)


def blur(a, sigma):
    r = int(sigma * 3) + 1
    k = np.exp(-(np.arange(-r, r + 1) / sigma) ** 2 / 2)
    k = (k / k.sum()).astype(np.float32)
    for ax in (0, 1):
        n = a.shape[ax]
        size = 1
        while size < n + 4 * r: size *= 2
        p = np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge")
        f = np.fft.rfft(k, size).reshape([-1 if i == ax else 1 for i in range(a.ndim)])
        a = np.take(np.fft.irfft(np.fft.rfft(p, size, axis=ax) * f, size, axis=ax), np.arange(2 * r, 2 * r + n), ax).astype(np.float32)
    return a


def without_stripes(a):
    """Generated images have faint stripes in every second row and column."""
    for ax in (0, 1):
        n = a.shape[ax]
        f = np.fft.rfft(a, axis=ax)
        t = np.clip((.97 - np.arange(f.shape[ax]) / (n / 2)) / .1, 0, 1)
        a = np.fft.irfft(f * (t * t * (3 - 2 * t)).reshape([-1 if i == ax else 1 for i in range(a.ndim)]), n, axis=ax).astype(np.float32)
    return a


class Map:
    def __init__(s, name):
        s.name = name
        s.dir = K.R + "art/design/maps/" + name
        l = K.L(K.R + "bin/LEVELS/640/%s.LVL" % name.upper())
        layers, palette = K.mapitem(l)
        palette = np.array(palette, np.float32)
        s.nx, s.ny = l.u(layers[0] + 12), l.u(layers[0] + 16)
        s.w, s.h = s.nx * T, s.ny * T
        s.index, s.prints, s.tiles = [], [], []
        for o in layers:
            a, hash = np.zeros((s.h, s.w), np.uint8), 0x811C9DC5
            nx, ny = l.u(o + 12), l.u(o + 16)       # mute_18: the upper layer is narrower than the ground, and empty
            own, tiles = [l.u(o + 20 + 4 * k) for k in range(nx * ny)], [0] * (s.nx * s.ny)
            for k, t in enumerate(own):
                y, x = k // nx * T, k % nx * T
                if t and x < s.w and y < s.h:
                    tiles[y // T * s.nx + x // T] = t
                    a[y:y + T, x:x + T] = np.frombuffer(l.d, np.uint8, T * T, t + 4).reshape(T, T)
                if k % 7 == 0:      # as map_fingerprint() in src/HdSprites.cpp
                    for i in range(5, T * T, 331): hash = ((hash ^ (l.d[t + 4 + i] if t else 0)) * 0x01000193) & 0xffffffff
            s.index.append(a); s.prints.append(hash); s.tiles.append(tiles)
        s.cover = s.index[1] > 0
        s.rgb = palette[np.where(s.cover, s.index[1], s.index[0])]

    def pieces(s):
        spread = lambda size, part: [round(i * (size - part) / n) for n in [-(-(size - part) * 100 // (part * 81))] for i in range(n + 1)]
        return [(r, c, x, y) for r, y in enumerate(spread(s.h, PH)) for c, x in enumerate(spread(s.w, PW))]

    def piece_dir(s, r, c):
        return "%s/work/%d_%d" % (s.dir, r, c)

    def result(s, r, c):
        """A finished piece, None if missing."""
        p = s.piece_dir(r, c) + "/result.png"
        return without_stripes(resize(read_image(p), PH * S, PW * S)) if os.path.exists(p) else None

    def input(s):
        """The enlarged original without the grid of its pixels."""
        return np.clip(resize(blur(s.rgb, .55), s.h * S, s.w * S), 0, 255)


def edge_weight(m, x, y, soft=48):
    """1 inside of a piece, falling to 0 at borders shared with other pieces."""
    def ramp(n, start, size):
        d = np.minimum(np.arange(n) + .5 if start else np.full(n, 1e9), n - np.arange(n) - .5 if start * S + n < size * S else np.full(n, 1e9))
        t = np.clip((d - 8) / (soft * S / 2), 0, 1)
        return (t * t * (3 - 2 * t)).astype(np.float32)
    return np.maximum(np.outer(ramp(PH * S, y, m.h), ramp(PW * S, x, m.w)), 1e-5)


def paint(m, only=None):
    pieces = m.pieces()
    original = m.input()
    print(m.name, m.w, "x", m.h, len(pieces), "pieces", flush=True)
    for turn in (0, 1):
        canvas, sure = original.copy(), np.zeros(original.shape[:2], bool)
        if turn:
            for r, c, x, y in pieces:
                a = m.result(r, c) if (r + c) % 2 == 0 else None
                if a is None: continue
                b = MARGIN
                area = np.s_[y * S + b:(y + PH) * S - b, x * S + b:(x + PW) * S - b]
                canvas[area] = a[b:-b, b:-b]
                sure[area] = True

        def run(p):
            r, c, x, y = p
            d = m.piece_dir(r, c)
            os.makedirs(d, exist_ok=True)
            write_image(d + "/original.png", canvas[y * S:(y + PH) * S, x * S:(x + PW) * S])
            for attempt in range(2):
                with open(d + "/log.txt", "w") as log:
                    subprocess.run([CODEX, "exec", "--ignore-user-config", "--skip-git-repo-check", "-s", "workspace-write",
                                    "-C", d, "-i", d + "/original.png", "-"], stdout=log, stderr=log, text=True,
                                   input=PROMPT.format(neighbours=NEIGHBOURS if turn else ""))
                if os.path.exists(d + "/result.png"): break
            print(r, c, "ok" if os.path.exists(d + "/result.png") else "MISSING, see " + d + "/log.txt", flush=True)

        todo = [p for p in pieces if (p[0] + p[1]) % 2 == turn and not os.path.exists(m.piece_dir(*p[:2]) + "/result.png")]
        with ThreadPoolExecutor(JOBS) as pool:
            list(pool.map(run, todo))


def drift(a, b):
    """How far a is moved against b, in HD pixels."""
    la, lb = [(x.mean(2) - blur(x.mean(2), 40)) * np.outer(np.hanning(x.shape[0]), np.hanning(x.shape[1])) for x in (a, b)]
    f = np.fft.rfft2(blur(la, 4)) * np.conj(np.fft.rfft2(blur(lb, 4)))
    c = np.fft.irfft2(f / (np.abs(f) + np.abs(f).mean()), la.shape)
    y, x = np.unravel_index(np.argmax(c), c.shape)
    return (y + a.shape[0] // 2) % a.shape[0] - a.shape[0] // 2, (x + a.shape[1] // 2) % a.shape[1] - a.shape[1] // 2


MARGIN = 6 * S      # the outermost pixels of a piece are the least reliable


def first_turn(m, x, y):
    """The parts of a piece of the second turn that its neighbours had already painted."""
    known = np.zeros((m.h * S, m.w * S), bool)
    for r, c, px, py in m.pieces():
        if (r + c) % 2 == 0:
            known[py * S + MARGIN:(py + PH) * S - MARGIN, px * S + MARGIN:(px + PW) * S - MARGIN] = True
    return known[y * S:(y + PH) * S, x * S:(x + PW) * S]


def join(m):
    """All pieces on one canvas."""
    original = m.input()

    def prepare(p):
        r, c, x, y = p
        a = m.result(r, c)
        if a is None: sys.exit("piece %d_%d is missing" % (r, c))
        o = original[y * S:(y + PH) * S, x * S:(x + PW) * S]
        dy, dx = drift(a, o)
        if 0 < max(abs(dy), abs(dx)) <= 12:
            a = np.roll(np.pad(a, ((12, 12), (12, 12), (0, 0)), mode="edge"), (-dy, -dx), (0, 1))[12:-12, 12:-12]
        # Larger areas get the original's tones, so pieces fit together and to the other sprites. The
        # parts that were given to the second turn are corrected on their own: there is a step around them.
        known = first_turn(m, x, y) if (r + c) % 2 else np.zeros(a.shape[:2], bool)
        gain = np.zeros_like(a)
        for part in (known, ~known):
            if not part.any(): continue
            w = part[..., None].astype(np.float32)
            g = np.clip((blur(o * w, 60) + .01) / (blur(a * w, 60) + .01), .6, 1.6)
            gain += np.where(part[..., None], g, 0)
        return np.clip(a * (1 + (gain - 1) * .9), 0, 255), (dx, dy)

    out, total = np.zeros_like(original), np.zeros(original.shape[:2], np.float32)
    pieces = m.pieces()
    with ThreadPoolExecutor(6) as pool:
        for (r, c, x, y), (a, moved) in zip(pieces, pool.map(prepare, pieces)):
            if any(moved): print("piece", r, c, "was off by", moved, flush=True)
            area = np.s_[y * S:(y + PH) * S, x * S:(x + PW) * S]
            w = edge_weight(m, x, y) * (1 if (r + c) % 2 == 0 else .02)    # the first turn wins
            out[area] += a * w[..., None]
            total[area] += w
    return out / total[..., None]


def cover_alpha(m, hd):
    """How much of every HD pixel belongs to the upper layer, which is drawn over units."""
    rough = np.clip(resize(m.cover.astype(np.float32), m.h * S, m.w * S), 0, 1)
    near = blur(rough, 6)
    front, back = (near > .72).astype(np.float32), (near < .06).astype(np.float32)
    # between them, the painted colour decides
    f, b = blur(hd * front[..., None], 14), blur(hd * back[..., None], 14)
    fw, bw = blur(front, 14)[..., None], blur(back, 14)[..., None]
    f, b = f / (fw + 1e-4), b / (bw + 1e-4)
    d = f - b
    t = ((hd - b) * d).sum(2) / ((d * d).sum(2) + 1)
    known = np.clip(np.minimum(fw, bw)[..., 0] * 20, 0, 1) * np.clip((d * d).sum(2) / 900, 0, 1)
    soft = np.clip(rough * 1.5 - .25, 0, 1)
    colour = np.clip(t * 1.8 - .4, 0, 1) * np.clip(blur(rough, 3) * 4, 0, 1)
    return soft * (1 - .7 * known) + colour * .7 * known


def encode_blocks(hd):
    """Every 4 x 4 pixels: two colours along the main direction and 2 bits per pixel."""
    b = hd.reshape(hd.shape[0] // S, S, hd.shape[1] // S, S, 3).transpose(0, 2, 1, 3, 4).reshape(-1, S * S, 3)
    def encode(part):
        mean = part.mean(1, keepdims=True)
        d = part - mean
        axis = d[np.arange(len(d)), np.argmax((d * d).sum(2), 1)]
        for _ in range(4):
            axis = np.einsum("nki,nk->ni", d, np.einsum("nki,ni->nk", d, axis))
            axis /= np.linalg.norm(axis, axis=1, keepdims=True) + 1e-9
        t = np.einsum("nki,ni->nk", d, axis)
        lo, hi = t.min(1), t.max(1)
        q = np.clip(np.rint((t - lo[:, None]) / (hi - lo + 1e-6)[:, None] * 3), 0, 3)
        # best end colours for this choice
        u = q / 3
        aa, ab, bb = ((1 - u) ** 2).sum(1), (u * (1 - u)).sum(1), (u * u).sum(1)
        pa, pb = np.einsum("nk,nki->ni", 1 - u, part), np.einsum("nk,nki->ni", u, part)
        det = aa * bb - ab * ab
        ok = det > 1e-3
        det = np.where(ok, det, 1)[:, None]
        c0 = np.where(ok[:, None], (bb[:, None] * pa - ab[:, None] * pb) / det, mean[:, 0])
        c1 = np.where(ok[:, None], (aa[:, None] * pb - ab[:, None] * pa) / det, mean[:, 0])
        ends = np.clip(np.rint(np.concatenate([c0[:, ::-1], c1[:, ::-1]], 1)), 0, 255).astype(np.uint8)
        q = q.astype(np.uint8).reshape(-1, S, S)
        return np.concatenate([ends, q[..., 0] | q[..., 1] << 2 | q[..., 2] << 4 | q[..., 3] << 6], 1)

    with ThreadPoolExecutor(6) as pool:
        return np.concatenate(list(pool.map(encode, np.array_split(b, 64))))


def pack_cover(m, hd):
    """What is in front of units, the end of a pack: an index for every tile, then 4 bits per pixel."""
    alpha = np.rint(cover_alpha(m, hd) * 15).astype(np.uint8)
    index, cover = np.zeros(m.nx * m.ny, np.uint16), []
    for k in range(m.nx * m.ny):
        y, x = k // m.nx * T * S, k % m.nx * T * S
        a = alpha[y:y + T * S, x:x + T * S]
        # only tiles of the upper layer: the lower parts of trees stay behind units
        if not m.tiles[1][k] or not a.any(): continue
        a = a.reshape(T, S, T, S).transpose(0, 2, 1, 3).reshape(-1, S * S)
        cover.append((a[:, ::2] | a[:, 1::2] << 4).tobytes())
        index[k] = len(cover)
    print(len(cover), "tiles in front")
    return index.tobytes() + struct.pack("<I", len(cover)) + b"".join(cover)


def pack(m, hd, path, margin=0):
    """See HdMap in src/HdSprites.cpp. margin: how many tiles hd has more than the original left and right."""
    header = struct.pack("<6I", 2 if margin else 1, S, m.nx, m.ny, *m.prints)
    if margin: header += struct.pack("<I", margin)
    with open(path, "wb") as f:
        f.write(b"KHDM" + header + encode_blocks(hd).tobytes() + pack_cover(m, hd))
    print(path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    level = Map(sys.argv[2])
    if sys.argv[1] == "paint": paint(level)
    elif sys.argv[1] == "pack":
        hd = join(level)
        write_image(level.dir + "/work/map.png", hd[::2, ::2] / 4 + hd[1::2, ::2] / 4 + hd[::2, 1::2] / 4 + hd[1::2, 1::2] / 4)
        subprocess.run(["sips", "-s", "format", "jpeg", level.dir + "/work/map.png", "--out", level.dir + "/map.jpg"], check=True, capture_output=True)
        pack(level, hd, K.R + "bin/HD/" + level.name + ".hdm")
    else: print("unknown step")
