"""Builds a Kaos Mode map with ruined landmarks from a plan in art/design/maps/landmarks/: level file, HD pack, preview.

    python art/design/maps/landmarks/one.py beijing     from the repository root: checks the plan
    python art/design/maps/landmarks/mock.py beijing    the drawings of the ruins, how they lean and how deep they sit
    python art/prototype/landmark_map.py mlti_18        writes bin/LEVELS/640/MLTI_18.LVL, bin/HD/mlti_18.hdm and map.jpg
    python art/prototype/landmark_map.py mlti_18 oil    only what the deposits of the finished level hold

Ground, roads, houses and trees are cells of finished maps as in make_map.py. Only tiles that a landmark, its shadow, the square or a road
end changes are new: they go into the pack as pictures of its own, and in the colours of the level's palette into the level file, for the game without HD.
"""
import json, os, struct, subprocess, sys
from collections import Counter
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, HERE + "/../design/maps/landmarks"]
import kknd_assets as K
import make_map as M
import repaint_map as R
import reuse_map as U
import ruins

C, Z, HT = 64, 256, U.HT        # a cell in original and in HD pixels, a tile in HD pixels
PLANS = K.R + "art/prototype/out/landmarks/"
A, B = "mlti_13", "mlti_01"     # the original maps with ruined cities

# map, row and column, height and width in cells; then row of the foot and column of the middle within the piece
WHITE, ORANGE, DARK = (A, 10, 21, 3, 2, 1.96, .8), (A, 48, 16, 2, 2, 1.55, 1.2), (A, 36, 13, 3, 2, 2.66, 1)
GREEN, SHOP, TALL = (A, 38, 10, 3, 2, 2.5, 1), (A, 36, 42, 2, 2, 1.4, .8), (A, 27, 2, 4, 3, 3, 1.4)
HUT, ROOF, HUTS = (A, 41, 29, 2, 3, 1.95, 1.6), (A, 44, 0, 3, 3, 2.5, 1.2), (A, 38, 2, 3, 3, 2.7, 1.4)
HOUSES, RUBBLE = [WHITE, DARK, ORANGE, GREEN, WHITE, SHOP, DARK], [HUT, ROOF, HUTS]
TREES = (B, 26, 0, 3, 4, 2.5, 1.8)
# pieces at a fixed place: row and column of the upper left corner
MAPS = {
    "mlti_18": dict(plan="beijing", seed=18, row=(1700, 2200),
        fixed=[((A, 0, 0, 3, 4), 0, 6), ((A, 36, 18, 5, 6), 41, 16), ((B, 26, 0, 6, 8), 32, 0), (TALL, 20, 47)],
        # what becomes plain ground: arms of a crossing that has to be a corner or an end, a scrap of road beside the houses; left, top, right, bottom in cells
        erase=[(17.6, 31, 18.52, 33), (31.48, 31, 32.4, 33), (39.48, 37, 40.4, 39), (11, 37, 12.4, 39), (15.9, 40.9, 16.95, 41.6)]),
}


class Own:
    """New tiles in the form of a level, for M.write_level()."""
    def __init__(s, ny, nx):
        s.name, s.l, s.box = "own", type("", (), {"d": bytearray(4)})(), {}
        s.tiles = [np.zeros((ny, nx), int) for _ in range(2)]

    def add(s, k, y, x, pixels):
        if not pixels.any(): return
        s.tiles[k][y, x] = len(s.l.d)
        s.l.d += bytes(4) + pixels.astype(np.uint8).tobytes()

    def rects(s, y, x): return s.box.get((y, x), [])


