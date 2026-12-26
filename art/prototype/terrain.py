"""HD remake of a 480x360 region of SURV_01, aligned to the original pixels."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import kknd_assets as K

X0, Y0, W, H = 420, 560, 480, 360
MG, Q = 12, 3                       # margin in px, grid samples per original px
rng = np.random.default_rng(7)
random.seed(7)
gw, gh = (W + 2 * MG) * Q, (H + 2 * MG) * Q
SX, SY = np.meshgrid(np.arange(gw) / Q - MG, np.arange(gh) / Q - MG)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(size, octaves=4, sx=1.0, sy=1.0, seed=None):
    """fBm value noise over the grid, feature size in original px, about -1..1."""
    r = np.random.default_rng(seed) if seed is not None else rng
    out, amp, tot = np.zeros((gh, gw), np.float32), 1.0, 0.0
    for _ in range(octaves):
        fx, fy = (SX + MG) / (size * sx), (SY + MG) / (size * sy)
        ix, iy = fx.astype(int), fy.astype(int)
        tx, ty = fx - ix, fy - iy
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        g = r.uniform(-1, 1, (iy.max() + 2, ix.max() + 2))
        out += amp * ((g[iy, ix] * (1 - tx) + g[iy, ix + 1] * tx) * (1 - ty) + (g[iy + 1, ix] * (1 - tx) + g[iy + 1, ix + 1] * tx) * ty)
        tot += amp
        amp *= 0.55
        size /= 2
        if size < 0.7:
            break
    return out / tot * 1.6


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def line_dist(pts, px, py):
    return np.min([seg_dist(px, py, a, b) for a, b in zip(pts, pts[1:])], axis=0)


def line_param(pts, px, py):
    """Distance to the polyline and arc length of the nearest point."""
    best, arc, acc = np.full(px.shape, 1e9), np.zeros(px.shape), 0.0
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) + 1e-9
        t = np.clip(((px - a[0]) * dx + (py - a[1]) * dy) / (L * L), 0, 1)
        d = np.hypot(px - a[0] - t * dx, py - a[1] - t * dy)
        m = d < best
        best[m], arc[m] = d[m], acc + t[m] * L
        acc += L
    return best, arc


def strata_blocks(s, v):
    """Layered, jointed sandstone. s: screen x, v: pixels below the rim."""
    r = np.random.default_rng(23)
    edges = np.cumsum(r.choice([11, 17, 26, 34], 30))
    li = np.searchsorted(edges, v)
    lo = np.concatenate([[0], edges])[li]
    # joints run straight down; every second layer splits the columns differently
    cuts = np.cumsum(r.choice([4, 6, 9, 13, 17], 80)) - 40.0
    s = s + 3.0 * (li % 2)
    ci = np.searchsorted(cuts, s)
    gap = np.minimum(s - cuts[np.clip(ci - 1, 0, 79)], cuts[np.clip(ci, 0, 79)] - s)
    h = lambda k: np.modf(np.abs(np.sin(ci * 12.9898 + li * 78.233 + k) * 43758.5453))[0]
    column = np.modf(np.abs(np.sin(ci * 41.17) * 9631.7))[0]
    ledge = smooth(2.6, 0.0, v - lo) * (v > 0)              # lit shelf on top of each layer
    under = smooth(3.0, 0.0, edges[li] - v)                 # shade below each overhang
    return .65 * column + .35 * h(0), gap, h(1), r.random(31)[li], ledge, under


def spline(p, n=8):
    p = [p[0]] + list(p) + [p[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(*p[i - 1:i + 3])))
    return out + [p[-1]]


def inside(poly, px, py):
    r = np.zeros(px.shape, bool)
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if y1 != y2:
            r ^= ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1)
    return r


def original_rgb():
    m = K.L(K.R + "bin/LEVELS/640/SURV_01.LVL")
    ims, pal = K.mapitem(m)
    pal = np.array(pal, np.uint8)
    nx, ny = m.u(ims[0] + 12), m.u(ims[0] + 16)
    idx = np.zeros((ny * 32, nx * 32), np.uint8)
    for li, o in enumerate(ims):
        for k in range(nx * ny):
            t = m.u(o + 20 + 4 * k)
            if t:
                px = np.frombuffer(m.d, np.uint8, 1024, t + 4).reshape(32, 32)
                y, x = k // nx * 32, k % nx * 32
                d = idx[y:y + 32, x:x + 32]
                d[:] = px if li == 0 else np.where(px > 0, px, d)
    return pal[idx]


def blur(a, r):
    for ax in (0, 1):
        for _ in range(2):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge"), axis=ax)
            n = a.shape[ax]
            a = (np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, np.arange(0, n), ax)) / (2 * r + 1)
    return a


# ---------------------------------------------------------------- layout traced from the original
ROADS = [([(90, -20), (90, 150), (90, 302)], 31), (spline([(-20, 305), (40, 305), (95, 306), (150, 304), (200, 290), (240, 255), (280, 212), (315, 176), (350, 154), (390, 146), (430, 146), (465, 132), (500, 100)]), 25)]
RIM = [(290, 400), (292, 352), (303, 312), (330, 300), (350, 292), (375, 284), (392, 262), (400, 240), (413, 224), (426, 210)]
BASE = [(430, 214), (429, 240), (420, 280), (412, 320), (405, 360), (398, 410)]
PIT = (190, 148)


def build():
    print("terrain: masks")
    rgb = original_rgb()[Y0 - MG:Y0 + H + MG, X0 - MG:X0 + W + MG].astype(float)
    ratio = blur(rgb[..., 1] / (rgb[..., 0] + 1), 4)
    ratio = np.kron(ratio, np.ones((Q, Q)))
    n40, n12, n5, n2 = noise(40), noise(12), noise(5), noise(2.2, 2)
    wx, wy = SX + 3.5 * n12 + 1.2 * n5, SY + 3.5 * noise(12) + 1.2 * noise(5)

    d1 = line_dist(ROADS[0][0], SX, SY) - ROADS[0][1]
    d2 = line_dist(ROADS[1][0], SX, SY) - ROADS[1][1]
    dr = np.minimum(d1, d2)
    road = smooth(3.5, -3.5, dr + 5.0 * n12 + 5.0 * n5 + 2.5 * n2 + 2.0)
    road *= 1 - .9 * smooth(0.25, 0.75, n12 + 0.6 * n5 + .3 * n2) * smooth(-20, -2, dr)      # dirt blown over the edge

    face = inside(RIM + BASE, wx, wy)
    drim, dbase = line_dist(RIM, wx, wy), line_dist(BASE, wx, wy)
    low = inside(BASE + [(700, 410), (700, 214)], wx, wy) & ~face
    drop = 15.0 * smooth(205, 420, SY) ** 0.8
    t = drim / (drim + dbase + 1e-6)
    pr = np.hypot((SX - PIT[0]) / 34, (SY - PIT[1]) / 37) + 0.20 * n12 + 0.10 * n5
    pit = smooth(1.0, 0.45, pr)

    print("terrain: height")
    rx, ry = zip(*[p for p in RIM if p[0] >= 290])
    below = np.maximum(0, SY - np.interp(SX, rx, ry))
    depth, gap, btone, ltone, ledge, under = strata_blocks(SX - 280 + 1.3 * n12 + .5 * n5, below + 3.0 * n12 + 1.0 * n5)
    joint = smooth(1.1, 0.1, gap) * smooth(-.9, .3, noise(9, 3))
    buttress = noise(22, 3, 1.0, 9.0)
    flute = noise(5, 4, 0.6, 6.0)                            # vertical weathering
    z = 0.16 * n40 + 0.05 * n5 + 0.035 * n2
    z = z * (1 - 0.6 * road) - 0.03 * road
    rim_up = np.exp(-(drim / 5) ** 2) * (~low) * smooth(205, 240, SY)
    z += rim_up * (0.25 + 0.55 * n5)
    z = np.where(face, -drop * t + smooth(0, .12, t) * smooth(0, .1, 1 - t) * (1.3 * depth + 1.5 * buttress + 0.45 * ledge - 0.55 * joint + 0.40 * flute + 0.25 * n5 + .10 * n2), z)
    z = np.where(low, z - drop + 0.9 * np.exp(-dbase / 7) * np.maximum(0, n5 + 0.4), z)
    z += pit * (-7.0 + 1.6 * noise(7, 4)) + 0.5 * np.exp(-((pr - 1.05) / 0.13) ** 2) * (0.4 + n5)
    cr = np.abs(noise(26, 4))
    crack = smooth(0.030, 0.0, cr) * smooth(-0.1, 0.5, noise(50, 2))
    pcr = smooth(0.10, 0.0, np.abs(noise(16, 4))) * smooth(1.7, 1.0, pr) * (1 - pit)
    z -= 0.10 * crack * road + 0.7 * pcr

    print("terrain: colour")
    C = lambda *c: np.array(c)[None, None, :]
    mix = lambda a, b, m: a + (b - a) * m[..., None]
    grass = smooth(0.66, 0.80, ratio + 0.05 * n12 + 0.05 * n5) * smooth(1, 9, dr + 3 * n5)
    dirt = mix(C(.120, .050, .017), C(.190, .086, .030), smooth(-1.1, 1.1, .7 * n12 + .4 * n5 + .9 * n2))
    dirt = mix(dirt, C(.25, .145, .068), .4 * smooth(.35, .9, n2 + .3 * n5))
    gcol = mix(C(.070, .060, .012), C(.150, .112, .030), smooth(-.8, .8, n5 + .5 * n12))
    sand = mix(C(.23, .110, .036), C(.34, .180, .066), smooth(-.8, .8, n12 + .5 * n5))
    rc = mix(C(.046, .031, .021), C(.098, .069, .046), smooth(-1.1, 1.1, .6 * n12 + .9 * n2 + .3 * n40))
    # streaks and wheel tracks follow the direction of travel
    lane = np.random.default_rng(5).uniform(-1, 1, 400)
    streak = lambda d: np.interp((d + 60) * 1.4, np.arange(400), lane)
    vert = smooth(4, -4, d1 - d2)[...] * (SY < 292)
    st = np.where(vert > .5, np.interp((SX - 40) * 1.4, np.arange(400), lane), streak(d2)) * smooth(-1.0, .6, n12 + .5 * n40)
    rc = rc * (1 + .30 * st[..., None])
    track = np.where(vert > .5, np.abs(np.abs(SX - 90) - 13), np.abs(np.abs(d2 + 25) - 11))
    rc = mix(rc, C(.026, .018, .013), .50 * smooth(5, 0, track + 2 * n5) * smooth(-.9, .3, n12))
    rc = mix(rc, C(.165, .088, .040), .62 * smooth(-.25, 1.0, noise(22, 5) + .5 * n5 + .25 * n2 + .35 * smooth(-16, 0, dr)))
    rc = mix(rc, C(.020, .017, .015), .85 * crack)
    paint = np.zeros((gh, gw))
    marks = [((90, y), (90, y + 17)) for y in range(-14, 280, 38)]
    r2, acc, start = ROADS[1][0], 0.0, None
    for a, b in zip(r2, r2[1:]):
        for k in range(10):
            p = (a[0] + (b[0] - a[0]) * k / 10, a[1] + (b[1] - a[1]) * k / 10)
            on = acc % 34 < 16
            if on and start is None: start = p
            if not on and start is not None: marks.append((start, p)); start = None
            acc += math.hypot(b[0] - a[0], b[1] - a[1]) / 10
    for a, b in marks:
        paint = np.maximum(paint, smooth(1.15, .55, seg_dist(SX, SY, a, b)))
    edge = smooth(.9, .3, np.abs(d1 + 5)) * (SY < 275) + smooth(.9, .3, np.abs(d2 + 4)) * (d1 > 2)
    rc = mix(rc, C(.25, .205, .150), .68 * paint * smooth(-.35, .45, n5 + n2 + .15))
    rc = mix(rc, C(.17, .135, .095), .5 * edge * smooth(-.2, .5, n5 + n12))
    ct = mix(dirt, gcol, .85 * grass)
    ct = mix(ct, sand, low * smooth(2, 30, dbase + 6 * n12) * smooth(262, 330, SY + 18 * n12))
    ct = mix(ct, rc, road)
    rock = mix(C(.215, .112, .054), C(.420, .245, .128), np.clip(.55 * ltone + .45 * btone, 0, 1))
    rock = mix(rock, C(.085, .048, .028), .7 * smooth(-.1, .8, flute + .3 * n5 - .5 * buttress))
    rock = mix(rock, C(.46, .30, .165), .65 * ledge * smooth(-.6, .5, n5 + .3))
    rock = mix(rock, C(.030, .018, .011), .75 * joint)
    rock = mix(rock, C(.050, .029, .017), .45 * under)
    rock = rock * (1.05 - .45 * t[..., None]) * (1 + .22 * n2[..., None])
    ct = np.where(face[..., None], rock, ct)
    ct = mix(ct, C(.32, .215, .125), .75 * np.clip(rim_up * smooth(-.4, .5, n5 + .2), 0, 1))
    ct = mix(ct, mix(C(.050, .028, .016), C(.17, .095, .05), smooth(-.5, .8, noise(6, 4))), smooth(1.12, .9, pr))
    ct = mix(ct, C(.022, .013, .008), .8 * pcr)

    print("terrain: mesh")
    Y = (-SY * PX - z * CE) / SE
    co = np.stack([SX * PX, Y, z], -1).reshape(-1, 3).astype(np.float32)
    i = np.arange(gw * gh).reshape(gh, gw)
    quad = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("terrain")
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
    me.loops.add(quad.size); me.loops.foreach_set("vertex_index", quad.ravel().astype(np.int32))
    me.polygons.add(len(quad)); me.polygons.foreach_set("loop_start", np.arange(0, quad.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(quad), bool))
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([np.clip(ct, 0, 1), np.ones((gh, gw, 1))], -1).astype(np.float32).ravel())
    me.materials.append(attr_mat("ground", .92, 5.0, .35))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("terrain", me))

    F = dict(z=z, road=road, grass=grass * (1 - smooth(1.25, 1.0, pr)) * ~face, face=face, low=low, pr=pr, dbase=dbase)
    scatter(F)
    trees(F)
    return F


def attr_mat(name, rough, scale, bump, translucent=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = .2
    if bump:
        g = nt.nodes.new("ShaderNodeNewGeometry")
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 5
        p = nt.nodes.new("ShaderNodeBump"); p.inputs["Strength"].default_value = bump; p.inputs["Distance"].default_value = .12
        nt.links.new(g.outputs["Position"], n.inputs["Vector"]); nt.links.new(n.outputs[0], p.inputs["Height"]); nt.links.new(p.outputs[0], b.inputs["Normal"])
    return m


def tri_cloud(name, v, col, mat):
    """v: (n,3,3) triangles, col: (n,3) colours."""
    me = bpy.data.meshes.new(name)
    n = len(v)
    me.vertices.add(n * 3); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(n * 3); me.loops.foreach_set("vertex_index", np.arange(n * 3, dtype=np.int32))
    me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.repeat(np.c_[col, np.ones(n)], 3, 0).astype(np.float32).ravel())
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


def sample(F, k, x, y):
    return F[k][np.clip(((y + MG) * Q).astype(int), 0, gh - 1), np.clip(((x + MG) * Q).astype(int), 0, gw - 1)]


def scatter(F):
    print("terrain: grass and stones")
    n = 420000
    cx, cy = rng.uniform(-MG, W + MG, n // 6), rng.uniform(-MG, H + MG, n // 6)
    x, y = np.repeat(cx, 6) + rng.normal(0, .9, n), np.repeat(cy, 6) + rng.normal(0, .8, n)
    tone = np.repeat(rng.random(n // 6), 6)
    k = rng.random(n) < sample(F, "grass", x, y) * .62 + .012 * (1 - sample(F, "road", x, y)) * (1 - sample(F, "face", x, y))
    k &= sample(F, "pr", x, y) > 1.02
    x, y, tone = x[k], y[k], tone[k]
    n = len(x); print("  blades", n)
    z = sample(F, "z", x, y)
    b = np.stack([x * PX, (-y * PX - z * CE) / SE, z - .03], -1)
    an, h = rng.uniform(0, 2 * np.pi, n), rng.uniform(.13, .36, n)
    wv = np.stack([np.cos(an), np.sin(an), 0 * an], -1) * .022
    tip = b + np.stack([rng.normal(.05, .1, n), rng.normal(0, .1, n), h], -1)
    c0, c1, c2 = np.array([.075, .100, .012]), np.array([.22, .165, .040]), np.array([.135, .135, .020])
    col = np.where((tone < .45)[:, None], c0, np.where((tone < .75)[:, None], c2, c1)) * rng.uniform(.65, 1.25, (n, 1))
    tri_cloud("grass", np.stack([b - wv, b + wv, tip], 1), col, attr_mat("grass", .8, 1, 0))
    # stones: jittered octahedra
    n = 5200
    x, y = rng.uniform(-MG, W + MG, n), rng.uniform(-MG, H + MG, n)
    foot = sample(F, "low", x, y) * np.exp(-sample(F, "dbase", x, y) / 12)
    s = .035 + .10 * rng.random(n) ** 5 + .30 * foot * rng.random(n) ** 2
    k = (sample(F, "face", x, y) == 0) & (sample(F, "pr", x, y) > .9) & (rng.random(n) > .75 * sample(F, "road", x, y))
    x, y, s = x[k], y[k], s[k]; n = len(x)
    z = sample(F, "z", x, y)
    c = np.stack([x * PX, (-y * PX - z * CE) / SE, z + s * .2], -1)
    d = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, .8], [0, 0, -.8]], float)
    v = c[:, None] + s[:, None, None] * (d[None] + rng.normal(0, .28, (n, 6, 3)))
    f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    col = np.array([.19, .115, .065]) * rng.uniform(.5, 1.4, (n, 1))
    tri_cloud("stones", v[:, f].reshape(-1, 3, 3), np.repeat(col, 8, 0), attr_mat("stone", .9, 8, .3))


def trees(F):
    print("terrain: trees")
    V_, F_, leaves, lcol = [], [], [], []

    def tube(a, b, ra, rb, n=8):
        d = (b - a).normalized()
        s = d.orthogonal().normalized(); u = d.cross(s)
        k = len(V_)
        for p, r in ((a, ra), (b, rb)):
            for i in range(n):
                t = 2 * math.pi * i / n
                V_.append(p + (s * math.cos(t) + u * math.sin(t)) * r * random.uniform(.85, 1.15))
        F_.extend((k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n))

    def leaf(c, r, n, flat=.6):
        p = rng.normal(0, 1, (n, 3)); p /= np.linalg.norm(p, axis=1)[:, None]
        rad = r * rng.uniform(.45, 1, (n, 1)) ** .5
        q = np.array(c) + p * rad * [1, 1, flat]
        a, b = rng.normal(0, 1, (n, 3)), rng.normal(0, 1, (n, 3))
        a = .085 * a / np.linalg.norm(a, axis=1)[:, None]; b = .10 * b / np.linalg.norm(b, axis=1)[:, None]
        leaves.append(np.stack([q - a, q + a, q + b * 1.5], 1))
        shade = .55 + .75 * (p[:, 2:] * .5 + .5) * rad / r
        lcol.append(np.array([.055, .085, .012]) * shade * rng.uniform(.7, 1.5, (n, 1)))

    def grow(p, d, L, r, depth, leafy):
        q, seg = p, 3
        for i in range(seg):
            nd = (d + Vector([random.gauss(0, .27) for _ in range(3)])).normalized()
            e = q + nd * L / seg
            tube(q, e, r * (1 - .28 * i / seg), r * (1 - .28 * (i + 1) / seg))
            q, d = e, nd
        if depth == 0:
            if leafy and random.random() < .80: leaf(q, random.uniform(.28, .50) * 1.35, 190)
            return
        if leafy and depth == 1 and random.random() < .25: leaf(q, random.uniform(.25, .4), 60)
        for i in range(3):
            a = random.uniform(0, 2 * math.pi)
            nd = (d * .75 + Vector((math.cos(a), math.sin(a), random.uniform(-.25, .45))) * 1.1).normalized()
            grow(q, nd, L * random.uniform(.55, .75), r * .50, depth - 1, leafy)

    def at(x, y):
        return ground(x, y, float(sample(F, "z", np.array([x]), np.array([y]))[0]))

    for x, y, L, r, dep, lf in ((313, 264, 3.0, .52, 3, True), (99, 366, 3.2, .46, 3, True), (3, 163, 2.4, .32, 3, False), (232, 128, .9, .12, 2, False)):
        p = at(x, y)
        for k in range(6):
            a = k * math.pi / 3 + random.random()
            tube(p + Vector((0, 0, r)), p + Vector((math.cos(a) * r * 2.6, math.sin(a) * r * 2.6, -.05)), r * .55, r * .12)
        grow(p - Vector((0, 0, .1)), Vector((random.uniform(-.12, .12), 0, 1)), L, r, dep, lf)
    for x, y, r in ((204, 103, 1.35), (365, 263, 1.30)):
        for k in range(16):
            a = random.uniform(0, 6.28); e = random.uniform(.1, .95) * r
            leaf(at(x, y) + Vector((math.cos(a) * e, math.sin(a) * e, random.uniform(.2, 1.0) * r * .8)), r * random.uniform(.22, .42), 170)
    o = mesh_object("wood", V_, F_, material("bark", (.215, .150, .098), .95, var=.6, scale=40, bump=.8))
    tri_cloud("leaves", np.concatenate(leaves), np.concatenate(lcol), attr_mat("leaf", .6, 1, 0))
