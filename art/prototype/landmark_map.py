"""Builds a Kaos Mode map with ruined landmarks from a plan in art/design/maps/landmarks/: level file, HD pack, preview.

    python art/design/maps/landmarks/one.py beijing     from the repository root: checks the plan
    python art/design/maps/landmarks/mock.py beijing    the drawings of the ruins, how they lean and how deep they sit
    python art/prototype/landmark_map.py mlti_18        writes bin/LEVELS/640/MLTI_18.LVL, bin/HD/mlti_18.hdm and map.jpg
    python art/prototype/landmark_map.py mlti_18 layout only where everything stands, in seconds
    python art/prototype/landmark_map.py mlti_18 oil    only what the deposits of the finished level hold
    python art/prototype/landmark_map.py mlti_18 feet   only what houses and wrecks of the finished level block, without the pictures

Ground, roads, houses and trees are cells of finished maps as in make_map.py. Only tiles that a landmark, its shadow, the square or a road
end changes are new: they go into the pack as pictures of its own, and in the colours of the level's palette into the level file, for the game without HD.
"""
import json, os, struct, subprocess, sys
from collections import Counter
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, HERE + "/../design/maps/landmarks"]
import kknd_assets as K
import make_map as M
import repaint_map as R
import ground as soils
import river
import reuse_map as U
import ruins

C, Z, HT = 64, 256, U.HT        # a cell in original and in HD pixels, a tile in HD pixels
PLANS = K.R + "art/prototype/out/landmarks/"
A, B = "mlti_13", "mlti_01"     # the original maps with ruined cities

# map, row and column, height and width in cells; then row of the foot and column of the middle within the piece
WHITE, ORANGE, DARK = (A, 10, 21, 3, 2, 1.96, .8), (A, 48, 16, 2, 2, 1.55, 1.2), (A, 36, 13, 3, 2, 2.66, 1)
GREEN, SHOP, TALL = (A, 38, 10, 3, 2, 2.5, 1), (A, 36, 42, 2, 2, 1.4, .8), (A, 27, 2, 4, 3, 3, 1.4)
HUT, ROOF, HUTS = (A, 41, 29, 2, 3, 1.95, 1.6), (A, 44, 0, 3, 3, 2.5, 1.2), (A, 38, 2, 3, 3, 2.7, 1.4)
HOUSES, RUBBLE = [WHITE, DARK, ORANGE, GREEN, WHITE, SHOP, DARK], [HUT, ROOF, HUTS]
TREES = (B, 26, 0, 3, 4, 2.5, 1.8)
# high-rises; two that look alike share the last value
TOWERS = [(A, 2, 6, 4, 2, 2.9, 1.1, "brown"), (A, 18, 20, 4, 2, 2.9, .9, "green"), (A, 12, 17, 3, 3, 2, .9, "dark"), (A, 27, 32, 3, 2, 2.9, .85, "grey"),
          (A, 17, 5, 5, 3, 3.9, 1.7, "white"), (A, 16, 11, 6, 3, 4, 1.3, "leaning"), (A, 0, 44, 3, 2, 2.4, .9, "green")]
# The houses of the original are too bright and clean beside the weathered landmarks: their places and what is passable stay, the picture comes from
# art/design/scenery/houses/. Row and column of the piece: sheet, number, column of the middle, row of the foot, width in cells, lean
AGED = {(10, 21): ("small", 0, .85, 2, 1.7, 3), (48, 16): ("small", 1, 1.25, 1.62, 1.6, -3), (36, 13): ("small", 2, 1, 2.68, 2.1, 2), (38, 10): ("small", 3, 1, 2.6, 2, -2),
        (36, 42): ("small", 4, .85, 1.5, 1.7, 3), (27, 2): ("small", 5, 1.36, 3.05, 1.95, -2), (12, 17): ("small", 5, 1.36, 2.1, 1.9, 3), (2, 6): ("towers", 0, 1.1, 3.05, 1.9, -2),
        (18, 20): ("towers", 1, .88, 3.05, 1.95, 2), (0, 44): ("towers", 1, .87, 2.6, 1.95, -2), (27, 32): ("towers", 2, 1, 3, 2.15, 2), (17, 5): ("towers", 3, 1.65, 4.1, 2.9, 0),
        (0, 0): ("towers", 3, 1.8, 2.45, 2.9, 0), (16, 11): ("towers", 4, 1.3, 4.2, 2.25, 0), (36, 18): ("towers", 5, 2.6, 4.6, 5.2, 0)}
