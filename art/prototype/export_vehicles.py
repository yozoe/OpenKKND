"""Renders the pickup, its machine gun and the dirt bike and packs them into bin/HD/.

Run: Blender -b -P art/prototype/export_vehicles.py -- pickup   (then turret, dirtbike, pack)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from hdpack import Pack, load
import vehicles as M

STEP, SCALE, DIRS = sys.argv[-1], 4, 16
# cell size, anchor in the cell, one builder per row
SHEETS = dict(
    pickup=((84, 72), (34, 38), [lambda: M.pickup(0), lambda: M.pickup(1)]),
    turret=((44, 48), (22, 32), [M.turret]),
    dirtbike=((72, 64), (30, 40), [lambda k=k: M.dirtbike(k) for k in ("ride", "aim", "fire")]))
GROUND = dict(pickup=0, turret=0, dirtbike=6)          # the bike's origin is above the ground
sheet = lambda name: os.path.join(OUT, name + "_sheet.png")

if STEP in SHEETS:
    # one column per direction: N, then clockwise
    (CW, CH), (AX, AY), rows = SHEETS[STEP]
    sc = reset()
    for r, build in enumerate(rows):
        M.place(build, [(math.pi - d * math.pi / 8, ground(d * CW + AX, r * CH + AY + GROUND[STEP])) for d in range(DIRS)])
    W, H = DIRS * CW * PX, len(rows) * CH * PX / SE
    if STEP != "turret":                               # the gun is drawn over the truck, without a shadow
        mesh_object("g", [(-20, -H - 20, 0), (W + 20, -H - 20, 0), (W + 20, 20, 0), (-20, 20, 0)],
                    [(0, 1, 2, 3)]).is_shadow_catcher = True
    camera(sc, DIRS * CW, len(rows) * CH, SCALE)
    render(sc, os.path.basename(sheet(STEP)), 24, transparent=True)
    sys.exit()

look = dict(vivid=1.15, contrast=1.15)
img = {n: load(sheet(n), blue=1.0, **look) for n in SHEETS}
BIKE, PICKUP, MONSTER_TRUCK = 0x07, 0x36, 0x2F
p, q = Pack(), Pack()
def add(pack, name, mobd, table, f, row):
    for d in range(DIRS):
        pack.add(name, mobd, table + 4 * d, d, f, img[name], d, row, *SHEETS[name][:2])
add(p, "pickup", PICKUP, 1024, 0, 0)
add(p, "pickup", PICKUP, 1024, 1, 1)
add(p, "pickup", PICKUP, 896, 0, 0)                    # idle: mostly the same pictures
add(p, "turret", MONSTER_TRUCK, 704, 0, 0)             # the pickup borrows this gun
p.save("pickup", also=[(PICKUP, 768)])
add(q, "dirtbike", BIKE, 1024, 0, 0)
add(q, "dirtbike", BIKE, 960, 0, 1)
add(q, "dirtbike", BIKE, 960, 1, 2)
add(q, "dirtbike", BIKE, 896, 0, 1)                    # idle: the one facing south is flagged as mirrored
q.save("dirtbike")
