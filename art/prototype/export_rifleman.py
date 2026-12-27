"""Renders every rifleman frame the game uses and packs them into bin/HD/rifleman.hds.

Run: Blender -b -P art/prototype/export_rifleman.py -- idle   (then aim, run, pack)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from rifleman import soldier
from hdpack import Pack, load

SCALE, CW, CH, AX, AY, COLS = 4, 72, 64, 24, 38, 8
MOBD = 0x22
KICK = (0.0, 1.0, 0.55, 0.2)
STEP = sys.argv[-1]

# animation -> (offset of its frame table, pose parameter of each frame)
ANIMS = dict(idle=(1344, [0.0]), aim=(1408, KICK), run=(1472, [f / 6 for f in range(6)]))
sheet = lambda kind: os.path.join(OUT, "rifleman_%s.png" % kind)

if STEP in ANIMS:
    # one column per direction (N, NE, E, SE, S, SW, W, NW), one row per frame
    sc, times = reset(), ANIMS[STEP][1]
    short_shadows()
    for f, t in enumerate(times):
        for d in range(8):
            soldier(STEP, t, math.pi - d * math.pi / 4, ground(d * CW + AX, f * CH + AY))
    W, H = COLS * CW * PX, len(times) * CH * PX / SE
    mesh_object("g", [(-20, -H - 20, 0), (W + 20, -H - 20, 0), (W + 20, 20, 0), (-20, 20, 0)],
                [(0, 1, 2, 3)]).is_shadow_catcher = True
    camera(sc, COLS * CW, len(times) * CH, SCALE)
    render(sc, os.path.basename(sheet(STEP)), 32, transparent=True)
    sys.exit()

pack = Pack()
sheets = {kind: load(sheet(kind)) for kind in ANIMS}
# the original has one idle picture for NE, E, SE and one for SW, W, NW: use the middle direction
for kind, (off, times) in ANIMS.items():
    for d in (2, 6, 0, 1, 3, 4, 5, 7):
        for f in range(len(times)):
            pack.add(kind, MOBD, off + 8 * d, d, f, sheets[kind], d, f, (CW, CH), (AX, AY))
pack.save("rifleman")
