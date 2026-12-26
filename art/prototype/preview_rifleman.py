"""Quick look at the drawn rifleman: `-- close` for three large views, `-- game` for the size used in the game."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from rifleman import soldier
sc = reset()
C, close = 50, "close" in sys.argv
for k, (kind, t, h) in enumerate((("idle", 0, 0), ("aim", 0, 45), ("run", 0, 90), ("run", .33, 45),
                                  ("idle", 0, 180), ("aim", 0, -90), ("aim", 0, 180), ("run", .66, -45))):
    if close:
        if k in (1, 2, 5):
            soldier(kind, t, math.radians(h), ground({1: 24, 2: 66, 5: 122}[k], 43))
        continue
    soldier(kind, t, math.radians(h), ground((k % 4 + .42) * C, (k // 4 + .72) * C))
mesh_object("g", [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)],
            material("floor", (.115, .12, .075), .95, var=.15))
game = "game" in sys.argv
if close:
    camera(sc, 144, 56, 13)
else:
    camera(sc, 4 * C, 2 * C, 4 if game else 9)
render(sc, "rifleman_v3_close.png" if close else "rifleman_v3_game.png" if game else "rifleman_v3.png", 16 if close else 24)
