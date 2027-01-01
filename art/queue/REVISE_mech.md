Read `art/queue/WASTELAND.md` first, then points 2 to 9 of `art/queue/WASTELAND_VEHICLES.md` (work order, blue, seams, unchanged tables, what to save); this note wins over both. Approved drawing: `art/design/style-goal/wasteland/mech.png`.
`original.png` and `reference.png` decide sizes, outline and places, the drawing decides parts, materials and wear. Tables, attachment points and how the walk was measured are in `art/design/mech/notes.md`.
There is no earlier queue copy of this unit: former script, pack and picture are in `art/prototype/out/queue/mech-v1.*`. `art/prototype/robot.py` is shared and must not be changed: put what you need into your own script.

Sister of the finished `plasma_tank` (`bin/HD/`, `art/design/plasma_tank/wasteland.jpg`, its script): same blue, bare steel, cyan, same wear. Put yours beside it at the same scale after every change.

Lessons of the Plasma Tank, do them right at once:
- No even speckles, no rows of short orange rust dashes, no flat single-coloured plates, no smooth balls and tubes. 3 to 5 clearly different shades of blue, 4 to 6 LARGE places worn to grey steel, dust on top, dirt on the lowest third, matt.
- Cyan light lies inside its opening, uneven and dim; mask byte 0, it stays cyan for every side. It must be seen at game size. Blue armour is in the mask.
- Small parts of the drawing vanish at game size: model the large and middle ones boldly, at least 3 HD pixels wide, leave out the rest.

Movement: the same poses, feet and timing as now (`walk.json`, `BOB`, mirrored directions). Parts are rigid and turn in real joints, nothing bends, no gap opens and nothing pokes through in any frame: look at ALL directions of one step enlarged. Feet stay on the ground where they stand. Wear belongs to the part and does not swim.
Shots and beams stay byte for byte as they are. Pack at most 1.5 times the former one.

Mech: two-legged, broad, hunched, headless.
- Not symmetrical, never mirror the upper part: long gun on its own RIGHT arm, short weapon with blue cuff on its LEFT, box with black opening on the LEFT shoulder beside the ridge, cyan light at the rear of the box, dark nose below the ridge.
- Shoulder plates wide, flat, thick, with small broken corners and one welded patch; seen from above they are the largest blue area. Left one more faded.
- The box: deep black opening with a faint cyan point. The slit in the nose is narrow and dark, higher up than in the drawing, straight, so that the nose does not look like a smiling head.
- Long gun: angular pale grey housing, fins at the root, two rails with a dim cyan core between them, open at the top and at the front, as on the Plasma Tank. The core is seen in all 16 directions, 3 to 4 HD pixels wide. Length as in the original.
- Short weapon: six blunt rods round a cyan lens, no hollow barrels.
- Legs bent backwards with pistons, blue thigh and ankle plates, cyan glint at the ankles, two dark toes. Legs thick enough to carry the body.
- Upper and lower part are separate sprites; the bearing follows the attachment points in every frame.

Finish with `outline.jpg`, `wasteland.jpg` (drawing, model enlarged in 4 directions, original, old and new pack at game size in 8 directions on sand and grass), `walk.jpg` (one direction from the side and one from the front, all frames, original above new) and `check.jpg`. At least three rounds beside the drawing at three times game size.

### Second pass: surfaces and light

Shape, sides, places, poses and outline are right: keep them.
- All cyan parts are flat even strips like tape, and there are too many of equal brightness: eight. Ranking: core of the long gun and lens of the short one the brightest; light at the rear of the box weaker; ankles only a small dim glint, a third of their present area. Inside each opening: dark rim, uneven, brighter in the middle or towards the tip, faint light on the edge beside it.
- The core of the gun lies between two SEPARATE rails with dark walls, interrupted by one clamp and ending between two prongs, as on `plasma_tank`.
- Worn places are soft grey clouds. Hard, irregular, torn edges, steel below a little darker with a thin light edge. White dots as bolts: darker, fewer, with a rust run.
- Plates of the shoulders, thighs and cuff in clearly different blue, rust and dirt running down their fronts; blue less bright, about rgb 46 71 135.
- Legs and arms are smooth tubes: add flat armour plates with seams, dust and oil. Toes: blocky steel with mud, no smooth fingers.
- Crisp render, no blurred texture.