def lay(plan, p, levels, names, cells, taken):
    def put(piece, row, column, force=False):
        source, a, b, h, w = piece[:5]
        if not (0 <= row and row + h <= 50 and 0 <= column and column + w <= 50): return False
        if taken[row:row + h, column:column + w].any(): return False
        for y, x in np.ndindex(h, w): cells[row + y, column + x] = names.index(source), a + y, b + x
        taken[row:row + h, column:column + w] = True
        return True

    open_road, stand = np.zeros(taken.shape, bool), []

    def road(y, x, v, u):
        cells[y, x] = names.index(A), v, u
        taken[y, x] = open_road[y, x] = True

    straight, met = [], Counter()
    for line in plan["road"]:
        for (a, b), (c, d) in zip(line, line[1:]):
            a, b, c, d = map(int, (a, b, c, d))
            if a == c:
                straight.append((a, min(b, d), a, max(b, d)))
                for y in range(min(b, d), max(b, d)):
                    for i in (0, 1): road(y, a - 1 + i, 15 + y % 4, 8 + i)
            else: straight.append((min(a, c), b, max(a, c), b))
    for a, b, c, d in straight:
        if b == d:
            for x in range(a, c):
                for i in (0, 1): road(b - 1 + i, x, 15 + i, 44 + x % 6)
    for a, b, c, d in straight:
        for e, f, g, h in straight:
            if a != c or f != h or not (e <= a <= g and b <= f <= d): continue
            up, down = any(q == a == s and r < f <= t for q, r, s, t in straight), any(q == a == s and r <= f < t for q, r, s, t in straight)
            v, u = (41, 8) if up and down else (29, 14) if up else (15, 42)
            for i, j in np.ndindex(2, 2): road(f - 1 + i, a - 1 + j, v + i, u + j)
    for piece, row, column in p["fixed"]:
        if not put(piece, row, column): raise SystemExit("no room at %d, %d" % (row, column))

    def near(piece, x, y):
        """Beside the place in the plan, at most two cells away."""
        for dy, dx in sorted(np.ndindex(5, 5), key=lambda q: np.hypot(q[0] - 2, q[1] - 2)):
            if put(piece, round(y - piece[5]) + dy - 2, round(x - piece[6]) + dx - 2): return
        print("  left out: a building at %.1f, %.1f" % (x, y))
    for i, (_, x, y, dx, dy) in enumerate(plan["house"]):
        beside = [k for _, k in sorted((np.hypot(x - a, y - b), k) for a, b, k in stand)[:3]]      # not the same as the next three
        k = next(k for k in (j % len(HOUSES) for j in range(i, i + len(HOUSES))) if HOUSES[k] not in [HOUSES[b] for b in beside])
        near(HOUSES[k], x, y + dy / 2)
        stand.append((x, y, k))
    for i, (x, y, dx, dy) in enumerate(plan["rubble"]): near(RUBBLE[i % len(RUBBLE)], x, y + dy)
    for _, x, y, dx, dy in plan["blob"]: near(TREES, x, y + dy)
    return open_road


