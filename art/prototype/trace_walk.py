"""Measures the poses of a walking robot from the original pictures.

A robot is a list of capsules (ends, radii, colour) that depends on a few numbers. They are chosen so that its outline
matches the original in all directions at once. The poses are written to art/design/<unit>/walk.json for the model.

    python trace_walk.py sentinel_droid|mech|gort [seconds per frame]        needs only numpy
"""
import json, math, os, struct, sys, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K

SE, CE = math.sin(math.radians(50)), math.cos(math.radians(50))
GREY, BLUE, ANY = 0, 1, 2
lib = {}


def level():
    if not lib:
        lib["l"] = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
        lib["pal"] = np.array(K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1], int)
    return lib["l"], lib["pal"]


def picture(mobd, table, d, f):
    """x, y of the pixels around the picture and their kind: -1 empty, 0 grey, 1 blue, 2 too dark to tell from the shadow."""
    l, pal = level()
    frame = l.u(l.u(l.tab("MOBD")[mobd] + table + 4 * d) + 4 + 4 * f)
    ox, oy = struct.unpack_from("<ii", l.d, frame)
    w, h, buf, _, _ = l.sprite(l.u(frame + 12))
    i = np.pad(np.frombuffer(buf, np.uint8).reshape(h, w), 6)
    c = pal[i]
    kind = np.where(c[..., 2] > c[..., 0] * 1.35 + 12, BLUE, GREY)
    kind = np.where(c.max(-1) < 48, 2, kind)
    kind = np.where(i == 0, -1, kind)
    y, x = np.mgrid[:h + 12, :w + 12]
    return x.ravel() - 6 - ox + .5, y.ravel() - 6 - oy + .5, kind.ravel()


def frames(mobd, table, d):
    l, _ = level()
    o, n = l.u(l.tab("MOBD")[mobd] + table + 4 * d) + 4, 0
    while o + 4 * n in l.ptr: n += 1
    return n


def views(mobd, table, f, dirs=(0, *range(8, 16))):
    """All pixels of one frame in every direction. Directions 1 to 7 are the others mirrored, so in them the left leg does what the right one does here."""
    v = []
    for d in dirs:
        if f >= frames(mobd, table, d): continue
        x, y, k = picture(mobd, table, d, f)
        a = math.pi - d * math.pi / 8
        v.append((math.cos(a), math.sin(a), x, y, k))
    return v


def cost(parts, seen, inside=1.0):
    """parts: capsules (x0, y0, z0, r0, x1, y1, z1, r1, colour) with the front at -y."""
    p = np.asarray(parts, float)
    total = n = 0
    for c, s, x, y, kind in seen:
        X0, Y0, X1, Y1 = p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c, p[:, 4] * c - p[:, 5] * s, p[:, 4] * s + p[:, 5] * c
        u0, v0, u1, v1 = X0, -Y0 * SE - p[:, 2] * CE, X1, -Y1 * SE - p[:, 6] * CE
        z0, z1 = p[:, 2] * SE - Y0 * CE, p[:, 6] * SE - Y1 * CE
        du, dv = u1 - u0, v1 - v0
        t = np.clip(((x[:, None] - u0) * du + (y[:, None] - v0) * dv) / (du * du + dv * dv + 1e-6), 0, 1)
        r = p[:, 3] + (p[:, 7] - p[:, 3]) * t
        e = np.hypot(x[:, None] - u0 - t * du, y[:, None] - v0 - t * dv) - r        # below 0: covered
        near = e.min(1)
        lit, empty = (kind == 0) | (kind == 1), kind == -1
        total += np.minimum(np.maximum(near[lit] + .3, 0), 4).sum() + inside * np.minimum(np.maximum(.2 - near[empty], 0), 4).sum()
        front = np.where(e < .2, z0 + (z1 - z0) * t + np.sqrt(np.maximum(r * r - np.maximum(e + r, 0) ** 2, 0)), -1e9).argmax(1)
        col = p[front, 8]
        total += .8 * ((near < .2) & lit & (col != ANY) & (col != kind)).sum()
        n += lit.sum()
    return total / n


