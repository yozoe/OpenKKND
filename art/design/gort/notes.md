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
`sheet-v1.png`, first round. Matches: pale dome and collar, two blue lenses, blue shoulder caps, hands and boots, dark body with the brown strip.
The drawing shows pale steel at elbows and knees also when standing; in the original it only shows when the limbs move. Keep it duller.

## Model
- `art/prototype/units/gort.py`, rigid parts only; `check.jpg` shows the finished pack beside the original.
- `walk.json`: lengths of the limbs, eleven poses of the walk and the attack, from `art/prototype/trace_walk.py`.
- Attack: the body bends forward and both arms are stretched to the REAR with the hands hanging down. The beam leaves the two lenses.
- Beam: copy the original HD rings from the saved pack, including their mask and registration.

## B rebuild
Standing bounds without palette index 17 (shadow), inclusive, relative to origin:
N x -18..18 y -53..4, E -7..11 / -55..7, S -19..17 / -53..9,
SE -16..15 / -53..10. Target shoulder span 40, ankle spacing 10.70,
boot length 16, chest depth 13.4, dome diameter 9. No turret or wheels.
The B orthographic views and detail are together in gameview.png. The earlier
concept and its prompt are sheet-v1.png and sheet-v1.txt.

The visor centres retain local x = +/-1.55, y = -6.6 and
z = TOP - SZ - 10 relative to the old neck pivot and the same .45 lean.
The two emission surfaces terminate at -6.61, so the maximum displacement
of the optical centres in any projection is 0.01 game pixel.
The stance and the walk use the fitted joints without rescaling. For each
pose the lowest point on either sole sets the shadow plane. Moving along
the orthographic view ray preserves every projected joint position.
The same castings, dents and paint fields are reused for all 13 poses.

Run block then outline for the first overlay, preview then round3 for the
four-view comparison. Run body in the Blender queue, check with NumPy.
FROM (inclusive) and GORT_ROWS (exclusive) can limit body to a row range.
The final range packs the sprites. A standalone pack step reads existing
renders. Keep queue/gort-v1.hds for the old/new comparison.
