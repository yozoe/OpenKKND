"""Layout plans of maps, each around one place with famous landmarks, several only if they are neighbours in reality, with ordinary buildings of the country along its roads: draws plans.html next to this file and checks every plan.

    python plan.py        needs the installed game, for the comparison with the maps that are there

Drafts only, in cells of 64 x 64 pixels like make_map.py. Checked: room for every base, ways of two cells between all of
them, oil on free ground, how far each base has to its nearest oil, and the likeness to all Kaos Mode maps and to each other.
"""
import glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../../../prototype")
import make_map as M

COLOURS = {"canyon": "#b98a4e", "meadow": "#6d7440", "ruins": "#9a6846"}
SOLID = {"wall": "#8d8778", "water": "#58737f", "forest": "#39452a", "cliff": "#6f5433", "rail": "#77716a", "rubble": "#4e443a"}
# Everything is a ruin: marks and houses are stumps and shells, "rubble" is what fell from them. Rubble blocks the way as well.
# line: kind, width, points. blob: kind, middle, radii. open: a passage through them. mark: name, middle, size. All (x, y)
PLANS = {
    # the wall is the landmark; a road through its gate joins a village in the north and a small factory town in the south
    "greatwall": dict(name="长城关", land="meadow", size=(50, 45), site="北京郊外", landmark=["长城"],
        line=[("wall", 2, [(0, 29), (8, 25), (14, 27), (21, 22), (29, 23), (36, 17), (42, 19), (50, 14)])],
        open=[(11, 26, 4, 5), (25, 22.5, 4, 5), (39, 18, 4, 5)],
        blob=[("cliff", 3, 18, 3, 2), ("cliff", 47, 25, 2.5, 3), ("forest", 34, 10, 3, 2), ("forest", 17, 35, 3, 2)],
        mark=[("长城", 21, 22, 3, 3), ("长城", 29, 23, 3, 3)],
        rubble=[(8, 25, 1.6, 1.4), (17, 25, 1.6, 1.4), (33, 20, 1.8, 1.6), (45, 17, 1.6, 1.4), (18, 4, 1.2, 1.1), (38, 40, 1.3, 1.6), (33.5, 25, 1, 1)],
        road=[[(15, 0), (15, 9), (25, 17), (25, 29), (35, 33), (35, 45)]],
        house=[("自建房", 12, 4, 2, 2), ("自建房", 12, 8, 2, 2), ("自建房", 19, 9, 2, 2), ("厂房", 31, 37, 3, 3), ("商铺", 38, 35, 3, 2), ],
        base=[(6, 7), (26, 6), (45, 7), (6, 39), (25, 39), (44, 38)],
        oil=[(11, 21), (13, 31), (21, 17), (29, 29), (39, 25)]),
    # like the real place: gate and palace north of the avenue, the square open between hall and museum, the temple in the south-east
    "beijing": dict(name="北京中轴线", land="ruins", size=(50, 50), site="北京市区", city=True, landmark=["天安门", "故宫", "人民大会堂", "国家博物馆", "人民英雄纪念碑", "毛主席纪念堂", "天坛", "故宫角楼"],
        # measured on Google Earth, 27.5 m to a cell, north to south shortened to 0.7: the halls 206 x 336 m, the memorial hall 105 x 105 m, the square 290 x 620 m
        area=[("天安门广场", 25, 27, 9, 13)],
        blob=[("forest", 16, 9, 2, 1.2), ("forest", 36.5, 46, 1.5, 1.2), ("forest", 45.5, 34, 1.5, 1.2)],
        mark=[("天安门", 20.9, 16.4, 1.8, 1.4), ("天安门", 25, 16.2, 5.8, 2), ("天安门", 29.1, 16.4, 1.8, 1.4), ("故宫", 24.5, 5.8, 6, 2.6), ("故宫角楼", 33.2, 3.4, 4, 2.4), ("人民大会堂", 14, 26.4, 7, 8), ("国家博物馆", 36, 26.4, 7, 8), ("人民英雄纪念碑", 25, 27.2, 1.8, 1.2), ("毛主席纪念堂", 25, 32.6, 3.8, 2.4), ("天坛", 33.5, 42, 4, 4)],
        road=[[(0, 19), (50, 19)], [(19, 19), (19, 35), (31, 35), (31, 19)], [(25, 35), (25, 50)], [(11, 0), (11, 19)], [(12, 38), (25, 38)], [(25, 38), (39, 38)]],
        hero=(25, 16.6, 10, 6), tall={"人民大会堂": (7.5, 9.4), "国家博物馆": (7.5, 9.4), "人民英雄纪念碑": (3, 2.4), "毛主席纪念堂": (4, 3.4), "故宫": (6.4, 5.4), "天坛": (5.6, 5.2), "故宫角楼": (5.2, 4)}, block=(19, 43), seed=1, low=(25, 19, 20), counts=dict(house=28, tower=0, rubble=8, frame=2),
        base=[(6, 8), (44, 8), (5, 27), (45, 27), (43, 45), (9, 45)],
        oil=[(22.5, 23), (27.5, 23), (28, 29), (35, 35), (35.5, 9)]),
    # pyramids and Sphinx are one site; the village lies at the road to it, the rest is open desert
    "giza": dict(name="金字塔高地", land="canyon", size=(50, 45), site="吉萨", landmark=["吉萨金字塔群", "狮身人面像"],
        blob=[("cliff", 2, 14, 2.5, 2), ("cliff", 17, 12, 3, 2), ("cliff", 47, 13, 2, 2.5)],
        mark=[("吉萨金字塔群", 25, 21, 7, 6), ("吉萨金字塔群", 37, 13, 8, 6), ("吉萨金字塔群", 13, 30, 5, 4), ("狮身人面像", 34, 25, 5, 3)],
        rubble=[(30, 20, 2, 3), (26, 26, 3.5, 1.4), (41.5, 15, 1.5, 2), (16.5, 33, 1.6, 1.3), (42, 31, 1.2, 1), (35, 38, 1.2, 1.1)],
        road=[[(50, 33), (38, 34), (30, 36), (18, 37), (13, 45)]],
        house=[("加油站", 46, 30, 3, 2), ("土坯房", 38, 31, 2, 2), ("土坯房", 38, 37, 2, 2), ("集市", 32, 32, 3, 2), ("土坯房", 31, 39, 2, 2)],
        base=[(8, 5), (28, 5), (5, 23), (45, 23), (44, 41), (22, 41)],
        oil=[(19, 18), (31, 16), (18, 27), (32, 29), (20, 24)]),
    # measured on Google Earth (3D view), about 100 m to a cell: the Seine comes from the southwest, passes the tower, bends east and runs southeast round the island of the cathedral. The tower stands on the
    # south bank directly at the river, the Arc 1.7 km north of it, the dome of the Invalides 1.4 km east, the Louvre on the north bank, the cathedral on the island in the east
    "paris": dict(name="塞纳河畔", land="ruins", size=(50, 50), site="巴黎", city=True, landmark=["埃菲尔铁塔", "凯旋门", "巴黎圣母院", "卢浮宫", "荣军院"],
        line=[("water", 3, [(0, 33.4), (4, 28.6), (8, 24.4), (13, 22.4), (22, 22), (30, 23.4), (35.5, 27.6)]), ("water", 3, [(48.6, 32.5), (50, 33.5)])],
        blob=[("water", 42, 31, 8.4, 6)], island=[(42, 31, 5.4, 3.2)],
        open=[(24, 22, 3, 7), (32, 24.6, 3, 8), (45, 26.4, 3, 6), (45, 35.6, 3, 6)],
        mark=[("埃菲尔铁塔", 10.4, 29.8, 5, 2.4), ("埃菲尔铁塔", 17, 30.2, 7, 1.6), ("凯旋门", 11, 11, 4.4, 1.6), ("巴黎圣母院", 40, 32, 5.6, 1.6), ("卢浮宫", 38, 19.4, 6.4, 1.8), ("荣军院", 27.8, 32.6, 4.4, 2)],
        road=[[(0, 14), (50, 14)], [(17, 0), (17, 14)], [(35, 0), (35, 14)], [(24, 14), (24, 36)], [(32, 14), (32, 36)], [(0, 36), (35, 36), (35, 50)], [(16, 36), (16, 50)], [(45, 14), (45, 39)], [(35, 39), (50, 39)]],
        hero=(14.4, 30.8, 15, 9), apart=5.6, clear=True, strict=True, tall={"凯旋门": (5.4, 4.6), "巴黎圣母院": (7, 5), "卢浮宫": (7.4, 4.4), "荣军院": (5.4, 5)}, low=(28, 16, 12), block=(3.4, 39.8), seed=22, counts=dict(tower=11, house=18, rubble=7, frame=1),
        base=[(5, 7), (7, 45), (25, 6), (25, 44), (45, 45), (45, 7)],
        oil=[(27.6, 26.6), (35.6, 23.4), (47.6, 23.4), (20, 18.4), (38, 37)]),
    # the gate stands in the water at the causeway; the village follows the road at the eastern shore, the west is woodland, fordable at low tide
    "shrine": dict(name="鸟居湾", land="ruins", size=(50, 50), site="宫岛", landmark=["大鸟居", "五重塔"],
        blob=[("water", 25, 25, 11, 9), ("forest", 12, 35, 3, 2)], island=[(25, 25, 4, 3)], open=[(25, 25, 3, 20), (9, 19, 4, 9)],
        line=[("water", 5, [(0, 16), (15, 21)])],
        mark=[("大鸟居", 22.5, 18.5, .9, .9), ("大鸟居", 27.5, 18.5, .9, .9), ("五重塔", 35.5, 17, 2, 2)],
        rubble=[(20, 18, 1.6, 0.8), (31, 10, 1.2, 1.1), (40.5, 37, 1.2, 1.1), (21, 36, 1.5, 1.1)],
        road=[[(38, 0), (38, 13), (39, 20), (39, 31), (37, 39), (25, 40), (25, 13), (38, 13)]],
        house=[("住宅", 28, 10, 2, 2), ("住宅", 34, 10, 2, 2), ("住宅", 41, 13, 2, 2), ("便利店", 29, 36.5, 2, 2), ("住宅", 33, 36, 2, 2), ("住宅", 31, 42.5, 2, 2), ("住宅", 21.5, 40, 2, 2), ("住宅", 41.5, 33, 2, 2)],
        base=[(7, 7), (43, 6), (5, 26), (46, 26), (9, 45), (45, 45)],
        oil=[(23, 26), (27, 26), (25, 14), (25, 36.5), (38, 25)]),
    # the pyramid lies in the middle lane of the jungle, two small villages at the roads outside
    "maya": dict(name="玛雅丛林", land="meadow", size=(50, 45), site="尤卡坦", landmark=["奇琴伊察金字塔"],
        line=[("forest", 3, [(17, 0), (24, 8)]), ("forest", 3, [(29, 13), (37, 22)]), ("forest", 3, [(41, 27), (50, 34)]),
              ("forest", 3, [(0, 13), (8, 20)]), ("forest", 3, [(13, 25), (21, 33)]), ("forest", 3, [(26, 37), (33, 45)])],
        mark=[("奇琴伊察金字塔", 25, 22, 6, 5)],
        rubble=[(29, 24, 1.8, 2), (22, 26, 2, 1.4), (33, 7, 1.2, 1.1), (44, 14, 1.2, 1.1), (5.5, 37, 1.2, 1.1)],
        road=[[(36, 0), (36, 10), (50, 12)], [(8, 45), (9, 35), (0, 32)]],
        house=[("街角店", 33, 3, 2, 2), ("车站", 40, 13.5, 3, 2), ("街角店", 6, 41, 2, 2), ("小酒馆", 12, 34, 2, 2), ("玉米饼摊", 5, 30.5, 2, 1)],
        base=[(5, 5), (39, 5), (46, 21), (4, 26), (17, 40), (44, 40)],
        oil=[(20, 18), (30, 26), (20, 25), (30, 18), (25, 28)]),
    # the statue on its hill, huts at the foot of it, the stadium in the north, the bay with the Sugarloaf in the east
    "corcovado": dict(name="基督山", land="meadow", size=(50, 45), site="里约热内卢", city=True, landmark=["基督像", "糖面包山", "马拉卡纳球场"],
        line=[("rubble", 1, [(22, 24), (25, 23)])],
        blob=[("cliff", 19, 21, 7, 6), ("cliff", 12, 16, 4, 2.5), ("water", 50, 22, 11, 9), ("forest", 7, 20, 2, 3), ("forest", 36, 35, 2.5, 2)],
        mark=[("基督像", 19, 19, 2, 2), ("糖面包山", 40, 23, 3, 3), ("马拉卡纳球场", 14, 9, 4, 3)],
        road=[[(33, 0), (33, 10), (30, 20), (29, 28), (20, 31), (10, 31), (0, 29)]],
        rubble=[(22, 23, 1.6, 1.2), (20, 28.5, 1.6, 1.1), (36, 8, 1.2, 1.1)],
        house=[("贫民窟", 27, 25, 2, 2), ("贫民窟", 24, 27.5, 2, 2), ("贫民窟", 16, 28.5, 2, 2), ("缆车站", 33, 22, 2, 2), ("贫民窟", 12, 28, 2, 2), ("公共建筑", 12, 34, 4, 2)],
        tower=[("高楼残骸", 30, 4.5, 2, 3), ("高楼残骸", 36, 12, 2, 2), ("高楼残骸", 36.3, 4, 2, 3), ("高楼残骸", 9, 34, 2, 3), ("高楼残骸", 5.5, 33.5, 2, 2), ("高楼残骸", 26, 31.5, 4, 2)],
        base=[(44, 6), (22, 6), (5, 10), (43, 39), (23, 40), (5, 38)],
        oil=[(27, 18), (13, 24), (37, 20), (19, 33), (24, 14)]),
    # Red Square between the Kremlin and the arcade, the cathedral at its southern end, the river behind; high-rises only far outside
    "moscow": dict(name="莫斯科红场", land="ruins", size=(50, 50), site="莫斯科", city=True, landmark=["圣瓦西里大教堂", "克里姆林宫钟楼", "国立百货商场", "大剧院", "斯大林式高楼"],
        area=[("红场", 28, 21.6, 5, 3.6)],
        line=[("water", 3, [(0, 33), (11, 38), (23, 35), (36, 40), (50, 36)])],
        open=[(6, 36, 4, 9), (32, 38.5, 4, 9), (45, 37.5, 4, 9)],
        blob=[("forest", 3.5, 17, 1.5, 2), ("forest", 25, 48.6, 2, 1)],
        mark=[("圣瓦西里大教堂", 20.2, 28, 3.2, 1.6), ("圣瓦西里大教堂", 25.6, 27.6, 5.4, 2.4), ("圣瓦西里大教堂", 30.8, 28, 3.4, 1.6), ("克里姆林宫钟楼", 20.4, 23.2, 3, 2), ("国立百货商场", 25.8, 17.6, 4.4, 2), ("大剧院", 21, 11.2, 4.4, 2.2), ("斯大林式高楼", 38.4, 27.4, 4.4, 2.4), ("宫墙北段", 14.6, 18, 6, 1.2), ("宫墙角楼", 9, 22.4, 3.4, 1.8), ("宫墙西段", 10.8, 26.8, 4, 1.8), ("宫墙南段", 13.4, 30.6, 5, 1.2)],
        road=[[(0, 11), (14, 11), (17, 14), (50, 14)], [(34, 14), (34, 32), (32, 36), (32, 50)], [(34, 31), (45, 31), (50, 31)], [(45, 31), (45, 50)], [(37, 0), (37, 14)], [(32, 45), (12, 45), (6, 40), (6, 24)]],
        hero=(25.5, 29.4, 15, 9), strict=True, tall={"克里姆林宫钟楼": (8, 5.8), "国立百货商场": (7.6, 5.4), "大剧院": (8.8, 5), "斯大林式高楼": (8, 5.8), "宫墙北段": (6.6, 3), "宫墙角楼": (4.6, 4), "宫墙西段": (4.8, 3.6), "宫墙南段": (6, 2.6)}, clear=True, low=(24, 21, 13), block=(42, 20), seed=4, counts=dict(tower=10, house=22, rubble=7, frame=3),
        base=[(6, 5), (46, 27), (28, 6), (18, 42), (39, 45), (44, 6)],
        oil=[(31, 23), (13, 25.5), (3.5, 28.5), (39, 18), (24, 32)]),
    # Manhattan between the Hudson and the East River, the statue in the harbour in the south-west
    "newyork": dict(name="纽约港", land="ruins", size=(50, 50), site="纽约", city=True, landmark=["自由女神像", "克莱斯勒大厦", "帝国大厦", "布鲁克林大桥", "熨斗大厦", "中央车站", "华盛顿广场拱门"],
        line=[("water", 3, [(14.5, 0), (13.5, 16), (15, 30)]), ("water", 3, [(43, 0), (40, 16), (38, 32), (33, 50)])],
        blob=[("water", 8, 41, 13, 9), ("forest", 47, 24, 1.5, 2)], island=[(10, 40, 6, 4.4)],
        open=[(14, 10, 8, 4), (14.4, 25, 8, 4), (10, 34, 4, 10), (40.3, 19, 8, 4), (36, 40, 8, 4)],
        mark=[("自由女神像", 7.6, 41, 2, 1.6), ("自由女神像", 12.6, 41, 4, 2), ("克莱斯勒大厦", 32.8, 15, 2.6, 2.4), ("中央车站", 28.4, 13.6, 4.4, 2), ("帝国大厦", 26.8, 24, 3, 2.2), ("熨斗大厦", 26.8, 31.6, 2.8, 2),
              ("华盛顿广场拱门", 20.6, 33.6, 3.2, 1.8), ("布鲁克林大桥", 31.6, 44, 4, 1.8)],
        road=[[(0, 10), (24, 10)], [(24, 0), (24, 50)], [(24, 19), (50, 19)], [(18, 0), (18, 28), (24, 28), (32, 28), (35, 19)], [(24, 40), (50, 40)], [(35, 0), (35, 19)]],
        hero=(10.4, 41.6, 8, 5), block=(32.2, 34.6), seed=5, counts=dict(tower=16, house=14, rubble=7, frame=5),
        base=[(5, 5), (29, 6), (6, 22), (46, 13), (45, 32), (26, 46)],
        oil=[(21, 15), (31, 25), (21, 37), (39, 45), (10, 34)]),
    # tomb and fort on the southern bank of the river
    "agra": dict(name="泰姬陵畔", land="meadow", size=(50, 45), site="阿格拉", landmark=["泰姬陵", "阿格拉堡"],
        line=[("water", 3, [(0, 21), (12, 13), (24, 12), (38, 15), (50, 9)])],
        open=[(5, 18, 4, 7), (24, 12, 4, 7), (44, 12, 4, 7)],
        blob=[("forest", 34, 7, 2.5, 1.5), ("forest", 14, 36, 2.5, 2)],
        rubble=[(37, 23, 1.5, 1.2), (17, 21, 1.5, 1.1), (29.5, 34, 1.2, 1.1), (18, 30, 1.2, 1.1)],
        mark=[("泰姬陵", 33.5, 21, 5, 5), ("阿格拉堡", 14, 19, 5, 3)],
        road=[[(0, 28), (20, 27), (33, 28), (33, 45)]],
        house=[("彩色小楼", 14, 25, 2, 2), ("彩色小楼", 18, 24.5, 2, 2), ("电影院", 23, 24.8, 3, 2), ("火车站", 30, 38, 3, 2), ("棚屋群", 36, 32, 3, 2), ("砖窑", 36, 36, 3, 2)],
        base=[(8, 6), (27, 5), (45, 21), (5, 35), (23, 38), (43, 39)],
        oil=[(9, 23), (25, 20), (24, 16), (39, 29), (41, 7)]),
    # the Tiber divides the city; the arena can be entered from four sides
    "rome": dict(name="罗马斗兽场", land="ruins", size=(50, 50), site="罗马", city=True, landmark=["圣彼得大教堂", "万神殿", "斗兽场"],
        line=[("water", 3, [(16, 0), (18, 11), (12, 19), (17, 28), (14, 38), (20, 50)])],
        blob=[("wall", 36, 29, 6.5, 5.5), ("forest", 8, 28, 2, 1.5)], island=[(36, 29, 4.4, 3.4)],
        open=[(36, 29, 3, 13), (36, 29, 15, 3), (17, 8, 7, 4), (14.5, 23, 7, 4), (15, 40, 7, 4)],
        rubble=[(41, 33.5, 1.6, 1.2), (24.5, 23, 1.3, 1.1), (26, 13.8, 1.2, 1.1), (30, 37.3, 1.2, 1.1)],
        mark=[("圣彼得大教堂", 6, 18, 4, 4), ("万神殿", 22, 21.5, 3, 3), ("斗兽场", 32, 25.6, 3, 1.6)],
        road=[[(0, 23), (27, 23.8), (27, 50)], [(27, 24), (27, 17), (50, 17)], [(27, 40), (50, 40)]],
        house=[("公寓", 30, 14, 2, 2), ("公寓", 24, 28, 2, 2), ("咖啡馆", 24, 32, 2, 2), ("公寓", 41, 20, 2, 2)],
        tower=[("高楼残骸", 34, 13.8, 2, 3), ("高楼残骸", 38, 13.8, 3, 2), ("高楼残骸", 46, 20.5, 2, 3), ("高楼残骸", 34, 43, 3, 2), ("高楼残骸", 23.5, 37, 2, 3)],
        base=[(7, 7), (29, 6), (45, 9), (6, 36), (26, 45), (44, 45)],
        oil=[(35, 29), (38, 30), (20, 16), (20, 33), (45, 27)]),
    # the plateau of the Acropolis is open only to the west, as in reality
    "athens": dict(name="雅典卫城", land="canyon", size=(50, 45), site="雅典", city=True, landmark=["帕特农神庙", "宙斯神庙"],
        blob=[("cliff", 23, 19, 9, 7), ("cliff", 48, 17, 2.5, 3)], island=[(23, 19, 7.2, 5.2)], open=[(14, 19, 6, 4)],
        rubble=[(28, 21.5, 1.2, 1), (41, 27.5, 1.3, 1), (13, 33.5, 1.2, 1.1), (33, 35.5, 1.2, 1.1)],
        mark=[("帕特农神庙", 24.5, 18, 5, 3), ("宙斯神庙", 38, 25, 4, 2)],
        road=[[(0, 26), (10, 30), (26, 31), (38, 32), (50, 27)], [(37, 0), (36, 12), (36, 32)]],
        house=[("公寓", 17, 28, 2, 2), ("咖啡馆", 21, 28.3, 2, 2), ("市场", 32.5, 28, 3, 2), ("公寓", 9, 33.5, 2, 2)],
        tower=[("高楼残骸", 39.5, 8, 2, 3), ("高楼残骸", 33, 14, 2, 3), ("高楼残骸", 17, 34, 3, 2), ("高楼残骸", 42, 33.5, 2, 3), ("高楼残骸", 29, 34.5, 2, 3)],
        base=[(6, 7), (26, 5), (44, 7), (5, 36), (23, 39), (43, 40)],
        oil=[(19, 19), (23, 22), (12, 24), (33, 20), (41, 20)]),
    # the river runs north from the clock tower and then east through the bridge
    "london": dict(name="泰晤士河", land="ruins", size=(50, 50), site="伦敦", city=True, landmark=["大本钟", "圣保罗大教堂", "伦敦塔桥"],
        line=[("water", 3, [(15, 50), (13, 36), (15, 27), (25, 25), (36, 28), (50, 26)])],
        open=[(14, 40, 8, 3.4), (24.5, 25, 3.4, 8), (37, 28, 3.4, 8)],
        blob=[("forest", 7, 20, 2.5, 2)],
        rubble=[(17.5, 18.5, 1.3, 1.1), (9.5, 32.5, 1.1, 1.3), (32, 11, 1.2, 1.1), (30, 36, 1.2, 1.1)],
        mark=[("大本钟", 9.5, 29, 2, 3), ("圣保罗大教堂", 20, 16.5, 4, 4), ("伦敦塔桥", 34.6, 28, 1.6, 2), ("伦敦塔桥", 39.4, 27.7, 1.6, 2)],
        road=[[(0, 14), (24.5, 13), (50, 14)], [(24.5, 13), (24.5, 34), (37, 34), (37, 14)], [(24.5, 34), (24.5, 50)]],
        house=[("联排公寓", 12, 10.5, 2, 2), ("联排公寓", 15, 10.5, 2, 2), ("酒馆", 27.5, 16, 2, 2), ("联排公寓", 28, 37, 2, 2)],
        tower=[("高楼残骸", 28, 20, 3, 2), ("高楼残骸", 34, 17.5, 2, 3), ("高楼残骸", 40, 18, 2, 3), ("高楼残骸", 36, 10.5, 2, 3), ("高楼残骸", 34, 37, 3, 2), ("高楼残骸", 40.5, 34, 2, 3)],
        base=[(6, 7), (26, 6), (45, 8), (5, 43), (45, 40), (30, 44)],
        oil=[(31, 23), (31, 31), (20, 31), (12, 22), (45, 20)]),
    # an island: sea along two sides, a crater lake, rows of statues facing inland
    "easter": dict(name="复活节岛", land="meadow", size=(50, 45), site="复活节岛", landmark=["摩艾石像"],
        line=[("water", 4, [(0, 44), (18, 44), (32, 41), (45, 32), (49, 18), (49, 0)])],
        blob=[("cliff", 11, 34, 5, 4), ("water", 11, 34, 3, 2.2), ("cliff", 31, 19, 3, 2.5)],
        rubble=[(35.5, 33.3, 1.2, 1), (15.5, 17, 1.3, 1)],
        mark=[("摩艾石像", 44, 22, 1, 5), ("摩艾石像", 31, 35.5, 5, 1), ("摩艾石像", 17, 14, 5, 1)],
        road=[[(14, 0), (13, 9), (23, 17), (23, 28), (34, 28), (43, 12), (43, 0)]],
        house=[("木屋", 20, 19, 2, 2), ("木屋", 20, 23, 2, 2), ("木屋", 26, 25, 2, 2), ("木屋", 10.5, 4, 2, 2)],
        base=[(5, 7), (25, 6), (39, 5), (5, 22), (22, 36), (39, 27)],
        oil=[(27, 17), (13, 25), (35, 14), (29, 31), (10, 15)]),
    # the temple in its moat with gates in the west and east, the second one in the jungle north of it
    "angkor": dict(name="吴哥丛林", land="meadow", size=(50, 45), site="吴哥", landmark=["吴哥窟", "巴戎寺"],
        line=[("water", 2, [(18, 21), (38, 21), (38, 37), (18, 37), (18, 21)]), ("forest", 3, [(28, 10), (36, 14)]), ("forest", 3, [(7, 14), (13, 17)])],
        open=[(18, 29, 5, 4), (38, 29, 5, 4)],
        blob=[("forest", 28, 42, 4, 1.5)],
        rubble=[(31.5, 31, 1.4, 1.2), (24.5, 12, 1.2, 1.1)],
        mark=[("吴哥窟", 28.5, 28.5, 6, 5), ("巴戎寺", 22, 11, 4, 3)],
        road=[[(0, 30), (15, 29), (15, 0)], [(43, 45), (43, 29), (50, 28)]],
        house=[("高脚屋", 12, 24, 2, 2), ("高脚屋", 11, 32, 2, 2), ("高脚屋", 18, 6, 2, 2), ("高脚屋", 46, 32, 2, 2)],
        base=[(7, 6), (28, 5), (45, 9), (5, 22), (9, 39), (37, 41)],
        oil=[(22, 26), (34, 32), (24, 17), (43, 24), (15, 34)]),
    # the tower west of the river, the pagoda in the low old town in the north, palace and parliament in the west, the bay in the south-east
    "tokyo": dict(name="东京湾", land="ruins", size=(50, 50), site="东京", city=True, landmark=["东京塔", "浅草寺五重塔", "雷门", "皇居", "国会议事堂", "彩虹大桥", "晴空塔"],
        line=[("water", 3, [(38, 0), (37, 14), (36, 28), (36.5, 42)])],
        blob=[("water", 33.2, 48.5, 11.2, 7.5)], open=[(37, 17, 8, 4), (36.5, 28, 8, 4)],
        mark=[("东京塔", 8, 34, 2, 1.4), ("东京塔", 13.4, 33.6, 7.6, 2), ("东京塔", 20.6, 34, 3, 1.6), ("浅草寺五重塔", 28, 6.4, 3, 2), ("雷门", 32.2, 11.6, 4, 2), ("皇居", 19.4, 22, 3.6, 2.2), ("国会议事堂", 13, 24.6, 4.6, 2), ("彩虹大桥", 21, 44, 4, 1.8), ("晴空塔", 43, 14.4, 4, 1.4)],
        road=[[(0, 17), (50, 17)], [(24, 0), (24, 38)], [(24, 28), (50, 28)], [(24, 38), (0, 38)], [(12, 17), (12, 0)], [(16, 38), (16, 50)], [(47, 28), (47, 50)]],
        hero=(14, 35, 15, 9), apart=5.6, gap=5, tall={"浅草寺五重塔": (6.2, 5), "雷门": (5.6, 5), "皇居": (4.6, 5), "国会议事堂": (4.9, 5.8), "彩虹大桥": (6, 5.6), "晴空塔": (4.6, 5.2)}, clear=True, strict=True, low=(30, 8, 8), block=(42.4, 37.8), seed=268, counts=dict(tower=11, house=16, rubble=6, frame=2),
        base=[(6, 6), (44, 6), (5, 24), (45, 25), (31, 34), (7, 45)],
        oil=[(22, 27.5), (24, 11.5), (17.5, 27.5), (26, 21.5), (20, 45.5)]),
    # hotel and arch on the western bank, the stadium on its island, the tower on the eastern bank
    "pyongyang": dict(name="平壤大同江", land="ruins", size=(50, 50), site="平壤", city=True, landmark=["柳京饭店", "平壤凯旋门", "五一体育场", "主体思想塔", "人民大学习堂"],
        line=[("water", 3, [(42, 0), (34, 12), (28, 24), (23, 36), (14, 50)])],
        blob=[("water", 34, 12.8, 8, 6.8), ("forest", 46, 44, 1.6, 1.2), ("forest", 4, 32, 1.5, 2), ("forest", 46.4, 17.4, 2, 1.2)], island=[(34, 13, 5.8, 4.8)],
        open=[(27.6, 14.6, 5, 2.6), (40.8, 14.6, 5, 2.6), (29.5, 21, 9, 4), (21.5, 40, 10, 4), (40.5, 3, 9, 4)],
        mark=[("柳京饭店", 4.6, 24, 3, 1.6), ("柳京饭店", 9.8, 23.6, 5.6, 2.4), ("柳京饭店", 15, 24, 3, 1.6), ("平壤凯旋门", 21, 14.6, 4.6, 2), ("五一体育场", 34, 11.4, 5, 2.4), ("主体思想塔", 29.4, 34.4, 4, 2), ("人民大学习堂", 18.4, 32, 4.4, 2)],
        road=[[(17, 0), (17, 18)], [(0, 17), (17, 17), (19, 21), (50, 21)], [(12, 29), (12, 40), (8, 50)], [(12, 40), (50, 40)], [(39, 21), (39, 50)], [(34, 3), (50, 3)], [(25.6, 21), (25.6, 16.4), (27, 14.6), (41, 14.6), (42.2, 16.4), (42.2, 21)]],
        hero=(9.8, 25.4, 15, 9), tall={"平壤凯旋门": (6.6, 5), "五一体育场": (7.2, 4.6), "主体思想塔": (6.4, 5.4), "人民大学习堂": (7.4, 5)}, clear=True, strict=True, low=(0, 0, 0), block=(34, 26.5), seed=6, counts=dict(tower=14, house=16, rubble=7, frame=4),
        base=[(6, 7), (45, 10), (25, 6), (45, 29), (32, 46), (6, 38)],
        oil=[(31.5, 24), (33.8, 16.6), (35, 5.6), (20, 37.4), (22, 43)]),
    # the coast runs from northeast to southwest, the hotel on its island before it, tower, museum and frame inland along the main road (Sheikh Zayed Road)
    "dubai": dict(name="迪拜海岸", land="ruins", size=(50, 50), site="迪拜", city=True, far=16, landmark=["哈利法塔", "帆船酒店", "迪拜之框", "未来博物馆"],
        line=[("water", 6, [(8.6, 0), (7, 6), (7.4, 12), (5.6, 17), (5.9, 22), (4.8, 26), (6.4, 31), (6.8, 34.6), (3.4, 40), (2.6, 44), (-.5, 50)]), ("water", 9.5, [(1, 0), (1, 40)])], blob=[], island=[(4, 33, 3.5, 3.5)],
        open=[(8.6, 34, 9, 3)],
        mark=[("哈利法塔", 25, 24.4, 5.4, 2.4), ("哈利法塔", 32, 24.2, 7, 1.6), ("帆船酒店", 4, 31.7, 4, 1.8), ("迪拜之框", 39, 6.2, 4.4, 1.6), ("未来博物馆", 30, 10.6, 4.4, 2), ("地铁站", 21.8, 40.6, 4, 1.6)],
        road=[[(25, 0), (25, 14)], [(21, 14), (37, 14)], [(21, 14), (21, 34)], [(4, 34), (21, 34)], [(18, 34), (18, 50)], [(37, 14), (37, 37)], [(37, 22), (50, 22)], [(18, 37), (50, 37)], [(37, 37), (37, 50)]],
        hero=(29, 24.6, 14.4, 9), apart=5.6, prize=[(4.8, 35.3), (45.5, 42.5)], tall={"帆船酒店": (5.4, 6.4), "迪拜之框": (5.4, 6), "未来博物馆": (5.6, 4.8), "地铁站": (5, 3.4)}, clear=True, strict=True, low=(0, 0, 0), block=(30.6, 31.8), seed=131, counts=dict(tower=12, house=12, rubble=6, frame=1),
        base=[(18, 7), (44, 13), (15, 24), (44, 30), (30, 45), (11, 43)],
        oil=[(34, 11.5), (26.5, 28), (22.5, 45.5), (24, 33), (33.5, 30.5)]),
}
# where the landmarks are, latitude and longitude: only neighbours may share a map, and they have to lie in the right direction from each other
REAL = {"毛主席纪念堂": (39.9012, 116.3915), "雷门": (35.7111, 139.7964), "熨斗大厦": (40.7411, -73.9897), "中央车站": (40.7527, -73.9772), "华盛顿广场拱门": (40.7312, -73.9971), "故宫角楼": (39.9224, 116.4018), "天安门": (39.9087, 116.3975), "故宫": (39.9163, 116.3972), "人民大会堂": (39.9033, 116.3875), "国家博物馆": (39.9051, 116.4013), "天坛": (39.8822, 116.4066), "人民英雄纪念碑": (39.9032, 116.3915),
        "吉萨金字塔群": (29.9760, 31.1308), "狮身人面像": (29.9753, 31.1376), "埃菲尔铁塔": (48.8584, 2.2945), "凯旋门": (48.8738, 2.2950), "巴黎圣母院": (48.8530, 2.3499), "卢浮宫": (48.8606, 2.3376), "荣军院": (48.8550, 2.3125),
        "大鸟居": (34.2973, 132.3181), "五重塔": (34.2970, 132.3203), "基督像": (-22.9519, -43.2105), "糖面包山": (-22.9486, -43.1566), "马拉卡纳球场": (-22.9121, -43.2302),
        "斯大林式高楼": (55.7470, 37.6427), "克里姆林宫钟楼": (55.7525, 37.6215), "圣瓦西里大教堂": (55.7525, 37.6231), "大剧院": (55.7601, 37.6186), "自由女神像": (40.6892, -74.0445), "克莱斯勒大厦": (40.7516, -73.9755),
        "泰姬陵": (27.1751, 78.0421), "阿格拉堡": (27.1795, 78.0211), "圣彼得大教堂": (41.9022, 12.4539), "万神殿": (41.8986, 12.4769), "斗兽场": (41.8902, 12.4922),
        "帕特农神庙": (37.9715, 23.7267), "宙斯神庙": (37.9693, 23.7331), "大本钟": (51.5007, -0.1246), "圣保罗大教堂": (51.5138, -0.0984), "伦敦塔桥": (51.5055, -0.0754),
        "吴哥窟": (13.4125, 103.8670), "巴戎寺": (13.4412, 103.8590), "柳京饭店": (39.0364, 125.7306), "平壤凯旋门": (39.0447, 125.7531), "五一体育场": (39.0496, 125.7753), "主体思想塔": (39.0176, 125.7637), "皇居": (35.6852, 139.7528), "国会议事堂": (35.6759, 139.7449), "彩虹大桥": (35.6366, 139.7631), "国立百货商场": (55.7547, 37.6215), "人民大学习堂": (39.0200, 125.7527), "哈利法塔": (25.1972, 55.2744), "帆船酒店": (25.1412, 55.1853), "迪拜之框": (25.2354, 55.3003), "未来博物馆": (25.2192, 55.2820),
        "帝国大厦": (40.7484, -73.9857), "布鲁克林大桥": (40.7061, -73.9969), "晴空塔": (35.7101, 139.8107), "东京塔": (35.6586, 139.7454), "浅草寺五重塔": (35.7148, 139.7967)}