def search(f, start, spread, seconds, seed=1):
    """CMA-ES, short version."""
    rng = np.random.default_rng(seed)
    m, spread = np.array(start, float), np.array(spread, float)
    n, lam = len(m), 8 + 2 * int(3 * math.log(len(m)))
    mu = lam // 2
    w = math.log(mu + .5) - np.log(np.arange(1, mu + 1)); w /= w.sum()
    me = 1 / (w ** 2).sum()
    cc, cs, c1 = 4 / (n + 4), (me + 2) / (n + me + 5), 2 / ((n + 1.3) ** 2 + me)
    cm, damp = min(1 - c1, 2 * (me - 2 + 1 / me) / ((n + 2) ** 2 + me)), 1 + (me + 2) / (n + me + 5)
    C, pc, ps, sigma, chi = np.eye(n), np.zeros(n), np.zeros(n), .5, math.sqrt(n) * (1 - 1 / (4 * n))
    x, best, end = np.zeros(n), (f(m), m.copy()), time.time() + seconds
    while time.time() < end and sigma > .004:
        val, B = np.linalg.eigh(C); D = np.sqrt(np.maximum(val, 1e-12))
        z = rng.normal(size=(lam, n)); y = z * D @ B.T
        q = [f(m + spread * (x + sigma * a)) for a in y]
        o = np.argsort(q)[:mu]
        if q[o[0]] < best[0]: best = q[o[0]], m + spread * (x + sigma * y[o[0]])
        step = w @ y[o]; x = x + sigma * step
        ps = (1 - cs) * ps + math.sqrt(cs * (2 - cs) * me) * (B @ ((B.T @ step) / D))
        sigma *= math.exp((np.linalg.norm(ps) / chi - 1) * cs / damp)
        pc = (1 - cc) * pc + math.sqrt(cc * (2 - cc) * me) * step
        C = (1 - c1 - cm) * C + c1 * np.outer(pc, pc) + cm * (y[o].T * w) @ y[o]
    return best


def bend(a, b, l1, l2, out):
    """The joint between a and b for two bones of these lengths; it points towards out."""
    a, b, out = np.asarray(a, float), np.asarray(b, float), np.asarray(out, float)
    v = b - a; far = np.linalg.norm(v); d = min(far, (l1 + l2) * .999); u = v / far
    k = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    side = out - u * (out @ u)
    return a + u * k + side / np.linalg.norm(side) * math.sqrt(max(l1 * l1 - k * k, 0))


def capsule(a, r0, b, r1, c): return (*a, r0, *b, r1, c)


