"""Writes art/design/compare/index.html: the drawings of every unit and building next to the finished model.
The models come from the packs in bin/HD/; those with a turret and the buildings are parts of their check.jpg.

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B art/prototype/compare_page.py
"""
import html, os, shutil, struct, zlib
import numpy as np

R = os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) + "/"
OUT = R + "art/design/compare/"
SAND = np.array((208, 171, 115), np.float32)

# unit: name, pictures of its pack (numbers) or parts of check.jpg (columns, rows of the cells; or x, y, w, h in pixels)
def cells(w, h, *places): return [(c * w, r * h, w, h) for c, r in places]

GROUPS = [
    ("幸存者 · 步兵", dict(
        rifleman=("步枪兵", [0, 1, 2, 4]), swat=("特警", [2, 3, 4, 5]), flamer=("喷火兵", [0, 4, 8, 12]),
        sapper=("爆破兵", [0, 1, 2, 8]), rpg_launcher=("火箭筒兵", [0, 1, 2, 7]), sniper=("狙击手", [0, 1, 3, 8]),
        saboteur=("破坏者", [1, 2, 3, 8]), technician=("技师", [0, 1, 2, 10]), general=("将军", [1, 2, 3, 9]))),
    ("幸存者 · 车辆和飞机", dict(
        pickup=("四驱皮卡", "pickup/model.png"), dirtbike=("越野摩托", [2, 4, 6, 9]),
        atv=("全地形车", cells(200, 200, (3, 0), (3, 1), (5, 2), (1, 3))),
        atv_flamethrower=("喷火全地形车", cells(266, 206, (3, 0), (1, 1), (3, 2), (5, 3))),
        autocannon_tank=("机炮坦克", cells(200, 148, (5, 0), (3, 1), (3, 2), (5, 2))),
        anaconda_tank=("蟒蛇坦克", cells(264, 228, (5, 0), (5, 1), (3, 2), (3, 3))),
        barrage_craft=("弹幕战车", cells(264, 260, (3, 0), (3, 1), (1, 2), (1, 3))),
        oil_tanker=("油罐车", [2, 4, 6, 9]), mobile_derrick=("移动钻井车", [2, 6, 10, 13]),
        mobile_outpost=("移动前哨站", [0, 4, 8, 12]), bomber=("轰炸机", [0, 2, 4, 8]))),
    ("幸存者 · 建筑", dict(
        outpost=("前哨站", [(650, 890, 470, 660)]), machine_shop=("机械车间", (22, 151, 84, 74)),
        power_station=("发电站", (3, 101, 90, 92)), research_lab=("研究所", (20, 136, 70, 72)), repair_bay=("维修站", (2, 125, 85, 80)),
        detention_center=("拘留所", (128, 0, 100, 100)), guard_tower=("警戒塔", [(290, 1312, 180, 216)]), cannon_tower=("加农炮塔", (0, 140, 28, 36)),
        missile_battery=("导弹阵地", (0, 128, 26, 40)), drillrig=("钻井台", (80, 0, 76, 70)))),
    ("进化者 · 步兵", dict(
        berserker=("狂战士", [3, 5, 8, 12]), shotgunner=("霰弹枪手", [1, 2, 3, 8]), pyromaniac=("纵火狂", [0, 1, 2, 4]),
        rioter=("暴徒", [1, 3, 4, 12]), bazooka=("巴祖卡炮手", [0, 1, 2, 12]), crazy_harry=("疯狂哈里", [1, 2, 3, 8]),
        vandal=("捣乱者", [2, 0, 4, 6]), mekanik=("机械师", [2, 6, 9, 11]), chieftan=("军阀", [0, 1, 2, 12]))),
    ("进化者 · 车辆和巨兽", dict(
        bike_sidecar=("边三轮摩托", cells(264, 228, (1, 0), (1, 1), (3, 3), (1, 5))), monster_truck=("怪兽卡车", [(x - 12, y, 264, 266) for x, y, *_ in cells(264, 266, (3, 0), (3, 1), (1, 2), (1, 3))]),
        mute_oil_tanker=("油罐车", [4, 8, 10, 12]), mute_mobile_derrick=("移动钻井车", [2, 6, 10, 13]),
        clanhall_wagon=("氏族大厅马车", [2, 5, 8, 12]), dire_wolf=("恐狼", [2, 4, 6, 10]), giant_scorpion=("巨蝎", [0, 5, 8, 6]),
        war_mastodon=("战争乳齿象", cells(200, 174, (3, 0), (1, 1), (3, 2), (1, 5))), giant_beetle=("巨型甲虫", [0, 40, 80, 120]),
        missile_crab=("导弹蟹", cells(190, 183, (3, 0), (1, 1), (3, 2), (1, 3))), wasp=("雷霆黄蜂", [0, 4, 8, 13]))),
    ("进化者 · 建筑", dict(
        clanhall=("氏族大厅", (50, 0, 52, 42)), blacksmith=("铁匠铺", (52, 0, 52, 40)), beast_enclosure=("野兽围栏", (0, 144, 105, 63)),
        mute_power_station=("发电站", (5, 149, 92, 79)), alchemy_hall=("炼金大厅", (3, 138, 60, 69)), menagerie=("兽栏", (0, 153, 52, 54)),
        holding_pen=("囚笼", (118, 5, 85, 85)), machinegun_nest=("机枪巢", [(192, 1035, 192, 245)]), grapeshot_tower=("霰弹炮塔", (0, 152, 30, 28)),
        rotary_cannon=("旋转炮", (0, 118, 30, 32)), mute_drillrig=("钻井台", (78, 0, 60, 66)))),
    ("机器人和中立建筑", dict(
        plasma_tank=("等离子坦克", cells(284, 248, (3, 0), (3, 1), (1, 2), (3, 3))),
        sentinel_droid=("哨兵机器人", cells(320, 264, (3, 1), (3, 4), (9, 2), (3, 6))),
        mech=("机甲", cells(320, 296, (1, 0), (3, 0), (3, 4), (3, 7))), gort=("戈特机器人", cells(352, 336, (3, 0), (3, 1), (9, 2), (3, 6))),
        tech_bunker=("科技地堡", (82, 101, 55, 68)), hut=("小屋", (41, 0, 40, 38)))),
]


