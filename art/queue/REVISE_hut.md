Read `art/queue/WASTELAND_BUILDINGS.md` first: its ten points hold here, except everything about blue, the team colour, plates and concrete. This note wins over it and over the general notes. Approved drawing: `art/design/style-goal/wasteland/hut.png`, the five huts and the fire drum.
`original.png` decides sizes, places and outline: first row the five huts (tables 400 to 416), second row the same five destroyed (336 to 352), third the fire drum (table 0, 4 frames).

Miserable shelters of wasteland dwellers who belong to no side: no blue, empty mask of the team colour, no flags, no weapons, no skulls or faces, no thick bone knobs.

- Hide: old, bleached, stiff, unequal pieces with coarse seams as geometry or 2 HD pixels wide, folds and sagging between the poles, torn lower hem, a few holes that show the dark inside. Patches: grey canvas on the first, rusty corrugated sheet on the third.
- Top clearly lighter (pale yellow hide) than the dark brown walls, entrance nearly black: three values that are told apart at game size and on sand.
- Poles crooked, split, tied with rope, one broken and propped up. Ribs slim, curved, pointed, yellowish white, of unequal length, one broken; they have to be seen at game size as in the original.
- The third has its flat roof of crossed sticks, the fourth the large tunnel of ribs and hide at the front, the fifth ribs all round and points above the top.
- Small things of the drawing (pot, canister, half a tyre) only on the soil patch and only where they do not change the outline by more than 2 original pixels.
- Destroyed: the same hut fallen down, its own materials at the places where the original shows them: split poles, torn hide, ribs lying about, soot. Not a darker copy of the whole hut.
- Fire drum: rusty cut oil drum with torn rim. The fire keeps its four frames; drum and soil do not move between them.
- Soil patch: size and soft edge as now. Check sand, red earth and grass with `art/prototype/ground_check.py`.
- Neighbours at the same scale: `mute_drillrig`, `clanhall_wagon`, for wood, hide and rope only. `states.jpg` shows all pictures, original beside new; `wasteland.jpg` drawing, the five huts, old and new pack at game size on four grounds.

### Second pass

Sizes, places, soil patches and the three values (light top, dark walls, black entrance) of the first pass are right: keep them. Close up the huts still look like new plastic tents. Compare `states.jpg` with `original.png` and the approved drawing, and correct:

- Top: the folds all run to one point in the middle like an umbrella or a pumpkin. Wrong: it is a skin of 3 to 4 unequal sewn pieces that SAGS between the poles, with flat areas, a few folds near the corners only, blotches of different yellow and brown, hem hanging unevenly over the edge. Another seam and other holes on every hut.
- Ribs are too thick, too short and too few. In the original they are thin bright arcs, 1 to 1.5 original pixels thick: the second has three on each side of the entrance, the fourth four to five long ones over the tunnel that reach the ground, the fifth about fifteen all round. Count them in `original.png` and place each where it is there.
- Walls: too smooth and even. Overlapping pieces of hide of clearly different brown, coarse seams, torn hem with long tatters, dirt at the foot, two or three real holes.
- Fourth: the tunnel is a smooth bright orange vault. Hide stretched over the ribs, sunk between them, torn front edge, dull red-brown; the entrance irregular.
- Half tyre of the third looks like a caterpillar: a plain worn black ring half in the soil, or leave it out. Corrugated sheet: dull rust, not orange.
- Destroyed: crumpled grey clay with sticks arranged like a star. Instead flat, large torn sheets of the same brown and yellow hide lying over broken poles that fell in different directions, ribs where the original has them, burnt edges. The third is a collapsed roof, not a tidy grid.
- Fire: cartoon flames with outlines. Small real fire: white-yellow root, orange, transparent red tips, soft edge, a little glow on the rim; no outline. Height as in the original, four different frames. Drum: plain rusty steel with torn rim, dark and dull, not red clay with knobs.

At least two rounds, each looked at beside the approved drawing at three times game size.

### Third pass: holes in the tops only

Everything else of the second pass is approved and stays pixel for pixel. In the second and fifth hut two dark holes of equal size lie side by side above the entrance: two eyes and a mouth, the hut is a FACE; in the fourth the hole is a pair of eyes too. Change only the holes in the tops of these three:
- second: one single long tear from the right edge inwards, nothing at the left;
- fourth: one small irregular hole far back at the left;
- fifth: one larger hole near the back right corner with a flap of hide hanging into it, nothing above the entrance.
Holes show the dark inside and a pole, with a frayed light edge, no comb of parallel black strokes. Check at game size that no hut looks like a face. The first and third, all ruins and the fire stay as they are.