class Sentinel:
    mobd, idle, walk, count = 0x42, 1792, 1920, 10
    corners = [(1, -1), (1, 1), (-1, 1), (-1, -1)]         # left front, left rear, right rear, right front
    # hip x, y, z; knee x, y, z; foot x, y; where the ground lies below the origin
    start, spread = [9, 6.5, 13, 16, 9.5, 14, 21, 13, 8], [2, 2, 3, 2, 2, 3, 2, 2, 4]

    @staticmethod
    def body(z, low):
        r = [capsule((0, 0, z + 1.5 + low), 8, (0, 0, z + 1.6 + low), 8, ANY)]
        for i in range(8):
            a = i * math.pi / 4 + .39
            r.append(capsule((8.5 * math.cos(a), 8.5 * math.sin(a), z + low), 2.4, (8.5 * math.cos(a + .785), 8.5 * math.sin(a + .785), z + low), 2.4, ANY))
        return r

    @staticmethod
    def leg(hip, knee, foot):
        e = knee + (foot - knee) * .3
        return [capsule(hip, 2.1, hip, 2.1, BLUE), capsule(hip, 1.5, knee, 1.5, GREY), capsule(knee, 2, knee, 2, BLUE), capsule(e, 1.6, foot, 1, GREY)]

    @classmethod
    def standing(s, q):
        hx, hy, hz, kx, ky, kz, fx, fy, g = q
        up = np.array((0, 0, -g / CE))
        r = s.body(hz, up[2])
        for a, b in s.corners: r += s.leg(np.array((a * hx, b * hy, hz)) + up, np.array((a * kx, b * ky, kz)) + up, np.array((a * fx, b * fy, .6)) + up)
        return r

    @classmethod
    def walking(s, body, q):
        """q: foot of each leg and how high the body is."""
        hx, hy, hz, kx, ky, kz, fx, fy, g = body
        l1, l2 = math.dist((hx, hy, hz), (kx, ky, kz)), math.dist((kx, ky, kz), (fx, fy, .6))
        up = np.array((0, 0, -g / CE)); r = s.body(hz + q[12], up[2]); joints = []
        for i, (a, b) in enumerate(s.corners):
            hip, foot = np.array((a * hx, b * hy, hz + q[12])), np.array(q[3 * i:3 * i + 3])
            out = np.array((a * 1., b * .5, 1.6))
            knee = bend(hip, foot, l1, l2, out)
            r += s.leg(hip + up, knee + up, foot + up); joints.append([hip.tolist(), knee.tolist(), foot.tolist()])
        return r, joints

    @classmethod
    def first(s, body): return [v for a, b in s.corners for v in (a * body[6], b * body[7], 1)] + [0]
    step = [3, 6, 3] * 4 + [1]

    @staticmethod
    def wrong(q):
        """Outside of what a leg can do: under the ground, on the wrong side."""
        w = max(0, abs(q[12]) - 2)
        for i, (a, b) in enumerate(Sentinel.corners):
            x, y, z = a * q[3 * i], b * q[3 * i + 1], q[3 * i + 2]
            w += max(0, .3 - z) + max(0, z - 9) + max(0, 13 - x) + max(0, x - 25) + max(0, 1 - y) + max(0, y - 21)
        return w


def along(p, angle, length):
    """From p in the plane of the walk; 0 is straight down, positive to the front."""
    return np.array((p[0], p[1] - math.sin(angle) * length, p[2] - math.cos(angle) * length))


class Mech:
    mobd, idle, walk, count = 0x28, 1432, 1560, 10
    # half distance of the hips, their height, thigh, shin, instep, toes, foot out to the side, ground below the origin; then the angles of both legs
    start = [7, 27, 12, 13, 9, 7, 9, 2] + [.7, -.8, .3, 1.5, .5, -.8, .3, 1.5]
    spread = [2, 4, 3, 3, 3, 2, 2, 3] + [.5, .5, .5, .3] * 2

    @staticmethod
    def height(f):
        """The bearing of the upper body goes up and down with the steps."""
        l, _ = level(); y = lambda t, k: struct.unpack_from("<ii", l.d, l.u(l.u(l.u(l.tab("MOBD")[0x28] + t + 48) + 4 + 4 * k) + 24) + 4)[1] / 256
        return -(y(1560, f) - y(1432, 0)) / CE

    @staticmethod
    def pose(body, q, up):
        hx, hz, l1, l2, l3, l4, fx, g = body
        o = np.array((0, 0, -g / CE)); r = [capsule(o + (-hx * .6, 0, hz + up), 3.5, o + (hx * .6, 0, hz + up), 3.5, ANY), capsule(o + (0, 0, hz + up + 1), 4, o + (0, 0, hz + up + 4), 4, ANY)]
        joints = []
        for a, (t, k, m, n) in ((1, q[:4]), (-1, q[4:8])):
            p = [np.array((a * hx, 0, hz + up))]
            for angle, length in ((t, l1), (k, l2), (m, l3), (n, l4)): p.append(along(p[-1], angle, length))
            for i, x in enumerate((0, .3, .7, 1, 1)): p[i][0] = a * (hx + (fx - hx) * x)
            joints.append([v.tolist() for v in p]); p = [v + o for v in p]
            r += [capsule(p[0], 2.6, p[1], 2, ANY), capsule(p[1], 1.6, p[2], 1.6, GREY), capsule(p[2], 1.6, p[3], 2, ANY), capsule(p[3], 3.2, p[3], 3.2, BLUE), capsule(p[3], 2.2, p[4], 2.2, GREY)]
        return r, joints

    @classmethod
    def standing(s, q): return s.pose(q[:8], q[8:], 0)[0]

    @classmethod
    def walking(s, body, q): return s.pose(body[:8], q, q[8])

    @classmethod
    def first(s, body): return body[8:] + [0]
    step = [.7, .7, .6, .5] * 2 + [1]

    @staticmethod
    def wrong(q):
        """The knee bends to the front, the joint above the foot to the rear."""
        w = max(0, abs(q[8]) - 4)
        for t, k, m, n in (q[:4], q[4:8]):
            w += 2 * (max(0, k - t + .2) + max(0, t - k - 2.4) + max(0, k - m + .1) + max(0, m - k - 2.2) + max(0, abs(n - 1.55) - .8) + max(0, abs(t) - 1.6) + max(0, abs(m) - 1.5))
        return w


