"""Procedural rifleman: joints from a pose, volumes from fused ellipsoids."""
import math
from common import *

V = Vector


def mats():
    return dict(
        skin=material("skin", (0.43, 0.185, 0.090), 0.72, var=0.32, scale=11, bump=0.25),
        top=material("top", (0.018, 0.150, 0.62), 0.95, var=0.45, scale=9, bump=0.7),
        pants=material("pants", (0.016, 0.060, 0.205), 0.95, var=0.55, scale=9, bump=0.8),
        boot=material("boot", (0.022, 0.018, 0.016), 0.45, var=0.4, scale=20),
        gear=material("gear", (0.085, 0.070, 0.045), 0.8, var=0.35, scale=18, bump=0.3),
        hair=material("hair", (0.016, 0.011, 0.009), 0.6, var=0.5, scale=50, bump=0.6),
        gun=material("gun", (0.035, 0.037, 0.042), 0.32, 0.75, var=0.4, scale=25, bump=0.05),
        roll=material("top", (0, 0, 0)),
        pad=material("pad", (0.10, 0.11, 0.12), 0.5, 0.2, var=0.3, scale=20),
    )


_U = []
def _unit():
    if not _U:
        n, m = 14, 8
        vs = [V((0, 0, 1))]
        for j in range(1, m):
            for i in range(n):
                a, b = 2 * math.pi * i / n, math.pi * j / m
                vs.append(V((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b))))
        vs.append(V((0, 0, -1)))
        fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        for j in range(m - 2):
            for i in range(n):
                a, b = 1 + j * n + i, 1 + j * n + (i + 1) % n
                fs.append((a, a + n, b + n, b))
        e, k = len(vs) - 1, 1 + (m - 2) * n
        fs += [(k + i, e, k + (i + 1) % n) for i in range(n)]
        _U.extend((vs, fs))
    return _U


class Part:
    def __init__(s): s.v, s.f = [], []
    def ball(s, p, r, rot=None):
        vs, fs = _unit()
        r = V((r, r, r)) if isinstance(r, (int, float)) else V(r)
        k = len(s.v)
        for u in vs:
            q = V((u.x * r.x, u.y * r.y, u.z * r.z))
            s.v.append(p + (rot @ q if rot else q))
        s.f += [tuple(k + i for i in f) for f in fs]
    def limb(s, pts):
        for (a, ra), (b, rb) in zip(pts, pts[1:]):
            n = max(2, int((b - a).length / (min(ra, rb) * 0.35)))
            for i in range(n + 1):
                t = i / n
                s.ball(a.lerp(b, t), ra + (rb - ra) * t)
    def box(s, c, half, rot):
        k = len(s.v)
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1):
                    s.v.append(c + rot @ V((x * half[0], y * half[1], z * half[2])))
        s.f += [tuple(k + i for i in f) for f in
                ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]


def ik(a, c, l1, l2, pole):
    d = c - a
    L = min(d.length, (l1 + l2) * 0.999)
    d.normalize()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(0, l1 * l1 - x * x))
    p = (pole - d * pole.dot(d)).normalized()
    return a + d * x + p * h, a + d * L


def pose(kind, t=0.0):
    p = dict(pel=V((0, 0, 0.95)), yaw=0.0, lean=0.05, gun=V((-0.15, -0.20, 0.22)), gdir=V((0.50, -0.76, -0.40)),
             feet=[V((-0.17, 0.05, 0.09)), V((0.17, -0.05, 0.09))], pitch=[0, 0], look=0.0, out=0.35)
    if kind == "aim":
        p.update(pel=V((0, 0.02, 0.88)), yaw=-0.62, lean=0.12, gun=None, gdir=V((0, -1, 0.0)),
                 feet=[V((-0.19, 0.31, 0.09)), V((0.15, -0.27, 0.09))])
    if kind == "run":
        feet, pit = [], []
        for s, off in ((-1, 0.0), (1, 0.5)):
            ph = (t + off) % 1
            y = -0.44 * math.cos(2 * math.pi * ph) + 0.06
            lift = 0.40 * math.sin(2 * math.pi * (ph - 0.5)) ** 1 if ph > 0.5 else 0.0
            feet.append(V((s * 0.09, y, 0.09 + lift + (0.10 if 0.40 < ph <= 0.5 else 0))))
            pit.append(-0.9 * math.sin(math.pi * (ph - 0.35) / 0.4) if 0.35 < ph < 0.75 else 0.25 if ph > 0.85 else 0)
        sw = math.cos(2 * math.pi * t)
        p.update(pel=V((0, 0, 0.90 + 0.03 * math.cos(4 * math.pi * t))), yaw=0.22 * sw, lean=0.34,
                 gun=V((-0.11, -0.27, 0.24)), gdir=V((0.86, -0.25, 0.36)), feet=feet, pitch=pit)
    return p


