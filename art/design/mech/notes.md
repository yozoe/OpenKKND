# Mech, MOBD 0x28

180 pictures in `SPRITES.LVL`. The upper body with both arms is the turret and turns by itself. One cell.

| Table | Use | Directions x frames | Different pictures | Largest |
| --- | --- | --- | --- | --- |
| 1432 | pelvis and legs, idle | 16 x 1 | 16, all taken from the walk | 45 x 40 |
| 1560 | pelvis and legs, walking | 16 x 10 | 160 | 45 x 47 |
| 1304 | upper body (`turret_mech`), idle and firing | 16 x 1 | 16 | 42 x 38 |
| 1152 (single animation, not a table) | energy shot (`UNIT_DmgHandler_Mech`) | 4 frames | 4 | 15 x 15 |

Attachment of the upper body: (0, -20) to (0, -22) when idle, (0, -18) to (0, -22) while walking: the body bobs with the steps, so the pelvis has to as well.

No picture of a death exists in this MOBD. Compass order of every table: north first, then clockwise, 16 directions.
`original.png`: contact sheet at 3x. `reference.png`: six directions at 8x, given to Codex. Prompts are next to the drawings.
`reference-upper.png`: the upper body alone in eight directions.

## Drawing
`sheet.png` is round 3. `sheet-v1.png` had a square head in the middle; the original has none: it is a box with an open front on the LEFT shoulder beside the ridge,
and a dark nose jutting out. In `sheet-v2.png` that box stood too high.
Matches now: long cannon on its right arm, short cluster of barrels on its left, flat blue shoulders, ridge, box, dark nose, legs bent backward, blue ankles.
The original is a few pixels wide in the arms, so number and kind of the small barrels are an interpretation. The game fires one kind of shot for the whole robot.

## Model
- `art/prototype/units/mech.py`; `check.jpg` shows the finished pack beside the original.
- Lower part: pelvis and two legs with five joints each, poses in `walk.json` from `art/prototype/trace_walk.py`. The bearing goes up and down with the attachment (`BOB`).
- Directions 1 to 7 are mirrored pictures in the original, so the legs are mirrored there too; otherwise it stands on the wrong leg.
- Standing is a frame of the walk, a different one by direction, as in the original.
- Upper part: one rigid mesh without a shadow on the ground. Not symmetric: never mirror directions. Shot by script.
