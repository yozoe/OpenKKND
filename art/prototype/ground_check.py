"""Shows sprites of packs at game size on pieces of real maps, to see whether a unit stands out from the ground.

Run: <python with numpy> art/prototype/ground_check.py out.png pack.hds:0,4,8 [older.hds:0,4,8 ...]
Every pack is one row of figures; `20+3` draws sprite 3 centred on sprite 20 (a turret on its hull, only roughly placed).
Needs Google Chrome for reading the maps. Maps are painted at 2 pixels per original pixel, sprites at 4.
"""
import base64, os, struct, subprocess, sys, tempfile, zlib
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/"
GROUNDS = [("sand", "mute_12", 700, 1560), ("red earth", "mute_17", 2900, 3000), ("grass", "surv_25", 1800, 1100),
           ("mud", "surv_20", 1900, 1500), ("paving", "mlti_18", 2700, 2900)]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def sprite(d, n):
    w, h, at = struct.unpack_from("<2iI", d, 20 + 36 * n + 24)
    p = np.frombuffer(d, np.uint8, w * h * 4, at).reshape(h, w, 4).astype(np.float32)
    rgb = np.clip(p[..., 2::-1] * 255 / np.maximum(p[..., 3:], 1), 0, 255)
    a = np.concatenate([rgb, p[..., 3:]], -1).astype(np.uint8)
    chunk = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    raw = b"".join(b"\0" + row.tobytes() for row in a)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    return f'<img style="width:{w / 2}px;margin:{-h / 4}px 0 0 {-w / 4}px" src="data:image/png;base64,{base64.b64encode(data).decode()}">'


rows = []
for arg in sys.argv[2:]:
    path, numbers = arg.rsplit(":", 1)
    d = open(path, "rb").read()
    rows.append(["".join(sprite(d, int(k)) for k in n.split("+")) for n in numbers.split(",")])
W, H = 330, 150 * len(rows)
html = "<style>body{margin:0;display:flex;gap:4px;background:#000}div{position:relative;overflow:hidden}img{position:absolute;left:0;top:0}i{position:absolute}b{font:12px Arial;background:#fff}</style>"
for name, level, x, y in GROUNDS:
    html += f'<div style="width:{W}px;height:{H}px;background:url(file://{R}art/design/maps/{level}/map.jpg) {-x}px {-y}px"><b>{name}</b>'
    for r, row in enumerate(rows):
        for c, s in enumerate(row):
            html += f'<i style="left:{(c + .5) * W / len(row):.0f}px;top:{r * 150 + 80}px">{s}</i>'
    html += "</div>"
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    open(t + "/p.html", "w").write(html)
    subprocess.run([CHROME, "--headless=new", "--user-data-dir=" + t + "/c", "--screenshot=" + os.path.abspath(sys.argv[1]),
                    f"--window-size={(W + 4) * len(GROUNDS)},{H}", "file://" + t + "/p.html"], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL, timeout=60)