def png(path, a):
    h, w = a.shape[:2]
    a = np.clip(a, 0, 255).astype(np.uint8)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    raw = b"".join(b"\0" + row.tobytes() for row in a)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def sprites(unit, numbers):
    """Writes four pictures of a pack in two rows, all in the same scale."""
    d, found = open(R + f"bin/HD/{unit}.hds", "rb").read(), []
    for n in numbers:
        w, h, at = struct.unpack_from("<2iI", d, 20 + 36 * n + 24)
        found.append(np.frombuffer(d, np.uint8, w * h * 4, at).reshape(h, w, 4).astype(np.float32))
    cw, ch = max(p.shape[1] for p in found) + 24, max(p.shape[0] for p in found) + 24
    a = np.empty((ch * 2, cw * 2, 3), np.float32)
    a[:] = SAND
    for i, p in enumerate(found):
        h, w = p.shape[:2]
        y, x = i // 2 * ch + (ch - h) // 2, i % 2 * cw + (cw - w) // 2
        a[y:y + h, x:x + w] = p[..., 2::-1] + a[y:y + h, x:x + w] * (1 - p[..., 3:] / 255)
    png(OUT + unit + ".png", a)


def jpeg_size(path):
    d, i = open(path, "rb").read(), 2
    while not 0xC0 <= d[i + 1] <= 0xC3: i += 2 + struct.unpack_from(">H", d, i + 2)[0]
    h, w = struct.unpack_from(">HH", d, i + 5)
    return w, h