def soft_noise(r, h, w, size):
    return R.resize(r.random((h // size + 2, w // size + 2, 3)).astype(np.float32), h, w)[..., 0]


def square(canvas, area, path, r):
    """The slabs of the square, from the picture if there is one, with ragged borders."""
    _, a, b, dx, dy = area
    x0, y0, w, h = int((a - dx / 2 - .5) * Z), int((b - dy / 2 - .5) * Z), int((dx + 1) * Z), int((dy + 1) * Z)
    G = canvas[y0:y0 + h, x0:x0 + w].astype(np.float32)
    y, x = np.mgrid[:h, :w].astype(np.float32) / Z
    edge = np.minimum(np.minimum(x, dx + 1 - x), np.minimum(y, dy + 1 - y))
    ragged = (soft_noise(r, h, w, 200) - .5) * .9 + (soft_noise(r, h, w, 40) - .5) * .25
    if os.path.exists(path):
        m = np.clip((edge - .45 + ragged * .8) * 9, 0, 1)
        slab = R.resize(R.read_image(path)[..., :3], h, w)
    else:
        m = np.clip((edge - .45 + ragged) * 9, 0, 1) * (.35 + .65 * (soft_noise(r, h, w, 300) > .38))* .7
        joint = ((x * 1.5) % 1 < .05) | ((y * 1.5) % 1 < .05)
        slab = np.where(joint, 84, 104 + 22 * soft_noise(r, h, w, 12))[..., None] * np.array([1.02, .93, .8], np.float32)
    canvas[y0:y0 + h, x0:x0 + w] = np.clip(G * (1 - m[..., None]) + slab * m[..., None] + .5, 0, 255)
    return x0, y0, w, h


def erase(canvas, box, plain, r):
    x0, y0, x1, y1 = [int(v * Z) for v in box]
    v, u = plain
    h, w, e = y1 - y0, x1 - x0, 40
    y, x = np.mgrid[:h, :w]
    d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + (soft_noise(r, h, w, 60) - .5) * 50
    m = np.clip(d / e, 0, 1)[..., None]
    canvas[y0:y1, x0:x1] = np.clip(canvas[y0:y1, x0:x1] * (1 - m) + canvas[v:v + h, u:u + w] * m + .5, 0, 255)


def main(name):
    p, r = MAPS[name], np.random.default_rng(MAPS[name]["seed"])
    plan = json.load(open(PLANS + p["plan"] + ".json"))
    names = [A, B]
    levels = [M.Level(n) for n in names]
    base = levels[0]
    H, W = base.h, base.w
    cells, taken = np.full((H, W, 3), -1), np.zeros((H, W), bool)
    # room for the landmarks, so that no house gets there
    stored = np.load(PLANS + p["plan"] + "_ruins.npz")
    for i, (x, y, wide, _, _) in enumerate(stored["how"]):
        tall = wide * stored["a%d" % i].shape[0] / stored["a%d" % i].shape[1]
        taken[max(int(y - tall), 0):int(y + .6), int(x - wide / 2):int(x + wide / 2) + 1] = True
    for _, a, b, dx, dy in plan["area"]: taken[int(b - dy / 2):int(b + dy / 2) + 1, int(a - dx / 2):int(a + dx / 2) + 1] = True
    reserved = taken.copy()
    roads = lay(plan, p, levels, names, cells, taken)
    M.fill(base, cells, r)

    # the HD picture of the cells, as the engine will put it together
    library, first, packs = [], {}, [M.read_refs(n) for n in names]
    files = sorted({f for q in packs for f in q[0]})
    for f in files:
        first[f] = len(library)
        library += [q.pixels for q in U.read_pack(f)]
    src, refs = np.empty((2 * H, 2 * W, 3), int), np.empty((2 * H, 2 * W, 4), int)
    index, cover = np.zeros((2 * H, 2 * W), int), []
    for y, x in np.ndindex(2 * H, 2 * W):
        n, v, u = cells[y // 2, x // 2]
        f, picture, sy, sx = packs[n][1][2 * v + y % 2, 2 * u + x % 2]
        file = packs[n][0][f]
        src[y, x], refs[y, x] = (first[file] + picture, sy, sx), (1 + files.index(file), picture, sy, sx)
    canvas = U.paste(np.zeros((2 * H * HT, 2 * W * HT, 3), np.uint8), src, library, True)
    del library
    before = canvas.copy()

    # what is new
    windows = []
    even = [(y, x) for y, x in np.argwhere(~taken[:H - 1, :W - 1]) if not taken[y:y + 2, x:x + 2].any()]
    for box in p["erase"]:
        y, x = even[r.integers(len(even))]
        erase(canvas, box, (y * Z, x * Z), r)
        windows.append([int(v * Z) for v in box])
    for area in plan["area"]:
        x, y, w, h = square(canvas, area, K.R + "art/design/scenery/%s/square.png" % p["plan"], r)
        windows.append([x, y, x + w, y + h])
    front, blocked = np.zeros(canvas.shape[:2], np.uint8), np.zeros((H, W), bool)
    for i, (x, y, wide, lean, depth) in enumerate(stored["how"]):
        picture, alpha = stored["p%d" % i].astype(np.float32), stored["a%d" % i].astype(np.float32) / 255
        tall = wide * alpha.shape[0] / alpha.shape[1]
        x0, x1 = max(int(x - wide / 2 - 2), 0), min(int(x + wide / 2 + 3), W)
        y0, y1 = max(int(y - tall - 1.5), 0), min(int(y + 2), H)
        G, laid = canvas[y0 * Z:y1 * Z, x0 * Z:x1 * Z].astype(np.float32), []
        ruins.slump(G, Z, stored["med"], picture, alpha, x - x0, y - y0, wide, lean, depth, laid=laid)
        canvas[y0 * Z:y1 * Z, x0 * Z:x1 * Z] = np.clip(G + .5, 0, 255)
        windows.append([x0 * Z, y0 * Z, x1 * Z, y1 * Z])
        for a, b, al, line in laid:
            h, w = al.shape
            rows = np.arange(a, a + h)[:, None]
            stands = ((al > .5) & (rows > line - .7 * Z)).any(0)                    # columns in which the piece reaches the ground
            part = front[y0 * Z + a:y0 * Z + a + h, x0 * Z + b:x0 * Z + b + w]
            np.maximum(part, np.where(rows < line - .6 * Z, al * 255, 0).astype(np.uint8), out=part)     # lower down it stays behind units
            ground = np.zeros((y1 * Z - y0 * Z, x1 * Z - x0 * Z), np.float32)
            ground[a:a + h, b:b + w] = stands & (rows > line - 1.25 * Z) & (rows < line + .1 * Z)
            share = ground.reshape(y1 - y0, Z, x1 - x0, Z).mean((1, 3))
            blocked[y0:y1, x0:x1] |= share > .3
        print("ruin %d done" % i, flush=True)

    changed = (np.abs(canvas.astype(np.int16) - before).max(-1) > 1).reshape(2 * H, HT, 2 * W, HT).any((1, 3))
    del before
    # the level: new tiles in the palette
    own = Own(2 * H, 2 * W)
    n_own = len(levels)
    pal = base.palette[1:240]
    small = canvas.reshape(2 * H * 32, 4, 2 * W * 32, 4, 3).mean((1, 3), dtype=np.float32)
    over = front.reshape(2 * H * 32, 4, 2 * W * 32, 4).mean((1, 3), dtype=np.float32) > 128
    new = np.zeros((H, W), bool)
    for y, x in np.ndindex(H, W): new[y, x] = changed[2 * y:2 * y + 2, 2 * x:2 * x + 2].any() or blocked[y, x] or roads[y, x] and levels[cells[y, x, 0]].blocked[cells[y, x, 1], cells[y, x, 2]]
    for y, x in np.ndindex(2 * H, 2 * W):
        if not new[y // 2, x // 2]: continue
        n, v, u = cells[y // 2, x // 2]
        q = np.s_[y * 32:y * 32 + 32, x * 32:x * 32 + 32]
        if changed[y, x]:
            t = 1 + ((small[q].reshape(-1, 1, 3) - pal) ** 2).sum(-1).argmin(1).reshape(32, 32)
            own.add(0, y, x, t)
            own.add(1, y, x, np.where(over[q], t, 0))
        else:
            for k in (0, 1):
                t = int(levels[n].tiles[k][2 * v + y % 2, 2 * u + x % 2])
                if t: own.add(k, y, x, np.frombuffer(levels[n].l.d, np.uint8, 1024, t + 4).reshape(32, 32))
    for y, x in np.argwhere(new):
        n, v, u = cells[y, x]
        own.box[y, x] = [(6, 0, 0, -2147483648, 16384, 16384)] if blocked[y, x] else [] if roads[y, x] else levels[n].rects(v, u)
    hides = (front > 128).reshape(H, Z, W, Z).mean((1, 3)) > .15
    free = ~(taken & ~reserved) & ~blocked & ~hides
    for _, a, b, dx, dy in plan["area"]: free[int(b - dy / 2) - 1:int(b + dy / 2) + 2, int(a - dx / 2) - 1:int(a + dx / 2) + 2] &= True
    old = cells.copy()
    for y, x in np.argwhere(new): cells[y, x] = n_own, y, x
    # an oil well of the plan can lie in a corner that is hidden now: arrange() moves it to the nearest free ground
    spots = lambda *keys: [(a * C, b * C) for k in keys for a, b in plan[k]]
    solid = blocked | np.array([[bool(own.rects(y, x)) if new[y, x] else levels[old[y, x, 0]].blocked[old[y, x, 1], old[y, x, 2]] for x in range(W)] for y in range(H)])
    g, wells = rules(), spots("own", "contested")
    for turn in range(2):       # the second time with the oil of each base at the right distance from where everything stands now
        moved, starts = M.arrange(base, free, spots("base"), wells, spots("bunkers"), p["row"], 400)
        if turn == 0: wells = nearby(g["ways"], base, free, solid, moved, starts) + spots("contested")
    M.write_level(base, levels + [own], cells, moved, K.R + "bin/LEVELS/640/%s.LVL" % name.upper())
    reserves(name)
    level = M.Level(name)
    M.check_rigs(level)
    M.check_new(level)
    check(level)

    # the pack
    pictures = []
    for x0, y0, x1, y1 in windows:
        a, b, c, d = max(y0 // HT - 1, 0), max(x0 // HT - 1, 0), min(-(-y1 // HT) + 1, 2 * H), min(-(-x1 // HT) + 1, 2 * W)
        k = len(pictures)
        for y, x in np.argwhere(changed[a:c, b:d]) + (a, b):
            if refs[y, x, 0]: refs[y, x] = 0, k, y - a, x - b
        pictures.append((a, b, c - a, d - b, R.encode_blocks(canvas[a * HT:c * HT, b * HT:d * HT].astype(np.float32)).reshape((c - a) * 32, -1, U.B)))
    assert (refs[changed][:, 0] == 0).all()
    for y, x in np.ndindex(2 * H, 2 * W):
        if changed[y, x]:
            a = np.rint(front[y * HT:y * HT + HT, x * HT:x * HT + HT] / 17).astype(np.uint8)
            if not level.tiles[1][y, x] or not a.any(): continue
            a = a.reshape(32, 4, 32, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
            cover.append((a[:, ::2] | a[:, 1::2] << 4).tobytes())
        else:
            n, v, u = old[y // 2, x // 2]
            _, _, there, d, at = packs[n]
            k = int(there[2 * v + y % 2, 2 * u + x % 2])
            if not k: continue
            cover.append(d[at + (k - 1) * 8192:at + k * 8192])
        index[y, x] = len(cover)
    m = R.Map(name)
    U.write_pack(m, name, pictures, refs, files, index.astype("<u2").tobytes() + struct.pack("<I", len(cover)) + b"".join(cover))
    print("%d new tiles, %d in front of units" % (changed.sum(), len(cover)))
    os.makedirs(m.dir, exist_ok=True)
    os.makedirs(U.OUT, exist_ok=True)
    R.write_image(U.OUT + "map.png", canvas[::2, ::2].astype(np.float32))
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", U.OUT + "map.png", "--out", m.dir + "/map.jpg"], check=True, capture_output=True)
    # preview with blocked cells and places
    show = canvas[::8, ::8].astype(np.float32)
    for y, x in np.argwhere(level.blocked): show[y * 32 + 13:y * 32 + 19, x * 32 + 13:x * 32 + 19] = 255, 0, 0
    kinds = {q[3]: q[0] for q in base.places()}
    for q, x, y in moved:
        colour = {M.START: (255, 255, 255), M.OIL: (0, 0, 0), M.BUNKER: (0, 200, 255), M.UNIT: (255, 255, 0)}.get(kinds[q], (255, 0, 200))
        s = 3 if kinds[q] == M.UNIT else 12
        show[max(int(y / 2) - s, 0):int(y / 2) + s, max(int(x / 2) - s, 0):int(x / 2) + s] = colour
    R.write_image(U.OUT + name + "_plan.png", show)
    R.write_image(U.OUT + name + "_original.png", level.rgb[::2, ::2])


def nearby(ways, base, free, solid, moved, starts):
    """Three deposits for every base: steps to it as in the plans, clear of its buildings, nearer to it than to any other base."""
    kinds = {q[3]: q[0] for q in base.places()}
    there = [(x / C, y / C) for q, x, y in moved if kinds[q] not in (M.OIL, M.BUNKER, M.UNIT)]
    field = [ways(solid, starts[i][0] / C, starts[i][1] / C) for i in range(6)]
    result, places = [], [(y, x) for y in range(2, free.shape[0] - 2) for x in range(2, free.shape[1] - 2) if free[y - 1:y + 2, x - 1:x + 2].all()]
    for steps in (7, 12, 14):
        for i in range(6):
            for clear, gap in ((2.3, 4), (1.6, 3.4), (1.2, 2.5)):
                fit = [(abs(field[i][y, x] - steps), y, x) for y, x in places if field[i][y, x] + 3 <= min(f[y, x] for k, f in enumerate(field) if k != i)
                       and all(np.hypot(x + .5 - a, y + .5 - b) >= clear for a, b in there) and all(np.hypot(x + .5 - a, y + .5 - b) >= gap for a, b in result)]
                if fit and min(fit)[0] <= 2: break
            _, y, x = min(fit)
            result.append((x + .5, y + .5))
    return [(a * C, b * C) for a, b in result]


def rules():
    f = HERE + "/../design/maps/landmarks/plan.py"
    s, g = open(f).read(), {"__file__": f, "__name__": "plan"}
    exec(compile(s[:s.index('print("original maps')], f, "exec"), g)
    return g


def check(level):
    """The limits of plan.py, measured on the finished level."""
    g = rules()
    at = lambda kind: [(q[1] / C, q[2] / C) for q in level.places() if q[0] == kind]
    m = g["measure"](level.blocked, at(M.START), at(M.OIL), at(M.BUNKER))
    print("  ".join("%s %s" % (k, " ".join("%.0f" % v for v in m[k])) for k in m))
    for what, low, high in g["LIMITS"]:
        for i, v in enumerate(m[what]):
            if not low <= v <= high: print("  base %d: %s %.0f is outside of %d to %d" % (i + 1, what, v, low, high))
    for w in g["alone"](g["measure"].between) + g["uneven"](g["measure"].oil) + g["draws"](g["measure"].between, g["measure"].oil) + check_reserves(level, g): print("  " + w)


HOME, FOUGHT, RICH = 50000, 100000, 200000      # what a deposit holds, by whose it is


def reserves(name):
    """Writes into the level what every deposit holds: most between the sides, the richest about equally far from both."""
    path = K.R + "bin/LEVELS/640/%s.LVL" % name.upper(); level = M.Level(name); g = rules()
    at = lambda kind: [(q[1] / C, q[2] / C) for q in level.places() if q[0] == kind]
    g["measure"](level.blocked, at(M.START), at(M.OIL), at(M.BUNKER)); far = np.array(g["measure"].oil); side = np.array(g["SIDE"])
    a, b = far[side == 0].min(0), far[side == 1].min(0); lead = abs(a - b)
    wells = [q for q in level.places() if q[0] == M.OIL]; rigs = [q for q in level.places() if q[0] in M.RIGS]
    ruled = np.array([min(np.hypot(q[1] - r[1], q[2] - r[2]) for r in rigs) < 40 for q in wells])
    fought = (lead <= 7) & (np.minimum(a, b) > 9) & ~ruled
    middle = [np.hypot(q[1] / C - level.w / 2, q[2] / C - level.h / 2) for q in wells]
    order = sorted(np.nonzero(fought)[0], key=lambda i: (lead[i], middle[i])); rich, rest = [i for i in order[:1] if lead[i] <= 5], order[1:]
    # as many rich ones for either side: the one with fewer decides
    one, two = [i for i in rest if a[i] <= b[i]], [i for i in rest if a[i] > b[i]]; n = min(len(one), len(two))
    amount = np.full(len(wells), HOME); amount[one[:n] + two[:n]] = FOUGHT; amount[rich] = RICH
    data = bytearray(open(path, "rb").read())
    for q, v in zip(wells, amount): struct.pack_into("<I", data, 8 + q[3] + 60, int(v) // 500)
    open(path, "wb").write(data)
    for i in np.nonzero(amount > HOME)[0]: print("  %.1f, %.1f holds %d, %d and %d steps from the sides" % (wells[i][1] / C, wells[i][2] / C, amount[i], a[i], b[i]))


def check_reserves(level, g):
    """More than usual only between the sides, and about the same amount nearer to each side."""
    wells = [q for q in level.places() if q[0] == M.OIL]; amount = np.array([500 * level.l.u(q[3] + 60) for q in wells])
    far, side = np.array(g["measure"].oil), np.array(g["SIDE"]); a, b = far[side == 0].min(0), far[side == 1].min(0); found = []
    for i in np.nonzero(amount > HOME)[0]:
        if abs(a[i] - b[i]) > (5 if amount[i] > FOUGHT else 7): found.append("the deposit at %.1f, %.1f holds %d and belongs to one side" % (wells[i][1] / C, wells[i][2] / C, amount[i]))
    whose = amount <= FOUGHT       # the richest is nobody's
    one, two = amount[(a < b) & whose].sum(), amount[(a > b) & whose].sum()
    print("oil nearer to the Survivors %d, to the Evolved %d" % (one, two))
    if max(one, two) > 1.25 * min(one, two): found.append("one side has much more oil")
    return found


if __name__ == "__main__":
    if sys.argv[2:] == ["oil"]: reserves(sys.argv[1]); check(M.Level(sys.argv[1]))      # only the reserves of a finished map
    else: main(sys.argv[1])
