"""Pickup, its machine gun and the dirt bike, built from the sheets in art/design/.

Vehicles are modelled in sheet pixels: X across (positive on the vehicle's left), Y along (negative is
the front, like the soldier), Z up. `place` builds once and repeats the result for every direction.
"""
from common import *
from rifleman import (soldier, coloured_mesh, cloth_material, linear, superellipse, grid_faces, normals,
                      smooth, blur, STEEL, DARK, WRAP)

V = Vector
UNIT = PX                                            # one original game pixel


class Sheet:
    def __init__(s, name):
        im = bpy.data.images.load(os.path.join(HERE, "..", "design", name, "sheet.png"))
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)[::-1, :, :3].copy()
        bg = np.median(a[:, :60].reshape(-1, 3), 0)
        s.mask = np.abs(a - bg).max(-1) > 0.075
        solid = s.mask.copy()
        for _ in range(2):
            solid[1:-1, 1:-1] &= solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
        for _ in range(30):                          # no background colour next to the outlines
            acc, n = np.zeros_like(a), np.zeros((h, w), np.float32)
            for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
                m = np.roll(solid, d, ax)
                acc += np.roll(a, d, ax) * m[..., None]
                n += m
            new = ~solid & (n > 0)
            a[new] = acc[new] / n[new][:, None]
            solid |= new
        s.a = a
        k = np.ones(13) / 13                         # without small scratches, for stretched areas
        s.soft = np.apply_along_axis(lambda q: np.convolve(q, k, "same"), 0,
                 np.apply_along_axis(lambda q: np.convolve(q, k, "same"), 1, a))

    def get(s, col, row, soft=False):
        x = np.clip(np.round(col), 0, s.a.shape[1] - 1).astype(int)
        y = np.clip(np.round(row), 0, s.a.shape[0] - 1).astype(int)
        return (s.soft if soft else s.a)[y, x]


class Mesh:
    def __init__(s): s.v, s.f, s.c, s.n = [], [], [], 0
    def add(s, v, f, c):
        v = np.asarray(v, float)
        s.f += [tuple(i + s.n for i in q) for q in f]
        s.v.append(v)
        s.c.append(np.broadcast_to(np.asarray(c, float), v.shape))
        s.n += len(v)
    def box(s, lo, hi, c):
        v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        s.add(v, ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)), c)
    def tube(s, pts, r, c, n=12):
        pts = [V(p) for p in pts]
        r = [r] * len(pts) if isinstance(r, (int, float)) else r
        v = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.cross(V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))).normalized()
            b = d.cross(a)
            v += [p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r[i] for k in range(n)]
        s.add(v, grid_faces(len(pts), n), c)
    def out(s, name, W, rough=0.5, metal=0.0, smooth_=True, bevel=0):
        ob = coloured_mesh(name, np.concatenate(s.v), s.f, np.concatenate(s.c), cloth_material(name, rough, metal), W, smooth_)
        if bevel:
            m = ob.modifiers.new("b", "BEVEL")
            m.width, m.segments = bevel, 2
        return ob


def speckle(n, col, amount=0.25, seed=1):
    g = np.random.default_rng(seed)
    return np.array(col) * (1 + amount * g.uniform(-1, 1, (n, 1)))


def wheel(m, sheet, hub, r, x, half, y, turn, lugs=24, tread=(.050, .043, .037)):
    """Off-road wheel; its side is painted from the side view around `hub` (column, row)."""
    seg = lugs * 6
    a = 2 * np.pi * np.arange(seg) / seg
    lug = np.where(np.arange(seg) % 6 < 4, 1.0, 0.925)
    for s in (-1, 1):
        ring = [0.0, .2, .4, .5, .6, .7, .8, .9, .97]
        dish = [0.55, .55, .5, .45, .75, .95, 1.0, 1.0, .93]
        v, c = [], []
        for k, d in zip(ring, dish):
            rr = r * k * (lug if k > .95 else 1)
            v.append(np.stack([np.full(seg, x + s * half * d), y + rr * np.sin(a), r + rr * np.cos(a)], -1))
            b = a + turn
            c.append(linear(sheet.get(hub[0] + r * k * np.sin(b), hub[1] - r * k * np.cos(b))) * 0.8)
        f = grid_faces(len(ring), seg, False)
        m.add(np.concatenate(v), f if s > 0 else [q[::-1] for q in f], np.concatenate(c))
    v = [np.stack([np.full(seg, x + half * d), y + r * k * np.sin(a), r + r * k * np.cos(a)], -1)
         for d, k in ((-.93, .97 * lug), (-.75, lug), (-.05, np.roll(lug, 0)), (.05, np.roll(lug, 3)), (.75, np.roll(lug, 3)), (.93, .97 * lug))]
    shade = np.tile(np.where(lug == 1, 1.0, 0.35), 6)[:, None]
    m.add(np.concatenate(v), grid_faces(6, seg, False), speckle(6 * seg, tread, .3) * shade)