# the huts: collapsed concrete houses, because cities of today have no wooden huts; only Pyongyang keeps old houses, cars and rotten huts ("old")
AGED.update({(41, 29): ("rubble", 0, 1.6, 1.95, 2.2, 3), (44, 0): ("rubble", 1, 1.3, 2.6, 2.5, -2), (38, 2): ("rubble", 2, 1.4, 2.75, 2.6, 2)})
# pieces at a fixed place: row and column of the upper left corner
MAPS = {
    "mlti_18": dict(plan="beijing", seed=18, keep="art/design/maps/mlti_18/places.json", mend=[(25, 38)], without=[0], row=(1700, 2200),
        # the halls beside the square stand on the ground along their whole length; broad: the sides with steps and the shadow, see ruins.settle
        deep={(14, 30.7), (36, 30.7), (25, 34.1), (28.06, 5.5)}, broad={(14, 30.7): (("right",), .1), (36, 30.7): (("left", "right"), .4), (25, 34.1): (("left", "right"), .12), (24.5, 7.4): ((), .5), (33.5, 44.3): ((), .4), (25, 28.1): ((), .35, .4), (28.06, 5.5): ((), .4, 3.2),
            # the walls: a shadow as long as they are high, not as long as the drawing
            **{q: ((), .35) for q in ((22.1, 2.8), (24.4, 2.8), (29.6, 7.4), (19.7, 5.7), (20.0, 11.3), (22.1, 11.1), (26.6, 11.1), (28.75, 11.3))}},
        # measured on the finished ground: a bunker comes within reach of base 6
        bunkers=[(3, 2), (46.5, 1.5), (8, 21), (41, 22), (40.5, 39), (6.5, 39), (13, 38.8), (29, 26), (28, 33), (39, 35), (31.5, 9), (25, 21)],
        # as on Google Earth: round the palace and south of the square only grey one-storey houses, beside the gate and round the Temple of Heaven woods without houses
        no_forest=[(16, 9), (36.5, 46), (45.5, 34)], aged={(36, 42): ("small", 0, .85, 1.5, 1.9, 3)}, old=dict(small="beijing/hutong", rubble="beijing/courtyards"), parks=[(12, 11, 22, 18), (28, 11, 37.5, 18), (26, 39, 39, 50)],
        swap=[((33.5, 11.5), (39.5, 31)), ((16.5, 33.7), (15.5, 41.3))],       # the northeastern base had seven deposits near it, the eastern and the southwestern one four
        fixed=[], no_rubble=[(3.9, 39.5)],
        # what becomes plain ground: arms of a crossing that has to be a corner or an end, a scrap of road beside the houses; left, top, right, bottom in cells
        erase=[(17.6, 34, 18.52, 36), (31.48, 34, 32.4, 36), (38.5, 37, 39.4, 38.9), (15.9, 40.9, 16.95, 41.6), (11.5, 37.2, 13, 38.8)],
        ends=[((10.8, 36.8, 14.6, 39.2), "right"), ((34.8, 36.8, 38.6, 39.2), "left")],
        # the parks round the palace and the Temple of Heaven are dry grass, the square and what stands at it, the courts and the high-rises are paved
        ground=dict(sand=True, slabs="pyongyang", grass=[(16.5, 15, 4.5, 2.8), (33, 15, 4.5, 2.8), (30, 8.5, 4.5, 4), (16.5, 9, 4, 3.6), (22, 12, 5, 2.4), (33.5, 44, 7.5, 5.5), (45.5, 34, 4.5, 4), (5, 35.5, 6, 4), (47.5, 12.5, 4, 3), (3, 3, 4, 3),
                (42, 2, 5, 2.4), (10, 48, 5, 3.4), (8, 24.5, 4, 3)],
            paving=[(25, 27.4, 5.4, 8.6, 5), (25, 17, 7.6, 1.9, 3), (14, 26.6, 4.6, 5.6, 4), (36, 26.6, 4.6, 5.6, 4), (24.5, 7.2, 4.4, 1.9)]),
        props=[("beijing/shops", 3, 0, 16.5, 36.6, 2.8, 4), ("beijing/shops", 3, 1, 41.3, 32.3, 2.2, 3), ("common/wrecks", 5, 2, 21.3, 21.2, 2.1, 6), ("common/wrecks", 5, 6, 22.7, 40.2, 1.4, -5),
            ("common/wrecks", 5, 3, 45.7, 21.1, 1.8, 5), ("common/wrecks", 5, 9, 19.5, 39.9, 1.8, -5), ("common/billboards", 3, 0, 7.8, 21.0, 1.9, 5),
            ("common/wrecks", 5, 0, 20.8, 34.0, 1.2, 9), ("common/wrecks", 5, 1, 13.0, 8.4, 1.2, -8), ("common/wrecks", 5, 4, 32.9, 21.1, 1.1, -7),
            ("common/wrecks", 5, 5, 26.8, 43.2, 1, 8),
            ("beijing/courtyards", 3, 0, 17.6, 43.4, 3, 3), ("beijing/courtyards", 3, 4, 20.9, 42.6, 2.8, -3), ("beijing/courtyards", 3, 2, 18.6, 46.4, 2.9, -2),
            ("beijing/hutong", 3, 3, 21.6, 46, 2.4, 3), ("beijing/shops", 3, 2, 34.4, 36.4, 2.6, -2), ("beijing/shops", 3, 3, 16.5, 48.6, 2.6, 2),
            ("beijing/grove", 3, 5, 15.9, 10.4, 2.4, 1), ("beijing/grove", 3, 3, 36.6, 47.6, 2.6, 1), ("beijing/grove", 3, 0, 45.6, 35.4, 2.6, -1),
            ("beijing/grove", 3, 1, 14.2, 16.6, 3, 1), ("beijing/grove", 3, 0, 17.8, 14.8, 2.8, -1), ("beijing/grove", 3, 4, 31.6, 14.6, 2.8, 1), ("beijing/grove", 3, 3, 35, 16.7, 2.8, -1),
            ("beijing/grove", 3, 2, 29, 41.8, 2.6, 1), ("beijing/grove", 3, 5, 31, 48.6, 2.6, -1), ("beijing/courtyards", 3, 1, 5.2, 35.6, 2.9, 2), ("beijing/courtyards", 3, 5, 8.6, 35.2, 2, -3),
            # The wall of the palace, measured on a satellite picture: 1 : 1.24, foreshortened here by the view from above; the hall on its axis, a little south of the
            # middle; a corner tower much smaller than the hall. Open where the Meridian Gate was, in the northwest, west and east, where oil and bunkers need a way
            ("beijing/walls", 3, 0, 22.1, 2.8, 2.3, 2), ("beijing/walls", 3, 4, 24.4, 2.8, 2.3, -2),
            ("beijing/corner-tower", 1, 0, 28.06, 5.5, 4.2, 1), ("beijing/walls-side", 4, 2, 29.6, 7.4, .95, -2),
            ("beijing/walls-side", 4, 0, 19.7, 5.7, .95, 2), ("beijing/walls-side", 4, 5, 20.0, 11.3, 2.4, -2),
            ("beijing/walls", 3, 1, 22.1, 11.1, 2.45, 2), ("beijing/walls", 3, 3, 26.6, 11.1, 2.45, -2), ("beijing/walls-side", 4, 7, 28.75, 11.3, 2.4, 2)]),
    "mlti_19": dict(plan="pyongyang", seed=19, unblock=[(16, 34), (16, 35), (16, 36), (16, 37), (17, 34), (17, 37), (18, 37), (19, 36), (19, 37)],      # half cells (row, column) round a van, where the tankers of a power station unload
        mend=[(17, 17), (39, 28), (12, 40), (39, 40)], row=(1700, 2200), keep="art/design/maps/mlti_19/places.json", old=dict(small="pyongyang/houses", towers="pyongyang/towers", rubble="pyongyang/huts"), settled=((), .08, .7, .2), shallow=.09, dull={"towers": (.95, .82), "small": (.85, .86), "rubble": (.9, .9)}, towers=True, tight=True, beach=True, no_forest=[(46.4, 17.4)],
        fixed=[((A, 36, 18, 4, 6), 23, 31)], foot={(36, 18): 4.3},      # its last row belongs to the road,
        erase=[(17.45, 16.3, 18.15, 17.7), (15.85, 20.3, 16.55, 21.7), (10.85, 39.3, 11.55, 40.7), (43.5, 14.3, 44.15, 15.7), (23.85, 14.3, 24.55, 15.7), (30.9, 22.8, 31.95, 23.7), (39.45, 27.3, 40.15, 28.7), (10.85, 27.3, 11.55, 28.7)],
        # where roads are lost under sand: box, and the side where the road goes on
        ends=[((34.2, 1.9, 36.9, 4.1), "right")],
        # the roads of the draft with right angles, because the tiles have no others
        road=[[(17, 0), (17, 21)], [(0, 17), (17, 17)], [(17, 21), (50, 21)], [(12, 28), (12, 50)], [(12, 28), (39, 28)], [(12, 40), (50, 40)], [(39, 21), (39, 50)], [(35, 3), (50, 3)],
              [(25, 15), (25, 21)], [(25, 15), (43, 15)], [(43, 15), (43, 21)]],
        contested=[(18.5, 35), (34, 16.5), (36.5, 1.3), (32, 22.6), (23.6, 41.4)],
        swap=[((37, 23), (48, 1.5))],       # the eastern base had eight deposits near it, the one in the northeast four
        rich=(34, 16.5),
        # each fell in its own way, see mock.py; soil over the foot, a shadow as long as what stands is high
        broad={(34, 12.9): ((), .15, .9, .8), (21.3, 18.2): ((), .15, .9, .9), (18.4, 33.3): ((), .15, .9, .8), (29.7, 35.7): ((), .12, .35, .6), (9.8, 26.8): ((), .12, 1.6, 1.6),
            **{q: ((), .12, .9, .6) for q in ((19.1, 3.8), (7.3, 15.9), (9.5, 32.8), (33.6, 38.7))}, **{q: ((), .1, .7, .2) for q in ((14.2, 19.9), (20.2, 24), (46.3, 42.6), (23.2, 20))}},
        without=[0, 7, 9],        # each block of flats stands only once
        # no two alike near each other
        instead={(25.3, 47.6): ("rubble", 3, 2.5, 2), (13.6, 6.95): ("rubble", 4, 2.3, -3), (2.6, 48.95): ("rubble", 5, 2.2, 2), (2.3, 14.2): ("towers", 3, 2.6, 0)},
        props=[("pyongyang/shops", 3, 4, 14.2, 19.9, 2.8, 5), ("pyongyang/shops", 3, 2, 20.2, 24, 3.2, -4), ("pyongyang/shops", 3, 3, 46.3, 42.6, 2.9, 4), ("pyongyang/shops", 3, 1, 41.9, 37.6, 2.9, -5), ("pyongyang/shops", 3, 5, 23.2, 20, 2, 5),
            ("pyongyang/wrecks", 5, 0, 18, 6.6, 1.2, 9), ("pyongyang/wrecks", 5, 1, 18.2, 9.5, 1.2, -8), ("pyongyang/wrecks", 5, 2, 8.6, 18.8, 2.1, 6), ("pyongyang/wrecks", 5, 4, 3.2, 18.1, 1.1, -7),
            ("pyongyang/wrecks", 5, 3, 31.4, 41.1, 1.8, 5), ("pyongyang/wrecks", 5, 6, 45.4, 22.7, 1.8, -5), ("pyongyang/wrecks", 5, 7, 37, 14.4, 1.1, 7), ("pyongyang/wrecks", 5, 5, 13, 33.6, 1, 8),
            ("pyongyang/wrecks", 5, 9, 40.1, 45.6, 1.8, -5), ("pyongyang/wrecks", 5, 8, 40.1, 33.3, 1.2, 5),
            ("common/billboards", 3, 0, 18.9, 20, 1.9, 5), ("common/billboards", 3, 3, 14.6, 42.2, 1.9, -4), ("common/billboards", 3, 1, 28.2, 41.7, 1.8, 5),
            ("common/billboards", 3, 2, 40.6, 29.4, 1.1, 6), ("common/billboards", 3, 4, 13.6, 16.3, 1.9, -3)],
        # as in reality: grass along the river, on Rungra island and round the hill of parks behind the arch, paving at the monuments and the high-rises, else sand
        ground=dict(sand=True, slabs="pyongyang", banks=2, worn=.42, grass=[(34, 13, 6, 5), (22, 9.5, 4.5, 5), (3, 31, 4.5, 4), (46, 44, 5, 4.5), (47, 17.5, 4, 3), (12, 4, 3.4, 3), (43, 36, 3, 3), (9, 46, 3.6, 3)],
            paving=[(10, 26, 7.6, 2.8), (19.2, 34, 6.2, 2.4, 3), (28.4, 35.8, 4.4, 2.1, 3), (21.3, 17.6, 3.6, 2), (34, 13.4, 4, 1.4), (34.6, 25.6, 4.6, 3.2)]),
        # drawing on bridges.png, middle and length in cells
        bridges=[(0, 40.1, 3, 6), (3, 27, 15, 5), (4, 41, 15, 5), (1, 29.5, 21, 6), (2, 21.1, 40, 6.6), (5, 26.2, 28, 5.9)]),
    "mlti_20": dict(plan="dubai", seed=20, keep="art/design/maps/mlti_20/places.json", row=(1480, 1760), sheet="common/bridges", beach=True, towers=True, tight=True, wells="plan",
        base=[(18, 7), (44, 13), (15, 24), (44, 31), (30, 45), (11, 43)],
        free=[(4, 34), (5, 34), (4, 35), (5, 35)],      # the bunker on the island stands beside its road and near the bank
        fixed=[((A, 36, 18, 4, 6), 29, 27)], foot={(36, 18): 4.3},
        erase=[(19.85, 13.3, 20.55, 14.7), (37.45, 13.3, 38.15, 14.7), (35.85, 21.3, 36.55, 22.7), (21.45, 33.3, 22.15, 34.7), (16.85, 36.3, 17.55, 37.7)], mend=[(37, 22), (18, 37), (37, 37)],
        ends=[((3.6, 32.8, 6.6, 35.2), "right")],
        old=dict(small="dubai/small", towers="dubai/towers", rubble="dubai/rubble"), settled=((), .08, .7, .2), shallow=.09, dull={"towers": (.65, .86), "small": (.9, .88), "dubai/more": (.72, .8)},
        # a storey of a high-rise is about as high as that of a villa
        aged={(2, 6): ("towers", 0, 1.1, 3.05, 3, -2), (18, 20): ("towers", 1, .88, 3.05, 2.8, 2), (27, 32): ("towers", 4, 1, 3, 3.1, 2), (17, 5): ("towers", 3, 1.65, 4.1, 3.6, 0),
            (16, 11): ("towers", 2, 1.3, 4.2, 3.2, 0), (36, 18): ("towers", 5, 3.4, 4.6, 4.5, 0), (10, 21): ("small", 0, .85, 2, 1.6, 3), (48, 16): ("small", 1, 1.25, 1.62, 1.6, -3),
            (36, 13): ("small", 2, 1, 2.68, 1.8, 2), (38, 10): ("small", 3, 1, 2.6, 1.8, -2), (36, 42): ("small", 4, .85, 1.5, 1.6, 3), (12, 17): ("small", 5, 1.36, 2.1, 1.8, 3)},
        # as on Google Earth: at the coast and inland only villas, high-rises along the main road and round the tower; the office tower beside the museum
        instead={(15.1, 32.05): ("small", 5, 1.8, 3), (15.3, 48.2): ("small", 3, 1.8, -2), (48.3, 19.2): ("small", 4, 1.7, 2), (27, 7): ("towers", 2, 3, 0),
            (39.88, 20.05): ("dubai/more", 0, 3, 2), (39, 49): ("dubai/more", 1, 3.4, 0), (43.1, 20.05): ("dubai/more", 2, 1.8, -2), (35, 40.68): ("dubai/more", 3, 1.9, 2), (12.3, 17.6): ("dubai/more", 4, 2.4, 0), (47.4, 25.75): ("dubai/more", 5, 2.2, 0)},
        broad={(29, 26): ((), .12, 1.6, 2.4), (1.9, 34.3): (("left",), .08, .7, .2), (4, 32.9): ((), .15, .9, .9), (38.3, 7.3): ((), .12, .9, 1.1), (29, 4.2): ((), .15, .9, .8), (29.9, 11.9): ((), .12, .9, .7), (21.8, 41.7): ((), .12, .9, .9),
            (22.6, 3.1): ((), .1, .9, .5), (34.9, 35.8): ((), .1, .9, .5), (20.2, 48.8): ((), .1, .9, .5),
            **{q: ((), .1, .7, .2) for q in ((24.2, 16.9), (31, 16.9), (25.5, 35.75), (12.5, 32.6), (26.4, 12.8), (28.8, 35.9), (43.5, 23.7))}},
        # open sea on one side, no river: no grass at the bank. Dry grass where the parks are in reality: Zabeel Park at the frame, Safa Park between hotel and tower, the gardens
        # of Jumeirah near the coast, the golf courses inland; paving at the tower, the hotel and the high-rises, else sand
        ground=dict(sand=True, slabs="pyongyang", grass=[(40, 8.8, 6, 4), (15.5, 28.6, 4.4, 3.4), (12.5, 11.5, 3.2, 4.6), (44.5, 43, 5, 4), (9.5, 46.5, 4, 3), (46.5, 27, 3.6, 4), (29, 18.4, 5, 2.2), (30.4, 11.6, 4, 2)],
            worn=.3, paving=[(27, 27, 3.6, 2.6, 3), (32.4, 26.3, 3.6, 1.3, 2.4), (30.2, 28.6, 2.4, 1.1, 2), (31, 33.6, 4.6, 2, 3), (4.8, 34, 2.8, 1.9), (27.6, 4.4, 3, 3.4)]),
        bridges=[(0, 8.7, 34, 5.3)],
        props=[("common/shops", 3, 4, 24.2, 16.9, 3.2, -4), ("common/shops", 3, 1, 31, 16.9, 2.6, 4), ("common/shops", 3, 3, 25.5, 35.75, 2.8, 4), ("common/shops", 3, 2, 12.5, 32.6, 2.5, -3), ("common/shops", 3, 5, 26.4, 12.8, 2, 5),
            ("common/wrecks", 5, 0, 19.6, 17.2, 1, 9), ("common/wrecks", 5, 1, 38.8, 28.6, 1, -8), ("common/wrecks", 5, 2, 45.9, 21.5, 1.8, 6), ("common/wrecks", 5, 3, 16.7, 42.3, 1.5, 5), ("common/wrecks", 5, 4, 35.3, 19.6, 0.95, -7),
            ("common/wrecks", 5, 5, 42.3, 39, 0.86, 8), ("common/wrecks", 5, 6, 33.6, 13.1, 1.2, -5), ("common/wrecks", 5, 7, 16.3, 35.9, 0.95, 7), ("common/wrecks", 5, 8, 38.8, 31.6, 1.5, 5), ("common/wrecks", 5, 9, 23.2, 27.6, 1.5, -5),
            ("common/billboards", 3, 0, 27.6, 16.4, 1.9, 5), ("common/billboards", 3, 1, 43.5, 23.7, 1.8, 5), ("common/billboards", 3, 2, 26.5, 10, 1.1, 6), ("common/billboards", 3, 3, 28.8, 35.9, 1.9, -4), ("common/billboards", 3, 4, 47.2, 36, 1.9, -3)],
        # shipwrecks: sheet, columns, number, middle and foot, width, share under water
        ships=[("common/ships", 3, 0, 3.4, 7.4, 4.6, .2), ("common/ships", 3, 1, 7.3, 12.6, 3.6, .2), ("common/ships", 3, 2, 3, 18.6, 4.4, .11), ("dubai/boat", 1, 0, 6.2, 24.2, 3, .16),
            ("common/ships", 3, 4, 2.2, 42.6, 2, .12), ("common/ships", 3, 5, 8.4, 3.2, 1.6, .03), ("dubai/island", 3, 1, 8.25, 31.9, 1.9, .08)]),
    "mlti_21": dict(plan="tokyo", seed=21, keep="art/design/maps/mlti_21/places.json", mend=[(24, 17), (24, 28)], row=(1860, 1300), sheet="common/bridges", beach=True, towers=True, tight=250, wells="plan",
        own=[(14.0, 8.5), (41.0, 8.5), (12.0, 27.0), (39.0, 21.0), (30.5, 37.0), (1.5, 48.0), (18.5, 6.0), (48.5, 10.0), (16.0, 22.0), (45.0, 41.0), (26.0, 36.0), (11.0, 48.0), (14.0, 13.5), (44.5, 7.5), (4, 31), (39.0, 26.0), (32.5, 34.5), (1.5, 43.0)],
        contested=[(22.0, 27.5), (26.0, 11.0), (22, 34), (26.0, 20.5), (20.5, 46.0)], bunkers=[(1.5, 2.0), (47.0, 1.0), (10.5, 19.0), (48.0, 19.0), (29.5, 39.0), (6.0, 36.0), (22.0, 31.5), (29.0, 13.5), (19.5, 24.0), (29.0, 19.0), (22.0, 36.0), (32.0, 22.0)],
        fixed=[((A, 36, 18, 4, 6), 35, 39)], foot={(36, 18): 4.3},
        erase=[(22.85, 27.3, 23.55, 28.7), (24.45, 37.3, 25.15, 38.7), (24.2, 37.9, 24.95, 38.8)],
        # on Google Earth the palace lies in woods without houses
        woods=[(22, 25.6)],
        old=dict(small="tokyo/small", towers="houses/towers", rubble="tokyo/rubble"),
        settled=((), .08, .7, .2), high=1.25,
        # heaps with low walls: soil over the foot, a shadow as long as what stands is high
        broad={(28, 7.7): ((), .15, .9, .9), (32.2, 12.9): ((), .15, .9, .6), (19.4, 23.4): ((), .2, .9, .8), (13, 25.9): ((), .15, .9, .8), (21, 45.2): ((), .12, .9, .7),
            (43, 15.4): ((), .12, .9, .3), (14, 36.4): ((), .12, 1.6, .5),
            (18.8, 40.3): ((), .1, .7, .2), (28.2, 15.7): ((), .1, .7, .2), (22.4, 40.3): ((), .1, .7, .2), (7, 15.7): ((), .1, .7, .2), (14.4, 19.4): ((), .1, .7, .2)},
        # as in reality: grass in the park round the palace, Shiba Park at the tower, along the Sumida, Ueno Park in the north and on the reclaimed land in the east; paving only in the
        # precinct of the temple between pagoda and gate and at the high-rises, else sand
        ground=dict(sand=True, banks=2, slabs="pyongyang", grass=[(19.5, 21.4, 5, 3.4), (21.8, 25.4, 3, 2.2), (9, 36, 6.4, 2.4), (34, 7, 3.4, 5), (17.4, 3.4, 4, 3), (44, 44.6, 4.4, 4), (4, 30.6, 4, 2.6), (28, 45, 4, 2.6)],
            worn=.3, paving=[(28.2, 9.7, 3.3, 1.9), (31, 10.6, 2.8, 1.8), (43.4, 40, 3.9, 2, 2.4), (18.4, 12, 4.6, 2.6, 2.4)]),
        bridges=[(2, 36.8, 17, 5.8), (4, 36.2, 28, 5.4)],
        props=[("common/shops", 3, 4, 18.8, 40.3, 2.8, -4), ("common/shops", 3, 1, 28.2, 15.7, 2.4, 4), ("common/shops", 3, 3, 22.4, 40.3, 2.5, 4), ("common/shops", 3, 2, 7, 15.7, 2.3, -3), ("common/shops", 3, 5, 14.4, 19.4, 2, 5),
            ("common/wrecks", 5, 0, 22.3, 20.2, 1, 9), ("common/wrecks", 5, 1, 25.9, 31.5, 1, -8), ("common/wrecks", 5, 2, 14.6, 15.8, 1.8, 6), ("common/wrecks", 5, 3, 48.9, 33.4, 1.5, 5), ("common/wrecks", 5, 4, 22.4, 12.2, 0.95, -7),
            ("common/wrecks", 5, 5, 25.7, 14.4, 0.86, 8), ("common/wrecks", 5, 6, 31.2, 15.8, 1.2, -5), ("common/wrecks", 5, 7, 17.6, 42.6, 0.95, 7), ("common/wrecks", 5, 8, 48.9, 38.6, 1.5, 5), ("common/wrecks", 5, 9, 2.8, 16, 1.5, -5),
            ("common/billboards", 3, 0, 48.9, 31.6, 1.8, 5), ("common/billboards", 3, 4, 49, 45.5, 1.9, -3)],
        ships=[("common/ships", 3, 0, 31, 45.8, 4.2, .2), ("common/ships", 3, 1, 36.6, 45.6, 3.4, .2), ("common/ships", 3, 4, 28.4, 49, 1.9, .12), ("common/ships", 3, 5, 39.6, 48, 1.5, .03)]),
    "mlti_22": dict(plan="paris", seed=22, keep="art/design/maps/mlti_22/places.json", row=(1860, 1300), sheet="common/bridges", beach=True, towers=True, tight=True, wells="plan",
        own=[(5.0, 17.0), (1.5, 48.0), (32.0, 9.0), (19.0, 48.0), (37.0, 47.5), (37.0, 10.0), (10.0, 16.0), (6.0, 33.0), (28.5, 16.0), (22.0, 33.0), (42.0, 48.0), (42.5, 17.0), (8.4, 20.4), (11.0, 34.0), (21.0, 12.0), (30.0, 48.0), (48.0, 48.0), (48.0, 17.0)],
        fixed=[((A, 36, 18, 4, 6), 37, 1)], foot={(36, 18): 4.3}, mend=[(35, 39)],
        erase=[(35.45, 35.3, 36.15, 36.7), (33.85, 38.3, 34.55, 39.7)],
        # houses of the time of Haussmann everywhere, high-rises only at the Seine in the southwest, as in reality
        old=dict(small="paris/small", towers="paris/towers", rubble="paris/rubble", high="paris/highrise"), aged={(36, 18): ("paris/block", 0, 2.6, 4.6, 4.8, 0)},
        settled=((), .08, .7, .2), shallow=.09, dull={"towers": (.85, .8), "small": (.85, .8), "rubble": (.85, .85), "high": (.85, .82), "paris/block": (.85, .82)},
        # high-rises of the seventies near the river in the southwest, and the one of Montparnasse
        instead={(11.85, 39): ("high", 2, 2.3, 2), (20, 39.6): ("high", 0, 2.1, -2), (32.1, 49.05): ("towers", 5, 2.5, 2), (28.85, 19): ("rubble", 5, 2.3, 0), (5.4, 21.75): ("rubble", 3, 2.2, 3), (38.6, 41.95): ("rubble", 4, 2.3, -3),
            (2.3, 22.6): ("rubble", 4, 2.3, 3), (18.3, 48.2): ("high", 3, 2.4, 2), (7, 17.6): ("towers", 3, 2.4, 2), (40.36, 12.1): ("towers", 5, 2.3, -2),
            (33, 43): ("high", 5, 2.3, -2), (30, 39.68): ("rubble", 0, 2.2, 3)},
        woods=[(18.3, 34.6)],
        props=[("common/shops", 3, 4, 22.4, 38.3, 2.4, -4), ("common/shops", 3, 1, 21, 16.4, 2.3, 4), ("common/shops", 3, 3, 32.4, 38.7, 2.3, 4), ("common/shops", 3, 2, 46.9, 11, 2.3, -3), ("common/shops", 3, 5, 25.8, 34.9, 1.9, 5),
            ("common/wrecks", 5, 0, 18.1, 7.4, 1, 9), ("common/wrecks", 5, 1, 14.3, 40.8, 1, -8), ("common/wrecks", 5, 2, 40.6, 15.1, 1.8, 6), ("common/wrecks", 5, 3, 26.3, 37, 1.5, 5), ("common/wrecks", 5, 4, 36.2, 5.6, .95, -7),
            ("common/wrecks", 5, 5, 22.9, 28.9, .86, 8), ("common/wrecks", 5, 6, 43.9, 21.6, 1.2, -5), ("common/wrecks", 5, 7, 14.9, 46.4, .95, 7), ("common/wrecks", 5, 8, 7.4, 13.1, 1.5, 5), ("common/wrecks", 5, 9, 42.6, 40.2, 1.5, -5),
            ("common/billboards", 3, 0, 26.6, 13.1, 1.8, 5), ("common/billboards", 3, 1, 36.6, 41.1, 1.7, 5), ("common/billboards", 3, 3, 14.2, 38.4, 1.7, -4), ("common/billboards", 3, 4, 17, 5.2, 2.2, -3)],
        # the stone quays of the Seine, mostly fallen: on the northern banks, where one sees their face
        ships=[("paris/quays", 3, 0, 15.1, 21.3, 3.4, .1), ("paris/quays", 3, 1, 19.4, 21.1, 3, .1), ("paris/quays", 3, 5, 27.2, 21.7, 2, .1), ("paris/quays", 3, 3, 40.6, 25.6, 3, .1),
            ("paris/quays", 3, 4, 39.6, 34.4, 3, .1), ("paris/quays", 3, 2, 29.7, 22.05, 2.2, .1)],
        broad={(14.4, 32.2): ((), .12, .9, 1.2), (12, 12.7): ((), .15, .9, .9), (40.5, 33.1): ((), .15, .9, .9), (38, 20.6): ((), .15, .9, .7), (27.8, 33.9): ((), .15, .9, .9),
            **{q: ((), .1, .7, .2) for q in ((26.6, 13.1), (22.4, 38.3), (21, 16.4), (32.4, 38.7), (46.9, 11), (25.8, 34.9))}},
        # as on Google Earth: grass on the Champ de Mars behind the tower, in the Tuileries west of the Louvre, before the Invalides and on both banks; paving round the Arc, in the court of the Louvre,
        # before the cathedral and under the tower
        ground=dict(sand=True, banks=2, slabs="pyongyang", worn=.42, grass=[(16.6, 32, 7.4, 4.4), (28, 30, 3.4, 5), (29.5, 18.6, 4.4, 2), (42, 31, 6, 4), (46, 47, 4, 3), (3, 20, 4, 3), (12, 47, 4, 3), (20, 3, 3, 2.4)],
            paving=[(12, 11.7, 5.2, 3, 2), (37.2, 20, 5.6, 2.6, 2), (39, 32.7, 3.2, 1.5, 2), (12.2, 31.4, 6, 2.2, 2)]),
        bridges=[], crossings=[(0, 24, 22.4, 5.6), (1, 32, 25.1, 6.6), (2, 45, 26.8, 5), (3, 45, 35.2, 5)]),
}


