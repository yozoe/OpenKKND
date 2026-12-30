Read `art/queue/WASTELAND.md` first; it is the reason for this revision and wins over the general notes.

Flamer: pointed torn blue hood, gas mask with round glasses and corrugated hose, blue patched coat with a ragged, scorched hem down to the knees that swings with the legs (it must not cut
through them), right arm bare with a wrapped forearm, left shoulder with a dented blue plate, canvas bag at the hip. On the back a pipe frame with TWO DIFFERENT tanks: a red fire extinguisher
and a taller blue gas bottle, clearly visible from behind and from the side. Lance of plumbing with a red hand wheel, thick hose from tank to lance. The red tank is dull red and small, so that
nobody takes it for a red team.

### Second pass

The first pass with the new shape is done (hood, two tanks, coat). Keep that geometry and correct these points, reported by the user and seen at 4 times size:

1. **Eyes.** The goggles look like cartoon eyes: light beige rims sticking far out of the hood, black pupils with a white dot; from behind they stand above the hood. The gas mask is ONE dark object:
   charcoal rubber face piece filling the opening of the hood, face in deep shadow; two round lenses of dark glass, smaller, lying nearly flat in the mask, rims of dark gunmetal, no canvas colour,
   no white dot, at most one faint dull reflection near the upper edge, the same side on both lenses. The edge of the hood overhangs them. From behind and from the side-back nothing of the mask is seen
   above or beside the hood. Filter and corrugated hose dark grey, not beige.
2. **Colour**: the blue is pale and washed out. Deeper cobalt as in the drawing, lighter only on top of hood and shoulders; folds and lower hem darker. Still at once visible on all grounds of
   `art/prototype/ground_check.py`, beside the old pack.
3. **Wear**: hem of the coat clearly ragged with notches and a dark scorched edge, not smooth beige patches; one or two stitched patches with a sharp edge; soot on the lance and the lower coat.
4. **Shoulder**: the left shoulder is a smooth blue ball. Make it a bent angular steel plate with chipped edge and visible corner. Skin of the arm a little darker and dirtier. Cap of the gas bottle
   dull brass and smaller, not an orange ball.

Look at the mask enlarged 8 times in all 16 directions before the full render.

### Third pass

The mask is right now, leave it. The claim that the look is reached was rejected: compare honestly, `gameview.png` reduced to the size of the sprite beside the sprite.

1. The figure is a smooth, bright blue shape like a plastic raincoat. Reach the numbers in `art/queue/WASTELAND.md`. Hood, coat, sleeve and trousers must be told apart: four different faded blues, dark folds
   between them, dark seams, a dark belt and brown leather straps across chest and back (the straps of the drawing are missing).
2. The left shoulder is still a ball. Model it as a box-like bent plate of 4 or 5 flat faces with sharp edges, standing off from the shoulder, light worn edge, rust in the dents. The right shoulder:
   torn sleeve edge and bare, dirty skin, no blue ball either.
3. Boots dark brown and black instead of light grey; hose nearly black; lance darker steel with rust brown rings; bandages dirty beige, not white; canvas bag brown, not blue and white; gas bottle an even
   darker blue with a few chips, not blue and white stripes. Black knee pad of tyre rubber on the left knee.
4. Hem: long irregular rags of different length, burnt dark brown at the ends.
