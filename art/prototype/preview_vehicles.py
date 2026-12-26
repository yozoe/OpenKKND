"""Quick look at the vehicles: `-- pickup` or `-- dirtbike`."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import vehicles as M
what = sys.argv[-1]
sc = reset()
C = 64 if what == "pickup" else 46
dirs = (0, 45, 90, 135, 180, -90)
at = lambda k: ground((k % 3 + .42) * C, (k // 3 + .62) * C)
if what == "pickup":
    M.place(M.pickup, [(math.radians(a), at(k)) for k, a in enumerate(dirs)])
    def gun(a, p):
        h = math.radians(a)
        q = p + Matrix.Rotation(h, 3, "Z") @ Vector((0, 1.2, 0.93))
        return h + (0.6 if a == 90 else 0), q
    M.place(M.turret, [gun(a, at(k)) for k, a in enumerate(dirs)])
else:
    for n, kind in enumerate(("ride", "aim")):
        M.place(lambda: M.dirtbike(kind), [(math.radians(a), at(k)) for k, a in enumerate(dirs) if k // 3 == n])
mesh_object("g", [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)],
            material("floor", (.20, .125, .06), .95, var=.15))
camera(sc, 3 * C, 2 * C, 1500 / (3 * C))
render(sc, "%s_preview.png" % what, 16)
