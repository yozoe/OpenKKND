"""Original art (nearest-neighbour) next to the HD render, same region and positions."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import kknd_assets as K, terrain as T
from scene_units import UNITS
rgb = T.original_rgb()[T.Y0:T.Y0 + T.H, T.X0:T.X0 + T.W].copy()
S = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
pal = np.array(K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)
base = S.tab("MOBD")[0x22]                       # MOBD_SURV_RIFLEMAN
OFF = dict(idle=1344, attack=1408, aim=1408, run=1472)
for kind, t, d, x, y in sorted(UNITS, key=lambda u: u[4]):
    f = S.u(S.u(base + OFF[kind] + 8 * d) + 4 + 4 * t)
    ox, oy = struct.unpack_from("<ii", S.d, f)
    w, h, px, _, _ = S.sprite(S.u(f + 12))
    a = np.frombuffer(px, np.uint8).reshape(h, w)
    q = rgb[y - oy:y - oy + h, x - ox:x - ox + w]
    q[:] = np.where(a[..., None] > 0, pal[a], q)
old = np.kron(rgb, np.ones((4, 4, 1), np.uint8)).astype(np.float32) / 255
im = bpy.data.images.load(os.path.join(OUT, "terrain_squad.png"))
w, h = im.size
new = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(new); new = new.reshape(h, w, 4)[::-1, :, :3]
assert new.shape == old.shape, (new.shape, old.shape)
def save(name, a):
    h, w = a.shape[:2]
    i = bpy.data.images.new(name, w, h)
    i.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], -1)[::-1].astype(np.float32).ravel())
    i.filepath_raw, i.file_format = os.path.join(OUT, name), "PNG"; i.save()
half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
bar = lambda h: np.ones((h, 12, 3), np.float32)
save("compare_full.png", np.concatenate([half(old), bar(720), half(new)], 1))
y, x, ch, cw = 560, 540, 760, 960
save("compare_closeup.png", np.concatenate([old[y:y + ch, x:x + cw], bar(ch), new[y:y + ch, x:x + cw]], 1))