class Own:
    """New tiles in the form of a level, for M.write_level()."""
    def __init__(s, ny, nx):
        s.name, s.l, s.box = "own", type("", (), {"d": bytearray(4)})(), {}
        s.known = {}
        s.tiles = [np.zeros((ny, nx), int) for _ in range(2)]

    def add(s, k, y, x, pixels):
        if not pixels.any(): return
        key = pixels.astype(np.uint8).tobytes()
        if key in s.known:
            s.tiles[k][y, x] = s.known[key]
            return
        s.known[key] = s.tiles[k][y, x] = len(s.l.d)
        s.l.d += bytes(4) + pixels.astype(np.uint8).tobytes()

    def rects(s, y, x): return s.box.get((y, x), [])


def lay(plan, p, levels, names, cells, taken):
    def put(piece, row, column, force=False):
        source, a, b, h, w = piece[:5]
        if not (0 <= row and row + h <= 50 and 0 <= column and column + w <= 50): return False
        if taken[row:row + h, column:column + w].any(): return False
        for y, x in np.ndindex(h, w): cells[row + y, column + x] = names.index(source), a + y, b + x
        taken[row:row + h, column:column + w] = True
        if piece is TREES: p["groves"].append((row + h, column))
        if source == A and (a, b) in AGED: old_houses.append((a, b, h, w, row, column))
        return True

    open_road, stand, old_houses = np.zeros(taken.shape, bool), [], []

    def road(y, x, v, u):
        cells[y, x] = names.index(A), v, u
        taken[y, x] = open_road[y, x] = True

    straight, met = [], Counter()
    for line in plan["road"]:
        for (a, b), (c, d) in zip(line, line[1:]):
            a, b, c, d = map(int, (a, b, c, d))
            if a == c:
                straight.append((a, min(b, d), a, max(b, d)))
                for y in range(min(b, d), max(b, d)):
                    for i in (0, 1): road(y, a - 1 + i, 15 + y % 4, 8 + i)
            else: straight.append((min(a, c), b, max(a, c), b))
    for a, b, c, d in straight:
        if b == d:
            for x in range(a, c):
                for i in (0, 1): road(b - 1 + i, x, 15 + i, 44 + x % 6)
    for a, b, c, d in straight:
        for e, f, g, h in straight:
            if a != c or f != h or not (e <= a <= g and b <= f <= d): continue
            up, down = any(q == a == s and r < f <= t for q, r, s, t in straight), any(q == a == s and r <= f < t for q, r, s, t in straight)
            v, u = (41, 8) if up and down else (29, 14) if up else (15, 42)
            for i, j in np.ndindex(2, 2): road(f - 1 + i, a - 1 + j, v + i, u + j)
    for piece, row, column in p["fixed"]:
        if not put(piece, row, column): raise SystemExit("no room at %d, %d" % (row, column))

    def near(piece, x, y):
        """Beside the place in the plan, at most two cells away."""
        for dy, dx in sorted(np.ndindex(5, 5), key=lambda q: np.hypot(q[0] - 2, q[1] - 2)):
            if put(piece, round(y - piece[5]) + dy - 2, round(x - piece[6]) + dx - 2): return
        print("  left out: a building at %.1f, %.1f" % (x, y))
    used = []
    for _, x, y, dx, dy in plan["tower"] if p.get("towers") else ():
        if any(np.hypot(x - a, y - b) < 3.4 for a, b in p["apart"]): continue      # the block, or a drawing of its own
        piece = max(TOWERS, key=lambda q: min([99] + [np.hypot(x - a, y - b) for k, a, b in used if k == q[7]]))
        near(piece, x, y + dy / 2)
        used.append((piece[7], x, y))
    park = lambda x, y: any(a <= x <= c and b <= y <= d for a, b, c, d in p.get("parks", ()))       # where reality has no houses
    for i, (_, x, y, dx, dy) in enumerate(plan["house"]):
        if park(x, y): continue
        beside = [k for _, k in sorted((np.hypot(x - a, y - b), k) for a, b, k in stand)[:3]]      # not the same as the next three
        k = next(k for k in (j % len(HOUSES) for j in range(i, i + len(HOUSES))) if HOUSES[k] not in [HOUSES[b] for b in beside])
        near(HOUSES[k], x, y + dy / 2)
        stand.append((x, y, k))
    for i, (x, y, dx, dy) in enumerate(plan["rubble"]):
        if (x, y) not in p.get("no_rubble", ()) and not park(x, y): near(RUBBLE[i % len(RUBBLE)], x, y + dy)
    for kind, x, y, dx, dy in plan["blob"]:
        if kind == "forest" and (x, y) not in p.get("no_forest", ()): near(TREES, x, y + dy)
    for x, y in p.get("woods", ()): near(TREES, x, y)
    return open_road, old_houses


