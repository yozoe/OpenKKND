"""The whole map as landmark_map.py would build it, without writing anything into the game, and the draft shown to the user.

    python art/design/maps/landmarks/mock.py tokyo      first: the ruins
    python art/prototype/draft_map.py mlti_21           out/landmarks/draft.npy and art/design/maps/landmarks/tokyo-troops.jpg
    python art/prototype/look.py mlti_21 <folder> draft every place of it enlarged

The draft has the starting bases of all six sides, oil and bunkers at their real places. Rename older drafts to -v1 first.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import landmark_map as L
import repaint_map as R

name = sys.argv[1]
PLAN, T = L.MAPS[name]["plan"], L.PLANS


class Done(Exception): pass


def stop(base, levels, cells, moved, path):
    f = sys._getframe(1).f_locals
    c = f["canvas"]
    np.save(T + "draft.npy", sum(c[a::4, b::4] // 4 for a in (0, 2) for b in (0, 2)))
    kinds = {q[3]: q[0] for q in base.places()}
    at = lambda k: [(float(x) / L.C, float(y) / L.C) for q, x, y in moved if kinds[q] == k]
    start, oil, bunker = at(L.M.START), at(L.M.OIL), at(L.M.BUNKER)
    L.report(f["solid"], start, oil, bunker, L.rules())
    json.dump(dict(start=start, oil=oil, bunker=bunker), open(T + "draft.json", "w"))
    raise Done


L.M.write_level = stop
try: L.main(name)
except Done: pass

D, P = json.load(open(T + "draft.json")), json.load(open(T + PLAN + ".json"))
start, oil = D["start"], D["oil"]
away = lambda q, s: np.hypot(q[0] - s[0], q[1] - s[1])
rigs = []
for b in start:
    for q in sorted(oil, key=lambda q: away(q, b)):
        if q not in rigs: rigs.append(q)
        if sum(min(start, key=lambda s: away(u, s)) == b for u in rigs) >= 2: break
rest = [q for q in oil if q not in rigs]
near = lambda q, side: min(away(q, s) for s, v in zip(start, (0, 1, 0, 1, 1, 0)) if v == side)
contested = [q for q in rest if abs(near(q, 0) - near(q, 1)) < 7 and min(near(q, 0), near(q, 1)) > 9]
solid, things = np.load(T + PLAN + "_free.npz")["solid"], json.load(open(L.U.OUT + name + "_things.json"))
P.update(base=start, rigs=rigs, contested=contested, own=[q for q in rest if q not in contested], bunkers=D["bunker"], house=[], tower=[], rubble=[], hero=None,
         mark=[["", q[0], q[1] - 1, q[2] - .8, 2] for q in things], kind=[["x" if s else "" for s in q] for q in solid.tolist()])
json.dump(P, open(T + "draftmap.json", "w"))
R.write_image(T + "draftmap_final.png", R.resize(np.load(T + "draft.npy").astype(np.float32), 2400, 2400))
path = HERE + "/../design/maps/landmarks/troops.py"
code = open(path).read().replace("CLOSE=dict(", "def draftmap(): pass\nCLOSE=dict(draftmap=(9,41,14,41),").replace("D+MAP+'-troops", "D+'%s-troops" % PLAN)
sys.argv = ["troops.py", "draftmap"]
exec(compile(code, path, "exec"), {"__name__": "troops", "__file__": path})
print("draft done")
