"""Builds a new Kaos Mode map of MAPS out of terrain of the original maps: bin/LEVELS/640/MLTI_16.LVL and bin/HD/mlti_16.hdm, for example.

    python make_map.py mlti_16    writes both files and a preview in art/prototype/out/maps/

Terrain is moved in cells of 64 x 64 pixels (2 x 2 tiles), together with what is passable there. Pieces have plain ground all
around, so they join without seams. The base file gives size, palette and everything else; only ground, passability and positions
change. The level is made from the files of the installed game and holds original art, like the levels that are already in the repository.
"""
import glob, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K
import repaint_map as R
from reuse_map import LANDSCAPE

C = 64      # size of a cell
ALIKE = .3  # obstacles a new map may have in common with another one
# colour of plain ground in the original by landscape, how much it may vary inside a cell, and the most blue without spots of another ground
GROUND = {"canyon": ((152, 101, 43), 42, 66), "meadow": ((76, 80, 11), 60, 60), "ruins": ((117, 72, 36), 60, 80)}
INTERFACE = {7, 8, 39, 72, 75, 77, 78, 80, 81, 84}
START, OIL, BUNKER, UNIT = 0, 123, 89, 1       # kinds of places
TOWERS = {109, 110, 140, 142}                  # one cell each
RIGS = {96, 129}                               # drill rigs of both sides, each has to stand on oil of its own

# landscape: a cell of the object, so that component() finds the rest of it, and the row and column where its upper left corner goes
MESA, BLOCK, DUNE = ("mlti_14", 12, 23), ("mlti_11", 33, 42), ("mlti_14", 27, 24)
CACTI, PILLAR, PILLARS, ROCKS, STONES = ("mlti_14", 1, 17), ("mlti_14", 26, 34), ("mlti_14", 31, 35), ("mlti_14", 3, 29), ("mlti_14", 4, 34)
RIDGE, RIDGE2, RIDGE_FIRS, BEND = ("mlti_15", 14, 6), ("mlti_15", 6, 30), ("mlti_15", 27, 29), ("mlti_15", 11, 41)
HILL, HILL_FIRS, HILL2, PIT = ("mlti_15", 34, 4), ("mlti_15", 6, 5), ("mlti_15", 28, 18), ("mlti_12", 19, 7)
FIR, FIR2, FIRS = ("mlti_15", 8, 20), ("mlti_12", 24, 27), ("mlti_12", 26, 32)
# base file, seed, landscape, bases (Survivors 3, Evolved 3 as in the base file), oil that is not under a rig, bunkers, and where the row of small places goes
MAPS = {
    # Oil Basin: most of the oil in the middle, a broken ring of cliffs around it with an entrance on each side, three bases above and three below
    "mlti_16": dict(base="mlti_14", seed=16,
        layout=[(MESA, 11, 6), (MESA, 19, 32), (BLOCK, 11, 32), (BLOCK, 28, 11), (DUNE, 17, 20),
                (PILLAR, 11, 21), (PILLAR, 11, 27), (PILLARS, 30, 21), (PILLAR, 31, 28), (ROCKS, 1, 14), (STONES, 41, 32),
                (CACTI, 27, 2), (CACTI, 9, 43), (ROCKS, 38, 14), (STONES, 2, 33)],
        bases=[(420, 400), (420, 2480), (1600, 400), (1600, 2560), (2780, 2480), (2780, 400)],
        # three for each base, of which the one farthest from the rigs is used, then those in the middle
        oils=[(150, 700), (760, 330), (640, 620), (160, 2200), (760, 2560), (640, 2250), (1330, 180), (1880, 180), (1600, 640),
              (1330, 2720), (1880, 2720), (1600, 2280), (3050, 700), (2440, 330), (2560, 620), (3050, 2200), (2440, 2560), (2560, 2250),
              (1200, 1080), (1420, 960), (1780, 960), (1990, 1130), (1180, 1440), (2010, 1440), (1200, 1760), (1420, 1860), (1800, 1860), (1990, 1720), (1600, 900)],
        bunkers=[(1600, 1000), (1600, 1800), (1130, 1250), (1960, 1580), (250, 1300), (250, 1650), (2960, 1300), (2960, 1650), (1050, 700), (2150, 700), (1050, 2300), (2150, 2300)],
        row=(1180, 2080)),
    # Hunter Valley: every base in a bay at the edge, between long ridges, two deposits at each entrance, only five in the hollow in the middle.
    # inside: places may be put on open ground within a piece of landscape
    "mlti_17": dict(base="mlti_15", seed=17, inside=True,
        layout=[(RIDGE, 1, 13), (RIDGE2, 1, 32), (RIDGE_FIRS, 31, 13), (RIDGE, 31, 32), (PIT, 17, 14),
                (BEND, 18, 2), (HILL2, 25, 4), (HILL_FIRS, 16, 41), (HILL, 24, 39),
                (FIR, 14, 21), (FIR2, 14, 28), (FIRS, 30, 24), (FIR2, 15, 38), (FIR, 15, 9), (FIR, 31, 41), (FIR2, 24, 47)],
        bases=[(400, 380), (400, 2500), (1600, 380), (1600, 2500), (2800, 2500), (2800, 380)],
        oils=[(740, 960), (540, 900), (760, 1940), (520, 1980), (1400, 850), (1800, 850), (1400, 2080), (1800, 2080),
              (2440, 1950), (2700, 1960), (2450, 960), (2700, 860),
              (1600, 1440), (1250, 1400), (1950, 1440), (1720, 1600), (1700, 1250)],
        bunkers=[(130, 130), (130, 2750), (1600, 100), (1600, 2780), (3070, 2750), (3070, 130),
                 (800, 1150), (2420, 1150), (800, 1780), (2420, 1780), (1600, 1000), (1600, 1920)],
        row=(1300, 1600)),
}

