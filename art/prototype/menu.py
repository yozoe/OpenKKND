"""Packs the main menu and the screens behind it: bin/HD/menu*.hdm (backgrounds) and bin/HD/menu.hds (buttons
and texts). macOS, needs numpy.

    python menu.py [folder for previews of the backgrounds]

The game draws every button as a plate with a label on top, each with its own pictures for the states. When the
mouse is over a button only the label changes, so that label brings its own highlighted plate.
"""
import os, struct, subprocess, sys, tempfile
from types import SimpleNamespace
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kknd_assets as K
from repaint_map import S, T, blur, pack, read_image, resize, write_image

ART = K.R + "art/design/main_menu/final/"
W, H = 640 * S, 480 * S
# frame table of the label, button number from the top, label
BUTTONS = [(464, 0, "新游戏"), (448, 1, "读取存档"), (416, 2, "选择任务"), (432, 3, "画廊"),
           (388, 4, "新增任务"), (372, 5, "混战模式"), (404, 6, "退出游戏")]
MOBD = 79                       # the menu's sprites
X, Y, STEP = 217, 240, 30       # where the game puts them, see MainMenu.cpp
PLATE_W, PLATE_H, FONT = 824, 106, 66
CENTER = (1291, 1033)           # middle of the first button, in HD pixels

LIGHT, DARK = (250, 232, 190), (214, 184, 130)      # upper and lower edge of the letters
WHITE, YELLOW = (255, 255, 255), (255, 236, 190)    # the same while highlighted
GREY, GREY_DARK = (120, 104, 84), (96, 80, 62)      # and disabled

# The other screens: map in SUPER.LVL, title and captions as (text, middle x, middle y, size) in original pixels.
SCREENS = {
    "multiplayer": (1, [("画廊", 328, 42, 34)]),
    "new_game": (2, [("新游戏", 345, 38, 34), ("幸存者", 148, 327, 20), ("进化者", 390, 327, 20)]),
    "load_missions": (11, [("选择任务", 331, 37, 32)]),
    "new_missions": (14, [("新增任务", 331, 37, 32)]),
    "kaos_mode": (15, [("混战模式", 319, 30, 32), ("名字", 116, 98, 16)]),
}
CONTROLS = 45                   # the sprites with their buttons
BUTTON_H, FACE = 112, 31        # height in HD pixels, middle below the button's position in original pixels
# frame table of the label, plate (0 wide, 2 small), label
LABELS = [(1968, 0, "确定"), (2044, 0, "取消"), (1792, 0, "上一张"), (1904, 0, "下一张"), (1888, 0, "返回"),
          (1920, 0, "新建游戏"), (1936, 0, "编辑游戏"), (1952, 0, "删除游戏"), (1856, 0, "拨号"), (1840, 0, "等待"),
          (1980, 0, "新建"), (1872, 0, "开始"), (2080, 0, "连接"), (2128, 0, "幸存者"), (2020, 0, "进化者"),
          (1776, 0, "添加"), (1808, 0, "保存"), (2056, 2, "颜色"), (2032, 2, "阵营"), (2156, 0, "选择地图"),
          (2140, 0, "初始资源"), (2112, 2, "科技上限"), (2096, 2, "掩体"), (1824, 0, "加入"), (2068, 0, "删除"),
          (1996, 0, "读取"), (2008, 0, "波特率"), (1668, 2, "盟友"), (1656, 2, "敌人"), (1680, 0, "难度")]
NO_DISABLED = {1968, 2044, 2128, 2020, 2056, 2032, 2068, 1996, 2008, 1668, 1656, 1680}

MISSIONS = 46                   # every name has 12 bytes: flags, frame, end
MISSION_NAMES = {n * 12: name for n, name in enumerate((
    "新一代 建立前哨 抵御突袭队 营救侦察兵 收费关卡 铲除村庄 保护车队 重返海滩 营救指挥官 占领军 不自由毋宁死 "
    "外科手术式打击 守住大桥 溃退 兵临城下 "
    "鼻涕虫归来 击退他们 滚滚原油 突袭要塞 伏击 围攻 释放囚犯 摧毁车队 领土争夺战 近距离接触 世界末日 大举进攻 "
    "群岛之战 最后的突击 反击 - "
    "碾压 反击 求救信号 涓滴补给 求救 猎虫行动 渗透者 越狱 车队出发 双人搭档 "
    "新鲜血肉 变形虫 严峻考验 坚守奋战 预言 叛徒 追击 蜂群意识 狂轰滥炸 上帝之手").split()) if name != "-"}

