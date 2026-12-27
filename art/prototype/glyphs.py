"""Chinese texts of the game: joins the translations to bin/HD/briefings.txt and draws every character they use to
bin/HD/menu_glyphs.hds. src/HdSprites.cpp puts the lines together, see hd_write_line().

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B art/prototype/glyphs.py
"""
import os, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import menu as m

TEXTS = m.K.R + "art/design/briefing_text/"
SIZE, PAD, GROUP = 56, 8, 200       # 14 original pixels per character

videos = "".join("[video " + l[5:].strip() + "]\n" if l.startswith("#### ") else l
                 for l in open(TEXTS + "videos_zh.txt", encoding="utf-8"))
text = open(TEXTS + "missions_zh.txt", encoding="utf-8").read().rstrip() + "\n\n"
text += open(TEXTS + "words_zh.txt", encoding="utf-8").read().rstrip() + "\n\n" + videos
open(m.K.R + "bin/HD/briefings.txt", "w", encoding="utf-8", newline="\n").write(text)

used = sorted(set(text) | {chr(c) for c in range(33, 127)} - {" ", "\n"})
used = [c for c in used if c not in " \n"]
pack = m.Pack()
with tempfile.TemporaryDirectory() as d:
    subprocess.run(["swiftc", os.path.dirname(os.path.abspath(__file__)) + "/glyphs.swift", "-o", d + "/glyphs"], check=True)
    w, h = SIZE + 2 * PAD, SIZE + 2 * PAD
    for i in range(0, len(used), GROUP):
        part = used[i:i + GROUP]
        subprocess.run([d + "/glyphs", d + "/g.png", str(w), str(h), str(SIZE)] + part, check=True)
        sheet = m.read_image(d + "/g.png")[..., 0].reshape(len(part), h, w) / 255
        for c, alpha in zip(part, sheet):
            assert alpha.any(), "not in the font: " + c
            shadow = np.clip(m.blur(np.roll(alpha, (3, 2), (0, 1)).astype(np.float32), 1.5), 0, 1) * .8
            px = m.over(m.over(np.zeros((h, w, 4), np.float32), np.zeros(3), shadow), np.array(m.LIGHT), alpha)
            pack.put(m.text_key("@" + c), px, -PAD, -PAD)
pack.save(m.K.R + "bin/HD/menu_glyphs.hds")