class Gort:
    mobd, idle, walk, count = 0x1C, 2620, 2748, 11
    # hips, their height, thigh, shin, foot; shoulders, their height, upper arm, forearm with hand; top of the head; ground below the origin
    start, spread = [5, 39, 18, 19, 8, 14, 69, 15.5, 24, 85, 3], [1, 3, 3, 3, 2, 1, 3, .7, 1, 3, 2]

    @staticmethod
    def pose(body, q, bow=0):
        hx, hz, l1, l2, lf, sx, sz, a1, a2, top, g = body
        up = np.array((0, 0, -g / CE)); t = lambda z, y=0, x=0: up + (x, dy - math.sin(q[10]) * (z - hz) + y * math.cos(q[10]), hz + q[11] + math.cos(q[10]) * (z - hz) + y * math.sin(q[10])); dy = q[12]
        r = [capsule(t(hz + 3, 0, -2), 7, t(sz - 3, 0, -2), 7, GREY), capsule(t(hz + 3, 0, 2), 7, t(sz - 3, 0, 2), 7, GREY), capsule(t(top - 8), 4, t(top - 4), 4, GREY), capsule(t(sz, 0, -5), 5, t(sz, 0, 5), 5, GREY)]
        joints = []
        for i, a in enumerate((1, -1)):
            h, k, n = q[3 * i:3 * i + 3]
            p = [np.array((a * hx, dy, hz + q[11]))]
            p.append(along(p[0], h, l1)); p.append(along(p[1], h - k, l2)); toe = along(p[2], h - k + n + math.pi / 2, lf)
            m = p[1] + (p[2] - p[1]) * .3
            r += [capsule(p[0] + up, 4, p[1] + up, 3.6, GREY), capsule(p[1] + up, 3, m + up, 3, ANY), capsule(m + up, 4.4, p[2] + up, 4.6, BLUE), capsule(p[2] + up, 4.4, toe + up, 3.4, BLUE)]
            s, e = q[6 + 2 * i:8 + 2 * i]
            b = [t(sz, 0, a * sx) - up]; b.append(along(b[0], s, a1)); b.append(along(b[1], s + e, a2))
            w = b[1] + (b[2] - b[1]) * .5
            r += [capsule(b[0] + up, 4.8, b[0] + up, 4.8, BLUE), capsule(b[0] + up, 3.2, b[1] + up, 3.2, ANY), capsule(b[1] + up, 3, w + up, 2.8, ANY), capsule(w + up, 2.2, b[2] + up, 1.8, BLUE)]
            joints.append([v.tolist() for v in p + [toe] + b])
        return r, joints

    @classmethod
    def standing(s, q): return s.pose(q, [0] * 13)[0]

    @classmethod
    def walking(s, body, q): return s.pose(body, q)

    @staticmethod
    def first(body): return [0, .3, 0] * 2 + [0, .2] * 2 + [0, 0, 0]
    step = [.7, .5, .4] * 2 + [.8, .5] * 2 + [.15, 2, 2]

    @staticmethod
    def wrong(q, lean=.3):
        """Knees bend backward, elbows forward."""
        w = 3 * max(0, abs(q[10]) - lean)
        for i in (0, 1):
            h, k, n = q[3 * i:3 * i + 3]; s, e = q[6 + 2 * i:8 + 2 * i]
            w += 2 * (max(0, -k) + max(0, k - 2) + max(0, abs(n) - .7) + max(0, abs(h) - 1.7) + max(0, -e) + max(0, e - 1.8) + max(0, abs(s) - 2))
        return w


