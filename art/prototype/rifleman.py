"""Rifleman built from the drawn model sheet art/design/rifleman/turnaround.png.

The body is lofted from the front and side outlines of the sheet in its A-pose, coloured by
projecting the drawing onto it (vertex colours, finer than a sprite pixel), then bent into a
pose by blending rigid bones. Coordinates are metres, -Y is the front, +X the character's left.
"""
from common import *
from soldier import pose as base_pose, ik

V = Vector
SHEET = os.path.join(HERE, "..", "design", "rifleman", "turnaround.png")
PPM, FOOT = 391.0, 714                        # sheet pixels per metre, row of the ground
FRONT, SIDE, BACK = 524, 1080, 1648           # sheet column of the body axis in each view
Z = lambda row: (FOOT - row) / PPM


def load_sheet():
    im = bpy.data.images.load(SHEET)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1, :, :3].copy()
    bg = np.median(a[:, :200].reshape(-1, 3), 0)
    mask = np.abs(a - bg).max(-1) > 0.09
    r, g, b = a[..., 0].copy(), a[..., 1].copy(), a[..., 2].copy()
    # the blue cloth carries the team colour: lift it to the brightness of the original
    k = np.clip((b - r) / np.maximum(b, 0.02) * 3 - 0.55, 0, 1)
    rows = np.arange(h)[:, None]
    gain = np.where(rows < 300, 1.75, 1.30) * np.ones((1, w))
    gain[126:198, 1575:1727] = 1.15            # the bedroll is already drawn brighter
    lum = (r + g + b) / 3
    blue = np.stack([lum * 0.17, lum * 0.90, lum * 2.10], -1) * gain[..., None]
    a = a * (1 - k[..., None]) + np.clip(blue, 0, 1) * k[..., None]
    # grow the drawing into the background so that outlines never pick up grey
    solid = mask.copy()
    for _ in range(3):                        # drop the soft edge
        solid[1:-1, 1:-1] &= solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:]
    for _ in range(26):
        acc, n = np.zeros_like(a), np.zeros((h, w), np.float32)
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = np.roll(solid, s, ax)
            acc += np.roll(a, s, ax) * m[..., None]
            n += m
        new = ~solid & (n > 0)
        a[new] = acc[new] / n[new][:, None]
        solid |= new
    return a, mask


_S = {}
def sheet():
    if not _S:
        _S["rgb"], _S["mask"] = load_sheet()
    return _S["rgb"], _S["mask"]


def sample(col, row):
    a, _ = sheet()
    col, row = np.clip(col, 0, a.shape[1] - 2), np.clip(row, 0, a.shape[0] - 2)
    x, y = col.astype(int), row.astype(int)
    fx, fy = (col - x)[:, None], (row - y)[:, None]
    return ((a[y, x] * (1 - fx) + a[y, x + 1] * fx) * (1 - fy)
            + (a[y + 1, x] * (1 - fx) + a[y + 1, x + 1] * fx) * fy)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def grid_faces(rows, cols, cap=True):
    f = [(r * cols + c, r * cols + (c + 1) % cols, (r + 1) * cols + (c + 1) % cols, (r + 1) * cols + c)
         for r in range(rows - 1) for c in range(cols)]
    if cap:
        f += [tuple(range(cols))[::-1], tuple(range((rows - 1) * cols, rows * cols))]
    return f


def normals(v, faces):
    n = np.zeros_like(v)
    q = np.array([f for f in faces if len(f) == 4])
    c = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
    for i in range(4):
        np.add.at(n, q[:, i], c)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def paint(v, n, side):
    """Colour from the drawing: front or back by facing, side view weighted by `side`."""
    row = FOOT - v[:, 2] * PPM
    f = sample(FRONT + v[:, 0] * PPM, row)
    b = sample(BACK - v[:, 0] * PPM, row)
    s = sample(SIDE + v[:, 1] * PPM, row)
    k = smooth(-0.12, 0.12, n[:, 1])[:, None]
    w = (smooth(0.62, 0.82, np.abs(n[:, 0])) * side)[:, None]
    return (f * (1 - k) + b * k) * (1 - w) + s * w


def superellipse(m, power):
    a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    return np.sign(c) * np.abs(c) ** (2 / power), np.sign(s) * np.abs(s) ** (2 / power)


