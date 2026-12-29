"""Makes the HD version of a level map from tiles of maps that are finished, and has Codex paint only what is missing.

    python reuse_map.py plan  mlti_06     what can be reused, writes a preview, paints nothing
    python reuse_map.py make  mlti_06     paints the missing pieces, then writes bin/HD/mlti_06.hdm and map.jpg
    python reuse_map.py pack  mlti_06     the same without painting: stops if a piece is missing
    python reuse_map.py convert surv_01   turns a pack with a complete picture into one that other maps can refer to

The levels of the game are laid out with the same tiles of 32 x 32 pixels. A tile that is already painted somewhere is copied
together with its neighbours in areas as large as possible, and the borders of the areas are blended. Finished pieces are kept in
art/design/maps/<level>/work/, so `make` can be interrupted.

A pack (version 3) holds only what was painted for this map: pictures, stored in cells of 32 x 32 HD pixels, and for every tile of
the map the pack, picture and place it comes from. src/HdSprites.cpp puts the map together when a level is loaded, with the same
blending as paste(). So a pack never changes when more maps are added, and must not be repainted while others refer to it.
Uses pieces, colours and format of repaint_map.py. Blender's Python has numpy.
"""
import heapq, os, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K
import repaint_map as R
from repaint_map import S, T, PW, PH

HT, NX, NY, M = T * S, PW // T, PH // T, 24     # tile in HD pixels, piece in tiles, half of the blended border
OUT = K.R + "art/prototype/out/maps/"
# maps by landscape in the order in which they are made: each one can use those before it. Never change the order of finished maps.
LIBRARY = {"canyon": ["surv_01", "mlti_06", "mlti_04", "mlti_11", "mlti_10", "mlti_08", "mlti_14", "mlti_02", "surv_02", "surv_03", "surv_08", "surv_15", "surv_14", "surv_18", "surv_22", "surv_24",
                      "mute_15", "mute_20", "mute_09", "mute_23", "mute_11", "mute_19", "mute_06", "mute_12", "mute_04", "mute_02"],
           "ruins": ["mlti_01", "mlti_13", "mlti_05", "surv_04", "surv_09", "surv_11", "surv_13", "mute_21", "surv_23", "mute_13", "mute_25", "surv_19",
                     "mute_17", "mute_08", "surv_21", "mute_05", "mute_01"], "meadow": ["mlti_03", "mlti_07", "mlti_09", "mlti_12", "mlti_15", "surv_05", "surv_06", "surv_07", "surv_10", "surv_12",
                      "surv_20", "mute_14", "surv_16", "mute_22", "mute_16", "mute_24", "surv_17", "surv_25", "mute_10", "mute_03", "mute_07", "mute_18"]}
LANDSCAPE = {name: landscape for landscape, names in LIBRARY.items() for name in names}
SURFACES = {
    "canyon": "sandstone cliffs with layers and cracks, dry packed orange-brown desert soil with fine irregular grain, few small "
              "pebbles and subtle cracks, pale sand, short dry olive grass, worn asphalt, real bark, leaves and cactus",
    "ruins": "dry packed red-brown soil with fine irregular grain and few pebbles, low rocky ledges, worn asphalt with faded markings, "
             "ruined concrete houses and towers with broken windows and rubble, rusty bridges, dull blue-grey water with soft ripples",
    "meadow": "short dense muted green grass with irregular tufts, bare grey-brown earth and gravel, pale rock ledges, grey boulders and "
              "rocky hills, old stone walls, dark bushes and fir trees",
}
PROMPT = """Use your built-in image generation tool to repaint original.png as high resolution game art.

original.png is a piece of terrain from an old real time strategy game. The camera looks down at 50 degrees, light comes from
the upper left. Edit this image: keep the exact composition. Every cliff edge, road border, tree, rock, building and object must
stay at the same position with the same size and outline, as the result will be laid exactly over the original and joined with
neighbouring pieces. Do not add, move, or remove objects. Do not change the framing or zoom.
%s
Replace the blurry pixels by realistic, detailed, painterly-realistic surfaces: %s. The ground must not have a regular pattern: no grid, no
weave, no canvas or paper texture. Keep the original's palette and the brightness of each area; shaded sides stay dark. Even
lighting, no vignette, no added text, no border, no people, no additional vehicles. Landscape format 1536x1024.

Save the result as result.png in the current directory. Do nothing else.
"""
SHARP = """
Parts of the image are already repainted: they are sharp. Leave those parts exactly as they are and continue their style, colours,
brightness and level of detail into the blurry rest, without any visible seam.
"""
ids = {}


