"""The pictures of the Kaos Mode maps in the menu where one is chosen, see hd_show_map_preview() in src/HdSprites.cpp.
Rerun after more maps are finished: maps without an HD version show their original art.

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B art/prototype/map_previews.py [preview.png]
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import menu as m
from gallery import frame_of
from repaint_map import Map, blur, encode_blocks

S = m.S
X, Y, W, H = 232, 318, 160, 156     # between the buttons and beside the list, original pixels
BORDER = 3


def page(name):
    a = np.empty((H * S, W * S, 3), np.float32)
    a[:] = 26, 22, 19
    finished = m.K.R + f"art/design/maps/{name}/map.jpg"
    hd = os.path.exists(finished) and os.path.exists(m.K.R + f"bin/HD/{name}.hdm")
    picture = m.read_image(finished)[..., :3] if hd else Map(name).rgb
    h, w = picture.shape[:2]
    scale = min((H - 2 * BORDER) * S / h, (W - 2 * BORDER) * S / w)
    if scale < 1: picture = blur(picture, .4 / scale)
    h, w = round(h * scale), round(w * scale)
    y, x = (H * S - h) // 2, (W * S - w) // 2
    a[y:y + h, x:x + w] = np.clip(m.resize(picture, h, w), 0, 255)
    return frame_of(a), hd


if __name__ == "__main__":
    names = [f"mlti_{n:02}" for n in range(1, 19)       # as in the list; those after 15 are made by make_map.py
             if os.path.exists(m.K.R + f"bin/LEVELS/640/MLTI_{n:02}.LVL")]
    pages = [page(n) for n in names]
    path = m.K.R + "bin/HD/map_previews.hdg"
    with open(path, "wb") as f:
        # the format of the gallery, without places of titles
        f.write(b"KHDG" + struct.pack("<7I", 2, S, len(pages), X, Y, W, H) + bytes(8 * len(pages)))
        for a, _ in pages: f.write(encode_blocks(a).tobytes())
    if len(sys.argv) > 1:
        m.write_image(sys.argv[1], np.concatenate([np.concatenate([a for a, _ in pages[r:r + 5]], 1) for r in range(0, len(pages) // 5 * 5, 5)])[::2, ::2])
    print(path, os.path.getsize(path) // 1024, "KB, HD:", *[n for n, (_, hd) in zip(names, pages) if hd])