def loft(rows, x0, x1, y0, y1, m=72, power=2.4):
    """Closed tube with one superellipse per sheet row; x0..y1 are extents in metres."""
    cx, cy = superellipse(m, power)
    rows, x0, x1, y0, y1 = (np.asarray(q, float) for q in (rows, x0, x1, y0, y1))
    v = np.stack([(x0 + x1)[:, None] / 2 + (x1 - x0)[:, None] / 2 * cx,
                  (y0 + y1)[:, None] / 2 + (y1 - y0)[:, None] / 2 * cy,
                  np.repeat(Z(rows)[:, None], m, 1)], -1).reshape(-1, 3)
    return v, [f[::-1] for f in grid_faces(len(rows), m)]


def blur(q, k=2):
    q = np.asarray(q, float)
    p = np.pad(q, k, mode="edge")
    return np.convolve(p, np.ones(2 * k + 1) / (2 * k + 1), "valid")


def run_at(row, col, lo, hi):
    """Extent of the outline around `col` in one sheet row, limited to lo..hi."""
    m = sheet()[1][int(row)]
    a = b = int(col)
    while a > lo and m[a - 1]: a -= 1
    while b < hi and m[b + 1]: b += 1
    return a, b


# rest joints
def J(col, row, y=0.0):
    return V(((col - FRONT) / PPM, y, Z(row)))

PEL = V((0, 0, 0.92))
REST = dict(neck=J(524, 100, 0.03))
for i, s in enumerate((-1, 1)):
    REST["sh", i] = V((s * 0.232, 0.030, Z(150)))
    REST["el", i] = V((s * 0.358, 0.035, Z(238)))
    REST["wr", i] = V((s * 0.508, -0.005, Z(300)))
    REST["hip", i] = V((s * 0.100, 0.0, 0.90))
    REST["kn", i] = V((s * 0.165, -0.010, Z(508)))
    REST["an", i] = V((s * 0.215, 0.020, Z(668)))
L_ARM, L_FORE, L_THIGH, L_SHIN = 0.285, 0.265, 0.405, 0.410