FAR = 15        # kilometres between two landmarks of a map
# the maps to be made first; the others stay drafts
FIRST = ["beijing", "newyork", "tokyo", "moscow", "pyongyang", "dubai", "paris"]
HOUSES = {"beijing": ["居民楼", "商铺"], "newyork": ["公寓", "餐车餐厅"], "tokyo": ["杂居楼", "住宅", "便利店"], "moscow": ["板楼", "木屋"], "pyongyang": ["居民楼", "平房"], "paris": ["奥斯曼公寓", "老房子"], "dubai": ["别墅", "公寓楼"]}
COMPARED = {}
# what every base must have, from the 15 original maps: steps to the next base, free cells within 8 cells, share of the land, oil within 10 and 16 steps, all oil that is nearest, steps to a bunker
LIMITS = [("neighbour", 18, 99), ("room", 110, 999), ("land", 10, 24), ("oil10", 2, 5), ("oil16", 4, 9), ("oil", 4, 9), ("bunker", 2, 16)]


def settle_town(key, p):
    """Buildings as in MLTI_01 and MLTI_13: loose along the roads, about four cells apart and never in rows, some alone in the open, one tight block of high-rises."""
    w, h = p["size"]
    r = np.random.default_rng(p["seed"])
    p.update(house=[], tower=[], rubble=[])
    kind, blocked = grid(p)
    a, b = p["block"]
    p["tower"] = [("高楼残骸", a + x, b + y, 1.6, 1.8) for x, y in ((-2, -1), (0, -1.6), (-.6, .9), (1.6, .5))]
    done = [(m[1], m[2], max(m[3:5]) / 2 + 2.2) for m in p["mark"]] + [(a, b, 4)] + [(x, y, 5.6) for x, y in p["base"]] + [(x, y, 2) for x, y in p["oil"]]
    if "hero" in p: done += [(p["hero"][0] + d, p["hero"][1] - 2, p["hero"][2] / 4 + 2.4) for d in (-p["hero"][2] / 3, 0, p["hero"][2] / 3)]
    counts = p.get("counts") or dict(tower=11, house=20, rubble=7, frame=4)
    for what, n in counts.items():
        size = dict(tower=(1.8, 2), house=(1.7, 1.5), rubble=(1.6, 1.4), frame=(1.2, 1.4))[what]
        tries = 0
        while n and tries < 6000:
            tries += 1
            x, y = r.uniform(1.5, w - 1.5), r.uniform(1.5, h - 1.5)
            road = min(way_to(q, x, y) for q in p["road"])
            if not (2 <= road <= (3.2 if what != "rubble" else 9)): continue
            if what in ("tower", "frame") and "low" in p and np.hypot(x - p["low"][0], y - p["low"][1]) < p["low"][2]: continue
            if any(abs(x - c) <= d[0] / 2 and abs(y - e) <= d[1] / 2 for _, c, e, *d in p.get("area", [])): continue
            if p.get("clear") and what != "rubble" and any(way_to(q, x + u, y - v) < .9 for q in p["road"] for u in (-.9, .9) for v in np.arange(0, 5.1 if what in ("tower", "frame") else 2.2, .5)): continue
            if any(np.hypot(x - c, y - e) < g + (1.3 if g < 3 else 1) for c, e, g in done): continue
            if blocked[max(int(y - 2), 0):int(y + 2) + 1, max(int(x - 2), 0):int(x + 2) + 1].any(): continue
            if p.get("gap") and what in ("tower", "frame") and any(abs(x - t[1]) < 2.4 and abs(y - t[2]) < p["gap"] for t in p["tower"]): continue       # one behind the other they look stacked
            done.append((x, y, 2.2)); n -= 1
            x, y = round(x, 1), round(y, 1)
            if what == "rubble": p["rubble"].append((x, y, size[0] / 2 + .2, size[1] / 2 + .2))
            elif what == "house": p["house"].append((HOUSES[key][n % len(HOUSES[key])], x, y, *size))
            else: p["tower"].append(("高楼残骸", x, y, *size))
        if n: print("  %s: %d %s without a place" % (key, n, what))