def grid(m):
    """The number of the tile in every cell; the same picture has the same number in all maps."""
    a = m.rgb.astype(np.uint8)
    return np.array([[ids.setdefault(a[y:y + T, x:x + T].tobytes(), len(ids)) for x in range(0, m.w, T)] for y in range(0, m.h, T)])


CELL, B = 8, 10     # blocks per side of a cell, bytes per block


class Picture:
    """Painted tiles: ids of those that may be copied (else -1), and the pixels around them."""
    def __init__(s, file, number, y, x, tiles, pixels):
        s.file, s.number, s.y, s.x, s.tiles, s.pixels = file, number, y, x, tiles, pixels


def decode(b):
    h, w = b.shape[:2]
    out = np.empty((h * S, w * S, 3), np.uint8)
    ends = b[..., :6].astype(np.uint16).reshape(h, w, 2, 3)[..., ::-1]
    for y in range(S):
        for x in range(S):
            q = (b[..., 6 + y] >> 2 * x & 3)[..., None].astype(np.uint16)
            out[y::S, x::S] = (ends[:, :, 0] * (3 - q) + ends[:, :, 1] * q + 1) // 3
    return out


def cells_of(y, x, h, w):
    """The cells that tile y, x of a picture of h x w tiles needs, with the border that is blended."""
    return np.ix_(np.clip(np.arange(4 * y - 1, 4 * y + 5), 0, 4 * h - 1), np.clip(np.arange(4 * x - 1, 4 * x + 5), 0, 4 * w - 1))


def read_pack(name):
    """The pictures that belong to a finished map."""
    ids_here = grid(R.Map(name))
    d = open(K.R + "bin/HD/%s.hdm" % name, "rb").read()
    version, scale, nx, ny, _, _, _, files, pictures, count = struct.unpack_from("<10I", d, 4)
    assert d[:4] == b"KHDM" and version == 3 and scale == S, name + ": use `convert` first"
    at = 44 + 16 * files
    places = np.frombuffer(d, "<u4", 4 * pictures, at).reshape(-1, 4)
    at += 16 * pictures
    cells = np.frombuffer(d, np.uint8, count * CELL * CELL * B, len(d) - count * CELL * CELL * B).reshape(-1, CELL, CELL, B)
    result = []
    for number, (y, x, h, w) in enumerate(places.tolist()):
        index = np.frombuffer(d, "<u4", 16 * h * w, at).reshape(4 * h, 4 * w)
        at += 64 * h * w
        blocks = np.zeros((4 * h, 4 * w, CELL, CELL, B), np.uint8)
        blocks[index > 0] = cells[index[index > 0] - 1]
        tiles = ids_here[y:y + h, x:x + w].copy()
        for v in range(h):
            for u in range(w):
                if not index[cells_of(v, u, h, w)].all(): tiles[v, u] = -1
        result.append(Picture(name, number, y, x, tiles, decode(blocks.transpose(0, 2, 1, 3, 4).reshape(h * T, w * T, B))))
    return result