class Body:
    """Rest pose geometry, colours and bone weights; built once."""
    def __init__(s):
        s.v, s.c, s.f, s.w, s.n = [], [], [], [], 0
        s.torso(); s.head()
        for i in (0, 1):
            s.leg(i); s.arm(i)
        s.gear()
        s.F = np.array([max(f) for f in s.f])
        s.V, s.C = np.concatenate(s.v), np.concatenate(s.c)

    def add(s, v, faces, bones, side=0.0, color=None, relief=0.010):
        """bones: list of (name, weight per vertex)."""
        n = normals(v, faces)
        c = paint(v, n, side) if color is None else color
        if relief:                            # folds, straps and seams from the drawing's shading
            lum = c.mean(-1)
            v = v + n * np.clip((lum - np.median(lum)) * relief * 2, -relief, relief)[:, None]
        s.v.append(v); s.c.append(c)
        s.f += [tuple(i + s.n for i in f) for f in faces]
        s.w += [(b, np.arange(s.n, s.n + len(v)), np.broadcast_to(w, len(v))) for b, w in bones]
        s.n += len(v)

    def torso(s):
        r = [98, 104, 112, 122, 135, 155, 180, 210, 245, 275, 292, 318, 335, 355, 378, 392]
        x = [30, 44, 62, 77, 82, 83, 80, 77, 74, 74, 79, 81, 84, 87, 86, 70]
        f = [1066, 1060, 1050, 1042, 1036, 1028, 1024, 1028, 1034, 1030, 1016, 1014, 1016, 1016, 1018, 1030]
        b = [1112, 1118, 1126, 1132, 1136, 1138, 1138, 1134, 1130, 1128, 1132, 1132, 1130, 1130, 1124, 1108]
        rows = np.arange(98, 393, 2.0)
        x, f, b = (blur(np.interp(rows, r, q)) for q in (x, f, b))
        v, fc = loft(rows, -x / PPM, x / PPM, (f - SIDE) / PPM, (b - SIDE) / PPM, 120, 2.5)
        w = smooth(0.90, 1.12, v[:, 2])
        s.add(v, fc, [("pel", 1 - w), ("chest", w)])

    def head(s):
        rows = np.arange(11, 112, 1.5)
        xs, ys = [], []
        for r in rows:
            a, b = run_at(min(r, 90), 524, 485, 563)
            xs.append((a, b))
            ys.append(run_at(min(r, 92), 1068, 1024, 1112))
        xs, ys = np.array(xs, float), np.array(ys, float)
        low = rows > 84                                    # neck, hidden by the jaw and the collar
        xs[low], ys[low] = (497, 551), (1056, 1100)
        x0, x1, y0, y1 = (blur(q, 2) for q in (xs[:, 0], xs[:, 1], ys[:, 0], ys[:, 1]))
        v, f = loft(rows, (x0 - FRONT) / PPM, (x1 - FRONT) / PPM, (y0 - SIDE) / PPM, (y1 - SIDE) / PPM, 72, 2.3)
        c = v.mean(0)
        v = (v - c) * (1.07, 1.05, 1.03) + c               # slightly heroic, reads better when tiny
        w = smooth(Z(104), Z(88), v[:, 2])
        s.add(v, f, [("chest", 1 - w), ("head", w)], side=1.0, relief=0.006)

    def leg(s, i):
        sg = (-1, 1)[i]
        rows = np.arange(322, 713, 2.0)
        ext = []
        for r in rows:
            a, b = run_at(max(r, 350), FRONT + sg * 60 if r < 420 else FRONT + sg * 80,
                          *((400, 522) if i == 0 else (526, 648)))
            ya, yb = run_at(r, 1085, 990, 1130)
            if r < 392:
                ya, yb = 1018, 1126
            ext.append((a, b, ya, yb))
        e = np.array(ext, float)
        x0, x1, y0, y1 = (blur(e[:, k], 2) for k in range(4))
        v, f = loft(rows, (x0 - FRONT) / PPM, (x1 - FRONT) / PPM, (y0 - SIDE) / PPM, (y1 - SIDE) / PPM, 84, 2.4)
        z = v[:, 2]
        hip = smooth(0.80, 0.95, z + 0.25 * np.clip(v[:, 1], 0, 1))
        shin = 1 - smooth(Z(508) - 0.05, Z(508) + 0.05, z)
        foot = 1 - smooth(Z(668) - 0.02, Z(668) + 0.07, z)
        s.add(v, f, [("pel", hip), (("thigh", i), (1 - hip) * (1 - shin)),
                     (("shin", i), shin * (1 - foot)), (("foot", i), shin * foot)],
              side=smooth(Z(388), Z(408), z))

    def arm(s, i):
        sg = (-1, 1)[i]
        a, b, c = REST["sh", i], REST["el", i], REST["wr", i]
        la, lb = (b - a).length, (c - b).length
        # along the arm: distance, half width in the front view, half depth
        prof = [(-0.075, .012, .015), (-0.06, .045, .048), (-0.035, .066, .072), (0, .077, .084), (0.05, .079, .086),
                (0.11, .070, .078), (0.17, .064, .070), (0.22, .057, .060), (la, .055, .057), (la + .05, .059, .060),
                (la + .09, .053, .054), (la + .14, .042, .046), (la + lb - .01, .041, .045), (la + lb + .02, .040, .044)]
        ts = np.linspace(prof[0][0], prof[-1][0], 90)
        hw, hd = (np.interp(ts, [p[0] for p in prof], [p[k] for p in prof]) for k in (1, 2))
        hw, hd = blur(hw), blur(hd)
        cx, cy = superellipse(48, 2.1)
        v = []
        for t, w, d in zip(ts, hw, hd):
            u1, u2 = (b - a).normalized(), (c - b).normalized()
            k = float(smooth(la - 0.05, la + 0.05, np.array(t)))
            p = a + u1 * t if t < la else b + u2 * (t - la)
            u = u1.lerp(u2, k).normalized()
            across = u.cross(V((0, 1, 0))).normalized()
            deep = across.cross(u).normalized()
            v += [p + across * (w * x) + deep * (d * y) for x, y in zip(cx, cy)]
        v = np.array(v)
        f = grid_faces(len(ts), 48)
        t = np.repeat(ts, 48)
        n = normals(v, f)
        if np.mean(np.einsum("ij,ij->i", n, v - v.reshape(len(ts), 48, 3).mean(1).repeat(48, 0))) < 0:
            f = [q[::-1] for q in f]
            n = -n
        # keep the cloth of the shirt off the shoulder
        q = v.copy()
        edge = np.where(q[:, 2] > Z(200), 0.222, 0.0)
        q[:, 0] = sg * np.maximum(np.abs(q[:, 0]), edge)
        c_ = paint(q, n, 0.0)
        s_ = sample(SIDE + (v[:, 1] + 0.012) * PPM * 0.9, FOOT - v[:, 2] * PPM)
        k = smooth(0.35, 0.65, n[:, 0] * sg)[:, None] * smooth(-0.02, 0.04, t)[:, None]
        col = c_ * (1 - k) + s_ * k
        blue = (col[:, 2] > col[:, 0]) & (t < la)
        skin = np.median(col[~blue & (t < la)], 0)
        col[blue] = skin
        up = smooth(-0.045, 0.03, t)
        fore = smooth(la - 0.045, la + 0.045, t)
        s.add(v, f, [("chest", 1 - up), (("arm", i), up * (1 - fore)), (("fore", i), fore)],
              color=col, relief=0.007)

    def box(s, cols, rows, y0, y1, bone, view="front"):
        """Rounded pouch; front pouches run from y0 (outside) to y1, in side view columns."""
        axis, sg = (FRONT, 1) if view == "front" else (BACK, -1)
        x = sorted(sg * (c - axis) / PPM for c in cols)
        r = np.linspace(rows[0], rows[1], 26)
        t = np.linspace(-1, 1, 26)
        k = (1 - np.abs(t) ** 7) ** (1 / 7)
        k = np.maximum(k, 0.55)
        mx, hx, my, hy = (x[0] + x[1]) / 2, (x[1] - x[0]) / 2, (y0 + y1) / 2 - SIDE, abs(y1 - y0) / 2
        v, f = loft(r, mx - hx * k, mx + hx * k, (my - hy * k) / PPM, (my + hy * k) / PPM, 48, 5)
        n = normals(v, f)
        n[:, 1] = -1 if view == "front" else 1
        s.add(v, f, [(bone, 1.0)], color=paint(v, n, 0.0), relief=0.008)

    def gear(s):
        for c in ((448, 504), (545, 599)):
            s.box(c, (204, 271), 998, 1046, "chest")
        for c in ((433, 466), (580, 615)):
            s.box(c, (280, 342), 1008, 1062, "pel")
        for c in ((1559, 1600), (1713, 1738)):
            s.box(c, (282, 342), 1096, 1144, "pel", "back")
        s.roll = s.n                          # everything from here on is the bedroll
        # bedroll: cylinder along X
        m, k = 48, 60
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        xs = np.linspace(-0.188, 0.188, k)
        r = 0.086 * np.minimum(1, (1 - np.abs(xs / 0.190) ** 14) ** 0.4 + 0.25)
        v = np.stack([np.repeat(xs[:, None], m, 1), 0.200 + r[:, None] * np.cos(a),
                      Z(160) + r[:, None] * np.sin(a)], -1).reshape(-1, 3)
        f = [q[::-1] for q in grid_faces(k, m)]
        # wrap the drawn front of the roll around it, so that straps go all the way round
        turn = np.tile(np.abs((a + np.pi) % (2 * np.pi) - np.pi) / np.pi, k)
        up = np.tile(np.sign(np.sin(a)), k)
        col = sample(BACK - v[:, 0] * PPM * 0.97, 161 - up * turn * 27)
        s.add(v, f, [("chest", 1.0)], color=col, relief=0.012)