def model(unit, view):
    if isinstance(view, str) or isinstance(view[0], int) and isinstance(view, list):
        if isinstance(view, str): shutil.copy(R + "art/design/" + view, OUT + unit + ".png")
        else: sprites(unit, view)
        return f'<img class="strip" loading="lazy" src="{unit}.png" alt="">'
    w, h = jpeg_size(R + f"art/design/{unit}/check.jpg")
    if isinstance(view, tuple):         # measured on a square overview, 207 for the shorter side
        k = min(w, h) / 207
        x, y = view[0] * k, view[1] * k
        view = [(x, y, min(view[2] * k, w - x), min(view[3] * k, h - y))]
    room = (225, 225) if len(view) > 1 else (600, 520)
    parts = ""
    for x, y, cw, ch in view:
        k = min(room[0] / cw, room[1] / ch)
        parts += (f'<i style="width:{cw * k:.0f}px;height:{ch * k:.0f}px;background:url(../{unit}/check.jpg) {-x * k:.1f}px {-y * k:.1f}px / {w * k:.1f}px auto"></i>')
    return f'<div class="parts">{parts}</div>'


def main():
    os.makedirs(OUT, exist_ok=True)
    body, menu, count = "", "", 0
    for title, units in GROUPS:
        menu += f'<h2>{title} <small>{len(units)}</small></h2>'
        for unit, (name, view) in units.items():
            count += 1
            menu += f'<a href="#{unit}">{name}</a>'
            folder = R + f"art/design/{unit}/"
            drawings = [n for n in ("gameview.png", "sheet.png", "turnaround.png") if os.path.exists(folder + n)]
            assert drawings, unit
            pictures = "".join(f'<img class="big" loading="lazy" src="../{unit}/{n}" alt="{html.escape(name)}">' for n in drawings)
            check = f'<button data-src="../{unit}/check.jpg">看全部动作（每对左边原版，右边新模型）</button>' if os.path.exists(folder + "check.jpg") else ""
            body += (f'<section id="{unit}"><h1>{name} <small>{title}</small></h1><div class="pair"><figure><figcaption>设计稿</figcaption><div class="draw n{len(drawings)}">{pictures}</div></figure>'
                     f'<figure><figcaption>实际模型 {check}</figcaption>{model(unit, view)}</figure></div></section>')
    page = TEMPLATE.replace("@MENU@", menu).replace("@BODY@", body)
    open(OUT + "index.html", "w", encoding="utf-8").write(page)
    print(count, "units")


TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>设计稿和模型对照</title>
<style>
  :root { color-scheme: dark; } * { box-sizing: border-box; }
  body { margin: 0; height: 100vh; display: grid; grid-template-columns: 250px 1fr; background: #1c1815; color: #e8dcc4; font: 15px/1.5 system-ui, "PingFang SC", sans-serif; }
  nav { height: 100vh; overflow: auto; padding: 12px 14px 30px; background: #26201b; border-right: 1px solid #6b5638; }
  nav h2 { margin: 16px 0 4px; font-size: 14px; color: #f0a040; } nav a { display: inline-block; margin: 0 3px 3px 0; padding: 2px 8px; border-radius: 4px; color: inherit; text-decoration: none; }
  nav a:hover { background: #3a3026; } nav a.on { background: #b8651b; color: #fff; } small { color: #a89878; font-weight: 400; font-size: 14px; }
  main { height: 100vh; overflow: auto; padding: 14px 24px; } section { display: none; } section.on { display: block; } h1 { margin: 0 0 12px; font-size: 24px; }
  header { float: right; display: flex; align-items: center; gap: 8px; }
  .pair { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; } figure { margin: 0; min-width: 0; } figcaption { min-height: 32px; color: #b5a789; }
  .draw { display: grid; gap: 8px; height: calc(100vh - 130px); min-height: 520px; } .n2 { grid-template-rows: 3fr 2fr; }
  .draw img { width: 100%; height: 100%; min-height: 0; object-fit: contain; background: #15120f; border-radius: 4px; }
  img { cursor: zoom-in; } .strip, .parts { width: 100%; height: calc(100vh - 130px); min-height: 520px; background: #d0ab73; border-radius: 4px; }
  .strip { object-fit: contain; } .parts { display: flex; flex-wrap: wrap; align-content: center; justify-content: center; gap: 4px; overflow: hidden; } .parts i { display: block; }
  button { padding: 2px 12px; font: inherit; font-size: 14px; color: inherit; background: #3a3026; border: 1px solid #6b5638; border-radius: 4px; cursor: pointer; } button:hover { background: #55452f; }
  dialog { max-width: none; max-height: none; width: 100vw; height: 100vh; padding: 0; border: 0; background: rgba(0, 0, 0, .92); overflow: auto; }
  dialog img { display: block; margin: auto; max-width: 96vw; cursor: zoom-out; } dialog img.fit { max-height: 100vh; }
  @media (max-width: 800px) {
    body { display: block; height: auto; } main { height: auto; padding: 10px 12px 24px; } header { float: none; justify-content: space-between; margin-bottom: 8px; } #place { order: 1; } #place span { display: none; }
    nav { display: flex; align-items: center; gap: 4px; height: auto; padding: 8px 12px; overflow-x: auto; white-space: nowrap; position: sticky; top: 0; z-index: 1; border-right: 0; border-bottom: 1px solid #6b5638; }
    nav b { display: none; } nav h2 { margin: 0 4px 0 12px; } nav a { margin: 0; padding: 6px 10px; } button { padding: 6px 12px; }
    .pair { grid-template-columns: 1fr; } .draw { height: auto; min-height: 0; grid-template-rows: none; } .draw img { height: auto; }
    .strip, .parts { height: auto; min-height: 300px; } .parts { padding: 8px 0; } .parts i { zoom: .72; } .parts i:only-child { zoom: .55; }
  }
</style>
<nav><b>设计稿和模型对照</b>@MENU@</nav>
<main><header><small id="place"></small><button data-step="-1">← 上一个</button><button data-step="1">下一个 →</button></header>@BODY@</main><dialog><img alt=""></dialog>
<script>
  const box = document.querySelector('dialog'), picture = box.firstElementChild;
  const all = [...document.querySelectorAll('section')], links = [...document.querySelectorAll('nav a')];
  let now = 0;
  const show = () => {
    now = Math.max(0, all.findIndex(s => '#' + s.id === location.hash));
    all.forEach((s, i) => s.classList.toggle('on', i === now));
    links.forEach((a, i) => a.classList.toggle('on', i === now));
    const nav = links[now].parentElement, a = links[now].getBoundingClientRect(), n = nav.getBoundingClientRect();
    nav.scrollBy(a.left - n.left - (n.width - a.width) / 2, a.top - n.top - (n.height - a.height) / 2);
    document.querySelector('#place').innerHTML = `${now + 1} / ${all.length}<span>，也可以按键盘左右键</span>`;
  };
  const step = n => { location.hash = all[(now + n + all.length) % all.length].id; };
  addEventListener('hashchange', show);
  addEventListener('keydown', e => { if (!box.open && !e.metaKey && !e.altKey) { if (e.key === 'ArrowRight') step(1); if (e.key === 'ArrowLeft') step(-1); } });
  show();
  document.querySelector('main').onclick = e => {
    if (e.target.dataset.step) return step(+e.target.dataset.step);
    const src = e.target.dataset.src ?? (e.target.tagName === 'IMG' && e.target.src);
    if (!src) return;
    picture.src = src; picture.className = e.target.dataset.src ? '' : 'fit'; box.showModal(); box.scrollTop = 0;
  };
  box.onclick = () => box.close();
</script></html>
"""

if __name__ == "__main__":
    main()
