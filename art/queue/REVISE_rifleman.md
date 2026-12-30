Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_INFANTRY.md` first; they are the reason for this revision and win over the general notes. Approved drawing: `art/design/style-goal/wasteland/rifleman.png`.
Rifleman, the simplest and most common soldier: blue headscarf knotted at the back with two short flying ends, no helmet; torn blue sleeveless jacket, right arm bare, left arm in a loose quilted blue sleeve; big blue sleeping roll tied with rope
across the upper back, frayed at one end; canvas pouches and a canteen at the belt; patched blue trousers, right knee pad cut from a tyre, left shin bandaged; long rifle with wooden, cloth-wrapped stock and a small scope.
Big shapes at game size: headscarf, sleeping roll, bare arm on one side and blue sleeve on the other. The roll is lighter blue on top than the jacket, so that it is seen from above. No armour, slim outline.

The present sprites come from `art/prototype/export_rifleman.py` and `art/prototype/rifleman.py`. Other units import that second file: do NOT change either of them. Write the new rifleman as `art/prototype/units/rifleman_unit.py`
(never `rifleman.py`) with the steps `preview`, `render` or one per animation, `pack` and `check`; tables, cell size, anchor, frames, directions and the kick of the gun as in `export_rifleman.py`. Pack: `bin/HD/rifleman.hds`; read it before you overwrite it,
a copy is in `art/prototype/out/queue/rifleman-v2.hds`. The original shares one idle picture between NE, E, SE and one between SW, W, NW, keep the middle direction as there.

### Second pass

Pose, proportions and the large parts of the first pass are right: keep them and change only what follows. Drawings and `turnaround.png` stay as they are. Look at `wasteland.jpg` of `swat` and `flamer` beside yours: that is the level of wear to reach.
Compare enlarged 4 times AND at game size after each change; at least two rounds.

1. The cloth carries blotches of equal size everywhere and looks like modern camouflage. Take this pattern out. Instead: folds that follow the body (elbow, belt, crotch, knee), a seam, two sewn patches in another blue-grey, dirt at the hems. Jacket, quilted sleeve, trousers and roll each in a blue of their own.
2. The torn hem of the jacket is missing: 4 to 5 clear strips of different length over the hips, longest at the left thigh, dark at the ends.
3. Black tyre knee pad on the right knee and dirty beige bandage on the left shin have to be seen in all directions that show them; exaggerate them.
4. Headscarf: a knot at the back and two short ends hanging and flying BACK, not a plume standing up from the head. The front edge crosses the forehead, below it a dark, weathered face with stubble.
5. Skin browner and dirtier; it is pale pink. Stock of the rifle dark brown with beige cloth, not orange.
6. Blue a little less saturated: 51 78 144 now, aim at 48 74 134, not darker.
