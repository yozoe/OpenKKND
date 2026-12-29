# Plasma Tank, MOBD 0x24

51 pictures in `SPRITES.LVL`. The turret turns by itself. 2x2 cells.

| Table | Use | Directions x frames | Different pictures | Largest |
| --- | --- | --- | --- | --- |
| 1048 | hull, idle | 16 x 1 | 16 | 55 x 42 |
| 1176 | hull, moving | 16 x 1 | the same 16 | 55 x 42 |
| 920 | turret (`turret_PlasmaCannon`), idle and firing | 16 x 1 | 16 | 51 x 40 |
| 792 | plasma ball (`dmg_plasma_ball`) | 16 x 1 | 16 | 24 x 24 |
| 768 (single animation, not a table) | small star, use not found in the source yet | 4 frames | 3 | 18 x 20 |

Attachment of the turret: N (0, -3), E (-7, -5), S (0, -10), W (7, -5): the bearing lies behind the middle of the hull.

No picture of a death exists in this MOBD. Compass order of every table: north first, then clockwise, 16 directions.
`original.png`: contact sheet at 3x. `reference.png`: six directions at 8x, given to Codex. Prompts are next to the drawings.

## Drawing
`sheet.png` is round 2. `sheet-v1.png` had a square barrel and a side view a third longer than the view from above.
Matches: two large blue pods, lower hull between them, small turret, three hoops at its rear, one bent pipe on each side, slotted fork, one barrel.
In the side view the barrel sticks out too far: it ends about 5 game pixels in front of the pods. The chips in the paint are dense; use fewer and larger ones.

## Model
- Hull: one pod used twice, middle hull, a visible strip of track and wheels. Nothing moves, the original has no track animation.
- Turret with hoops, pipes, fork and barrel: one rigid mesh, rendered separately. Every bearing position has to fit the attachment within one pixel.
- Shots by script.
- Built in `art/prototype/units/plasma_tank.py`; `check.jpg` shows the finished pack beside the original. Barrel as long as in the original, fewer and larger chips than on the sheet.

## Order of building, all four robots
1. Plasma Tank: 51 pictures, two rigid meshes, and it settles paint, coils and energy shots for the rest.
2. Sentinel Droid: one leg used four times, simple turret.
3. Mech: two bent legs and an asymmetric upper body.
4. GORT: most pictures, long strides, the attack pose and the beam.
Shared: materials and wear, the energy shots (white core, cyan rim), leg planting by script (Sentinel Droid, Mech), the turret check of `anaconda_tank.py`.
