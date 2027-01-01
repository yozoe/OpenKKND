Read `art/queue/WASTELAND.md` first, then points 2 to 9 of `art/queue/WASTELAND_VEHICLES.md` (work order, blue, seams, unchanged tables, what to save); this note wins over both. Approved drawing: `art/design/style-goal/wasteland/sentinel_droid.png`.
`original.png` and `reference.png` decide sizes, outline and places, the drawing decides parts, materials and wear. Tables, attachment points and how the walk was measured are in `art/design/sentinel_droid/notes.md`.
There is no earlier queue copy of this unit: former script, pack and picture are in `art/prototype/out/queue/sentinel_droid-v1.*`. `art/prototype/robot.py` is shared and must not be changed: put what you need into your own script.

Sister of the finished `plasma_tank` (`bin/HD/`, `art/design/plasma_tank/wasteland.jpg`, its script): same blue, bare steel, cyan, same wear. Put yours beside it at the same scale after every change.

Lessons of the Plasma Tank, do them right at once:
- No even speckles, no rows of short orange rust dashes, no flat single-coloured plates, no smooth balls and tubes. 3 to 5 clearly different shades of blue, 4 to 6 LARGE places worn to grey steel, dust on top, dirt on the lowest third, matt.
- Cyan light lies inside its opening, uneven and dim; mask byte 0, it stays cyan for every side. It must be seen at game size. Blue armour is in the mask.
- Small parts of the drawing vanish at game size: model the large and middle ones boldly, at least 3 HD pixels wide, leave out the rest.

Movement: the same poses, feet and timing as now (`walk.json`, `BOB`, mirrored directions). Parts are rigid and turn in real joints, nothing bends, no gap opens and nothing pokes through in any frame: look at ALL directions of one step enlarged. Feet stay on the ground where they stand. Wear belongs to the part and does not swim.
Shots and beams stay byte for byte as they are. Pack at most 1.5 times the former one.

Sentinel Droid: small crab-like spider with four legs.
- Measured: shell 16 game pixels across, 22 with the frame; housing 19 x 10, gun 16 long; feet 40 from left to right and 26 from front to rear. The body of the drawing is larger and its ring higher than that: follow the numbers.
- Body: low blue band between narrow steel rings. Egg-shaped faceted blue housing, pale hatch on the rear half, small cyan light on top, welded patch.
- Each leg: blue cap at the hip, pale upper segment, blue cap at the knee, angular pale shin with a visible piston, blunt spike. One knee without its cap, one leg repaired. Legs are pale and bright enough to be told from the ground in all directions.
- Gun is a LASER: finned root, two ceramic rings, evenly tapering, tip a third as thick as the root, round cyan lens 4 to 5 HD pixels with a soft dim halo. No hollow tube. Pale steel as its main colour.
- Turret and body are separate sprites: cable and fins turn with the turret and touch nothing of the body.

Finish with `outline.jpg`, `wasteland.jpg` (drawing, model enlarged in 4 directions, original, old and new pack at game size in 8 directions on sand and grass), `walk.jpg` (one direction from the side and one from the front, all frames, original above new) and `check.jpg`. At least three rounds beside the drawing at three times game size.

### Second pass: surfaces and gun

Shape, legs, poses and outline are right: keep them.
- The gun ends like a needle and its lens cannot be seen at game size. Tip a third as thick as the root, lens 5 HD pixels across in every direction in which the front is seen, otherwise a soft cyan rim at the tip.
- The body ring is one large flat blue disc, it looks like a flying saucer. Divide its top by 6 radial plates with steps, one missing plate shows dark machinery, one faded; slope steeper, steel ring narrower.
- Worn places: hard irregular edges instead of soft grey clouds. Blue less bright, about rgb 46 71 135, plates of clearly different shade, rust and dirt running down.
- Knee and hip caps are round marbles: flat-topped armour caps with two bolts and a dark bearing beside them.
- Crisp render, no blurred texture.