def attack(job):
    """GORT bends forward and stretches both arms to the rear; both sides alike. 2684, five times the same picture."""
    body, seed, seconds = job
    whole = lambda q: [*q[:3], *q[:3], *q[3:5], *q[3:5], *q[5:]]; seen = views(Gort.mobd, 2684, 0)
    c, q = search(lambda q: cost(Gort.walking(body, whole(q))[0], seen) + Gort.wrong(whole(q), 1.5), [.2, .3, 0, -1.5, .8, .9, 0, 0], [.4, .4, .3, .6, .6, .4, 3, 3], seconds, seed)
    return c, whole(q.tolist())


ROBOTS = dict(sentinel_droid=Sentinel, mech=Mech, gort=Gort)


def stand(name, seed, seconds):
    s = ROBOTS[name]; seen = views(s.mobd, s.idle, 0)
    bad = {Mech: lambda q: s.wrong([*q[8:], 0]), Gort: lambda q: 2 * (max(0, abs(q[7] - 15.5) - 1) + max(0, abs(q[8] - 24) - 1.5))}.get(s, lambda q: 0)     # elbow: grey mark in the picture
    c, q = search(lambda q: cost(s.standing(q), seen) + bad(q), s.start, s.spread, seconds, seed)
    return c, q.tolist()


def one(job):
    name, f, body, seconds, seed, start, near = job
    s = ROBOTS[name]; seen = views(s.mobd, s.walk, f)
    first, step = (s.first(body), s.step) if start is None else (start, np.array(s.step) * .5)
    calm = lambda q: 0 if near is None else .006 * (((np.asarray(q) - near) / s.step) ** 2).sum()        # a joint does not jump between its neighbours
    c, q = search(lambda q: cost(s.walking(body, q)[0], seen) + s.wrong(q) + calm(q), first, step, seconds, seed)
    return cost(s.walking(body, q)[0], seen) + s.wrong(q), q.tolist()


def even(name, poses):
    """Left and right do the same, half a walk apart: the mean of both takes out errors of the measurement."""
    n, half = len(poses), len(poses) // 2
    if name == "gort": return poses         # 11 frames, no half
    q, r = np.array(poses), np.zeros_like(poses)
    for f in range(n):
        o = q[(f + half) % n]
        if name == "mech": other = [*o[4:8], *o[:4], o[8]]
        else:
            swap = [o[3 * i:3 * i + 3] * (-1, 1, 1) for i in (3, 2, 1, 0)]
            other = [*np.concatenate(swap), o[12]]
        r[f] = (q[f] + other) / 2
    return r.tolist()