def towers(p):
    """Every big city needs wrecks of high-rises along its streets, open country has none."""
    n = len(p.get("tower", []))
    if "low" in p and any(np.hypot(t[1] - p["low"][0], t[2] - p["low"][1]) < p["low"][2] for t in p["tower"]): return ["high-rise where none is allowed"]
    return ["too few high-rises"] if p.get("city") and n < 5 else ["high-rises in open country"] if n and not p.get("city") else []


def way_to(points, x, y):
    """Distance to the middle of a road."""
    best = np.inf
    for (a, b), (c, d) in zip(points, points[1:]):
        t = np.clip(((x - a) * (c - a) + (y - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1)
        best = np.minimum(best, np.hypot(x - a - t * (c - a), y - b - t * (d - b)))
    return best


def ways(blocked, a, b):
    """Steps from a place to every cell."""
    h, w = blocked.shape
    way = np.full((h, w), np.inf)
    todo = [(min(int(b), h - 1), min(int(a), w - 1))]
    way[todo[0]] = 0
    for v, u in todo:
        for t, s in ((v + 1, u), (v - 1, u), (v, u + 1), (v, u - 1)):
            if 0 <= t < h and 0 <= s < w and not blocked[t, s] and way[t, s] == np.inf: way[t, s] = way[v, u] + 1; todo.append((t, s))
    return way


def behind(p, x, y):
    """Is this place behind a ruin? The pictures are taller than the ground they stand on; `tall` gives width and height for each landmark."""
    tall = p["tall"]
    boxes = [(m[1], m[2] + m[4] / 2 + .3, *tall[m[0]]) for m in p["mark"] if m[0] in tall]
    if "hero" in p: boxes.append((p["hero"][0], p["hero"][1] + 1.4, p["hero"][2], p["hero"][2] * .56))
    boxes += [(q[1], q[2] + q[4] / 2 + .4, 2.8, 5.6) for q in p["tower"]] + [(q[1], q[2] + q[4] / 2 + .4, 2.4, 2.8) for q in p["house"]]
    for k, _, points in p.get("line", []):          # the pieces of a town wall
        if k == "wall": boxes += [(a + t * (c - a), b + t * (d - b) + .9, 3.8, 3.2) for (a, b), (c, d) in zip(points, points[1:]) for t in (.2, .5, .8)]
    if p.get("gap"): boxes.append((p["block"][0], p["block"][1] + 2.4, 5.6, 5))
    if p.get("strict"): boxes += [(a, b + d, 2.4, 2.2) for a, b, _, d in p["rubble"]]
    return any(abs(x - a) < w / 2 + .5 and b - h - .5 < y < b + .5 for a, b, w, h in boxes)


def supply(p, blocked):
    """Every base gets the same: two deposits for its rigs, some of its own outside and a bunker. The rest of the bunkers stands at the contested oil."""
    w, h = p["size"]
    field = [ways(blocked, *b) for b in p["base"]]
    good = [(x / 2, y / 2) for y in range(3, 2 * h - 2) for x in range(3, 2 * w - 2)
            if not blocked[int(y / 2 - 1):int(y / 2 + .9) + 1, int(x / 2 - 1):int(x / 2 + .9) + 1].any() and min(way_to(r, x / 2, y / 2) for r in p["road"]) >= 1.7]
    if "tall" in p: good = [s for s in good if not behind(p, *s)]
    done, rigs, bunkers = [], [], []
    at = lambda f, s: f[int(s[1]), int(s[0])]

    def take(places, order, gap):
        places = [s for s in places if all(np.hypot(s[0] - c, s[1] - d) >= gap for c, d in done)]
        if not places: return None
        done.append(min(places, key=order))
        return done[-1]

    contested = []
    for a, b in p["oil"]:
        contested.append(take(good, lambda s: np.hypot(s[0] - a, s[1] - b), 3))
        if np.hypot(contested[-1][0] - a, contested[-1][1] - b) > 2.5: print("  oil moved from", (a, b), "to", contested[-1])
    own, each = [], 3 if p["land"] == "ruins" else 2       # the base file of the ruins has six deposits more
    ashore = [s for s in good if all(((s[0] - a) / rx) ** 2 + ((s[1] - b) / ry) ** 2 > 1.2 for a, b, rx, ry in p.get("island", []))]       # an island belongs to nobody
    mine = lambda i: [s for s in ashore if at(field[i], s) + 4 <= min(at(f, s) for j, f in enumerate(field) if j != i)]
    if p.get("gap"): ashore = [s for s in ashore if all(np.hypot(s[0] - a, s[1] - b) >= 4 for a, b in p["base"])]       # none among the buildings of a base
    inner = lambda i: [s for s in mine(i) if 4 <= at(field[i], s) <= 7 and np.hypot(s[0] - p["base"][i][0], s[1] - p["base"][i][1]) >= 4]
    for i in range(6):
        for _ in range(2): rigs.append(take(inner(i), lambda s: -min([np.hypot(s[0] - a, s[1] - b) for a, b in done[-1:]] + [6]), 4))
    for n in range(each):
        for i in range(6): own.append(next((q for q in (take(mine(i), lambda s: abs(at(field[i], s) - (10, 13, 15)[n]), gap) for gap in (5, 4, 3)) if q), None))
    for i in range(6): bunkers.append(take([s for s in good if at(field[i], s) + 2 <= min(at(f, s) for j, f in enumerate(field) if j != i)], lambda s: abs(at(field[i], s) - 9), 2.5))
    away = [s for s in good if all(np.hypot(s[0] - a, s[1] - b) >= p.get("apart", 0) for a, b in p["base"])]       # no bunker inside a base
    prize = p.get("prize", [])       # bunkers far out, one for each side, instead of the last ones in the middle
    for a, b in prize: bunkers.append(take([(a, b)], lambda s: 0, 0) if any(((a - x) / rx) ** 2 + ((b - y) / ry) ** 2 < 1 for x, y, rx, ry in p.get("island", [])) else take(away, lambda s: np.hypot(s[0] - a, s[1] - b), 3))
    for a, b in (contested + [(w / 2, h / 2)])[:6 - len(prize)]: bunkers.append(take(away, lambda s: abs(np.hypot(s[0] - a, s[1] - b) - 4), 3))
    p["contested"], p["rigs"], p["own"], p["bunkers"] = contested, rigs, own, bunkers


SIDE = (0, 1, 0, 1, 1, 0)       # Survivors and Evolved at the six starting positions of the base file; in Kaos Mode the same faction is the same side


def alone(between):
    """No base may be cut off from its side: at most one enemy nearer than its nearest ally, and that ally not more than half as far again as the nearest enemy."""
    wrong = []
    for i, row in enumerate(between):
        ally = min(row[j] for j in range(6) if j != i and SIDE[j] == SIDE[i])
        enemy = sorted(row[j] for j in range(6) if SIDE[j] != SIDE[i])
        if enemy[1] < ally or ally > 1.5 * enemy[0]: wrong.append("base %d alone: ally %.0f, enemies %.0f and %.0f steps" % (i + 1, ally, enemy[0], enemy[1]))
    return wrong


def uneven(oil):
    """The oil of the bases and sides, from the steps of every base to every deposit. The original maps are looser: fourth deposit at 8 to 21 steps, sides up to 5 apart."""
    wrong, steps, within = [], np.sort(oil, 1), (oil <= 16).sum(1)
    for i in range(6):
        for n, far in ((2, 9), (3, 12), (4, 15)):
            if steps[i, n - 1] > far: wrong.append("base %d: deposit %d only after %.0f steps" % (i + 1, n, steps[i, n - 1]))
    if np.ptp(within) > 3: wrong.append("oil within 16 steps from %d to %d" % (within.min(), within.max()))
    lead = oil[np.array(SIDE) == 0].min(0) - oil[np.array(SIDE) == 1].min(0)       # negative: nearer to the Survivors
    if abs((lead < 0).sum() - (lead > 0).sum()) > 3: wrong.append("oil nearer to one side: %d to %d" % ((lead < 0).sum(), (lead > 0).sum()))
    middle = lead[abs(lead) <= 7]
    if len(middle) < 3: wrong.append("only %d deposits between the sides" % len(middle))
    if abs((middle < 0).sum() - (middle > 0).sum()) > 2: wrong.append("the oil in the middle leans to one side")
    return wrong


def draws(between, oil):
    """A game has one to three players on each side, at positions drawn by lot: every one of the 49 draws has to be playable. The original maps are looser: enemies from 9 steps,
    a player alone with the second enemy from 15, with five times the oil of the other in a duel."""
    from itertools import combinations
    wrong, sides = [], [[i for i in range(6) if SIDE[i] == s] for s in (0, 1)]
    some = lambda s: [c for n in (1, 2, 3) for c in combinations(s, n)]
    for i in sides[0]:
        for j in sides[1]:
            if between[i, j] < 20: wrong.append("bases %d and %d are enemies %.0f steps apart" % (i + 1, j + 1, between[i, j]))
            a, b = (oil[i] < oil[j]).sum(), (oil[j] < oil[i]).sum()
            if max(a, b) > 2.5 * min(a, b): wrong.append("duel of base %d and %d: oil %d to %d" % (i + 1, j + 1, a, b))
    for own, other in (sides, sides[::-1]):
        for i in own:
            second = sorted(between[i, j] for j in other)[1]
            if second < 30: wrong.append("base %d on its own between two enemies, the second %.0f steps away" % (i + 1, second))
    cut = total = 0
    for a in some(sides[0]):
        for b in some(sides[1]):
            for own, other in ((a, b), (b, a)):
                for i in own:
                    total += 1
                    enemy = sorted(between[i, j] for j in other)
                    if len(own) > 1 and len(enemy) > 1:
                        ally = min(between[i, j] for j in own if j != i)
                        cut += enemy[1] < ally and ally > 1.5 * enemy[0]
    if cut > .05 * total: wrong.append("a base cut off from its side in %.0f%% of the draws" % (100 * cut / total))
    return wrong


def measure(blocked, bases, oils, bunkers):
    """What decides whether a map is fair, for each base."""
    h, w = blocked.shape
    y, x = np.mgrid[:h, :w] + .5
    blocked = blocked.copy()
    for a, b in bases + oils + bunkers: blocked[min(int(b), h - 1), min(int(a), w - 1)] = False
    field = np.array([ways(blocked, *b) for b in bases])
    at = lambda places: np.array([[f[min(int(b), h - 1), min(int(a), w - 1)] for a, b in places] for f in field])
    between = at(bases); np.fill_diagonal(between, np.inf)
    ok, owner, oil = np.isfinite(field.min(0)), field.argmin(0), at(oils)
    measure.between, measure.oil = between, oil
    return dict(neighbour=between.min(1), room=np.array([(~blocked & (np.hypot(x - a, y - b) < 8)).sum() for a, b in bases]),
                land=np.array([100 * ((owner == i) & ok).sum() / ok.sum() for i in range(6)]), oil10=(oil <= 10).sum(1), oil16=(oil <= 16).sum(1),
                oil=np.bincount(oil.argmin(0), minlength=6), bunker=at(bunkers).min(1))


def real(p):
    """Compares distance and direction of every two landmarks with reality."""
    wrong, where, widest = [], {n: np.mean([m[1:3] for m in p["mark"] if m[0] == n], 0) for n in p["landmark"]}, 0
    for i, n in enumerate(p["landmark"]):
        for k in p["landmark"][:i]:
            (a, b), (c, d) = REAL[n], REAL[k]
            north, east = (c - a) * 111.2, (d - b) * 111.2 * np.cos(np.radians(a))
            x, y = where[k] - where[n]
            turn = np.degrees(np.arctan2(east, north) - np.arctan2(x, -y))
            widest = max(widest, np.hypot(north, east))
            if np.hypot(north, east) > p.get("far", FAR): wrong.append("%s and %s are %.0f km apart" % (n, k, np.hypot(north, east)))
            if abs((turn + 180) % 360 - 180) > 50: wrong.append("%s lies in the wrong direction from %s" % (k, n))
    p["widest"] = widest
    return wrong


def sensible(p, kind):
    """Only the landmarks of the place, ordinary buildings beside a road, nothing on top of something else."""
    w, h = p["size"]
    wrong = ["landmarks do not match"] if {m[0] for m in p["mark"] if not m[0].startswith(("宫墙", "地铁站"))} != set(p["landmark"]) else []
    names = [m[0] for m in p["mark"] if m[0] != p["mark"][0][0]]
    wrong += ["%s more than once" % n for n in sorted(set(names)) if names.count(n) > 1]
    y, x = np.mgrid[:4 * h, :4 * w] / 4 + .125
    road = np.minimum.reduce([way_to(r, x, y) for r in p["road"]])
    solid = np.repeat(np.repeat(kind != "", 4, 0), 4, 1)
    if (solid & (road < .5)).any(): wrong.append("road blocked at %s" % (np.argwhere(solid & (road < .5))[0][::-1] / 4))
    used = np.zeros(road.shape, bool)
    for m in p["mark"]: used |= (abs(x - m[1]) < m[3] / 2) & (abs(y - m[2]) < m[4] / 2)
    if (used & (road < .75)).any(): wrong.append("landmark on the road")
    wrong += real(p) + towers(p)
    for n, a, b, dx, dy in p["house"] + p.get("tower", []):
        here = (abs(x - a) < dx / 2) & (abs(y - b) < dy / 2)
        if (here & (road < .75)).any(): wrong.append("%s %s on the road" % (n, (a, b)))
        if road[here].min() > 3 and "block" not in p: wrong.append("%s %s away from the road" % (n, (a, b)))
        if (here & (used | solid)).any(): wrong.append("%s %s on something else" % (n, (a, b)))
        used |= here
    return wrong


def grid(p):
    """What is not passable, and the kind of landscape in every cell for the picture."""
    w, h = p["size"]
    y, x = np.mgrid[:h, :w] + .5
    kind = np.full((h, w), "", object)
    for k, width, points in p.get("line", []):
        for (a, b), (c, d) in zip(points, points[1:]):
            t = np.clip(((x - a) * (c - a) + (y - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1)
            kind[np.hypot(x - a - t * (c - a), y - b - t * (d - b)) <= width / 2 + .2] = k
    for k, a, b, rx, ry in p.get("blob", []): kind[((x - a) / rx) ** 2 + ((y - b) / ry) ** 2 <= 1] = k
    for a, b, rx, ry in p.get("island", []): kind[((x - a) / rx) ** 2 + ((y - b) / ry) ** 2 <= 1] = ""
    for a, b, rx, ry in p.get("rubble", []): kind[((x - a) / rx) ** 2 + ((y - b) / ry) ** 2 <= 1] = "rubble"
    for a, b, dx, dy in p.get("open", []): kind[(abs(x - a) <= dx / 2) & (abs(y - b) <= dy / 2)] = ""
    blocked = kind != ""
    for _, a, b, dx, dy in p["mark"] + p.get("house", []) + p.get("tower", []): blocked |= (abs(x - a) <= dx / 2) & (abs(y - b) <= dy / 2)
    return kind, blocked


def check(key, p):
    w, h = p["size"]
    if "block" in p: settle_town(key, p)
    kind, blocked = grid(p)
    wrong = sensible(p, kind)
    for i, (a, b) in enumerate(p["base"]):
        if min(a, b, p["size"][0] - a, p["size"][1] - b) < 4: wrong.append("base %d too close to the edge" % (i + 1))
        if blocked[max(b - 3, 0):b + 3, max(a - 3, 0):a + 3].any(): wrong.append("base %d on something" % (i + 1))
    supply(p, blocked)
    wide = ~(blocked[:-1, :-1] | blocked[1:, :-1] | blocked[:-1, 1:] | blocked[1:, 1:])      # upper left corners of free squares of 2 x 2
    everything = p["contested"] + p["rigs"] + p["own"]
    if None in everything + p["bunkers"]: return print(key, "no room for oil or bunkers", [k for k in ("contested", "rigs", "own", "bunkers") if None in p[k]], wrong) or kind
    for i, (a, b) in enumerate(p["base"]):
        way = ways(~wide, a, b)
        if any(way[min(int(d), h - 2), min(int(c), w - 2)] == np.inf for c, d in p["base"]): wrong.append("no way from base %d" % (i + 1))
    m = measure(blocked, p["base"], everything, p["bunkers"])
    for what, low, high in LIMITS:
        for i, v in enumerate(m[what]):
            if not low <= v <= high: wrong.append("base %d: %s %.0f" % (i + 1, what, v))
    wrong += alone(measure.between) + uneven(measure.oil) + draws(measure.between, measure.oil)
    p["measure"] = m
    a = type("", (), {"blocked": blocked})
    found = sorted(((M.likeness(a, b), n) for n, b in COMPARED.items()), reverse=True, key=lambda f: f[0])[0]
    COMPARED[key] = a
    if found[0] > M.ALIKE: wrong.append("too much like " + found[1])
    print("%-10s blocked %2.0f%%, landmarks within %.1f km, most alike %s %.0f%%  %s" % (key, 100 * blocked.mean(), p["widest"], found[1], 100 * found[0], "; ".join(wrong) or "ok"))
    print("          ", "  ".join("%s %s" % (k, " ".join("%.0f" % v for v in m[k])) for k in m))
    return kind


def shell(x, y, dx, dy, colour):
    """A building as a ruin: its outline with corners missing."""
    r = np.random.default_rng(int(x * 100 + y * 7))
    points = []
    for a, b, c, d in ((0, 0, 1, 0), (1, 0, 1, 1), (1, 1, 0, 1), (0, 1, 0, 0)):
        for t in np.arange(0, 1, .2):
            deep = r.random() * .3
            u, v = a + t * (c - a), b + t * (d - b)
            points.append("%.2f,%.2f" % (x + (u - .5) * dx * (1 - deep), y + (v - .5) * dy * (1 - deep)))
    return '<polygon points="%s" fill="%s" stroke="#3b2a1e" stroke-width=".2"/>' % (" ".join(points), colour)


def svg(p, kind):
    w, h = p["size"]
    out = ['<svg viewBox="0 0 %d %d"><rect width="%d" height="%d" fill="%s"/>' % (w, h, w, h, COLOURS[p["land"]])]
    for y, x in np.argwhere(kind != ""): out.append('<rect x="%d" y="%d" width="1.03" height="1.03" fill="%s"/>' % (x, y, SOLID[kind[y, x]]))
    chips = np.random.default_rng(1)
    for y, x in np.argwhere(kind == "rubble"):
        for a, b, c in chips.random((4, 3)): out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#a89a84"/>' % (x + a * .7, y + b * .7, .15 + c * .25, .15 + c * .2))
    for name, a, b, dx, dy in p.get("area", []): out.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#a08c78"/><text x="%s" y="%s" font-size="1.4" fill="#fff">%s</text>' % (a - dx / 2, b - dy / 2, dx, dy, a, b + .5, name))
    for r in p["road"]: out.append('<polyline points="%s" fill="none" stroke="#5b5651" stroke-width="1.1" stroke-linejoin="round" stroke-dasharray="7 .5 11 .4 4 .9"/>' % " ".join("%s,%s" % q for q in r))
    for a, b in p["rigs"] + p["own"]: out.append('<circle cx="%s" cy="%s" r=".7" fill="#111"/>' % (a, b))
    for a, b in p["contested"]: out.append('<circle cx="%s" cy="%s" r=".85" fill="#111" stroke="#ffb52e" stroke-width=".4"/>' % (a, b))
    for a, b in p["bunkers"]: out.append('<rect x="%s" y="%s" width="1.4" height="1.4" fill="#25c4e8" stroke="#10343d" stroke-width=".2"/>' % (a - .7, b - .7))
    for i, (a, b) in enumerate(p["base"]):
        out.append('<circle cx="%d" cy="%d" r="2.4" fill="none" stroke="#fff" stroke-width=".35"/><text x="%d" y="%.1f" font-size="2.4" fill="#fff">%d</text>' % (a, b, a, b + .85, i + 1))
    for name, a, b, dx, dy in p["house"]: out.append(shell(a, b, dx, dy, "#c08f6a"))
    for name, a, b, dx, dy in p.get("tower", []): out.append(shell(a, b, dx, dy, "#8fa0a6"))
    for name, a, b, dx, dy in p["mark"]: out.append(shell(a, b, dx, dy, "#e9dfc4"))
    seen = set()
    for name, a, b, dx, dy in p["mark"] + p["house"] + p.get("tower", []):
        if name in seen: continue
        seen.add(name)
        a = min(max(a, .75 * len(name) + .3), w - .75 * len(name) - .3)
        out.append('<text x="%s" y="%s" font-size="1.4" fill="#fff" stroke="#2a221a" stroke-width=".4" paint-order="stroke">%s</text>' % (a, b + dy / 2 + 1.5, name))
    return "".join(out) + "</svg>"


print("original maps, lowest and highest value of a base:")
originals = []
for path in sorted(glob.glob(M.K.R + "bin/LEVELS/640/[Mm][Ll][Tt][Ii]_*.[Ll][Vv][Ll]")):
    name = os.path.basename(path)[:-4].lower()
    COMPARED[name] = level = M.Level(name)
    if name < "mlti_16":
        spots = lambda kind: [(q[1] / M.C, q[2] / M.C) for q in level.places() if q[0] == kind]
        originals.append(measure(level.blocked, spots(M.START), spots(M.OIL), spots(M.BUNKER)))
for k in originals[0]: print("   %-10s" % k, " ".join("%.0f-%.0f" % (min(m[k]), max(m[k])) for m in originals))
print()
drawn = {k: svg(p, check(k, p)) for k, p in PLANS.items()}
for file, keys in (("plans", FIRST), ("plans-later", [k for k in PLANS if k not in FIRST])):
    cards = "".join("<figure><figcaption>%d. %s（%s）</figcaption>%s</figure>" % (i + 1, PLANS[k]["name"], PLANS[k]["site"], drawn[k]) for i, k in enumerate(keys))
    with open(HERE + "/%s.html" % file, "w") as f:
        f.write('<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><title>名胜地图布局</title><style>body{margin:0;padding:12px;background:#211c17;color:#eee;'
                'font-family:"PingFang SC","Microsoft YaHei",sans-serif}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:12px}figure{margin:0}'
                'figcaption{font-size:18px;margin:4px 0}svg{width:100%%;display:block}text{text-anchor:middle}</style>'
                '<p>白圈数字：六个出生点。黑点：各基地自己的油井。黄圈黑点：中间争夺的油井。青色方块：科技碉堡。浅色方块：名胜，同一张图里的在现实中也相邻。棕色方块：当地普通建筑。蓝灰方块：残破的高楼，只在大城市。灰线：道路。深褐碎块：倒塌的废墟，不能通行。所有建筑都是残骸。</p><main>%s</main></html>' % cards)