# Values the game writes letter by letter; hd_text_image() in src/HdSprites.cpp looks for the original text
# without spaces and the line end.
VALUES = {"Blue": "蓝色", "Red": "红色", "Orange": "橙色", "Yellow": "黄色", "Green": "绿色", "Aqua": "青色",
          "Purple": "紫色", "HotPink": "亮粉", "DkBlue": "深蓝", "Pink": "粉色", "Brown": "棕色", "White": "白色",
          "Black": "黑色", "Gold": "金色", "Bronze": "古铜", "ON": "开", "OFF": "关", "SURV": "幸存者",
          "EVOL": "进化者", "EASY": "简单", "NORMAL": "普通", "HARD": "困难",
          "Urbane Assault": "都市突击", "War is Heck": "战争即地狱", "Highland Jig": "高地舞曲",
          "Bridge Too Far": "遥远的桥", "Napalm Death": "凝固汽油弹", "No Future": "没有未来",
          "Seas of Blood": "血海", "Crabs of Fury": "狂怒之蟹", "Scorched Earth": "焦土", "Desert Storm": "沙漠风暴",
          "Ground Zero": "归零地", "No Mans Land": "无人区", "City State": "城邦", "Hardware War": "硬件战争",
          "Black Ice": "黑冰", "Oil Basin": "中央油田", "Hunter Valley": "猎人谷", "Fallen Capital": "北京中轴线",
          "Taedong River": "平壤大同江", "Dubai Coast": "迪拜海岸", "Tokyo Bay": "东京湾",
          "Banks of the Seine": "塞纳河畔"}
VALUE_W, TEXT = 32, 56          # length of the key, size of values and mission names in HD pixels

LIST_W, LIST_ROW, LIST_MARGIN, LIST_ROWS = 176, 16, 4, 8   # choose_from_menu_list() in MainMenu.cpp

LETTERS = 80                    # the italic letters, frame of a character at 4 * (code + 1)
BARS = (1032, 1048, 1064)       # behind the selected line, in the same MOBD

# The load dialog on top of the main menu: frame table, place and size of the plate, label. Its plates are also used
# in the levels, so here every label brings its plate and the background around it.
DIALOG = (216, 270)
DIALOG_PANEL = 1392
DIALOG_BUTTONS = [(1740, 10, 105, 19, 52, "▲"), (1728, 10, 139, 19, 52, "▼"),
                  (1764, 100, 105, 21, 76, "读取"), (1752, 100, 139, 21, 76, "取消")]


def background():
    """The frame has to move down to the original buttons: the logo above it is stretched by 6 percent."""
    a = read_image(ART + "background/background.png")
    scale, cut, down = W / a.shape[1], 485, 52
    top = round(cut * scale) + down
    rest = resize(a[cut:], round((a.shape[0] - cut) * scale), W)
    return np.clip(np.concatenate([resize(a[:cut], top, W), rest])[:H], 0, 255)


