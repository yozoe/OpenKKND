# Sentinel Droid, MOBD 0x42

196 pictures in `SPRITES.LVL`. The turret turns by itself. One cell.

| Table | Use | Directions x frames | Different pictures | Largest |
| --- | --- | --- | --- | --- |
| 1792 | body, idle | 16 x 1 | 16 | 50 x 41 |
| 1920 | body, walking | 16 x 10 | 160 | 51 x 43 |
| 1664 | turret (`turret_SentinelDroid`), idle and firing | 16 x 1 | 16 | 35 x 28 |
| 1536 | laser shot (`dmg_laser_cannon`) | 16 x 4 | 4, shared by the directions | 21 x 21 |

Attachment of the turret: (0, -10) in every direction and frame, so the bearing is above the centre of the body.

No picture of a death exists in this MOBD. Compass order of every table: north first, then clockwise, 16 directions.
`original.png`: contact sheet at 3x. `reference.png`: six directions at 8x, given to Codex. Prompts are next to the drawings.

## Drawing
`sheet.png` is round 4 and final: small round shell with a visible blue band, grey frame, egg shaped housing with hatch, one plain cannon, blue balls at hip and knee.
`sheet-v1.png` had a square stance, `sheet-v2.png` a body twice too wide, `sheet-v3.png` a body too small and flat.
Sizes of the original in game pixels: shell 16 across, 22 with the frame; housing 19 x 10, cannon 16 long; feet 40 from left to right, 26 from front to rear.

## Model
- `art/prototype/units/sentinel_droid.py`, parts and paint from `art/prototype/robot.py`; `check.jpg` shows the finished pack beside the original.
- `walk.json`: measured by `art/prototype/trace_walk.py`. The feet are measured, hip and knee follow from them. Left and right do the same half a walk apart.
- The original draws the turret at one height, so the body does not bob either. Laser shot by script.
