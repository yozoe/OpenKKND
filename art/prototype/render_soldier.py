"""Sprite sheet: idle x8, aim x8, run east, run south-east."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from soldier import soldier
CELL, ROWS = 34, 4
sc = reset()
for c in range(8):
    # columns go N, NE, E, SE, S, SW, W, NW like the original tables
    hd = math.pi - c * math.pi / 4
    soldier("idle", 0, hd, ground((c + .5) * CELL, 28))
    soldier("aim", 0, hd, ground((c + .5) * CELL, CELL + 26))
    if c < 6:
        soldier("run", c / 6, math.pi / 2, ground((c + .5) * CELL, 2 * CELL + 27))
        soldier("run", c / 6, math.pi / 4, ground((c + .5) * CELL, 3 * CELL + 27))
g = mesh_object("g", [(-20, -60, 0), (60, -60, 0), (60, 40, 0), (-20, 40, 0)], [(0, 1, 2, 3)])
g.is_shadow_catcher = True
camera(sc, CELL * 8, CELL * ROWS, 6 if "final" in sys.argv else 4)
render(sc, "rifleman_sheet.png", 24, transparent=True)
# flat preview
im = bpy.data.images.load(os.path.join(OUT, "rifleman_sheet.png"))
w, h = im.size
a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
a[:, :3] = a[:, :3] * a[:, 3:] + np.array([.377, .408, .377]) * (1 - a[:, 3:]); a[:, 3] = 1
im.pixels.foreach_set(a.ravel()); im.filepath_raw = os.path.join(OUT, "rifleman_preview.png"); im.save()
