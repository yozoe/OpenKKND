"""Usage: blender -b --python render_terrain.py -- [scale] [samples] [squad]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import terrain
from scene_units import UNITS
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
scale, samples, squad = float(a[0]) if a else 4, int(a[1]) if len(a) > 1 else 64, "squad" in a
sc = reset()
F = terrain.build()
if squad:
    from soldier import soldier
    for kind, t, dirn, x, y in UNITS:
        z = float(terrain.sample(F, "z", np.array([x]), np.array([y]))[0])
        soldier(kind, t / 6, math.pi - dirn * math.pi / 4, ground(x, y, z))
camera(sc, terrain.W, terrain.H, scale)
render(sc, "terrain_squad.png" if squad else "terrain.png", samples)