_B = []
def body():
    if not _B:
        _B.append(Body())
    return _B[0]


def frame(d, ref):
    y = d.normalized()
    x = (ref - y * ref.dot(y)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def cloth_material(name, rough, metal=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.25
    ao.samples = 2
    mx = nt.nodes.new("ShaderNodeVectorMath")
    mx.operation = "MULTIPLY"
    nt.links.new(ao.outputs["Color"], mx.inputs[1])
    nt.links.new(at.outputs["Color"], mx.inputs[0])
    nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    return m


def coloured_mesh(name, v, f, c, mat, W, smooth_=True):
    ob = mesh_object(name, v, f, mat, smooth_)
    a = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    ob.matrix_world = W
    return ob


STEEL, DARK, WOOD, WRAP = (.17, .165, .16), (.060, .060, .064), (.20, .075, .028), (.36, .27, .15)
HELMET = (.012, .085, .52)
GLOVE, SKIN = (.030, .026, .024), (.50, .235, .125)

def gun_parts():
    """(kind, centre, half size, colour); the barrel runs along +Y."""
    p = [("box", (0, .06, .050), (.027, .150, .043), STEEL), ("box", (0, .03, .098), (.020, .115, .014), DARK),
         ("box", (0, -.01, -.035), (.018, .024, .056), WOOD), ("tube", (0, .335, .056), (.034, .125), DARK),
         ("tube", (0, .58, .062), (.0155, .15), STEEL), ("tube", (0, .735, .062), (.024, .042), DARK),
         ("box", (0, .65, .092), (.007, .011, .030), DARK), ("tube", (0, .06, .150), (.027, .098), DARK),
         ("tube", (0, .155, .150), (.034, .026), STEEL), ("tube", (0, -.035, .150), (.032, .020), STEEL),
         ("box", (0, .06, .118), (.012, .040, .014), STEEL),
         ("box", (0, -.165, .035), (.021, .085, .034), WOOD), ("box", (0, -.185, .034), (.026, .050, .040), WRAP),
         ("box", (0, -.285, .018), (.024, .045, .058), WOOD), ("box", (0, -.333, .017), (.025, .007, .060), DARK)]
    p += [("tube", (0, .225 + .034 * k, .056), (.040, .008), STEEL) for k in range(7)]          # ribs
    p += [("mag", (0, .125 + .010 * k * k, -.020 - .044 * k), (.017, .034 - .001 * k, .027), DARK) for k in range(4)]
    return p


def helmet(put_, R, a, b):
    """Open-face helmet with goggles in rest coordinates, moved with the head bone."""
    from soldier import _unit
    vs, fs = _unit()
    move = lambda q: b + R @ (V(q) - a)
    pts = [(u.x * 0.118, -0.022 + u.y * 0.142, 1.715 + u.z * 0.128) for u in vs]
    keep = [f for f in fs if all(pts[i][2] > (1.735 if pts[i][1] < -0.05 else 1.635) for i in f)]
    put_([move(p) for p in pts], keep, HELMET)
    n = 28
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    put_([move((x * 0.122, -0.022 + y * 0.146, z)) for z in (1.742, 1.768) for x, y in ring], grid_faces(2, n, False), WRAP)
    for s in (-1, 1):
        put_([move((s * 0.045 + u.x * 0.040, -0.150 + u.y * 0.030, 1.752 + u.z * 0.030)) for u in vs], fs, DARK)


def soldier(kind="idle", t=0.0, heading=0.0, at=V((0, 0, 0)), change=None, scale=METER, rider=False):
    """heading 0 faces the camera (south); positive turns counter-clockwise.

    `change` overrides parts of the pose (`hands` lets go of the weapon); a rider wears a helmet."""
    B, P = body(), base_pose(kind, t)
    P.update(change or {})
    pel = P["pel"] + V((0, 0, -0.045 if kind == "idle" else -0.035))
    yaw = Matrix.Rotation(P["yaw"], 3, "Z")
    C = yaw @ Matrix.Rotation(P["lean"], 3, "X")
    hipR = Matrix.Rotation(P["yaw"] * 0.35, 3, "Z") if kind == "aim" else Matrix.Rotation(-P["yaw"] * 0.4, 3, "Z")
    ch = lambda q: pel + C @ (q - PEL)
    neck = ch(REST["neck"])
    H = Matrix.Rotation(P["yaw"] * 0.15, 3, "Z") @ Matrix.Rotation(P["lean"] * 0.3, 3, "X")
    if kind == "aim":
        H = Matrix.Rotation(-0.05, 3, "Z") @ Matrix.Rotation(0.16, 3, "Y") @ Matrix.Rotation(0.12, 3, "X")
        neck = neck + V((-0.035, -0.045, -0.02))
    bones = dict(pel=(hipR, PEL, pel), chest=(C, PEL, pel), head=(H, REST["neck"], neck))
    # weapon frame
    d = P["gdir"].normalized()
    if P["gun"] is None:
        # t is the recoil: the weapon kicks straight back into the shoulder
        grip = pel + V((-0.125, -0.37 + 0.07 * t, 0.565 + 0.012 * t))
    else:
        grip, d = pel + C @ (P["gun"] + V((0, -0.045, 0.05))), yaw @ d
    up = V((0, 0, 1)) if kind == "aim" else V((0, -0.55, 0.85))
    side = d.cross(up).normalized()
    up = side.cross(d).normalized()
    G = Matrix((side, d, up)).transposed()
    at_g = lambda q: grip + G @ (V(q) * 1.10)
    hands = [at_g((0, -0.012, -0.028)), at_g((0, 0.30, 0.012))]
    if kind != "aim":
        hands[1] = at_g((0, 0.27, 0.012))
    if P.get("hands"):
        hands = P["hands"]
        G = Matrix.Identity(3)
    extra = []
    for i, s in enumerate((-1, 1)):
        sh = ch(REST["sh", i])
        pole = C @ V((s * 0.75, 0.25, -0.65))
        el, wr = ik(sh, hands[i] - (hands[i] - sh).normalized() * 0.045, L_ARM, L_FORE, pole)
        for name, a, b, a2, b2 in (("arm", "sh", "el", sh, el), ("fore", "el", "wr", el, wr)):
            r0, r1 = REST[a, i], REST[b, i]
            k = (b2 - a2).length / (r1 - r0).length
            F0, F1 = frame(r1 - r0, V((s * 0.25, 1, 0))), frame(b2 - a2, el - (sh + wr) / 2 + pole * 0.02)
            bones[name, i] = (F1 @ Matrix.Diagonal((1, k, 1)) @ F0.transposed(), r0, a2)
        fwd = (hands[i] - wr).normalized()
        extra.append((wr.lerp(hands[i], 0.75), G @ Matrix.Diagonal((0.046, 0.050, 0.046)), GLOVE))
        extra.append((wr.lerp(hands[i], 0.25), frame(fwd, pole) @ Matrix.Diagonal((0.041, 0.055, 0.041)), GLOVE))
        extra.append((hands[i] + G @ V((s * 0.012, 0.018, 0.012)), G @ Matrix.Diagonal((0.044, 0.036, 0.026)), SKIN))
        # legs
        hip = pel + hipR @ (REST["hip", i] - PEL)
        kn, an = ik(hip, P["feet"][i] + V((0, 0, 0.028)), L_THIGH, L_SHIN, V((s * (0.55 if rider else 0.12), -1, 0.1)))
        fw = V((0, -1, 0))
        knee = (kn - (hip + an) / 2) + V((s * 0.02, -0.06, 0))
        for name, a, b, a2, b2 in (("thigh", "hip", "kn", hip, kn), ("shin", "kn", "an", kn, an)):
            r0, r1 = REST[a, i], REST[b, i]
            k = (b2 - a2).length / (r1 - r0).length
            bones[name, i] = (frame(b2 - a2, knee) @ Matrix.Diagonal((1, k, 1)) @ frame(r1 - r0, fw).transposed(), r0, a2)
        bones["foot", i] = (Matrix.Rotation(-P["pitch"][i], 3, "X") @ Matrix.Rotation(s * 0.10, 3, "Z"), REST["an", i], an)

    out = np.zeros_like(B.V)
    for name, idx, w in B.w:
        R, a, b = bones[name]
        out[idx] += ((B.V[idx] - np.array(a)) @ np.array(R).T + np.array(b)) * w[:, None]
    W = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(scale, 4)
    coloured_mesh("body", out, [f for f, m in zip(B.f, B.F) if m < B.roll] if rider else B.f, linear(B.C), cloth_material("drawn", 0.78), W)

    # hands
    from soldier import _unit
    vs, fs = _unit()
    vs = np.array(vs)
    v, f, c = [], [], []
    for p, R, col in extra:
        f += [tuple(i + len(vs) * len(v) for i in q) for q in fs]
        v.append(vs @ np.array(R).T + np.array(p))
        c.append(np.tile(col, (len(vs), 1)))
    coloured_mesh("hands", np.concatenate(v), f, np.concatenate(c), cloth_material("hands", 0.6), W)

    if rider:
        v, f, c = [], [], []
        def put_(vv, ff, col):
            k = len(v)
            v.extend(vv)
            f.extend(tuple(k + i for i in q) for q in ff)
            c.extend([col] * len(vv))
        helmet(put_, *bones["head"])
        coloured_mesh("helmet", v, f, np.array(c), cloth_material("paint", 0.45), W)
    if P.get("hands"):
        return

    # weapon
    v, f, c = [], [], []
    def put(vv, ff, col):
        k = len(v)
        v.extend(at_g(q) for q in vv)
        f.extend(tuple(k + i for i in q) for q in ff)
        c.extend([col] * len(vv))
    for shape, p, h, col in gun_parts():
        p = V(p)
        if shape == "tube":
            a = [2 * math.pi * i / 14 for i in range(14)]
            put([p + V((h[0] * math.cos(q), y * h[1], h[0] * math.sin(q))) for y in (-1, 1) for q in a],
                grid_faces(2, 14), col)
        else:
            tilt = Matrix.Rotation(0.10 + p.y * 1.4 if shape == "mag" else 0, 3, "X")
            put([p + tilt @ V((x * h[0], y * h[1], z * h[2])) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)],
                ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)), col)
    ob = coloured_mesh("gun", v, f, np.array(c), cloth_material("gunmetal", 0.42, 0.35), W, False)
    bv = ob.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = 0.005, 2