def screen(name, texts):
    a = np.clip(resize(read_image(ART + name + "/background/background.png"), H, W), 0, 255)
    if name == "multiplayer":       # the gallery: the holder of the cancel button also for its other two buttons
        corners = [(1712, 1548), (2352, 1548), (2414, 1588), (2322, 1812), (2280, 1830), (1642, 1830), (1594, 1788), (1690, 1562)]
        yy, xx = np.mgrid[1540:1840, 1590:2420]
        inside = np.ones(yy.shape, np.float32)
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
            inside *= np.clip(((x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0)) / np.hypot(x1 - x0, y1 - y0) / 3 + .5, 0, 1)
        holder, inside = a[1540:1840, 1590:2420].copy(), inside[..., None]
        for left in 1590 - 724, 1590 - 2 * 724:
            part = a[1540:1840, left:left + 830]
            part[:] = holder * inside + part * (1 - inside)
    for text, x, y, size in texts:
        h, w = size * 3 // 2 * S, size * (len(text) + 1) * 5 // 4 * S
        part = a[y * S - h // 2:, x * S - w // 2:][:h, :w]
        t = labels([text], w, h, size * S)[0][-part.shape[0]:]
        px = engraved(np.zeros(part.shape[:2] + (4,), np.float32), t, LIGHT, (176, 140, 92) if size > 24 else DARK, size / 16)
        part[:] = px[..., :3] + part * (1 - px[..., 3:] / 255)
    return a


def pack_background(hd, index, name):
    level = K.L(K.R + "bin/LEVELS/640/SUPER.LVL")
    layer = K.mapitem(level, index)[0][0]
    nx, ny = level.u(layer + 12), level.u(layer + 16)
    tiles, hash = [level.u(layer + 20 + 4 * k) for k in range(nx * ny)], 0x811C9DC5
    for t in tiles[::7]:        # as map_fingerprint() in src/HdSprites.cpp
        for i in range(5, T * T, 331): hash = ((hash ^ (level.d[t + 4 + i] if t else 0)) * 0x01000193) & 0xffffffff
    margin = (hd.shape[1] // (T * S) - nx) // 2     # what wide displays show beside the original
    nx += 2 * margin
    m = SimpleNamespace(w=nx * T, h=ny * T, nx=nx, ny=ny, prints=(hash, 0), tiles=(None, [0] * (nx * ny)),
                        cover=np.zeros((ny * T, nx * T), bool))
    pack(m, hd, K.R + f"bin/HD/{name}.hdm", margin)


def plates(path, h, w=None):
    """The normal and the highlighted plate: colour and alpha."""
    a = read_image(ART + path)
    result = []
    for half in (a[:a.shape[0] // 2], a[a.shape[0] // 2:]):
        green = half[..., 1] - np.maximum(half[..., 0], half[..., 2])
        alpha = np.clip(1 - (green - 20) / 150, 0, 1)
        ys, xs = np.nonzero(alpha > .5)
        box = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        rgb = half[box].copy()
        rgb[..., 1] = np.minimum(rgb[..., 1], np.maximum(rgb[..., 0], rgb[..., 2]))    # no green rim
        al = alpha[box][..., None]
        width = w or round(rgb.shape[1] * h / rgb.shape[0])
        px = np.clip(resize(np.concatenate([rgb * al, al * 255], 2), h, width), 0, 255)
        result.append((px[..., :3] / np.maximum(px[..., 3:], 1) * 255, px[..., 3] / 255))
    return result


def fit(plate, w):
    """A slanted plate with another width: a slanted strip in the middle is left out or the whole is stretched."""
    px = np.dstack([plate[0] * plate[1][..., None], plate[1] * 255])
    h, old = px.shape[:2]
    if w >= old: px = resize(px, h, w)
    else:
        join = w / 2 + .5 * (h / 2 - np.arange(h))[:, None]
        t = np.clip((np.arange(w)[None] - join) / 24 + .5, 0, 1)[..., None]
        px = px[:, :w] * (1 - t) + px[:, old - w:] * t
    return np.clip(px, 0, 255)


def labels(texts, w, h, size, align="center"):
    if not hasattr(labels, "dir"):
        labels.dir = tempfile.TemporaryDirectory()
        source = os.path.dirname(os.path.abspath(__file__)) + "/menu_labels.swift"
        subprocess.run(["swiftc", source, "-o", labels.dir.name + "/labels"], check=True)
    d = labels.dir.name
    subprocess.run([d + "/labels", d + "/l.png", str(w), str(h), str(size), align] + texts, check=True)
    return read_image(d + "/l.png")[..., 0].reshape(len(texts), h, w) / 255


def over(below, colour, alpha):
    """Premultiplied RGBA."""
    a = alpha[..., None]
    return np.concatenate([np.broadcast_to(colour, alpha.shape + (3,)) * a, a * 255], 2) + below * (1 - a)


def engraved(below, text, light, dark, depth=1):
    """A label with a shadow and a slightly darker lower edge."""
    shadow = np.clip(blur(np.roll(text, (round(4 * depth), round(3 * depth)), (0, 1)).astype(np.float32), 2 * depth) * 1.2, 0, 1) * .8
    rows = np.nonzero(text.any(1))[0]
    t = np.clip((np.arange(len(text)) - rows[0]) / (rows[-1] - rows[0] + 1) * 2 - 1, -1, 1)[:, None, None]
    colour = np.array(light) + (np.array(dark, np.float32) - light) * np.clip(t * .5 + .5, 0, 1)
    return over(over(below, np.zeros(3), shadow), np.broadcast_to(colour, text.shape + (3,)), text)


class Pack:
    def __init__(s):
        s.level = K.L(K.R + "bin/LEVELS/640/SUPSPR.LVL")
        s.sprites = {}
        s.shared = set()        # also used in the levels, on purpose

    def add(s, frame, px, x, y):
        """Replaces a frame by a picture at x, y in HD pixels from where the game puts the sprite."""
        L = s.level
        ox, oy = struct.unpack_from("<ii", L.d, frame)
        image = L.u(frame + 12)
        w, h, v = K.raw_hash(L, image)
        s.put((v, w, h, L.u(image + 4) & 1), px, x + ox * S, y + oy * S)

    def put(s, key, px, x, y):
        assert key not in s.sprites, key
        px = np.clip(px + .5, 0, 255).astype(np.uint8)
        ys, xs = np.nonzero(px[..., 3])
        x0, x1, y0, y1 = (xs.min(), xs.max() + 1, ys.min(), ys.max() + 1) if len(xs) else (0, 1, 0, 1)
        px = px[y0:y1, x0:x1]
        s.sprites[key] = (int(x0) + x, int(y0) + y, px.shape[1], px.shape[0],
                          px[..., [2, 1, 0, 3]].tobytes() + bytes(px.shape[0] * px.shape[1]))

    def save(s, path):
        other = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
        for o, k in other.h.items():
            if k == b"TRPS":
                w, h, v = K.raw_hash(other, o)
                assert not any(key[:3] == (v, w, h) and key not in s.shared for key in s.sprites), "hash collision"
        head, blob, offset = b"KHDS" + struct.pack("<4I", 1, S, len(s.sprites), 0), b"", 20 + 36 * len(s.sprites)
        for (v, w, h, m), (x, y, pw, ph, data) in s.sprites.items():
            head += struct.pack("<4I4iI", v, w, h, m, x, y, pw, ph, offset + len(blob))
            blob += data
        open(path, "wb").write(head + blob)
        print(path, len(head + blob) // 1024, "KB,", len(s.sprites), "sprites")


def main_menu(p, hd):
    L = p.level
    table = L.tab("MOBD")[MOBD]
    empty = np.zeros((PLATE_H, PLATE_W, 4), np.float32)
    x, y = CENTER[0] - PLATE_W // 2 - X * S, CENTER[1] - PLATE_H // 2 - Y * S
    (red, a), (orange, b) = plates("buttons/plates.png", PLATE_H, PLATE_W)
    normal, bright, dull = over(empty, red, a), over(empty, orange, b), over(empty, red * .45, a)
    # plates: disabled, normal, pressed (the highlighted label covers it)
    for offset, px in (0, dull), (12, normal), (24, empty): p.add(L.u(table + offset + 4), px, x, y)
    preview = hd.copy()
    for (offset, n, _), text in zip(BUTTONS, labels([b[2] for b in BUTTONS], PLATE_W, PLATE_H, FONT)):
        frame = lambda state: L.u(L.u(table + offset + 4 * state) + 4)
        states = {0: engraved(empty, text, LIGHT, DARK), 2: engraved(bright, text, WHITE, YELLOW),
                  3: engraved(empty, text, GREY, GREY_DARK)}
        if offset == 404: del states[3]     # quit is never disabled
        for state, px in states.items(): p.add(frame(state), px, x, y)
        top, left = CENTER[1] - PLATE_H // 2 + n * STEP * S, CENTER[0] - PLATE_W // 2
        area = np.s_[top:top + PLATE_H, left:left + PLATE_W]
        for px in ([normal, states[0]] if n else [states[2]]):
            preview[area] = px[..., :3] + preview[area] * (1 - px[..., 3:] / 255)
    return preview


def small_buttons(p):
    L = p.level
    table = L.tab("MOBD")[CONTROLS]
    red, orange = plates("small_buttons/plates.png", BUTTON_H)
    frame = lambda offset, state: L.u(L.u(table + offset + 4 * state) + 4)
    y, place = FACE * S - BUTTON_H // 2, {}
    for size in range(3):
        f = frame(1716, size)
        left, w = -struct.unpack_from("<i", L.d, f)[0] * S, L.sprite(L.u(f + 12))[0] * S
        normal, bright = fit(red, w), fit(orange, w)
        dull = normal * np.array([.45, .45, .45, 1])
        p.add(f, normal, left, y)
        p.add(frame(1692, size), dull, left, y)
        p.add(frame(1704, size), np.zeros_like(normal), left, y)    # pressed, the label covers it
        place[size] = left, w, bright
    for size in 0, 2:
        left, w, bright = place[size]
        empty = np.zeros_like(bright)
        chosen = [l for l in LABELS if l[1] == size]
        for (offset, _, _), text in zip(chosen, labels([l[2] for l in chosen], w, BUTTON_H, 60)):
            p.add(frame(offset, 0), engraved(empty, text, LIGHT, DARK), left, y)
            p.add(frame(offset, 2), engraved(bright, text, WHITE, YELLOW), left, y)
            if offset not in NO_DISABLED: p.add(frame(offset, 3), engraved(empty, text, GREY, GREY_DARK), left, y)


def dialog(p, hd):
    L = p.level
    table = L.tab("MOBD")[CONTROLS]
    # the list and the line below it
    f = L.u(table + DIALOG_PANEL + 4)
    ox, oy = struct.unpack_from("<ii", L.d, f)
    w, h = L.sprite(L.u(f + 12))[:2]
    x, y = DIALOG[0] + 100 - ox, DIALOG[1] - 50 - oy
    px = hd[y * S:(y + h) * S, x * S:(x + w) * S].copy()
    for top, bottom in (2, 88), (95, 121):
        yy, xx = np.mgrid[:h * S, :w * S]
        inside = np.minimum(np.minimum(yy - top * S, bottom * S - yy), np.minimum(xx - 8, w * S - 8 - xx))
        px *= np.where(inside > 0, .22 + .2 * np.exp(-np.maximum(inside, 0) / 14), 1)[..., None]
        rim = (inside <= 0) & (inside > -5)
        light = np.where((yy < top * S) | (xx < 8), .45, 1)[..., None]
        px = np.where(rim[..., None], np.array([150, 112, 72]) * light, px)
    p.add(f, np.dstack([px, np.full(px.shape[:2], 255.)]), -ox * S, -oy * S)

    red, orange = plates("small_buttons/plates.png", BUTTON_H)
    for offset, bx, by, left, w, name in DIALOG_BUTTONS:
        w, h = w * S, 30 * S
        x, y = (DIALOG[0] + bx + left) * S, (DIALOG[1] + by) * S
        below = np.dstack([hd[y:y + h, x:x + w], np.full((h, w), 255.)])
        text = labels([name], w, h, 60 if len(name) > 1 else 44)[0]
        for state, plate, colours in (0, red, (LIGHT, DARK)), (2, orange, (WHITE, YELLOW)):
            px, pad = fit(plate, w), (h - BUTTON_H) // 2
            px = np.pad(px, ((pad, h - BUTTON_H - pad), (0, 0), (0, 0)))
            p.add(L.u(L.u(table + offset + 4 * state) + 4),
                  engraved(px + below * (1 - px[..., 3:] / 255), text, *colours), left * S, 0)


def text_key(text):
    v = 0x811C9DC5
    for c in text.encode().ljust(VALUE_W, b"\0"): v = (v ^ c) * 0x01000193 & 0xFFFFFFFF
    return v, VALUE_W, 1, 0


def drop_down_list(p):
    """The list of maps in Kaos Mode: its panel, and the bars behind the current and the selected row."""
    steel = np.clip(resize(read_image(ART + "load_missions/background/background.png"), H, W), 0, 255)
    for name, w, h in ("#list", LIST_W, LIST_ROWS * LIST_ROW + 2 * LIST_MARGIN), ("#list bar", 8, 40):
        w, h = w * S, h * S
        px = steel[112 * S:112 * S + h, 250 * S:250 * S + w].copy()
        yy, xx = np.mgrid[:h, :w]
        inside = np.minimum(np.minimum(yy, h - 1 - yy), np.minimum(xx, w - 1 - xx))
        px *= 2 if name == "#list bar" else (.62 - .35 * np.exp(-np.maximum(inside - 8, 0) / 16))[..., None]
        light = np.where((yy <= inside) | (xx <= inside), 1, .55)[..., None]
        px = np.where((inside < 8)[..., None], np.array([168, 124, 78]) * light, px)
        px = np.where((inside < 2)[..., None], 12, px)
        p.put(text_key(name), np.dstack([px, np.full((h, w), 255.)]), 0, 0)

    w, h = (LIST_W - 2 * LIST_MARGIN) * S, LIST_ROW * S
    yy, xx = np.mgrid[:h, :w]
    fade = np.clip((w - xx) / (w * .8), 0, 1)
    edge = (np.minimum(yy, h - 1 - yy) < 3)[..., None]
    for name, colour, rim, alpha in ("#list current", (110, 40, 16), (150, 84, 40), .6), \
                                    ("#list row", (190, 62, 14), (255, 170, 60), .9):
        p.put(text_key(name), over(np.zeros((h, w, 4)), np.where(edge, rim, colour), fade * alpha), 0, 0)


def texts(p):
    L = p.level
    table = L.tab("MOBD")[MISSIONS]
    w, h = 480, 80
    empty = np.zeros((h, w, 4), np.float32)
    for (offset, name), text in zip(MISSION_NAMES.items(), labels(list(MISSION_NAMES.values()), w, h, TEXT, "left")):
        f = L.u(table + offset + 4)
        width, height = L.sprite(L.u(f + 12))[:2]
        if np.nonzero(text.any(0))[0][-1] > width * S + 32: print("wider than the original:", name)
        top = -struct.unpack_from("<i", L.d, f + 4)[0] * S + (height * S - h) // 2
        p.add(f, engraved(empty, text, LIGHT, DARK), 0, top)
    for original, text in zip(VALUES, labels(list(VALUES.values()), w, h, TEXT, "left")):
        p.put(text_key(original), engraved(empty, text, LIGHT, DARK), 0, (13 * S - h) // 2)

    table = L.tab("MOBD")[LETTERS]
    codes = [c for c in range(33, 127) if table + 4 * (c + 1) in L.ptr]
    size = 80
    for c, text in zip(codes, labels([chr(c) for c in codes], 2 * size, 2 * size, size)):
        f = L.u(table + 4 * (c + 1))
        image = L.u(f + 12)
        w, h, px = L.sprite(image)[:3]
        ys, xs = np.nonzero(np.frombuffer(px, np.uint8).reshape(h, w))
        key = K.raw_hash(L, image)
        key = (key[2], w, h, L.u(image + 4) & 1)
        if not len(ys) or not text.any() or key in p.sprites: continue
        # the letter fills the place of the original one
        my, mx = np.nonzero(text > .3)
        part = text[my.min():my.max() + 1, mx.min():mx.max() + 1]
        y0, y1, x0, x1 = ys.min() * S, (ys.max() + 1) * S, xs.min() * S, (xs.max() + 1) * S
        x1 -= round((x1 - x0) * .14)      # its strokes are heavier and need more space between them
        letter = np.zeros((h * S + 16, w * S + 16))
        letter[y0:y1, x0:x1] = np.clip(resize(np.dstack([part] * 3).astype(np.float32), y1 - y0, x1 - x0)[..., 0], 0, 1)
        p.shared.add(key)
        ox, oy = struct.unpack_from("<ii", L.d, f)
        p.add(f, engraved(np.zeros(letter.shape + (4,), np.float32), letter, LIGHT, DARK), -ox * S, -oy * S)

    for offset in BARS:
        f = L.u(table + offset + 4)
        ox, oy = struct.unpack_from("<ii", L.d, f)
        image = L.u(f + 12)
        w, h, v = K.raw_hash(L, image)
        yy, xx = np.mgrid[:h * S, :w * S]
        left = xx - (h * S - yy) * .4
        alpha = np.clip(left + .5, 0, 1) * np.clip((w * S - left - 40) / (w * S * .7), 0, 1) * .85
        edge = np.minimum(yy, h * S - 1 - yy) < 3
        colour = np.where(edge[..., None], (255, 170, 60), (190, 62, 14))
        p.shared.add((v, w, h, L.u(image + 4) & 1))
        p.add(f, over(np.zeros(alpha.shape + (4,)), colour, alpha), -ox * S - 32, -oy * S)


if __name__ == "__main__":
    from units.menu_wide import widen       # it needs this file itself
    pictures = {}
    hd = background()
    pack_background(widen("menu", hd), 0, "menu")
    p = Pack()
    pictures["menu"] = main_menu(p, hd)
    small_buttons(p)
    dialog(p, hd)
    drop_down_list(p)
    mark = np.zeros((16 * S, 80 * S, 4), np.float32)       # under the mouse in the gallery's list of titles
    mark[:] = over(mark, np.array((255, 120, 40)), np.full(mark.shape[:2], .28))
    for edge in np.s_[:4], np.s_[-4:], np.s_[:, :4], np.s_[:, -4:]: mark[edge] = 255, 170, 60, 255
    p.put(text_key("#title"), mark, 0, 0)
    texts(p)
    p.save(K.R + "bin/HD/menu.hds")
    for name, (index, captions) in SCREENS.items():
        pictures[name] = screen(name, captions)
        pack_background(widen(name, pictures[name]), index, "menu_" + name)
    if len(sys.argv) > 1:
        for name, picture in pictures.items(): write_image(f"{sys.argv[1]}/{name}.png", picture[::2, ::2])
