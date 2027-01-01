Read `art/queue/WASTELAND.md` first, then points 2 to 9 of `art/queue/WASTELAND_VEHICLES.md` (work order, blue, seams, unchanged tables, what to save); this note wins over both. Approved drawing: `art/design/style-goal/wasteland/gort.png`.
`original.png` and `reference.png` decide sizes, outline and places, the drawing decides parts, materials and wear. Tables, attachment points and how the walk was measured are in `art/design/gort/notes.md`.
There is no earlier queue copy of this unit: former script, pack and picture are in `art/prototype/out/queue/gort-v1.*`. `art/prototype/robot.py` is shared and must not be changed: put what you need into your own script.

Sister of the finished `plasma_tank` (`bin/HD/`, `art/design/plasma_tank/wasteland.jpg`, its script): same blue, bare steel, cyan, same wear. Put yours beside it at the same scale after every change.

Lessons of the Plasma Tank, do them right at once:
- No even speckles, no rows of short orange rust dashes, no flat single-coloured plates, no smooth balls and tubes. 3 to 5 clearly different shades of blue, 4 to 6 LARGE places worn to grey steel, dust on top, dirt on the lowest third, matt.
- Cyan light lies inside its opening, uneven and dim; mask byte 0, it stays cyan for every side. It must be seen at game size. Blue armour is in the mask.
- Small parts of the drawing vanish at game size: model the large and middle ones boldly, at least 3 HD pixels wide, leave out the rest.

Movement: the same poses, feet and timing as now (`walk.json`, `BOB`, mirrored directions). Parts are rigid and turn in real joints, nothing bends, no gap opens and nothing pokes through in any frame: look at ALL directions of one step enlarged. Feet stay on the ground where they stand. Wear belongs to the part and does not swim.
Shots and beams stay byte for byte as they are. The pack must stay below 90 MB (90,000,000 bytes), GitHub refuses files over 100 MB: crop every sprite tightly.

Gort: giant in human shape, 2 x 2 cells. The user calls the former model ugly (doll with a thimble head, tubes as arms, boots like wellingtons). Build it completely NEW after drawing B; nothing of the old geometry is taken over, only the poses.
- Outline of the original within 2 original pixels when standing; shoulders, forearms and hands may be up to 3 wider on each side, for the powerful shape of the drawing. Same height, same feet on the ground, same place.
- Shoulders clearly the widest part, chest deep, waist narrower, head sunk low in the collar. Collar: thick faceted ring of pale armour segments, resting on chest and shoulders. Head: riveted pale dome, dark visor below it with two round cyan eyes close together, the left one cracked and dimmer, no nose, no mouth.
- Body: dark grey angular armour, channel in the middle with 8 to 10 old copper fins, front and back, seen as the brown strip at game size; the flank torn open once, cables inside.
- Arms: blue shoulder caps of two overlapping layers, one welded patch; open elbow with two pistons; heavy dark forearm; strong blue machine hand with thick fingers.
- Legs: dark thigh, knee joint with piston, huge blue greaves, heel and toe plates, dried mud.
- Dark parts are not black: dark steel between rgb 50 and 95 with lighter edges, so that arms are told from the body and the body from the shadow.
- At game size from the front one must see: pale dome and collar, two cyan eyes, blue shoulders, hands and boots, brown strip.
- Walk: a heavy machine; lengths of limbs, joints and contact of the feet as in `walk.json`. If the thicker boots or hands collide, make them slimmer, not the step wider.
- Attack: leans forward, arms to the rear as now; the beam has to begin at the eyes: move the eyes of the new model to where they were, or check the beam's start against the picture in every direction.
Notes of the drawing for the model: the two dents and hoses between shoulder and collar only as far as they are seen at game size.

Finish with `outline.jpg`, `wasteland.jpg` (drawing, model enlarged in 4 directions, original, old and new pack at game size in 8 directions on sand and grass), `walk.jpg` (one direction from the side and one from the front, all frames, original above new) and `check.jpg`. At least three rounds beside the drawing at three times game size.

### Second pass: it still looks like a toy

Poses, height, feet, beam, eyes, copper fins and file size are right: keep them. The user rejected the former model as ugly, and next to drawing B the new one is still a box with balls on it. Put `wasteland.jpg` beside the drawing and rebuild these shapes:

- Shoulders: now two small balls beside the collar. They are wide, heavy, ANGULAR shells like in the drawing: a sloping upper shell that begins at the collar and hangs out over the arm to the elbow, sharp lower edge, below it a second, darker shell, 3 to 4 facets, dark gap beneath. Each about 1.4 times as wide and high as now; they touch the collar, no hole between.
- Chest: now a straight box. Deep V: widest under the collar (arms close to it), a third narrower at the waist, chest plates left and right of the fin channel with clear steps and chamfered edges, separate flank plates with a dark gap, belt and groin plate. One flank torn open with 3 thick hoses.
- Arms: forearms clearly the thickest part, angular, with two plates, 1.3 times as wide as now; elbow with two visible pistons; hands large, fist half closed, three separate fingers and a thumb as blocks with dark gaps.
- Legs: thighs as two plates over a dark joint, knee with a round bearing; greaves wider at the bottom than at the top, front plate with a step, side plate, dark gap at the ankle. Feet: now flat planks. High blunt toe caps, two toes, heel block, thick sole, dried mud in the lowest fifth.
- Head sits lower, collar segments broader and paler: dome and collar are the brightest parts (rgb about 165 160 150), told at once at game size as in `original.png`. Now they are as grey as the body.
- Blue: too bright and like plastic. As `anaconda_tank` in the game and as in the drawing: rgb about 45 70 135, with clearly faded and clearly dark plates.
- Edges: every large plate has a 1 to 2 HD pixel lighter worn edge and a dark seam beside it, that is what makes it heavy. Crisp render, no blurred texture.
- Shoulders, forearms and hands may be up to 5 original pixels wider than the original on each side, nothing else. Check all frames of the walk in all directions: nothing collides, no gap.

At least four rounds beside the drawing, at three times game size and at game size. Ask each time: giant machine or toy?