class Level:
    def __init__(s, name):
        s.name, s.l = name, K.L(K.R + "bin/LEVELS/640/%s.LVL" % name.upper())
        l = s.l
        s.layers, palette = K.mapitem(l)
        s.palette = np.zeros((256, 3), np.float32); s.palette[:len(palette)] = palette
        s.nx, s.ny = l.u(s.layers[0] + 12), l.u(s.layers[0] + 16)
        s.w, s.h = s.nx // 2, s.ny // 2
        s.tiles = [np.array([l.u(o + 20 + 4 * k) for k in range(s.nx * s.ny)]).reshape(s.ny, s.nx) for o in s.layers]
        s.boxd = l.tab("BOXD")[0]
        s.bw = l.u(s.boxd + 12)
        a = np.zeros((s.ny * 32, s.nx * 32), np.uint8)
        for y, x in np.ndindex(s.ny, s.nx):
            for t in s.tiles:
                if t[y, x]:
                    p = np.frombuffer(l.d, np.uint8, 1024, int(t[y, x]) + 4).reshape(32, 32)
                    b = a[y * 32:y * 32 + 32, x * 32:x * 32 + 32]
                    b[p > 0] = p[p > 0]
        s.rgb = s.palette[a]
        g = s.rgb[:s.h * C, :s.w * C].reshape(s.h, C, s.w, C, 3)
        s.mean = g.mean((1, 3))
        colour, limit, blue = GROUND.get(LANDSCAPE.get(name), GROUND["canyon"])
        fine = g.reshape(s.h, 8, 8, s.w, 8, 8, 3).mean((2, 5))
        spread = (fine.max((1, 3)) - fine.min((1, 3))).max(-1)
        upper = (s.tiles[1] > 0)[:s.h * 2, :s.w * 2].reshape(s.h, 2, s.w, 2).any((1, 3))
        s.blocked = np.array([[len(s.rects(y, x)) > 0 for x in range(s.w)] for y in range(s.h)])
        s.open = ~upper & ~s.blocked
        s.plain = (spread < limit) & ~upper & ~s.blocked & (np.abs(s.mean - colour).max(-1) < 9)
        if LANDSCAPE.get(name) == "ruins":      # no scraps of asphalt and no thin grey lines, as some cells beside a road have
            s.plain &= (fine[..., 0] - fine[..., 2]).min((1, 3)) > 62
            red = (g[..., 0] - g[..., 2]).reshape(s.h, 2, 32, s.w, 2, 32)
            down, across = red.mean(2).transpose(0, 2, 1, 3, 4).reshape(s.h, s.w, -1), red.mean(5).transpose(0, 3, 1, 2, 4).reshape(s.h, s.w, -1)
            s.plain &= (down.min(-1) > 66) & (across.min(-1) > 66)
        s.even = s.plain & (fine.max((1, 3))[..., 2] < blue)      # without spots of pale sand, to fill large areas

    def rects(s, y, x):
        """What is not passable in a cell: type and corners in 1/256 pixel relative to the cell."""
        result, t = [], s.l.u(s.boxd + 20 + 4 * (y * s.bw + x))
        while t and s.l.u(t):
            kind, x0, y0, z, x1, y1 = struct.unpack_from("<6i", s.l.d, s.l.u(t))
            result.append((kind, x0 - x * 16384, y0 - y * 16384, z, x1 - x * 16384, y1 - y * 16384))
            t += 4
        return result

    def places(s):
        result, q = [], s.l.u(s.l.tab("CPLC")[0] + 4)
        while q:
            result.append([s.l.u(q), s.l.u(q + 4) / 256, s.l.u(q + 8) / 256, q])
            q = s.l.u(q + 16)
        return result


