"""The gallery of the main menu: puts the design drawings of every finished unit on a page, see hd_show_gallery() in
src/HdSprites.cpp. Rerun after new units are finished.

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B art/prototype/gallery.py [preview.png]
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import menu as m
from repaint_map import encode_blocks

S = m.S
X, Y, W, H = 60, 80, 520, 292       # place on the screen, original pixels
CAPTION = 26
SIDES = [("幸存者", [
    ("步兵", "rifleman swat flamer sapper rpg_launcher sniper saboteur technician general"),
    ("车辆", "pickup dirtbike atv atv_flamethrower autocannon_tank anaconda_tank barrage_craft oil_tanker mobile_derrick "
             "mobile_outpost"),
    ("飞行", "bomber"),
    ("建筑", "drillrig outpost machine_shop power_station research_lab repair_bay detention_center guard_tower cannon_tower "
             "missile_battery")]),
    ("进化者", [
    ("步兵", "berserker shotgunner pyromaniac rioter bazooka crazy_harry vandal mekanik chieftan"),
    ("车辆", "bike_sidecar monster_truck mute_oil_tanker mute_mobile_derrick clanhall_wagon"),
    ("巨兽", "dire_wolf giant_scorpion war_mastodon giant_beetle missile_crab"),
    ("飞行", "wasp"), ("建筑", "mute_drillrig")])]
TITLE_W, TITLE_H, COLUMNS = 80, 14, 3       # a title on the first page, original pixels
NAMES = {"pickup": "四驱皮卡", "rifleman": "步枪兵", "swat": "特警", "flamer": "喷火兵", "sapper": "爆破兵",
         "rpg_launcher": "火箭筒兵", "sniper": "狙击手", "saboteur": "破坏者", "technician": "技师", "general": "将军",
         "dirtbike": "越野摩托", "atv": "全地形车", "atv_flamethrower": "喷火全地形车", "autocannon_tank": "机炮坦克",
         "anaconda_tank": "蟒蛇坦克", "barrage_craft": "弹幕战车", "oil_tanker": "油罐车", "mobile_derrick": "移动钻井车",
         "drillrig": "钻井台", "mobile_outpost": "移动前哨站", "bomber": "轰炸机", "berserker": "狂战士",
         "shotgunner": "霰弹枪手", "pyromaniac": "纵火狂", "rioter": "暴徒", "bazooka": "巴祖卡炮手",
         "crazy_harry": "疯狂哈里", "vandal": "捣乱者", "mekanik": "机械师", "chieftan": "军阀", "dire_wolf": "恐狼",
         "bike_sidecar": "边三轮摩托", "monster_truck": "怪兽卡车", "giant_scorpion": "巨蝎", "war_mastodon": "战争乳齿象",
         "giant_beetle": "巨型甲虫", "missile_crab": "导弹蟹", "mute_oil_tanker": "油罐车",
         "mute_mobile_derrick": "移动钻井车", "mute_drillrig": "钻井台", "clanhall_wagon": "氏族大厅马车", "wasp": "雷霆黄蜂",
         "outpost": "前哨站", "machine_shop": "机械车间", "power_station": "发电站", "research_lab": "研究所", "repair_bay": "修理站",
         "detention_center": "拘留中心", "guard_tower": "警戒塔", "cannon_tower": "加农炮塔", "missile_battery": "导弹塔"}


def trimmed(a):
    """Without the empty sides of a drawing."""
    ys, xs = np.nonzero(np.abs(a - a[4, 4]).max(2) > 30)
    pad = a.shape[0] // 30
    return a[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad]


def write(a, text, x, y, w, h, size, dark=m.DARK, align="left"):
    part = a[y * S:(y + h) * S, x * S:(x + w) * S]
    px = m.engraved(np.zeros((h * S, w * S, 4), np.float32), m.labels([text], w * S, h * S, size * S, align)[0], m.LIGHT, dark)
    part[:] = px[..., :3] + part * (1 - px[..., 3:] / 255)


def frame_of(a):
    h, w = a.shape[:2]
    for k in range(3 * S):
        colour = np.array((150, 112, 72) if S <= k < 2 * S else (52, 40, 30), np.float32)
        a[k, k:w - k] = a[-1 - k, k:w - k] = colour
        a[k:h - k, k] = a[k:h - k, -1 - k] = colour
    return a


def contents(finished):
    """The first page: the titles of all pictures by side and kind. Returns it, the units and the places of their titles."""
    a, units, places = np.empty((H * S, W * S, 3), np.float32), [], []
    a[:] = 26, 22, 19
    a[14 * S:-14 * S, W * S // 2 - 2:W * S // 2 + 2] = 90, 68, 46
    for side, (name, kinds) in enumerate(SIDES):
        left, y = 12 + side * W // 2, 6
        write(a, name, left, y, W // 2 - 24, 24, 17, align="center")
        y += 26
        for kind, members in kinds:
            members = [u for u in members.split() if finished(u)]
            if not members: continue
            a[y * S:(y + 14) * S, left * S:(left + 236) * S] = 74, 26, 18
            write(a, kind, left + 4, y, 100, 14, 10)
            y += 16
            for n, unit in enumerate(members):
                place = left - 2 + n % COLUMNS * TITLE_W, y + n // COLUMNS * TITLE_H
                write(a, NAMES[unit], place[0] + 5, place[1], TITLE_W - 5, TITLE_H, 11, (225, 205, 165))
                units.append((unit, name + " · " + kind))
                places.append(place)
            y += (len(members) + COLUMNS - 1) // COLUMNS * TITLE_H + 4
        assert y <= H - 4, (name, y)
    return frame_of(a), units, places


def page(unit, faction):
    a = np.empty((H * S, W * S, 3), np.float32)
    a[:] = 26, 22, 19
    folder = m.K.R + f"art/design/{unit}/"
    wasteland = m.K.R + f"art/design/style-goal/wasteland/{unit}.png"
    if os.path.exists(wasteland):       # the later look of the Survivors, all views on one sheet
        pictures = [m.read_image(wasteland)[..., :3]]
    else:
        pictures = [m.read_image(folder + n)[..., :3] for n in ("gameview.png", "turnaround.png") if os.path.exists(folder + n)]
        pictures[1:] = map(trimmed, pictures[1:])
    gap, top, room = 10 * S, 6 * S, (H - CAPTION - 10) * S
    width = W * S - gap * (len(pictures) + 1)
    # all as high as possible, side by side
    ratio = sum(p.shape[1] / p.shape[0] for p in pictures)
    height = min(room, width / ratio)
    x = (W * S - round(height * ratio) - gap * (len(pictures) - 1)) // 2
    for p in pictures:
        h, w = int(height), int(height * p.shape[1] / p.shape[0])
        y = top + (room - h) // 2
        a[y:y + h, x:x + w] = np.clip(m.resize(p, h, w), 0, 255)
        x += w + gap
    text = m.labels([f"{NAMES[unit]} · {faction}"], W * S, CAPTION * S, 15 * S)[0]
    px = m.engraved(np.zeros((CAPTION * S, W * S, 4), np.float32), text, m.LIGHT, m.DARK)
    part = a[-CAPTION * S:]
    part[:] = px[..., :3] + part * (1 - px[..., 3:] / 255)
    return frame_of(a)


if __name__ == "__main__":
    index, units, places = contents(lambda u: os.path.exists(m.K.R + f"bin/HD/{u}.hds")
                                    and os.path.exists(m.K.R + f"art/design/{u}/gameview.png"))
    path = m.K.R + "bin/HD/gallery.hdg"
    with open(path, "wb") as f:
        f.write(b"KHDG" + struct.pack("<7I", 2, S, len(units) + 1, X, Y, W, H) + struct.pack("<2I", TITLE_W, TITLE_H))
        for x, y in places: f.write(struct.pack("<2I", X + x, Y + y))
        f.write(encode_blocks(index).tobytes())
        for unit, kind in units: f.write(encode_blocks(page(unit, kind)).tobytes())
    if len(sys.argv) > 1: m.write_image(sys.argv[1], index[::2, ::2])
    print(path, os.path.getsize(path) // 1024, "KB,", len(units), "pictures:", *[u for u, _ in units])
