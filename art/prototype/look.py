"""Every building, ruin, wreck and bridge of a finished landmark map enlarged, to check style and joints before the map is shown to anybody.

    python art/prototype/look.py mlti_19 [folder] [draft]      writes <map>-look-1.png, -2.png ... (12 on each); draft: of draft_map.py

What to look for: "Checking a map enlarged" in art/README.md.
"""
import json, os, sys
import numpy as np
import repaint_map as R
import landmark_map as L

name = sys.argv[1]
folder = sys.argv[2] if len(sys.argv) > 2 else L.U.OUT
picture = np.load(L.PLANS + "draft.npy") if sys.argv[3:] == ["draft"] else R.read_image(R.Map(name).dir + "/map.jpg")[..., :3]
k = picture.shape[0] / 50
things = json.load(open(L.U.OUT + name + "_things.json")) + [[x, y + .8, wide, wide * .5] for _, x, y, wide, *_ in L.MAPS[name].get("bridges", ())]
W, H, N = 640, 520, 12
for first in range(0, len(things), N):
    sheet = np.zeros((H * 3, W * 4, 3), np.float32)
    for i, (x, y, wide, tall) in enumerate(things[first:first + N]):
        w = max(wide + 1.6, (tall + 1.8) * W / H, 3)
        h = w * H / W
        a, b = min(max(x - w / 2, 0), 50 - w), min(max(y + .8 - h, 0), 50 - h)
        part = picture[int(b * k):int((b + h) * k), int(a * k):int((a + w) * k)].astype(np.float32)
        sheet[i // 4 * H:i // 4 * H + H - 4, i % 4 * W:i % 4 * W + W - 4] = R.resize(part, H - 4, W - 4)
        print("%d/%d: %.1f, %.1f" % (first // N + 1, i + 1, x, y))
    R.write_image("%s/%s-look-%d.png" % (folder, name, first // N + 1), sheet)