def soldier(kind="idle", t=0.0, heading=0.0, at=V((0, 0, 0))):
    """heading 0 faces the camera (south); positive turns counter-clockwise."""
    P, M, parts = pose(kind, t), mats(), {}
    g = lambda n: parts.setdefault(n, Part())
    pel = P["pel"]
    C = Matrix.Rotation(P["yaw"], 3, "Z") @ Matrix.Rotation(P["lean"], 3, "X")
    ch = lambda x, y, z: pel + C @ V((x, y, z))
    # torso
    b = g("top")
    b.ball(ch(0, 0, 0.12), (0.155, 0.115, 0.14), C)
    b.ball(ch(0, 0.0, 0.26), (0.180, 0.125, 0.16), C)
    b.ball(ch(0.085, -0.035, 0.37), (0.120, 0.115, 0.12), C)
    b.ball(ch(-0.085, -0.035, 0.37), (0.120, 0.115, 0.12), C)
    b.ball(ch(0, 0.045, 0.39), (0.205, 0.100, 0.13), C)
    for s in (-1, 1):
        b.ball(ch(s * 0.13, 0.01, 0.485), (0.075, 0.075, 0.05), C)
    # neck, head
    hd = ch(0, -0.035, 0.70)
    if kind == "aim":
        hd += V((-0.05, -0.04, -0.03))
    H = Matrix.Rotation(P["yaw"] * 0.25, 3, "Z") @ Matrix.Rotation(P["lean"] * 0.3, 3, "X")
    k = g("skin")
    k.limb([(ch(0, 0.0, 0.47), 0.075), (hd + V((0, 0.02, -0.06)), 0.062)])
    k.ball(hd, (0.088, 0.105, 0.120), H)
    k.ball(hd + H @ V((0, -0.035, -0.070)), (0.066, 0.072, 0.052), H)
    k.ball(hd + H @ V((0, -0.110, -0.012)), (0.017, 0.022, 0.028), H)
    for s in (-1, 1):
        k.ball(hd + H @ V((s * 0.090, 0.005, -0.01)), (0.014, 0.025, 0.034), H)
        g("hair").ball(hd + H @ V((s * 0.036, -0.100, 0.018)), (0.018, 0.010, 0.009), H)
    h = g("hair")
    h.ball(hd + H @ V((0, 0.022, 0.032)), (0.099, 0.108, 0.108), H)
    h.ball(hd + H @ V((0, -0.030, 0.085)), (0.082, 0.082, 0.050), H)
    # weapon frame
    d = P["gdir"].normalized()
    if P["gun"] is None:
        # t is the recoil: the weapon kicks straight back into the shoulder
        grip = pel + V((-0.115, -0.33 + 0.07 * t, 0.50 + 0.012 * t))
    else:
        grip, d = ch(*P["gun"]), (Matrix.Rotation(P["yaw"], 3, "Z") @ d)
    up = V((0, 0, 1)) if abs(d.z) < 0.9 else V((0, -1, 0))
    if kind != "aim":
        up = V((0, -0.55, 0.85))
    side = d.cross(up).normalized()
    up = side.cross(d).normalized()
    G = Matrix((side, d, up)).transposed()
    at_g = lambda x, y, z: grip + G @ V((x, y, z))
    w = g("gun")
    S = 1.12
    for c, hf in (((0, 0.05, 0.055), (0.026, 0.17, 0.042)), ((0, 0.33, 0.055), (0.030, 0.13, 0.034)),
                  ((0, 0.58, 0.060), (0.013, 0.16, 0.013)), ((0, 0.74, 0.060), (0.020, 0.035, 0.020)),
                  ((0, -0.22, 0.030), (0.020, 0.13, 0.040)), ((0, -0.34, 0.015), (0.024, 0.022, 0.068)),
                  ((0, 0.13, -0.065), (0.019, 0.036, 0.095)), ((0, -0.01, -0.03), (0.018, 0.026, 0.055)),
                  ((0, 0.06, 0.125), (0.018, 0.090, 0.020)), ((0, 0.44, 0.105), (0.008, 0.010, 0.028))):
        w.box(at_g(*[S * q for q in c]), [S * q for q in hf], G)
    # arms
    hands = [at_g(0, -0.01, -0.02), at_g(0, 0.33, 0.01)]
    for i, s in enumerate((-1, 1)):
        sh = ch(s * 0.225, 0.015, 0.435)
        pole = C @ V((s * 0.75, 0.25, -0.65))
        el, wr = ik(sh, hands[i], 0.29, 0.28, pole)
        k.limb([(sh, 0.080), (sh.lerp(el, 0.22), 0.060), (el, 0.047), (wr, 0.034)])
        k.ball(sh, 0.092)
        fr = (pole * 0.0 - (el - (sh + wr) / 2)).normalized()          # inside of the elbow bend
        k.ball(sh.lerp(el, 0.55) + fr * 0.022, 0.064)
        k.ball(sh.lerp(el, 0.50) - fr * 0.026, 0.056)
        k.ball(el.lerp(wr, 0.27) - fr * 0.008, 0.058)
        g("gear").ball(wr + (wr - el).normalized() * 0.035, (0.047, 0.047, 0.047))
        g("gear").limb([(wr.lerp(el, 0.10), 0.043), (wr.lerp(el, 0.22), 0.046)])
    # hips, legs
    q = g("pants")
    q.ball(pel + V((0, 0.01, 0.0)), (0.165, 0.125, 0.11))
    for i, s in enumerate((-1, 1)):
        hip = pel + V((s * 0.092, 0, -0.03))
        kn, an = ik(hip, P["feet"][i], 0.43, 0.43, V((s * 0.12, -1, 0.1)))
        q.limb([(hip, 0.105), (hip.lerp(kn, 0.4), 0.098), (kn, 0.069), (kn.lerp(an, 0.35), 0.075), (kn.lerp(an, 0.55), 0.066)])
        F = Matrix.Rotation(-P["pitch"][i], 3, "X") @ Matrix.Rotation(s * 0.18, 3, "Z")
        o = g("boot")
        o.limb([(kn.lerp(an, 0.55), 0.066), (an, 0.057)])
        o.limb([(an + F @ V((0, 0.035, -0.035)), 0.052), (an + F @ V((0, -0.13, -0.045)), 0.047)])
        g("pad").ball(kn + V((0, -0.045, 0)), (0.060, 0.045, 0.075))
        g("gear").box(hip.lerp(kn, 0.45) + V((s * 0.105, 0, 0)), (0.030, 0.055, 0.070), Matrix.Rotation(s * 0.1, 3, "Y"))
    # webbing
    e = g("gear")
    for a in range(20):
        th = 2 * math.pi * a / 20
        e.ball(pel + V((0.168 * math.cos(th), 0.130 * math.sin(th) + 0.005, 0.075)), (0.026, 0.026, 0.030))
    for x in (-0.10, 0.0, 0.10):
        e.box(ch(x, -0.138, 0.215), (0.042, 0.030, 0.062), C)
    for s in (-1, 1):
        for a in range(17):
            th = math.pi * a / 16
            e.ball(ch(s * 0.105, -0.150 * math.cos(th) + 0.01, 0.30 + 0.222 * math.sin(th)), (0.024, 0.018, 0.018), C)
    e.box(ch(0, 0.150, 0.27), (0.095, 0.045, 0.090), C)
    g("roll").limb([(ch(-0.15, 0.165, 0.415), 0.050), (ch(0.15, 0.165, 0.415), 0.050)])

    W = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(METER, 4)
    for n, part in parts.items():
        ob = mesh_object("s_" + n, part.v, part.f, M[n], smooth=n != "gun")
        ob.matrix_world = W
        if n != "gun":
            r = ob.modifiers.new("r", "REMESH")
            r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", 0.016, True
            m = ob.modifiers.new("s", "SMOOTH")
            m.factor, m.iterations = 0.5, 1 if n in ("top", "pants") else 2
            if n in ("top", "pants", "gear", "roll"):          # cloth folds
                tx = bpy.data.textures.get("folds") or bpy.data.textures.new("folds", "CLOUDS")
                tx.noise_scale, tx.noise_depth = 0.075, 2
                dm = ob.modifiers.new("d", "DISPLACE")
                dm.texture, dm.strength, dm.mid_level = tx, 0.040 if n != "gear" else 0.018, 0.5
        else:
            bv = ob.modifiers.new("b", "BEVEL")
            bv.width, bv.segments = 0.006, 2