def show(name, body, poses):
    """The capsules beside the original, to look at."""
    s = ROBOTS[name]; rows = []
    l, pal = level()
    for f in range(-1, len(poses)):
        parts = np.array(s.standing(body) if f < 0 else s.walking(body, poses[f])[0]); row = []
        for d in (0, 8, 10, 12, 14, 15):
            x, y, kind = picture(s.mobd, s.idle if f < 0 else 2684, d, 0) if f < 0 or f >= s.count else picture(s.mobd, s.walk, d, min(f, frames(s.mobd, s.walk, d) - 1))
            t = np.full((110, 80, 3), 165, np.uint8); u = t.copy()
            ix, iy = np.floor(x).astype(int) + 40, np.floor(y).astype(int) + 70
            ok = (kind >= 0) & (ix >= 0) & (iy >= 0) & (ix < 80) & (iy < 110)
            t[iy[ok], ix[ok]] = np.array([(150, 140, 130), (50, 110, 220), (10, 16, 30)])[kind[ok]]
            a = math.pi - d * math.pi / 8; c, k = math.cos(a), math.sin(a)
            gy, gx = np.mgrid[:110, :80]; z = np.full((110, 80), -1e9)
            for p in parts:
                P = [(p[i] * c - p[i + 1] * k, p[i] * k + p[i + 1] * c, p[i + 2]) for i in (0, 4)]
                (a0, b0, h0), (a1, b1, h1) = [(X, -Y * SE - Z * CE, Z * SE - Y * CE) for X, Y, Z in P]
                px, py = gx - 39.5, gy - 69.5; e, g = a1 - a0, b1 - b0
                w = np.clip(((px - a0) * e + (py - b0) * g) / (e * e + g * g + 1e-6), 0, 1); r = p[3] + (p[7] - p[3]) * w
                m = np.hypot(px - a0 - w * e, py - b0 - w * g); q = h0 + (h1 - h0) * w + np.sqrt(np.maximum(r * r - m * m, 0)); on = (m < r) & (q > z)
                z[on] = q[on]; u[on] = [(150, 140, 130), (50, 110, 220), (90, 90, 100)][int(p[8])]
            row += [t, u]
        rows.append(np.concatenate(row, 1))
    a = np.concatenate(rows).repeat(2, 0).repeat(2, 1)
    K.png(os.path.join(K.R, "art/prototype/out", name + "_trace.png"), a.shape[1], a.shape[0], a.tobytes())


if __name__ == "__main__":
    name, seconds = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 40
    s = ROBOTS[name]
    with Pool(10) as pool:
        tries = pool.starmap(stand, [(name, k, min(seconds, 25)) for k in range(4)])
        c, body = min(tries)
        print("standing %.3f" % c, np.round(body, 1).tolist(), [round(float(t[0]), 3) for t in tries], flush=True)
        n = s.count
        r = pool.map(one, [(name, f, body, seconds / 2, k, None, None) for k in range(3) for f in range(n)], 1)
        r = [min(r[f::n]) for f in range(n)]
        print("alone ", [round(float(c), 2) for c, _ in r], flush=True)
        for turn in range(2):       # again, from its own pose and from the one between its neighbours
            mid = [(np.array(r[f - 1][1]) + r[(f + 1) % n][1]) / 2 for f in range(n)]
            again = pool.map(one, [(name, f, body, seconds / 3, 7 + turn, q, mid[f]) for f in range(n) for q in (r[f][1], mid[f])], 1)
            r = [min(again[2 * f:2 * f + 2]) for f in range(n)]
        bow = min(pool.map(attack, [(body, k, seconds) for k in range(4)])) if s is Gort else None
    print("frames", [round(float(c), 2) for c, _ in r])
    poses = even(name, [q for _, q in r])
    json.dump(dict(body=body, poses=poses) | (dict(attack=bow[1]) if bow else {}), open(K.R + f"art/design/{name}/walk.json", "w"))
    for f, q in enumerate(poses): print(f, np.round(q, 1).tolist())
    if bow: print("attack %.3f" % bow[0], np.round(bow[1], 2).tolist())
    show(name, body, poses + ([bow[1]] if bow else []))