def soft_noise(r, h, w, size):
    return R.resize(r.random((h // size + 2, w // size + 2, 3)).astype(np.float32), h, w)[..., 0]


def square(canvas, area, path, r):
    """The slabs of the square, from the picture if there is one, with ragged borders."""
    _, a, b, dx, dy = area
    x0, y0, w, h = int((a - dx / 2 - .5) * Z), int((b - dy / 2 - .5) * Z), int((dx + 1) * Z), int((dy + 1) * Z)
    G = canvas[y0:y0 + h, x0:x0 + w].astype(np.float32)
    y, x = np.mgrid[:h, :w].astype(np.float32) / Z
    edge = np.minimum(np.minimum(x, dx + 1 - x), np.minimum(y, dy + 1 - y))
    ragged = (soft_noise(r, h, w, 200) - .5) * .9 + (soft_noise(r, h, w, 40) - .5) * .25
    if os.path.exists(path):
        m = np.clip((edge - .45 + ragged * .8) * 9, 0, 1)
        slab = R.resize(R.read_image(path)[..., :3], h, w)
    else:
        m = np.clip((edge - .45 + ragged) * 9, 0, 1) * (.35 + .65 * (soft_noise(r, h, w, 300) > .38))* .7
        joint = ((x * 1.5) % 1 < .05) | ((y * 1.5) % 1 < .05)
        slab = np.where(joint, 84, 104 + 22 * soft_noise(r, h, w, 12))[..., None] * np.array([1.02, .93, .8], np.float32)
    canvas[y0:y0 + h, x0:x0 + w] = np.clip(G * (1 - m[..., None]) + slab * m[..., None] + .5, 0, 255)
    return x0, y0, w, h


def erase(canvas, box, plain, r, side=None):
    x0, y0, x1, y1 = [int(v * Z) for v in box]
    v, u = plain
    h, w, e = y1 - y0, x1 - x0, 40
    y, x = np.mgrid[:h, :w]
    d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + (soft_noise(r, h, w, 60) - .5) * 50
    if side:        # the road comes out of the sand in patches
        d = (h - y if side == "bottom" else x if side == "left" else w - x) - .45 * (h if side == "bottom" else w)
        d = np.minimum(d + (soft_noise(r, h, w, 170) - .5) * 420 + (soft_noise(r, h, w, 40) - .5) * 260 + (soft_noise(r, h, w, 9) - .5) * 60, np.minimum(np.minimum(x, w - 1 - x) if side == "bottom" else x, y if side == "bottom" else np.minimum(y, h - 1 - y)))
        d, e = np.minimum(d, 3 * (h - 1 - y if side == "bottom" else x if side == "left" else w - 1 - x)), 9
    m = np.clip(d / e, 0, 1)[..., None]
    canvas[y0:y1, x0:x1] = np.clip(canvas[y0:y1, x0:x1] * (1 - m) + canvas[v:v + h, u:u + w] * m + .5, 0, 255)


def mend(canvas, x, y):
    """The original drawing of a crossing has a piece of a broken ditch below it, which leads nowhere here: road and sand from a little further down go over it."""
    x0, y0, x1, y1 = [int(v * Z) for v in (x + .04, y + .54, x + .95, y + 1.06)]
    v, u = np.mgrid[:y1 - y0, :x1 - x0]
    m = np.clip(np.minimum(np.minimum(u, x1 - x0 - 1 - u), np.minimum(v, y1 - y0 - 1 - v)) / (.05 * Z), 0, 1)[..., None]
    down = int(.55 * Z)
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - m) + canvas[y0 + down:y1 + down, x0:x1] * m + .5
    return [x0, y0, x1, y1]


def ground_colours(base):
    used = np.zeros(256, int)
    for level in (M.Level(n) for n in (A, B, river.SOURCE)):
        same = (level.palette == base.palette).all(1)
        for t in np.unique(level.tiles[0]):
            if t: used += np.bincount(np.frombuffer(level.l.d, np.uint8, 1024, int(t) + 4), minlength=256) * same
    return used > 0


def weathered(stored, i):
    return ruins.fade(stored["p%d" % i].astype(np.float32), stored["med"], bool(stored["worn"])), stored["a%d" % i].astype(np.float32) / 255


def aged(p, old_houses, busy, canvas, before, even, r):
    """Takes the old houses out of the picture and returns the weathered ones as things; busy without them; which cells they had."""
    there, found = np.zeros(busy.shape, bool), []
    path = p.get("old") or {n: "houses/" + n for n in ("small", "towers", "rubble")}
    sheets = {n: R.read_image(K.R + "art/design/scenery/%s.png" % q)[..., :3].astype(np.float32) for n, q in path.items()}
    for a, b, h, w, row, column in old_houses:
        there[row:row + h, column:column + w] = True
        for y, x in np.ndindex(h, w):
            v, u = even[r.integers(len(even))]
            canvas[(row + y) * Z:(row + y + 1) * Z, (column + x) * Z:(column + x + 1) * Z] = before[v * Z:v * Z + Z, u * Z:u * Z + Z]
        name, number, middle, foot, wide, lean = p.get("aged", {}).get((a, b), AGED[a, b])
        if name == "towers" and wide < 2.5: wide *= p.get("high", 1)        # a storey of a high-rise is no lower than that of a house
        foot = p.get("foot", {}).get((a, b), foot)
        x, y = column + middle, row + foot
        for at, q in p.get("instead", {}).items():        # another drawing at this place
            if np.hypot(at[0] - x, at[1] - y) < .3: name, number, wide, lean = q
        if name not in sheets: sheets[name] = R.read_image(K.R + "art/design/scenery/%s.png" % name)[..., :3].astype(np.float32)
        q, a = dusty(*cut_out(sheets[name], 3 if name in path or name.endswith("/more") else 1, number))
        if name in p.get("dull", {}): q = (q.mean(-1, keepdims=True) * (1 - p["dull"][name][0]) + q * p["dull"][name][0]) * p["dull"][name][1]      # colour and brightness left
        found.append((x, y, wide, lean, .1, q, a))
    return found, busy & ~there, there


def dusty(q, a):
    """The red rubble and bricks of the drawings under the dust of the map."""
    grey = q.mean(-1, keepdims=True)
    red = np.clip((q[..., :1] / (q[..., 1:2] + 1) - 1.25) * 3, 0, 1)
    dust = grey * np.array([1.2, .97, .74], np.float32) * .86
    return (q * (1 - red * .65) + dust * red * .65) * .93, a


def cut_out(sheet, columns, number):
    """One drawing of a sheet with two rows on green, or the only one on it (columns = 1)."""
    h, w = sheet.shape[0] // (1 if columns == 1 else 2), sheet.shape[1] // columns
    # the drawings do not keep to equal fields: cut in the gaps between them, not through a bonnet that reaches into the next field
    row = sheet[h * (number // columns):h * (number // columns + 1)]
    full = np.concatenate([[False], (row[..., 1] - np.maximum(row[..., 0], row[..., 2]) < 40).sum(0) > 2, [False]])
    edge = np.flatnonzero(full[1:] != full[:-1]).reshape(-1, 2)
    mine = edge[((edge.sum(1) / 2) // w == number % columns) & (edge[:, 1] - edge[:, 0] > 8)]
    q = row[:, mine[0, 0]:mine[-1, 1]].copy()
    green = q[..., 1] - np.maximum(q[..., 0], q[..., 2])
    a = 1 - np.clip((green - 12) / 50, 0, 1)
    q[..., 1] = np.minimum(q[..., 1], np.maximum(q[..., 0], q[..., 2]) + 4)
    a = a * river.whole(a)
    rows, cols = np.flatnonzero((a > .5).sum(1) > 3), np.flatnonzero((a > .5).sum(0) > 3)
    return q[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1], a[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]


def props(p, busy, water):
    """Wrecked cars, signs and shops: (sheet, columns, number, x, y, width, lean) in MAPS, x and y are the middle of the foot. What has no room is left out."""
    found, sheets = [], {}
    for name, columns, number, x, y, wide, lean in p.get("props", ()):
        path = K.R + "art/design/scenery/%s.png" % name
        if not os.path.exists(path): continue
        if name not in sheets: sheets[name] = R.read_image(path)[..., :3].astype(np.float32)
        q, a = cut_out(sheets[name], columns, number)
        foot = np.s_[int(y - .9):int(y + .1) + 1, int(x - wide * .42):int(x + wide * .42) + 1]
        if busy[foot].mean() > .3 and wide > 2.2 or water and water.near[foot].any(): print("  no room for %s %d at %.1f, %.1f" % (name, number, x, y)); continue
        if name.endswith("-side"): p.setdefault("deep", set()).add((x, y))
        grey = q.mean(-1, keepdims=True)
        found.append((x, y, wide, lean, (.1 if ("shops" in name or "billboards" in name) and wide < 2.2 else .3) if (x, y) in p.get("broad", {}) else .05 if wide < 2.2 or "walls" in name else .14, (grey + (q - grey) * .8) * .9, a))
    return found


def ships(p, canvas):
    """Wrecks in the sea and quay walls at the edge of a river, where nothing can go anyway."""
    for name, columns, number, x, y, wide, low in sorted(p.get("ships", ()), key=lambda q: q[4]):
        q, a = cut_out(R.read_image(K.R + "art/design/scenery/%s.png" % name)[..., :3].astype(np.float32), columns, number)
        grey = q.mean(-1, keepdims=True)
        tone = [.86, .79, .74] if name.endswith("quays") else [.93, .93, .8]       # stone like that of the ruins
        ruins.sink(canvas, Z, (grey + (q - grey) * .7) * np.array(tone, np.float32), a, x, y, wide, low)


def piled(p, canvas, things, houses, stored, windows=None):
    """Puts ruins, wrecks and houses into the picture, from the rear to the front. Returns what covers units, the cells that are blocked
    as a whole, the half cells (the engine finds its ways in steps of 32 pixels) in which something stands, and how much of each half cell is painted."""
    H, W = canvas.shape[0] // Z, canvas.shape[1] // Z
    front, blocked, halves = np.zeros(canvas.shape[:2], np.uint8), np.zeros((H, W), bool), np.zeros((2 * H, 2 * W), bool)
    painted = np.zeros((2 * H, 2 * W), np.float32)
    n_things = len(things)
    for i, (x, y, wide, lean, depth, picture, alpha) in sorted(enumerate(things + houses), key=lambda q: q[1][1]):
        tall = wide * alpha.shape[0] / alpha.shape[1]
        x0, x1 = max(int(x - wide / 2 - 2), 0), min(int(x + wide / 2 + 3), W)
        y0, y1 = max(int(y - tall - 1.5), 0), min(int(y + 2), H)
        G, laid = canvas[y0 * Z:y1 * Z, x0 * Z:x1 * Z].astype(np.float32), []
        broad = p.get("broad", {}).get((round(float(x), 2), round(float(y), 2)))
        if i >= n_things and p.get("settled"): broad, depth = (*p["settled"], 100 + i), min(.3, p.get("shallow", 1) * wide)       # ordinary houses with soil and stones over the foot like the landmarks
        ruins.slump(G, Z, stored["med"], picture, alpha, x - x0, y - y0, wide, lean, depth, (2, -2, 1, -1, 2) if i >= n_things else (9, -11, 12, -8, 10), laid=laid, broad=broad)
        canvas[y0 * Z:y1 * Z, x0 * Z:x1 * Z] = np.clip(G + .5, 0, 255)
        if i < n_things and windows is not None: windows.append([x0 * Z, y0 * Z, x1 * Z, y1 * Z])
        for a, b, al, line in laid:
            h, w = al.shape
            rows = np.arange(a, a + h)[:, None]
            stands = ((al > .5) & (rows > line - .7 * Z)).any(0)                    # columns in which the piece reaches the ground
            part = front[y0 * Z + a:y0 * Z + a + h, x0 * Z + b:x0 * Z + b + w]
            behind, solid_part = rows < line - .6 * Z, stands & (rows > line - 1.25 * Z) & (rows < line + .1 * Z)
            if (round(float(x), 2), round(float(y), 2)) in p.get("deep", ()):          # a wall that runs away from the viewer stands on the ground along its whole length
                low = int(.35 * Z)
                solid_part = (al > .5) & (np.pad(al, ((low, 0), (0, 0)))[:h] > .5)
                behind = ~solid_part & behind
            if i < n_things and wide >= 5: solid_part = solid_part | lying(al > .5, line)
            np.maximum(part, np.where(behind, al * 255, 0).astype(np.uint8), out=part)     # lower down it stays behind units
            ground = np.zeros((y1 * Z - y0 * Z, x1 * Z - x0 * Z), np.float32)
            ground[a:a + h, b:b + w] = solid_part
            share = lambda q: q.reshape(2 * (y1 - y0), Z // 2, 2 * (x1 - x0), Z // 2).mean((1, 3))
            drawn = np.zeros_like(ground)
            drawn[a:a + h, b:b + w] = al > .5
            drawn, feet = share(drawn), share(ground)
            feet = (feet > .35) & (drawn > .25)
            if not feet.any() and drawn.max() > .1: feet = drawn == drawn.max()      # something small on the border of two half cells
            halves[2 * y0:2 * y1, 2 * x0:2 * x1] |= feet
            painted[2 * y0:2 * y1, 2 * x0:2 * x1] += drawn
            if i >= n_things: continue
            share = ground.reshape(y1 - y0, Z, x1 - x0, Z).mean((1, 3))
            blocked[y0:y1, x0:x1] |= share > .3
        print("ruin %d done" % i, flush=True)
    return front, blocked, halves, painted


def lying(there, line):
    """What lies on the ground behind the foot of a large ruin, as the pieces of a fallen tower do: the lowest part of every column that ends well above the foot."""
    h, w = there.shape
    low = np.where(there.any(0), h - 1 - there[::-1].argmax(0), -1)
    rows = np.arange(h)[:, None]
    return there & (low < line - .7 * Z) & (rows > low - 1.1 * Z)


DOCKS = {95: (-40, 64), 126: (-47, 58)}     # power stations of both sides: where the engine sends the tankers, in pixels from the place in the level; those of the rigs lie near the oil


def stand(name, halves, painted, kept, picture):
    """Blocks the half cells in which something stands, in the finished level, and opens those in which hardly anything is painted: an invisible wall round a
    car is noticed at once. kept: cells with rocks, trees or cliffs of the original; picture: the whole map, for its water. Bases, oil, bunkers and units keep their place, power stations their dock."""
    level, free = M.Level(name), []
    path = K.R + "bin/LEVELS/640/%s.LVL" % name.upper()
    solid = fine(level)
    before = solid.copy()
    wet = np.array([[any(q[0] != 6 for q in level.rects(y, x)) for x in range(level.w)] for y in range(level.h)])
    near = np.pad(painted, 2)
    near = np.max([np.roll(near, (a, b), (0, 1)) for a in range(-2, 3) for b in range(-2, 3)], 0)[2:-2, 2:-2] > 0      # not what has nothing to do with a drawing
    blue = picture[4::8, 4::8].astype(np.int16)
    blue = (blue[..., 2] > blue[..., 0] + 6).reshape(2 * level.h, picture.shape[0] // level.h // 16, 2 * level.w, -1).mean((1, 3)) > .3
    empty = solid & ~halves & ~blue & (painted < .3) & near & ~(kept | wet).repeat(2, 0).repeat(2, 1)
    want = halves & ~solid
    for _ in range(3):        # a tip of one half cell at the left end of something larger catches units that come along from below: make it two high, as in the original maps
        full = np.pad((solid & ~empty) | want, 2)
        for y, x in np.argwhere(full[2:-2, 2:-2]):
            v, u = y + 2, x + 2
            if full[v, u - 1] or full[v - 1, u] or full[v + 1, u] or not full[v, u + 1] or not (full[v - 1, u + 1:u + 6].any() or full[v + 1, u + 1:u + 6].any()): continue
            n = y + 1 if y + 1 < 2 * level.h and (y == 0 or painted[y + 1, x] > painted[y - 1, x]) else y - 1
            want[n, x], empty[n, x] = not solid[n, x], False
    for kind, x, y, _ in level.places():
        if 0 < x < level.w * C and 0 < y < level.h * C:
            spots = [(x, y, 2.5 if kind in (M.START, M.OIL, M.BUNKER) else 1)]
            if kind in DOCKS: spots.append((x + DOCKS[kind][0], y + DOCKS[kind][1], 1.5))
            for v, u in np.argwhere(want):
                if any(abs(v + .5 - b / 32) < near and abs(u + .5 - a / 32) < near for a, b, near in spots): want[v, u] = False; free.append((round(float(u / 2), 1), round(float(v / 2), 1), kind))
    if free: print("left open for a base, oil, bunker or unit:", sorted(set(free)))
    rects, shut = level.rects, {}
    for v, u in list(MAPS[name].get("unblock", ())) + [tuple(q) for q in np.argwhere(empty)]:       # a cell blocked as a whole keeps the other half cells
        if solid[v, u]: shut[v // 2, u // 2] = True
        solid[v, u] = want[v, u] = False
    for y, x in shut: want[2 * y:2 * y + 2, 2 * x:2 * x + 2] |= solid[2 * y:2 * y + 2, 2 * x:2 * x + 2]
    level.rects = lambda y, x: ([] if (y, x) in shut else rects(y, x)) + [(6, i * 8192, j * 8192, -2147483648, (i + 1) * 8192, (j + 1) * 8192) for j in (0, 1) for i in (0, 1) if want[2 * y + j, 2 * x + i]]
    every = np.stack([np.zeros((level.h, level.w), int), *np.mgrid[:level.h, :level.w]], -1)
    M.write_level(level, [level], every, [], path)
    closed = fine(M.Level(name))
    for kind, x, y, _ in level.places():
        if kind in DOCKS and closed[int((y + DOCKS[kind][1]) / 32), int((x + DOCKS[kind][0]) / 32)]: print("  the power station at %.1f, %.1f cannot be reached by tankers" % (x / C, y / C))
    print("%d half cells are open now, %d more are blocked" % (empty.sum(), (fine(M.Level(name)) & ~before).sum()))


def fine(level):
    """Blocked half cells as the engine reckons them."""
    solid = np.zeros((2 * level.h, 2 * level.w), bool)
    for y, x in np.ndindex(level.h, level.w):
        for kind, x0, y0, _, x1, y1 in level.rects(y, x):
            if kind not in (6, 7, 8): continue
            for j, i in np.ndindex(2, 2):
                if x0 < (i + 1) * 8192 and x1 > i * 8192 and y0 < (j + 1) * 8192 and y1 > j * 8192: solid[2 * y + j, 2 * x + i] = True
    return solid


def whole(level):
    """Blocked cells without those of which stand() has blocked a half cell: the limits and reserves are measured in whole cells, and a unit passes beside a car."""
    half = lambda q: q[0] == 6 and q[3] == -2147483648 and q[4] - q[1] == q[5] - q[2] == 8192
    return np.array([[any(not half(q) for q in level.rects(y, x)) for x in range(level.w)] for y in range(level.h)])


def originals(levels, cells, housed):
    """Cells with something of the original maps that is not passable and not one of the houses that were redrawn."""
    return np.array([[bool(levels[n].blocked[v, u]) for n, v, u in row] for row in cells]) & ~housed


def main(name, quick=False, feet=False):
    p, r = MAPS[name], np.random.default_rng(MAPS[name]["seed"])
    plan = json.load(open(PLANS + p["plan"] + ".json"))
    for k in ("road", "contested", "bunkers", "base", "own"): plan[k] = p.get(k, plan[k])
    names = [A, B]
    levels = [M.Level(n) for n in names]
    base = levels[0]
    H, W = base.h, base.w
    cells, taken = np.full((H, W, 3), -1), np.zeros((H, W), bool)
    # room for the landmarks, so that no house gets there
    stored = np.load(PLANS + p["plan"] + "_ruins.npz")
    for i, (x, y, wide, _, _) in enumerate(stored["how"]):
        tall = wide * stored["a%d" % i].shape[0] / stored["a%d" % i].shape[1]
        taken[max(int(y - tall), 0):int(y + .6), int(x - wide / 2):int(x + wide / 2) + 1] = True
    for _, a, b, dx, dy in plan["area"]: taken[int(b - dy / 2):int(b + dy / 2) + 1, int(a - dx / 2):int(a + dx / 2) + 1] = True
    water = river.River(plan, p, H, W) if "bridges" in p else None
    if water: taken |= water.near
    p["apart"] = [(x, y - 1) for x, y, wide, _, _ in stored["how"] if wide < 4.6] + [tuple(plan["block"])]
    reserved = taken.copy()
    p["groves"] = []
    roads, old_houses = lay(plan, p, levels, names, cells, taken)
    busy = taken & ~reserved | roads
    things = [(x, y, p.get("size", {}).get(i, wide), lean, depth, *weathered(stored, i)) for i, (x, y, wide, lean, depth) in enumerate(stored["how"]) if i not in p.get("without", ())] + ([] if quick else props(p, busy, water))
    M.fill(base, cells, r)
    if quick: return layout(base, levels, plan, p, cells, taken, reserved, water, stored)
    if feet:
        canvas = np.zeros((2 * H * HT, 2 * W * HT, 3), np.uint8)
        even = [(y, x) for y, x in np.argwhere(~taken[:H - 1, :W - 1]) if not taken[y:y + 2, x:x + 2].any()]
        houses, _, housed = aged(p, old_houses, busy, canvas, canvas, even, r)
        return stand(name, *piled(p, canvas, things, houses, stored)[2:], originals(levels, cells, housed), R.read_image(R.Map(name).dir + "/map.jpg")[..., :3])

    # the HD picture of the cells, as the engine will put it together
    library, first, packs = [], {}, [M.read_refs(n) for n in names]
    files = sorted({f for q in packs for f in q[0]})
    for f in files:
        first[f] = len(library)
        library += [q.pixels for q in U.read_pack(f)]
    src, refs = np.empty((2 * H, 2 * W, 3), int), np.empty((2 * H, 2 * W, 4), int)
    index, cover = np.zeros((2 * H, 2 * W), int), []
    for y, x in np.ndindex(2 * H, 2 * W):
        n, v, u = cells[y // 2, x // 2]
        f, picture, sy, sx = packs[n][1][2 * v + y % 2, 2 * u + x % 2]
        file = packs[n][0][f]
        src[y, x], refs[y, x] = (first[file] + picture, sy, sx), (1 + files.index(file), picture, sy, sx)
    canvas = U.paste(np.zeros((2 * H * HT, 2 * W * HT, 3), np.uint8), src, library, True)
    # the roots of the clump of trees reach a little into the next row of cells, where a cliff begins on the map they come from
    n = names.index(TREES[0])
    under = [[(first[packs[n][0][f]] + q, sy, sx) for f, q, sy, sx in packs[n][1][2 * (TREES[1] + TREES[3]), 2 * TREES[2]:2 * (TREES[2] + TREES[4])]]]
    roots = U.paste(np.zeros((HT, 2 * TREES[4] * HT, 3), np.uint8), np.array(under), library, True).astype(np.float32)
    del library
    before = canvas.copy()

    # what is new
    windows = []
    even = [(y, x) for y, x in np.argwhere(~taken[:H - 1, :W - 1]) if not taken[y:y + 2, x:x + 2].any()]
    houses, open_ground, housed = aged(p, old_houses, busy, canvas, before, even, r)
    for box in p["erase"]:
        y, x = even[r.integers(len(even))]
        erase(canvas, box, (y * Z, x * Z), r)
        windows.append([int(v * Z) for v in box])
    for x, y in p.get("mend", ()): windows.append(mend(canvas, x, y))
    for box, side in p.get("ends", ()):
        room = [(y, x) for y, x in even if y < H - 4 and x < W - 3 and not taken[y:y + 4, x:x + 3].any()]
        y, x = room[r.integers(len(room))]
        erase(canvas, box, (y * Z, x * Z), r, side)
        windows.append([int(v * Z) for v in box])
    for area in plan["area"] if not p.get("ground") else ():
        x, y, w, h = square(canvas, area, K.R + "art/design/scenery/%s/square.png" % p["plan"], r)
        windows.append([x, y, x + w, y + h])
    if p.get("ground"):
        bare = soils.lay(canvas, p["ground"], p["plan"], open_ground, water, river.region_of, r)
        river.packs_of.clear()
    for row, column in p["groves"]:
        part = canvas[row * Z:row * Z + HT, column * Z:(column + TREES[4]) * Z]
        m = np.clip((np.abs(roots - np.median(roots, (0, 1))).max(-1, keepdims=True) - 22) / 20, 0, 1) * np.clip(1.6 - np.arange(HT)[:, None, None] / HT * 3.4, 0, 1)
        part[:] = np.clip(part * (1 - m) + roots * m + .5, 0, 255)
    if water: water.paint(canvas, r)
    ships(p, canvas)
    if not p.get("ground"): bare = None
    json.dump([[float(q[0]), float(q[1]), float(q[2]), float(q[2] * q[6].shape[0] / q[6].shape[1])] for q in things + houses], open(U.OUT + name + "_things.json", "w"))      # for look.py
    front, blocked, halves, painted = piled(p, canvas, things, houses, stored, windows)

    changed = (np.abs(canvas.astype(np.int16) - before).max(-1) > 1).reshape(2 * H, HT, 2 * W, HT).any((1, 3))
    # tiles with nothing but smoother sand keep their original tile for the game without HD files
    redrawn = changed & (np.abs(canvas.astype(np.int16) - bare).max(-1) > 1).reshape(2 * H, HT, 2 * W, HT).any((1, 3)) if bare is not None else changed
    # but not where an old house or something erased stood: the original tile still shows it
    gone = housed.repeat(2, 0).repeat(2, 1)
    for x0, y0, x1, y1 in p["erase"]: gone[int(y0 * 2):int(np.ceil(y1 * 2)), int(x0 * 2):int(np.ceil(x1 * 2))] = True
    redrawn |= changed & gone
    del bare
    # new ground around a house: what hides units there still does
    for y, x in np.argwhere(changed):
        n, v, u = cells[y // 2, x // 2]
        _, _, there, d, at = packs[n]
        k = int(there[2 * v + y % 2, 2 * u + x % 2])
        if not k or housed[y // 2, x // 2]: continue
        a = np.frombuffer(d, np.uint8, 8192, at + (k - 1) * 8192).reshape(32, 32, 4, 2)
        a = np.stack([a & 15, a >> 4], -1).reshape(32, 32, 4, 4).transpose(0, 2, 1, 3).reshape(HT, HT) * 17
        np.maximum(front[y * HT:y * HT + HT, x * HT:x * HT + HT], a, out=front[y * HT:y * HT + HT, x * HT:x * HT + HT])
    del before
    # the river has no windows of its own: runs of new tiles that are in no window yet
    left = changed.copy()
    for x0, y0, x1, y1 in windows: left[max(y0 // HT, 0):-(-y1 // HT), max(x0 // HT, 0):-(-x1 // HT)] = False
    tight = []
    # whole tiles of one ground are the same: only the first is stored
    same, seen = {}, {}
    for y, x in np.argwhere(changed):
        key = canvas[y * HT:y * HT + HT, x * HT:x * HT + HT].tobytes()
        if key in seen: same[y, x] = seen[key]; left[y, x] = False
        else: seen[key] = y, x
    print("%d different new tiles, %d repeated" % (len(seen), len(same)))
    del seen
    for y in range(0, 2 * H, 4):
        row = np.flatnonzero(left[y:y + 4].any(0))
        for run in np.split(row, np.flatnonzero(np.diff(row) > 3) + 1) if len(row) else (): tight.append((y, run[0], min(y + 4, 2 * H), run[-1] + 1))
    wet = water.wet if water else np.zeros((H, W), bool)
    # the level: new tiles in the palette
    own = Own(2 * H, 2 * W)
    n_own = len(levels)
    pal = base.palette[1:240].astype(np.float32)
    # only colours that the ground of the original maps uses: the others belong to units and team colours, and the game changes them
    pal[~ground_colours(base)[1:240]] = 9999
    warm = np.where((pal[:, 2] > pal[:, 0] + 8)[:, None], 9999, pal)         # no blue in dark grass or shadows either
    small = canvas.reshape(2 * H * 32, 4, 2 * W * 32, 4, 3).mean((1, 3), dtype=np.float32)
    over = front.reshape(2 * H * 32, 4, 2 * W * 32, 4).mean((1, 3), dtype=np.float32) > 128
    new = np.zeros((H, W), bool)
    for y, x in np.ndindex(H, W): new[y, x] = redrawn[2 * y:2 * y + 2, 2 * x:2 * x + 2].any() or blocked[y, x] or wet[y, x] or roads[y, x] and levels[cells[y, x, 0]].blocked[cells[y, x, 1], cells[y, x, 2]]
    for y, x in np.ndindex(2 * H, 2 * W):
        if not new[y // 2, x // 2]: continue
        n, v, u = cells[y // 2, x // 2]
        q = np.s_[y * 32:y * 32 + 32, x * 32:x * 32 + 32]
        if redrawn[y, x]:
            s = small[q].reshape(-1, 3)
            t = 1 + np.where(s[:, 2] > s[:, 0] + 6, ((s[:, None] - pal) ** 2).sum(-1).argmin(1), ((s[:, None] - warm) ** 2).sum(-1).argmin(1)).reshape(32, 32)
            own.add(0, y, x, t)
            own.add(1, y, x, np.where(over[q], t, 0))
        else:
            for k in (0, 1):
                t = int(levels[n].tiles[k][2 * v + y % 2, 2 * u + x % 2])
                if t: own.add(k, y, x, np.frombuffer(levels[n].l.d, np.uint8, 1024, t + 4).reshape(32, 32))
    for y, x in np.argwhere(new):
        n, v, u = cells[y, x]
        own.box[y, x] = [(6, 0, 0, -2147483648, 16384, 16384)] if blocked[y, x] else [(7, 0, 0, -2147483648, 16384, 16384)] if wet[y, x] else [] if roads[y, x] or housed[y, x] or water and water.near[y, x] else levels[n].rects(v, u)
    print("%d cells of old houses are free now" % sum(bool(levels[cells[y, x, 0]].rects(*cells[y, x, 1:])) for y, x in np.argwhere(housed & new & ~blocked & ~wet)))
    hides = (front > 128).reshape(H, Z, W, Z).mean((1, 3)) > .15
    free = ~(taken & ~reserved) & ~blocked & ~hides
    if water: free &= ~water.shore
    for _, a, b, dx, dy in plan["area"]: free[int(b - dy / 2) - 1:int(b + dy / 2) + 2, int(a - dx / 2) - 1:int(a + dx / 2) + 2] &= True
    old = cells.copy()
    for y, x in np.argwhere(new): cells[y, x] = n_own, y, x
    solid = blocked | wet | np.array([[bool(own.rects(y, x)) if new[y, x] else levels[old[y, x, 0]].blocked[old[y, x, 1], old[y, x, 2]] for x in range(W)] for y in range(H)])
    for x, y in p.get("free", ()): free[y, x] = not solid[y, x]
    np.savez_compressed(PLANS + p["plan"] + "_free.npz", free=free, solid=solid)
    moved, starts = place(base, plan, p, free, solid)
    M.write_level(base, levels + [own], cells, moved, K.R + "bin/LEVELS/640/%s.LVL" % name.upper())
    reserves(name)
    level = M.Level(name)
    M.check_rigs(level)
    M.check_new(level)
    check(level)
    stand(name, halves, painted, originals(levels, old, housed), canvas)

    # the pack
    pictures = []
    boxes = [(max(y0 // HT - 1, 0), max(x0 // HT - 1, 0), min(-(-y1 // HT) + 1, 2 * H), min(-(-x1 // HT) + 1, 2 * W)) for x0, y0, x1, y1 in windows]
    for a, b, c, d in boxes + tight:
        k = len(pictures)
        for y, x in np.argwhere(changed[a:c, b:d]) + (a, b):
            if refs[y, x, 0]: refs[y, x] = 0, k, y - a, x - b
        pictures.append((a, b, c - a, d - b, R.encode_blocks(canvas[a * HT:c * HT, b * HT:d * HT].astype(np.float32)).reshape((c - a) * 32, -1, U.B)))
    for (y, x), (v, u) in same.items(): refs[y, x] = refs[v, u]
    assert (refs[changed][:, 0] == 0).all()
    for y, x in np.ndindex(2 * H, 2 * W):
        if changed[y, x]:
            a = np.rint(front[y * HT:y * HT + HT, x * HT:x * HT + HT] / 17).astype(np.uint8)
            if not level.tiles[1][y, x] or not a.any(): continue
            a = a.reshape(32, 4, 32, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
            cover.append((a[:, ::2] | a[:, 1::2] << 4).tobytes())
        else:
            n, v, u = old[y // 2, x // 2]
            _, _, there, d, at = packs[n]
            k = int(there[2 * v + y % 2, 2 * u + x % 2])
            if not k: continue
            cover.append(d[at + (k - 1) * 8192:at + k * 8192])
        index[y, x] = len(cover)
    m = R.Map(name)
    U.write_pack(m, name, pictures, refs, files, index.astype("<u2").tobytes() + struct.pack("<I", len(cover)) + b"".join(cover))
    print("%d new tiles, %d in front of units" % (changed.sum(), len(cover)))
    os.makedirs(m.dir, exist_ok=True)
    os.makedirs(U.OUT, exist_ok=True)
    R.write_image(U.OUT + "map.png", canvas[::2, ::2].astype(np.float32))
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", U.OUT + "map.png", "--out", m.dir + "/map.jpg"], check=True, capture_output=True)
    # preview with blocked cells and places
    show = canvas[::8, ::8].astype(np.float32)
    for y, x in np.argwhere(level.blocked): show[y * 32 + 13:y * 32 + 19, x * 32 + 13:x * 32 + 19] = 255, 0, 0
    kinds = {q[3]: q[0] for q in base.places()}
    for q, x, y in moved:
        colour = {M.START: (255, 255, 255), M.OIL: (0, 0, 0), M.BUNKER: (0, 200, 255), M.UNIT: (255, 255, 0)}.get(kinds[q], (255, 0, 200))
        s = 3 if kinds[q] == M.UNIT else 12
        show[max(int(y / 2) - s, 0):int(y / 2) + s, max(int(x / 2) - s, 0):int(x / 2) + s] = colour
    R.write_image(U.OUT + name + "_plan.png", show)
    R.write_image(U.OUT + name + "_original.png", level.rgb[::2, ::2])


def layout(base, levels, plan, p, cells, taken, reserved, water, stored):
    """Where everything stands, in seconds and without the pictures: the ruins count as boxes. Writes <plan>_layout.png."""
    H, W = base.h, base.w
    blocked, hides = np.zeros((H, W), bool), np.zeros((H, W), bool)
    for i, (x, y, wide, _, _) in enumerate(stored["how"]):
        tall = wide * stored["a%d" % i].shape[0] / stored["a%d" % i].shape[1]
        a, b = max(int(x - wide * .42), 0), int(np.ceil(x + wide * .42))
        blocked[int(y - 1.2):int(y), a:b] = True
        hides[max(int(y - tall), 0):int(y - 1.2), a:b] = True
    wet = water.wet if water else np.zeros((H, W), bool)
    roads = water.near & ~water.wet if water else wet
    free = ~(taken & ~reserved) & ~blocked & ~hides
    if water: free &= ~water.shore
    solid = blocked | wet | np.array([[bool(levels[n].blocked[v, u]) for n, v, u in row] for row in cells]) & ~roads
    for x, y in p.get("free", ()): free[y, x] = not solid[y, x]
    known = PLANS + p["plan"] + "_free.npz"
    if os.path.exists(known): free, solid = (np.load(known)[k] for k in ("free", "solid"))       # measured by the last whole run
    show = np.full((H * 24, W * 24, 3), (150, 95, 50), np.float32)
    def fill(m, colour):
        for y, x in np.argwhere(m): show[y * 24 + 1:y * 24 + 23, x * 24 + 1:x * 24 + 23] = colour
    fill(~free, (100, 70, 45)); fill(hides, (90, 60, 90)); fill(solid, (40, 30, 25)); fill(wet, (60, 90, 130))
    try: moved, starts = place(base, plan, p, free, solid)
    except SystemExit as e: print(e); moved = [(None, a * C, b * C) for a, b in plan["base"]]
    kinds = {q[3]: q[0] for q in base.places()}
    for q, x, y in moved:
        kind = kinds.get(q, M.START)
        if kind == M.UNIT: continue
        colour = {M.START: (255, 255, 255), M.OIL: (0, 0, 0), M.BUNKER: (0, 200, 255)}.get(kind, (255, 0, 200))
        show[int(y * 24 / C) - 7:int(y * 24 / C) + 7, int(x * 24 / C) - 7:int(x * 24 / C) + 7] = colour
    R.write_image(PLANS + p["plan"] + "_layout.png", show)
    if moved[0][0] is None: return
    # free cells about equally far from both sides: places for the oil between them
    way = [rules()["ways"](solid, x / C, y / C) for q, x, y in moved if kinds[q] == M.START]
    a, b = [np.min([w for w, s in zip(way, rules()["SIDE"]) if s == k], 0) for k in (0, 1)]
    print("in the middle:", " ".join("%d,%d:%d/%d" % (x, y, a[y, x], b[y, x]) for y, x in np.argwhere(free & (abs(a - b) <= 4) & (np.minimum(a, b) > 9))))
    at = lambda kind: [(x / C, y / C) for q, x, y in moved if kinds[q] == kind]
    g = rules()
    report(solid, at(M.START), at(M.OIL), at(M.BUNKER), g)
    far, side = np.array(g["measure"].oil), np.array(g["SIDE"])
    for i in range(6): print("  base %d:" % (i + 1), " ".join("%.0f,%.0f:%.0f" % (*at(M.OIL)[k], far[i, k]) for k in np.argsort(far[i])[:9]))
    for (x, y), a, b in zip(at(M.OIL), far[side == 0].min(0), far[side == 1].min(0)):
        if abs(a - b) < 9 and min(a, b) > 8: print("  oil at %.1f, %.1f: %d and %d steps from the sides" % (x, y, a, b))


def place(base, plan, p, free, solid):
    """An oil well of the plan can lie in a corner that is hidden now: arrange() moves it to the nearest free ground.
    Places of an approved map stay as they are: keep names the file with them."""
    if p.get("keep"):
        kept = json.load(open(K.R + p["keep"]))
        assert [q[0] for q in kept] == [q[3] for q in base.places()], "the places belong to another level"
        bad = ["%.1f, %.1f" % (x / C, y / C) for (_, x, y), q in zip(kept, base.places()) if (x, y) != (q[1], q[2]) and solid[int(y // C), int(x // C)]]      # what never moved is no base, oil or bunker
        if bad: raise SystemExit("something new stands on a place of a base, oil or bunker at " + "; ".join(bad))
        return kept, None
    spots = lambda *keys: [(a * C, b * C) for k in keys for a, b in plan[k]]
    g, wells = rules(), spots("own", "contested")
    common = np.zeros(free.shape, bool)
    for a, b, rx, ry in plan.get("island", ()):
        y, x = np.mgrid[:free.shape[0], :free.shape[1]] + .5
        common |= ((x - a) / (rx + 1)) ** 2 + ((y - b) / (ry + 1)) ** 2 < 1
    for turn in range(2):       # the second time with the oil of each base at the right distance from where everything stands now
        moved, starts = M.arrange(base, free, spots("base"), wells, spots("bunkers"), p["row"], 400, p.get("tight", False), common)
        if p.get("wells") == "plan": break         # the oil stays where the approved draft has it
        if turn == 0: wells = nearby(g["ways"], base, free & ~common, solid, moved, starts) + spots("contested")
        for (a, b), (c, d) in p.get("swap", ()) if turn == 0 else ():
            i = min(range(len(wells)), key=lambda i: np.hypot(wells[i][0] / C - a, wells[i][1] / C - b))
            wells[i] = c * C, d * C
    return moved, starts


def nearby(ways, base, free, solid, moved, starts):
    """Three deposits for every base: steps to it as in the plans, clear of its buildings, nearer to it than to any other base."""
    kinds = {q[3]: q[0] for q in base.places()}
    there = [(x / C, y / C) for q, x, y in moved if kinds[q] not in (M.OIL, M.BUNKER, M.UNIT)]
    field = [ways(solid, starts[i][0] / C, starts[i][1] / C) for i in range(6)]
    result, places = [], [(y, x) for y in range(2, free.shape[0] - 2) for x in range(2, free.shape[1] - 2) if free[y - 1:y + 2, x - 1:x + 2].all()]
    for steps in (7, 12, 14):
        for i in range(6):
            for clear, gap in ((2.3, 4), (1.6, 3.4), (1.2, 2.5)):
                fit = [(abs(field[i][y, x] - steps), y, x) for y, x in places if field[i][y, x] + 3 <= min(f[y, x] for k, f in enumerate(field) if k != i)
                       and all(np.hypot(x + .5 - a, y + .5 - b) >= clear for a, b in there) and all(np.hypot(x + .5 - a, y + .5 - b) >= gap for a, b in result)]
                if fit and min(fit)[0] <= 2: break
            _, y, x = min(fit)
            result.append((x + .5, y + .5))
    return [(a * C, b * C) for a, b in result]


def rules():
    f = HERE + "/../design/maps/landmarks/plan.py"
    s, g = open(f).read(), {"__file__": f, "__name__": "plan"}
    exec(compile(s[:s.index('print("original maps')], f, "exec"), g)
    return g


def check(level):
    """The limits of plan.py, measured on the finished level."""
    g = rules()
    at = lambda kind: [(q[1] / C, q[2] / C) for q in level.places() if q[0] == kind]
    report(whole(level), at(M.START), at(M.OIL), at(M.BUNKER), g)
    for w in check_reserves(level, g): print("  " + w)


def report(blocked, starts, oil, bunkers, g):
    m = g["measure"](blocked, starts, oil, bunkers)
    print("  ".join("%s %s" % (k, " ".join("%.0f" % v for v in m[k])) for k in m))
    for what, low, high in g["LIMITS"]:
        for i, v in enumerate(m[what]):
            if not low <= v <= high: print("  base %d: %s %.0f is outside of %d to %d" % (i + 1, what, v, low, high))
    for w in g["alone"](g["measure"].between) + g["uneven"](g["measure"].oil) + g["draws"](g["measure"].between, g["measure"].oil): print("  " + w)


HOME, FOUGHT, RICH = 50000, 100000, 200000      # what a deposit holds, by whose it is


def reserves(name):
    """Writes into the level what every deposit holds: most between the sides, the richest about equally far from both."""
    path = K.R + "bin/LEVELS/640/%s.LVL" % name.upper(); level = M.Level(name); g = rules()
    at = lambda kind: [(q[1] / C, q[2] / C) for q in level.places() if q[0] == kind]
    g["measure"](whole(level), at(M.START), at(M.OIL), at(M.BUNKER)); far = np.array(g["measure"].oil); side = np.array(g["SIDE"])
    a, b = far[side == 0].min(0), far[side == 1].min(0); lead = abs(a - b)
    wells = [q for q in level.places() if q[0] == M.OIL]; rigs = [q for q in level.places() if q[0] in M.RIGS]
    ruled = np.array([min(np.hypot(q[1] - r[1], q[2] - r[2]) for r in rigs) < 40 for q in wells])
    fought = (lead <= 7) & (np.minimum(a, b) > 9) & ~ruled
    middle = [np.hypot(q[1] / C - level.w / 2, q[2] / C - level.h / 2) for q in wells]
    centre = MAPS[name].get("rich")       # the place of the richest, if the map has a middle of its own
    order = sorted(np.nonzero(fought)[0], key=lambda i: (np.hypot(wells[i][1] / C - centre[0], wells[i][2] / C - centre[1]) if centre else 0, lead[i], middle[i])); rich, rest = [i for i in order[:1] if lead[i] <= 5], order[1:]
    # as many rich ones for either side: the one with fewer decides
    one, two = [i for i in rest if a[i] < b[i]], [i for i in rest if a[i] > b[i]]
    for i in rest:
        if a[i] == b[i]: min(one, two, key=len).append(i)
    n = min(len(one), len(two))
    amount = np.full(len(wells), HOME); amount[one[:n] + two[:n]] = FOUGHT; amount[rich] = RICH
    data = bytearray(open(path, "rb").read())
    for q, v in zip(wells, amount): struct.pack_into("<I", data, 8 + q[3] + 60, int(v) // 500)
    open(path, "wb").write(data)
    for i in np.nonzero(amount > HOME)[0]: print("  %.1f, %.1f holds %d, %d and %d steps from the sides" % (wells[i][1] / C, wells[i][2] / C, amount[i], a[i], b[i]))


def check_reserves(level, g):
    """More than usual only between the sides, and about the same amount nearer to each side."""
    wells = [q for q in level.places() if q[0] == M.OIL]; amount = np.array([500 * level.l.u(q[3] + 60) for q in wells])
    far, side = np.array(g["measure"].oil), np.array(g["SIDE"]); a, b = far[side == 0].min(0), far[side == 1].min(0); found = []
    for i in np.nonzero(amount > HOME)[0]:
        if abs(a[i] - b[i]) > (5 if amount[i] > FOUGHT else 7): found.append("the deposit at %.1f, %.1f holds %d and belongs to one side" % (wells[i][1] / C, wells[i][2] / C, amount[i]))
    whose = amount <= FOUGHT       # the richest is nobody's
    one, two = amount[(a < b) & whose].sum(), amount[(a > b) & whose].sum()
    print("oil nearer to the Survivors %d, to the Evolved %d" % (one, two))
    if max(one, two) > 1.25 * min(one, two): found.append("one side has much more oil")
    return found


if __name__ == "__main__":
    if sys.argv[2:] == ["oil"]: reserves(sys.argv[1]); check(M.Level(sys.argv[1]))      # only the reserves of a finished map
    else: main(sys.argv[1], sys.argv[2:] == ["layout"], sys.argv[2:] == ["feet"])