def component(level, y, x):
    """The whole landscape object around a cell, with all cells that are not plain and touch each other."""
    todo, seen = [(y, x)], {(y, x)}
    while todo:
        a, b = todo.pop()
        for v in range(max(a - 1, 0), min(a + 2, level.h)):
            for u in range(max(b - 1, 0), min(b + 2, level.w)):
                if not level.plain[v, u] and (v, u) not in seen:
                    seen.add((v, u)); todo.append((v, u))
    return sorted(seen)


def write_level(base, levels, cells, moved, path):
    """cells: for every cell the level and the cell it comes from."""
    l = base.l
    data, pointers = bytearray(l.d), set(l.ptr)
    copied = {}

    def tile(level, offset):
        if not offset or level is base: return offset
        key = level.name, offset
        if key not in copied:
            copied[key] = len(data)
            data.extend(level.l.d[offset:offset + 4 + 1024])
        return copied[key]

    def put(at, value):
        struct.pack_into("<I", data, at, value)
        (pointers.add if value else pointers.discard)(at)

    for y, x in np.ndindex(base.h, base.w):
        n, v, u = cells[y, x]
        level = levels[n]
        for k, o in enumerate(base.layers):
            for i, j in np.ndindex(2, 2):
                put(o + 20 + 4 * ((2 * y + i) * base.nx + 2 * x + j), tile(level, int(level.tiles[k][2 * v + i, 2 * u + j])))
        rects = level.rects(v, u)
        if rects:
            starts = []
            data.extend(b"\0" * (-len(data) % 4))
            for kind, x0, y0, z, x1, y1 in rects:
                starts.append(len(data))
                data.extend(struct.pack("<6i", kind, x0 + x * 16384, y0 + y * 16384, z, x1 + x * 16384, y1 + y * 16384))
            table = len(data)
            data.extend(b"\0" * (4 * len(starts) + 4))
            for i, s in enumerate(starts): put(table + 4 * i, s)
            # the engine reads pairs of a pointer to the rectangle and the rest of the list
            put(base.boxd + 20 + 4 * (y * base.bw + x), table)
        else: put(base.boxd + 20 + 4 * (y * base.bw + x), 0)
    for q, x, y in moved: struct.pack_into("<2I", data, q + 4, int(x) * 256, int(y) * 256)

    handlers = [0x80000000 | o for o in sorted(l.h)]
    entries = handlers + sorted(pointers)
    data.extend(b"\0" * (-len(data) % 4))
    raw = open(K.R + "bin/LEVELS/640/%s.LVL" % base.name.upper(), "rb").read()
    second = 8 + struct.unpack(">I", raw[4:8])[0]
    with open(path + ".part", "wb") as f:
        f.write(raw[:4] + struct.pack(">I", len(data)) + data)
        reloc = struct.pack("<%dI" % (len(entries) + 1), len(entries), *entries)
        f.write(raw[second:second + 4] + struct.pack(">I", len(reloc)) + reloc)
    os.replace(path + ".part", path)
    print(path, os.path.getsize(path) // 1024, "KB,", len(copied), "tiles from other maps")


def read_refs(name):
    """Where the HD tiles of a map come from: file name, picture, y, x, and what is in front of units."""
    d = open(K.R + "bin/HD/%s.hdm" % name, "rb").read()
    version, _, nx, ny, _, _, _, files, pictures, _ = struct.unpack_from("<10I", d, 4)
    assert d[:4] == b"KHDM" and version == 3
    names = [name] + [d[44 + 16 * i:60 + 16 * i].rstrip(b"\0").decode() for i in range(files)]
    places = np.frombuffer(d, "<u4", 4 * pictures, 44 + 16 * files).reshape(-1, 4)
    at = 44 + 16 * files + 16 * pictures + 64 * int((places[:, 2] * places[:, 3]).sum())
    refs = np.frombuffer(d, "<u2", nx * ny * 4, at).reshape(ny, nx, 4)
    at += nx * ny * 8
    index = np.frombuffer(d, "<u2", nx * ny, at).reshape(ny, nx)
    return names, refs, index, d, at + nx * ny * 2 + 4


def write_hd(name, levels, cells, h, w):
    packs = [read_refs(level.name) for level in levels]
    names, refs, index, cover = [], np.zeros((2 * h, 2 * w, 4), int), np.zeros((2 * h, 2 * w), int), []
    for y, x in np.ndindex(2 * h, 2 * w):
        n, v, u = cells[y // 2, x // 2]
        files, r, front, d, at = packs[n]
        file, picture, sy, sx = r[2 * v + y % 2, 2 * u + x % 2]
        if files[file] not in names: names.append(files[file])
        refs[y, x] = names.index(files[file]) + 1, picture, sy, sx
        k = int(front[2 * v + y % 2, 2 * u + x % 2])
        if k:
            cover.append(d[at + (k - 1) * 8192:at + k * 8192])
            index[y, x] = len(cover)
    m = R.Map(name)
    path = K.R + "bin/HD/%s.hdm" % name
    with open(path + ".part", "wb") as f:
        f.write(b"KHDM" + struct.pack("<10I", 3, R.S, 2 * w, 2 * h, *m.prints, 0, len(names), 0, 0))
        f.write(b"".join(n.encode().ljust(16, b"\0") for n in names))
        f.write(refs.astype("<u2").tobytes() + index.astype("<u2").tobytes() + struct.pack("<I", len(cover)) + b"".join(cover))
    os.replace(path + ".part", path)
    print(path, os.path.getsize(path) // 1024, "KB, uses", *names)


def arrange(base, free, bases, oil, bunkers, row, reach=9999, tight=False, common=None):
    """New positions: every base as a whole, single items moved to the nearest free ground. reach: how far from the start the items of a base may be.
    tight: rather put them a little closer together than far away. common: cells where nothing of a base may stand, only the last five deposits, those between the sides."""
    places = [p for p in base.places() if p[0] not in INTERFACE]
    starts = [p for p in places if p[0] == START]
    near = lambda p: min(range(6), key=lambda i: np.hypot(p[1] - starts[i][1], p[2] - starts[i][2]))
    done, result, W, H = [], [], base.w * C, base.h * C
    everywhere = free
    if common is not None: free = free & ~common

    def settle(x, y, gap, clear):
        """The nearest point with free cells around it and enough distance to what is there."""
        for share, radius in [(share, radius) for share in (1, .85, .72) for radius in range(0, 320, 16)] * bool(tight) + [(1, radius) for radius in range(0, 1600, 16)]:
            for angle in np.arange(0, 2 * np.pi, 2 * np.pi / max(1, radius // 12)):
                px, py = x + radius * np.cos(angle), y + radius * np.sin(angle)
                if not (clear + 16 < px < W - clear - 16 and clear + 16 < py < H - clear - 16): continue
                c = clear * share if tight else clear
                if not free[int(py - c) // C:int(py + c) // C + 1, int(px - c) // C:int(px + c) // C + 1].all(): continue
                if all(np.hypot(px - a, py - b) >= (gap + g) / 2 * share for a, b, g in done):
                    done.append((px, py, gap))
                    return px, py
        raise SystemExit("no room for a place at %d, %d" % (x, y))

    def add(p, x, y): result.append((p[3], x, y))

    new = {}
    for i, p in enumerate(starts):
        new[i] = settle(*bases[i], 300, 100)
        add(p, *new[i])
    for p in places:
        i = near(p)
        dx, dy = p[1] - starts[i][1], p[2] - starts[i][2]
        if p[0] == UNIT and np.hypot(dx, dy) < 12: add(p, new[i][0] + dx, new[i][1] + dy)
    for p in sorted((p for p in places if p[0] not in (START, UNIT, OIL, BUNKER)), key=lambda p: (reach < 9999 and p[0] not in RIGS, np.hypot(p[1] - starts[near(p)][1], p[2] - starts[near(p)][2]))):
        i = near(p)
        part = min(.85, reach / max(1, np.hypot(p[1] - starts[i][1], p[2] - starts[i][2])))
        add(p, *settle(new[i][0] + (p[1] - starts[i][1]) * part, new[i][1] + (p[2] - starts[i][2]) * part, *((120, 40) if tight and p[0] in TOWERS else (190 if p[0] != 90 else 60, 70))))
    # the oil under a rig moves with it; without oil the game crashes on Windows
    at = {q: (x, y) for q, x, y in result}
    rigs, under = [p for p in places if p[0] in RIGS], []
    for p in rigs:
        o = min((o for o in places if o[0] == OIL), key=lambda o: np.hypot(o[1] - p[1], o[2] - p[2]))
        assert o not in under and np.hypot(o[1] - p[1], o[2] - p[2]) < 32, "a rig without oil of its own in the base file"
        under.append(o)
        add(o, at[p[3]][0] + o[1] - p[1], at[p[3]][1] + o[2] - p[2])
    if len(oil) == len(under) + 17:     # room for the oil of the rigs is in the list: of three for each base the one farthest from them stays
        away = lambda o: min(np.hypot(o[0] - at[p[3]][0], o[1] - at[p[3]][1]) for p in rigs)
        oil = [max(oil[n:n + 3], key=away) for n in range(0, 18, 3)] + oil[18:]
    lists = {OIL: oil, BUNKER: list(bunkers)}
    for kind, spots in lists.items():
        here = [p for p in places if p[0] == kind and p not in under]
        assert len(here) == len(spots), "%d places of kind %d" % (len(here), kind)
        for n, (p, spot) in enumerate(zip(here, spots)):
            if kind == OIL and n == len(here) - 5: free = everywhere
            add(p, *settle(*spot, 150, 40))
    group = [p for p in places if p[0] == UNIT and np.hypot(p[1] - starts[near(p)][1], p[2] - starts[near(p)][2]) >= 12]
    if group:
        x0, y0 = min(p[1] for p in group), min(p[2] for p in group)
        shape = [(p[1] - x0, p[2] - y0) for p in group]
        if tight:           # in two rows, half as long, or in more with the length given
            long = 500 if tight is True else tight
            shape = [(a % long, b - a // long * 9) for a, b in shape]
        def fits(x, y):
            return all(16 < x + a < W - 16 and 16 < y + b < H - 16 and free[int(y + b) // C, int(x + a) // C]
                       and all(np.hypot(x + a - c, y + b - d) > gap / 2 - 20 for c, d, gap in done) for a, b in shape)
        # as a whole to the nearest place without cliffs, buildings and oil
        spots = [(row[0] + dx, row[1] + dy) for dy in range(-1600, 1601, 16) for dx in range(-1600, 1601, 16)]
        x, y = next((s for s in sorted(spots, key=lambda s: np.hypot(s[0] - row[0], s[1] - row[1])) if fits(*s)), (None, None))
        if x is None: raise SystemExit("no room for the row of small places")
        print("row of small places at %d, %d" % (x, y))
        for p, (a, b) in zip(group, shape): add(p, x + a, y + b)
    assert len(result) == len(places)
    return result, new


def check_rigs(level):
    """Like the engine: the nearest oil, then both on the same tile, and no oil for two rigs."""
    used = set()
    for kind, x, y, _ in level.places():
        if kind not in RIGS: continue
        oil = min((p for p in level.places() if p[0] == OIL), key=lambda p: abs(p[1] - x) + abs(p[2] - y))
        if abs(oil[1] - x) + abs(oil[2] - y) >= 320 or oil[3] in used: raise SystemExit("the rig at %d, %d has no oil" % (x, y))
        used.add(oil[3])
    print("%d rigs, each on its own oil" % len(used))


def likeness(a, b):
    """How much the obstacles of two maps have in common, from 0 to 1, for the best of all shifts by up to 6 cells."""
    a, b, best = a.blocked, b.blocked, 0
    h, w = max(a.shape[0], b.shape[0]) + 12, max(a.shape[1], b.shape[1]) + 12
    c = np.zeros((h, w), bool); c[6:6 + a.shape[0], 6:6 + a.shape[1]] = a
    for y, x in np.ndindex(13, 13):
        d = np.zeros((h, w), bool); d[y:y + b.shape[0], x:x + b.shape[1]] = b
        best = max(best, (c & d).sum() / (c | d).sum())
    return best


def check_new(level):
    """Stops when the map looks too much like one that is there already."""
    found = []
    for path in glob.glob(K.R + "bin/LEVELS/640/[Mm][Ll][Tt][Ii]_*.[Ll][Vv][Ll]"):
        other = os.path.basename(path)[:-4].lower()
        if other != level.name: found.append((likeness(level, Level(other)), other))
    found.sort(reverse=True)
    print("most alike:", ", ".join("%s %.0f%%" % (n, 100 * v) for v, n in found[:3]))
    if found[0][0] > ALIKE: raise SystemExit("too much like " + found[0][1])


def fill(base, cells, random):
    """Puts plain ground into every cell that has nothing yet."""
    # plain ground: where the base has some it stays, the rest is copied in areas as large as possible
    plain = base.even
    shifts = [(int(v), int(u)) for v in range(-20, 21) for u in range(-20, 21)]
    missing = (cells[..., 0] < 0)
    here = missing & plain
    cells[here] = np.concatenate([np.zeros((here.sum(), 1), int), np.argwhere(here)], 1)
    missing &= ~plain
    while missing.any():
        ys, xs = np.nonzero(missing)
        best = (0, None)
        random.shuffle(shifts)
        for v, u in shifts:
            a, b = ys + v, xs + u
            ok = (a >= 0) & (a < base.h) & (b >= 0) & (b < base.w)
            ok[ok] = plain[a[ok], b[ok]]
            if ok.sum() > best[0]: best = ok.sum(), (v, u, ok)
        v, u, ok = best[1]
        cells[ys[ok], xs[ok]] = np.stack([np.zeros(ok.sum(), int), ys[ok] + v, xs[ok] + u], 1)
        missing[ys[ok], xs[ok]] = False


def main(name):
    plan = MAPS[name]
    names = [plan["base"]] + sorted({piece[0] for piece, _, _ in plan["layout"]} - {plan["base"]})
    levels = [Level(n) for n in names]
    base, random = levels[0], np.random.default_rng(plan["seed"])
    cells, taken = np.full((base.h, base.w, 3), -1), np.zeros((base.h, base.w), bool)
    for (source, a, b), row, column in plan["layout"]:
        n = names.index(source)
        part = np.array(component(levels[n], a, b))
        target = part - part.min(0) + (row, column)
        assert (target >= 1).all() and (target < (base.h - 1, base.w - 1)).all(), "piece at %d, %d leaves the map" % (row, column)
        for (y, x), (v, u) in zip(target, part):
            assert not taken[y - 1:y + 2, x - 1:x + 2][cells[y - 1:y + 2, x - 1:x + 2, 0] >= 0].any(), "pieces touch at %d, %d" % (y, x)
        for (y, x), (v, u) in zip(target, part): cells[y, x] = n, v, u
        taken[target[:, 0], target[:, 1]] = True
    fill(base, cells, random)
    free = ~taken
    if plan.get("inside"):
        for (y, x), (n, v, u) in zip(np.ndindex(base.h, base.w), cells.reshape(-1, 3)): free[y, x] |= levels[n].open[v, u]
    moved, starts = arrange(base, free, plan["bases"], plan["oils"], plan["bunkers"], plan["row"])
    write_level(base, levels, cells, moved, K.R + "bin/LEVELS/640/%s.LVL" % name.upper())
    write_hd(name, levels, cells, base.h, base.w)
    picture = Level(name).rgb
    check_rigs(Level(name))
    check_new(Level(name))
    kinds = {p[3]: p[0] for p in base.places()}
    for q, x, y in moved:
        colour = {START: (255, 255, 255), OIL: (0, 0, 0), BUNKER: (0, 200, 255), UNIT: (255, 255, 0)}.get(kinds[q], (255, 0, 200))
        r = 6 if kinds[q] == UNIT else 24
        picture[max(int(y) - r, 0):int(y) + r, max(int(x) - r, 0):int(x) + r] = colour
    os.makedirs(K.R + "art/prototype/out/maps", exist_ok=True)
    R.write_image(K.R + "art/prototype/out/maps/%s_plan.png" % name, picture[::2, ::2])


if __name__ == "__main__": main(sys.argv[1])