# ---------------------------------------------------------------- pickup
TC, TG, TF, TT, TB = 572, 472, 1280, 767, 1280        # origin column, ground row, front axis, top axis, rear axis
TRUCK = 0.0575 * UNIT
SQUASH = 0.90                                         # the machine gun has to clear the roof


def pickup(frame=0):
    S = Sheet("pickup")
    z = lambda row: TG - row
    cols = np.arange(140, 932, 4.0)
    xs = np.unique(np.concatenate([np.arange(-188, 189, 4.0)]))
    top = np.interp(cols, [140, 150, 190, 200, 255, 330, 392, 408, 462, 480, 500, 628, 636, 642, 930],
                    [z(q) for q in (250, 226, 226, 212, 201, 197, 193, 184, 100, 88, 85, 87, 92, 200, 203)])
    top = blur(top, 1)
    ax = np.abs(xs)
    side = np.interp(ax, [0, 80, 98, 106, 130, 146, 158], [z(q) for q in (84, 85, 88, 100, 190, 196, 204)])
    H = np.minimum(top[:, None], side[None, :])
    # fenders stick out around the wheels
    f = np.maximum(np.clip(1 - np.abs(cols - 331) / 108, 0, 1), np.clip(1 - np.abs(cols - 780) / 108, 0, 1))
    arch = z(246) - 105 * (1 - np.sqrt(np.clip(1 - (1 - np.minimum(1, f * 1.15)) ** 2, 0, 1)))
    out = ax > 158
    H[:, out] = np.where(f[:, None] > 0.02, arch[:, None] - (ax[out] - 158)[None] * 0.5, -1)
    width = np.where(f > 0.02, 188, 156)
    def raise_(c0, c1, w, h, slope=8):
        k = np.minimum(np.minimum(cols - c0, c1 - cols)[:, None], (w - ax)[None]) / slope
        return np.clip(k, 0, 1) * h
    H += raise_(255, 378, 64, 26, 18) + raise_(487, 626, 92, 11, 5)
    bed = (cols > 655) & (cols < 905)
    inside = bed[:, None] & (ax < 137)[None]
    H[inside] = z(330)
    bumper = cols < 192                               # bull bar: narrower than the fenders
    width = np.where(bumper, 150, width)
    ix = lambda w: (np.abs(ax - w)).argmin()
    v, idx = [], -np.ones((len(cols), len(xs)), int)
    for i, c in enumerate(cols):
        for j, x in enumerate(xs):
            if abs(x) <= width[i]:
                idx[i, j] = len(v)
                v.append((x, c - TC, H[i, j]))
    faces = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i in range(len(cols) - 1)
             for j in range(len(xs) - 1) if min(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) >= 0]
    v = np.array(v)
    n = normals(v, faces)
    n *= np.sign(n[:, 2:3] + 1e-9)
    col, row, across = v[:, 1] + TC, TG - v[:, 2], v[:, 0]
    paint_top = S.get(col, TT + across)
    paint_side = S.get(col, row)
    paint_front, paint_rear = S.get(TF + across, row), S.get(TB - across, 982 - v[:, 2])
    paint_top[np.abs(across) > 154] = S.get(col, row + 9)[np.abs(across) > 154]          # fenders
    k = smooth(0.36, 0.60, n[:, 2])[:, None]
    sideways = smooth(-0.12, 0.12, np.abs(n[:, 0]) - np.abs(n[:, 1]))[:, None]
    ends = np.where(n[:, 1:2] < 0, paint_front, paint_rear)
    c = paint_top * k + (1 - k) * (paint_side * sideways + ends * (1 - sideways))
    wall = (col > 648) & (col < 910) & (np.abs(across) < 141) & (v[:, 2] < z(207)) & (n[:, 2] < 0.6)
    c[wall] = (.20, .18, .165)
    body = Mesh()
    body.add(v, faces, linear(c))
    # vertical sides, front and back
    levels = np.arange(0, 1.001, 1 / 40)
    for s in (-1, 1):
        x = s * width
        t = H[np.arange(len(cols)), [ix(w) for w in width]]
        b = np.interp(cols, [140, 230, 420, 440, 625, 690, 930], [z(q) for q in (392, 388, 388, 388, 390, 385, 366)])
        q = np.array([(x[i], cols[i] - TC, t[i] + (b[i] - t[i]) * l) for l in levels for i in range(len(cols))])
        k = len(cols)
        fs = [(r * k + i, r * k + i + 1, (r + 1) * k + i + 1, (r + 1) * k + i) for r in range(40) for i in range(k - 1)]
        body.add(q, fs if s > 0 else [g[::-1] for g in fs], linear(S.get(q[:, 1] + TC, TG - q[:, 2])))
    # front and back of the fenders
    for i in range(1, len(cols)):
        a, b = (i, i - 1) if width[i] > width[i - 1] else (i - 1, i)
        if width[a] - width[b] < 25:
            continue
        for s in (-1, 1):
            q = [(s * w, cols[a] - TC, h) for w in (148, width[a]) for h in (H[a, ix(width[a])] + 4, z(386))]
            body.add(q, ((0, 1, 3, 2), (2, 3, 1, 0)), (.010, .035, .20))
    for i, axis, ground, sg in ((0, TF, TG, 1), (len(cols) - 1, TB, 982, -1)):
        js = np.nonzero(np.abs(xs) <= width[i])[0]
        b = z(408 if i == 0 else 366)
        q = np.array([(xs[j], cols[i] - TC, H[i, j] + (b - H[i, j]) * l) for l in levels for j in js])
        k = len(js)
        fs = [(r * k + j, r * k + j + 1, (r + 1) * k + j + 1, (r + 1) * k + j) for r in range(40) for j in range(k - 1)]
        body.add(q, [g[::-1] for g in fs] if i == 0 else fs, linear(S.get(axis + sg * q[:, 0], ground - q[:, 2])))
    steel, boxes = Mesh(), Mesh()
    metal = (.20, .175, .15)
    for s in (-1, 1):
        boxes.box((s * 163 if s > 0 else -192, 455 - TC, z(208)), (192 if s > 0 else -163, 486 - TC, z(166)), (.30, .27, .24))       # mirrors
        steel.tube([(s * 150, 462 - TC, z(212)), (s * 172, 468 - TC, z(196))], 5, metal)
        steel.tube([(s * 140, 676 - TC, z(330)), (s * 140, 676 - TC, z(62)), (s * 141, 677 - TC, z(48))], [14, 14, 15], (.34, .30, .26), 16)
        steel.tube([(s * 140, 677 - TC, z(47)), (s * 140, 677 - TC, z(46.5))], 10.5, (.01, .01, .01), 16)
        steel.tube([(s * 122, 652 - TC, z(215)), (s * 118, 652 - TC, z(140)), (s * 100, 652 - TC, z(100)), (0, 652 - TC, z(96))], 12, metal)
        steel.tube([(s * 112, 656 - TC, z(112)), (s * 128, 732 - TC, z(212))], 10, metal)
    # post of the machine gun
    steel.tube([(0, 790 - TC, z(330)), (0, 790 - TC, z(318))], 46, metal, 20)
    steel.tube([(0, 790 - TC, z(320)), (0, 790 - TC, z(150))], [15, 12], (.16, .15, .14), 14)
    for a in range(3):
        t = a * 2.1 + 0.5
        steel.tube([(38 * math.cos(t), 790 - TC + 38 * math.sin(t), z(318)), (0, 790 - TC, z(235))], 5, metal, 8)
    wheels = Mesh()
    for c in (331, 779):
        for s in (-1, 1):
            wheel(wheels, S, (c, 385) if c == 331 else (779, 385), 88, s * 158, 38, c - TC, frame * math.pi / 24)
    W = Matrix.Scale(TRUCK, 4) @ Matrix.Diagonal((1, 1, SQUASH, 1))
    lift = Matrix.Translation(V((0, 0, frame * 0.9 * UNIT)))
    body.out("carbody", lift @ W, 0.42)
    steel.out("steel", lift @ W, 0.40, 0.3)
    boxes.out("mirrors", lift @ W, 0.40, 0.3, False, 5)
    wheels.out("tyres", W, 0.85)


