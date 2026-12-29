# GORT ("Gort The Robot"), MOBD 0x1C

399 pictures in `SPRITES.LVL`. No turret, 2x2 cells, crushes infantry.

| Table | Use | Directions x frames | Different pictures | Largest |
| --- | --- | --- | --- | --- |
| 2620 | idle | 16 x 1 | 16 | 37 x 66 |
| 2684 | attack, bent forward, both arms stretched to the rear | 16 x 5, all five frames the same picture | 16 | |
| 2748 | walking | 16 x 11 (north 10) | 175 | 67 x 74 |
| 2364 | its beam, blue rings (`dmg_gort`) | 16 x 12 | 192 | 23 x 21 |

No picture of a death exists in this MOBD. Compass order of every table: north first, then clockwise, 16 directions.
`original.png`: contact sheet at 3x. `reference.png`: six directions at 8x, given to Codex. Prompts are next to the drawings.

## Drawing
`sheet.png`, first round. Matches: pale dome and collar, two blue lenses, blue shoulder caps, hands and boots, dark body with the brown strip.
The drawing shows pale steel at elbows and knees also when standing; in the original it only shows when the limbs move. Keep it duller.

## Model
- `art/prototype/units/gort.py`, rigid parts only; `check.jpg` shows the finished pack beside the original.
- `walk.json`: lengths of the limbs, eleven poses of the walk and the attack, from `art/prototype/trace_walk.py`.
- Attack: the body bends forward and both arms are stretched to the REAR with the hands hanging down. The beam leaves the two lenses.
- Beam by script: two rings side by side that move on by two pixels per frame, grow and fade; distances per frame in `RINGS`.