def write_pack(m, name, own, refs, files, cover):
    """own: (y, x, h, w, blocks) of every picture; refs: file (0 is this one), picture, y, x of every tile; cover: as packed by R.cover()."""
    grids, cells, count = [], [], 0
    for k, (y, x, h, w, blocks) in enumerate(own):
        used = np.zeros((4 * h, 4 * w), bool)
        for _, _, v, u in refs[(refs[..., 0] == 0) & (refs[..., 1] == k)].tolist(): used[cells_of(v, u, h, w)] = True
        index = np.zeros((4 * h, 4 * w), "<u4")
        index[used] = np.arange(count + 1, count + 1 + used.sum())
        count += int(used.sum())
        grids.append(index.tobytes())
        cells.append(blocks.reshape(4 * h, CELL, 4 * w, CELL, B).transpose(0, 2, 1, 3, 4)[used].tobytes())
    path = K.R + "bin/HD/%s.hdm" % name
    with open(path + ".part", "wb") as f:      # an interrupted pack must not look finished
        f.write(b"KHDM" + struct.pack("<10I", 3, S, m.nx, m.ny, *m.prints, 0, len(files), len(own), count))
        f.write(b"".join(n.encode().ljust(16, b"\0") for n in files))
        f.write(b"".join(struct.pack("<4I", *p[:4]) for p in own) + b"".join(grids))
        f.write(refs.astype("<u2").tobytes() + cover + b"".join(cells))
    os.replace(path + ".part", path)
    print(path, os.path.getsize(path) // 1024, "KB")


def convert(name):
    m, path = R.Map(name), K.R + "bin/HD/%s.hdm" % name
    d = open(path, "rb").read()
    assert d[:4] == b"KHDM" and struct.unpack_from("<4I", d, 4) == (1, S, m.nx, m.ny), "not a complete picture"
    size = m.nx * m.ny * T * T * B
    blocks = np.frombuffer(d, np.uint8, size, 28).reshape(m.ny * T, m.nx * T, B)
    y, x = np.mgrid[:m.ny, :m.nx]
    write_pack(m, name, [(0, 0, m.ny, m.nx, blocks)], np.stack([y * 0, y * 0, y, x], -1), [], d[28 + size:])


def sources(want, free, libraries):
    """For the free cells of want: the library and cell to copy from (-1: none), in areas as large as possible."""
    H, W = want.shape
    src, free = np.full((H, W, 3), -1), free.copy()
    have = []
    for n, tiles in enumerate(libraries):
        y, x = np.nonzero(tiles >= 0)
        have.append(np.stack([tiles[y, x], np.full(len(y), n), y, x], 1))
    have = np.concatenate(have or [np.zeros((0, 4), int)])
    have = have[np.argsort(have[:, 0], kind="stable")]
    cells = np.nonzero(free.ravel())[0]
    first = np.searchsorted(have[:, 0], want.ravel()[cells], "left")
    number = np.searchsorted(have[:, 0], want.ravel()[cells], "right") - first
    # every pair of a free cell and a place with the same tile, sorted by how far the place is shifted
    cell = np.repeat(cells, number)
    _, n, y, x = have[np.repeat(first, number) + np.arange(number.sum()) - np.repeat(np.cumsum(number) - number, number)].T
    dy, dx = y - cell // W, x - cell % W
    key = (n * 4096 + dy + 2048) * 4096 + dx + 2048
    order = np.argsort(key, kind="stable")
    starts = np.nonzero(np.diff(key[order], prepend=-1))[0]
    offsets = [(int(n[o[0]]), int(dy[o[0]]), int(dx[o[0]]), cell[o]) for o in np.split(order, starts[1:]) if len(o)]
    flat = free.ravel()
    queue = [(-len(o[3]), i) for i, o in enumerate(offsets)]
    heapq.heapify(queue)
    while queue:
        _, i = heapq.heappop(queue)
        n, dy, dx, cells = offsets[i]
        cells = cells[flat[cells]]
        if not len(cells): continue
        if queue and -len(cells) > queue[0][0]:
            heapq.heappush(queue, (-len(cells), i))
            continue
        y, x = cells // W, cells % W
        src[y, x] = np.stack([np.full(len(cells), n), y + dy, x + dx], 1)
        flat[cells] = False
    return src


RAMP = np.clip((np.arange(-M, HT + M) + M + .5) / (2 * M), 0, 1)
RAMP = np.minimum(RAMP, RAMP[::-1]).astype(np.float32)


def patch(a, y, x):
    """A tile with the border around it, repeated at the edges of the map."""
    rows = np.clip(np.arange(y * HT - M, y * HT + HT + M), 0, a.shape[0] - 1)
    left, right = max(x * HT - M, 0), min(x * HT + HT + M, a.shape[1])
    p = np.asarray(a[rows[0]:rows[-1] + 1, left:right])[rows - rows[0]]
    return np.pad(p, ((0, 0), (left - (x * HT - M), x * HT + HT + M - right), (0, 0)), mode="edge").astype(np.float32)


def paste(canvas, src, pictures, complete=False):
    """Puts the cells of src into a new canvas. Neighbours that do not come from the same place are blended at the border."""
    out = canvas.copy()
    H, W = src.shape[:2]
    for y in range(H):
        acc = np.zeros((HT, W * HT + 2 * M, 3), np.float32)
        total, linear = np.zeros((HT, W * HT + 2 * M, 1), np.float32), np.zeros((HT, W * HT + 2 * M, 1), np.float32)
        for row in range(max(y - 1, 0), min(y + 2, H)):
            top = (row - y) * HT - M        # of the patch, seen from this row
            a, b = max(top, 0), min(top + HT + 2 * M, HT)
            if a >= b: continue
            for x in np.nonzero(src[row, :, 0] >= 0)[0]:
                n, sy, sx = src[row, x]
                w = (RAMP[a - top:b - top, None] * RAMP)[..., None]
                linear[a:b, x * HT:x * HT + HT + 2 * M] += w
                w = w ** 3                  # a short transition: a long one looks blurred
                acc[a:b, x * HT:x * HT + HT + 2 * M] += patch(pictures[n], sy, sx)[a - top:b - top] * w
                total[a:b, x * HT:x * HT + HT + 2 * M] += w
        acc, total, linear = acc[:, M:-M], total[:, M:-M], np.clip(linear[:, M:-M], 0, 1)
        if complete: linear[:] = 1          # at the edge of the map, too
        strip = out[y * HT:(y + 1) * HT]
        strip[:] = np.clip(acc / np.maximum(total, 1e-6) * linear + strip * (1 - linear) + .5, 0, 255)
    return out


def choose(want, known):
    """Pieces that together show every missing tile once, those with the most new tiles first."""
    H, W = known.shape
    spots = [(y, x) for y in sorted({*range(0, H - NY + 1, 2), H - NY}) for x in sorted({*range(0, W - NX + 1, 3), W - NX})]
    missing = [frozenset(want[y:y + NY, x:x + NX][~known[y:y + NY, x:x + NX]].tolist()) for y, x in spots]
    queue, done, result = [(-len(t), i) for i, t in enumerate(missing)], set(), []
    heapq.heapify(queue)
    while queue:
        _, i = heapq.heappop(queue)
        new = len(missing[i] - done)
        if not new: continue
        if queue and -new > queue[0][0]:
            heapq.heappush(queue, (-new, i))
            continue
        done |= missing[i]
        result.append(spots[i])
    return result


def paint(m, canvas, known, spots, landscape, allowed=True):
    """Has Codex paint pieces at the same time. Returns the pictures, None for one that failed."""
    def run(spot):
        y, x = spot
        d = "%s/work/reuse_%d_%d" % (m.dir, y, x)
        os.makedirs(d, exist_ok=True)
        area = np.s_[y * HT:(y + NY) * HT, x * HT:(x + NX) * HT]
        if allowed and not os.path.exists(d + "/result.png"):
            R.write_image(d + "/original.png", canvas[area].astype(np.float32))
            some = known[y:y + NY, x:x + NX].any()
            with open(d + "/log.txt", "w") as log:
                subprocess.run([R.CODEX, "exec", "--ignore-user-config", "--skip-git-repo-check", "-s", "workspace-write", "-C", d,
                                "-i", d + "/original.png", "-"], stdout=log, stderr=log, text=True,
                               input=PROMPT % (SHARP if some else "", SURFACES[landscape]))
        print(y, x, "ok" if os.path.exists(d + "/result.png") else "MISSING, see " + d + "/log.txt", flush=True)
        if not os.path.exists(d + "/result.png"): return None
        a = R.without_stripes(R.resize(R.read_image(d + "/result.png"), NY * HT, NX * HT))
        o = m.enlarged[area]
        dy, dx = R.drift(a, o)
        if 0 < max(abs(dy), abs(dx)) <= 12:
            a = np.roll(np.pad(a, ((12, 12), (12, 12), (0, 0)), mode="edge"), (-dy, -dx), (0, 1))[12:-12, 12:-12]
        gain = np.clip((R.blur(o, 60) + .01) / (R.blur(a, 60) + .01), .6, 1.6)
        return np.clip(a * (1 + (gain - 1) * .9), 0, 255)

    with ThreadPoolExecutor(R.JOBS) as pool:
        return list(pool.map(run, spots))


def make(name, step):
    m, landscape = R.Map(name), LANDSCAPE[name]
    m.enlarged = m.input()
    want = grid(m)
    others = LIBRARY[landscape][:LIBRARY[landscape].index(name)]
    library = [p for n in others for p in read_pack(n)]
    blank = np.clip(m.enlarged + .5, 0, 255).astype(np.uint8)
    canvas, src, own = blank.copy(), np.full((m.ny, m.nx, 3), -1), []
    while True:
        known = src[..., 0] >= 0
        more = sources(want, ~known, [p.tiles for p in library])
        src = np.where(known[..., None], src, more)
        known = src[..., 0] >= 0
        spots = choose(want, known)
        print("%s: %.1f%% of the map, %d pieces left" % (name, 100 * known.mean(), len(spots)), flush=True)
        if step == "plan":
            os.makedirs(OUT, exist_ok=True)
            canvas = paste(blank, src, [p.pixels for p in library])
            R.write_image(OUT + name + "_plan.png", canvas[::4, ::4].astype(np.float32))
            return
        if not spots: break
        # neighbours have to wait, so that they continue each other
        batch = []
        for y, x in spots:
            if len(batch) < R.JOBS and all(abs(y - v) > NY or abs(x - u) > NX for v, u in batch): batch.append((y, x))
        for y, x in batch:              # what the pieces and the tiles around them look like now
            c = np.s_[max(y - 2, 0):y + NY + 2, max(x - 2, 0):x + NX + 2]
            top, left = max(y - 1, 0), max(x - 1, 0)
            part = paste(blank[c[0].start * HT:c[0].stop * HT, c[1].start * HT:c[1].stop * HT], src[c], [p.pixels for p in library])
            part = part[(top - c[0].start) * HT:, (left - c[1].start) * HT:][:(y + NY + 1 - top) * HT, :(x + NX + 1 - left) * HT]
            canvas[top * HT:top * HT + part.shape[0], left * HT:left * HT + part.shape[1]] = part
        for (y, x), a in zip(batch, paint(m, canvas, known, batch, landscape, step == "make")):
            if a is None: sys.exit("A piece is missing, run it again to continue.")
            y0, x0, y1, x1 = max(y - 1, 0), max(x - 1, 0), min(y + NY + 1, m.ny), min(x + NX + 1, m.nx)
            pixels = canvas[y0 * HT:y1 * HT, x0 * HT:x1 * HT].copy()
            inside = np.s_[(y - y0) * HT:(y - y0 + NY) * HT, (x - x0) * HT:(x - x0 + NX) * HT]
            pixels[inside] = np.clip(a + .5, 0, 255)
            tiles = np.full((y1 - y0, x1 - x0), -1)
            for v, u in np.argwhere(~known[y:y + NY, x:x + NX]):
                tiles[y + v - y0, x + u - x0] = want[y + v, x + u]
                src[y + v, x + u] = len(library), y + v - y0, x + u - x0
            library.append(Picture(name, len(own), y0, x0, tiles, pixels))
            own.append((library[-1], inside))
            known[y:y + NY, x:x + NX] = True
    canvas = paste(blank, src, [p.pixels for p in library], True)
    for p, inside in own:           # around the pieces: what is there now
        h, w = p.tiles.shape
        around = canvas[p.y * HT:(p.y + h) * HT, p.x * HT:(p.x + w) * HT].copy()
        around[inside] = p.pixels[inside]
        p.pixels = around
    canvas = paste(blank, src, [p.pixels for p in library], True)
    print(len(own), "pieces painted", flush=True)

    files = sorted({library[n].file for n in np.unique(src[..., 0])} - {name}, key=others.index)
    refs = np.empty((m.ny, m.nx, 4), int)
    for y, x in np.ndindex(m.ny, m.nx):
        n, v, u = src[y, x]
        refs[y, x] = 0 if library[n].file == name else 1 + files.index(library[n].file), library[n].number, v, u
    pictures = [(p.y, p.x, *p.tiles.shape, R.encode_blocks(p.pixels.astype(np.float32)).reshape(p.tiles.shape[0] * T, -1, B)) for p, _ in own]
    write_pack(m, name, pictures, refs, files, R.pack_cover(m, canvas.astype(np.float32)))
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(m.dir, exist_ok=True)      # nothing was painted when a map has only known tiles
    np.save(OUT + name + ".npy", canvas)
    R.write_image(OUT + "map.png", canvas[::2, ::2].astype(np.float32))
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", OUT + "map.png", "--out", m.dir + "/map.jpg"],
                   check=True, capture_output=True)


if __name__ == "__main__":
    if sys.argv[1] == "convert": convert(sys.argv[2])
    elif sys.argv[1] in ("plan", "make", "pack"): make(sys.argv[2], sys.argv[1])
    else: print("unknown step")