def turret():
    """Machine gun turning on the pickup's post. Origin: the mounting point in the original data."""
    m, g = Mesh(), Mesh()
    k, h = 1.0, 11.6                                  # game pixels, height of the barrel over the origin
    b = lambda lo, hi, c: g.box(lo, hi, c)
    b((-.95, -3.2, h - 1.0), (.95, 4.2, h + 1.0), (.115, .115, .12))                 # receiver
    b((-.75, -2.0, h + 1.0), (.75, 2.6, h + 1.45), (.05, .05, .052))                 # feed cover
    b((-.55, 4.2, h - .7), (.55, 5.0, h + .7), (.03, .03, .03))
    b((-1.6, 4.9, h - .3), (1.6, 5.5, h + .4), WRAP)                                # spade grips
    b((1.0, -1.2, h - 2.2), (3.1, 2.0, h + .5), (.15, .135, .045))                   # ammunition box
    b((-1.35, -.9, h - 2.4), (1.35, .9, h - .8), (.14, .13, .12))                    # cradle
    m.tube([(0, 0, h - 5.0), (0, 0, h - 2.0)], [.85, .95], (.16, .15, .14))
    m.tube([(0, -3.2, h), (0, -7.6, h)], .95, (.10, .10, .105), 14)                  # cooling jacket
    for i in range(6):
        m.tube([(0, -3.7 - i * .7, h), (0, -4.0 - i * .7, h)], 1.12, (.19, .185, .18), 14)
    m.tube([(0, -7.6, h), (0, -12.4, h)], .50, (.21, .205, .20))
    m.tube([(0, -12.2, h), (0, -13.6, h)], .82, (.06, .06, .062))
    for s in (-1, 1):                                                                # steel shield
        g.add([(s * .95, -2.7, h - 1.9), (s * 3.9, -1.7, h - 1.7), (s * 3.5, -1.7, h + 2.0), (s * .95, -2.7, h + 2.5),
               (s * .95, -2.45, h - 1.9), (s * 3.9, -1.45, h - 1.7), (s * 3.5, -1.45, h + 2.0), (s * .95, -2.45, h + 2.5)],
              ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)), (.24, .215, .19))
    W = Matrix.Scale(UNIT, 4)
    g.out("gunbox", W, 0.45, 0.3, False, 0.12)
    m.out("gunpipe", W, 0.42, 0.35)


# ---------------------------------------------------------------- dirt bike
BC, BG, BF, BT = 575, 539, 1290, 777                   # origin column, ground row, front axis, top axis
BPM = 430.0                                           # sheet pixels per metre
BIKE = 14.8 * PX                                      # metre -> Blender units (infantry: 17.5)


def relief(S):
    """The side view, given thickness: every drawn pixel becomes a piece of the bike."""
    st = 3
    r0, r1, c0, c1 = 14, 542, 100, 1014
    m = S.mask[r0:r1:st, c0:c1:st].copy()
    rows, cols = np.arange(r0, r1, st), np.arange(c0, c1, st)
    R, C = np.meshgrid(rows, cols, indexing="ij")
    T = np.full(m.shape, 26.0)
    def zone(c, r, t): T[(C >= c[0]) & (C < c[1]) & (R >= r[0]) & (R < r[1])] = t
    zone((420, 760), (200, 430), 56)                  # engine, frame
    zone((425, 612), (80, 206), 74)                   # tank
    zone((590, 860), (120, 206), 52)                  # seat
    zone((610, 740), (205, 300), 60)                  # side panels
    zone((840, 1014), (125, 215), 40)                 # rear fender
    zone((740, 920), (150, 300), 76)                  # exhaust, bag
    zone((140, 356), (140, 226), 38)                  # front fender
    zone((325, 392), (38, 132), 42)                   # headlight
    fork = np.abs(C - np.interp(R, [60, 400], [418, 262])) < 26
    T[fork & (R > 60) & (R < 420)] = 50
    arm = (C > 650) & (C < 900) & (R > 345) & (R < 412)
    T[arm] = 44
    zone((390, 500), (14, 60), 20)
    # round the thickness off towards the outline
    d, e = np.zeros(m.shape), m.copy()
    for _ in range(9):
        d += e
        q = e.copy()
        q[1:-1, 1:-1] &= e[:-2, 1:-1] & e[2:, 1:-1] & e[1:-1, :-2] & e[1:-1, 2:]
        q[0] = q[-1] = False
        e = q
    for _ in range(3):
        T[1:-1, 1:-1] = (T[1:-1, 1:-1] * 2 + T[:-2, 1:-1] + T[2:, 1:-1] + T[1:-1, :-2] + T[1:-1, 2:]) / 6
    k = np.clip(d / 9, 0, 1)
    T *= 0.30 + 0.70 * np.sqrt(1 - (1 - k) ** 2)
    v, f, idx = [], [], -np.ones(m.shape + (2,), int)
    for i, j in zip(*np.nonzero(m)):
        for s in (0, 1):
            idx[i, j, s] = len(v)
            v.append(((2 * s - 1) * T[i, j], cols[j] - BC, BG - rows[i]))
    h, w = m.shape
    full = m[:-1, :-1] & m[1:, :-1] & m[:-1, 1:] & m[1:, 1:]
    for i, j in zip(*np.nonzero(full)):
        q = [idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]]
        f.append(tuple(a[1] for a in q))
        f.append(tuple(a[0] for a in q)[::-1])
        for di, dj, a, b in ((-1, 0, 0, 1), (0, 1, 1, 2), (1, 0, 2, 3), (0, -1, 3, 0)):
            y, x = i + di, j + dj
            if not (0 <= y < h - 1 and 0 <= x < w - 1 and full[y, x]):
                f.append((q[b][1], q[a][1], q[a][0], q[b][0]))
    v = np.array(v, float)
    n = normals(v, f)
    col, row = v[:, 1] + BC, BG - v[:, 2]
    c = S.get(col, row)
    up = smooth(0.45, 0.70, n[:, 2]) * (row < 215) * (col > 170) * ~((col > 325) & (col < 425))
    c = c * (1 - up[:, None]) + S.get(col, BT + v[:, 0] * 0.7, True) * up[:, None]
    tyre = (row > 240) & (np.minimum(np.hypot(col - 251, row - 393), np.hypot(col - 871, row - 393)) > 118) \
        & ((col < 400) | (col > 740))
    c[tyre] = np.minimum(c[tyre], (.30, .27, .24))
    return v, f, linear(c)


def dirtbike(kind="ride"):
    S = Sheet("dirtbike")
    m, p = Mesh(), Mesh()
    m.add(*relief(S))
    g = lambda c, r, x: V((x, c - BC, BG - r))
    for s in (-1, 1):
        p.tube([g(418, 48, 0), g(424, 44, s * 45), g(438, 34, s * 90), g(452, 36, s * 118)], 8, (.24, .21, .17))
        p.tube([g(452, 36, s * 116), g(478, 36, s * 172)], 13, (.030, .030, .032))
        p.tube([g(648, 396, s * 40), g(648, 396, s * 104)], 9, (.12, .11, .10))
    W = Matrix.Scale(BIKE / BPM, 4)
    m.out("bikebody", W, 0.5)
    p.out("bikebar", W, 0.45, 0.2)
    # rider, in metres
    at = lambda c, r, x: V((x / BPM, (c - BC) / BPM, (BG - r) / BPM))
    ride = kind == "ride"
    feet = [at(640, 392, s * 100) + V((0, 0, 0.10)) for s in (-1, 1)]
    if not ride:                                      # stopped: a foot on the ground
        feet[1] = V((0.36, 0.02, 0.09))
    pose = dict(pel=at(668, 168, 0) + V((0, 0, 0.135)), feet=feet, pitch=[0, 0])
    if ride:
        pose.update(hands=[at(470, 34, s * 146) for s in (-1, 1)], yaw=0.0, lean=0.42)
        soldier("run", 0.0, change=pose, scale=BIKE, rider=True)
    else:
        pose.update(lean=0.02)
        soldier("aim", 1.0 if kind == "fire" else 0.0, change=pose, scale=BIKE, rider=True)


def place(build, spots):
    """Builds at the origin and repeats it: spots is a list of (heading, position)."""
    sc = bpy.context.scene
    before = set(sc.objects)
    build()
    made = [o for o in sc.objects if o not in before]
    for i, (a, at) in enumerate(spots):
        W = Matrix.Translation(at) @ Matrix.Rotation(a, 4, "Z")
        for o in made:
            if i == len(spots) - 1:
                o.matrix_world = W @ o.matrix_world
            else:
                q = o.copy()
                sc.collection.objects.link(q)
                q.matrix_world = W @ o.matrix_world
