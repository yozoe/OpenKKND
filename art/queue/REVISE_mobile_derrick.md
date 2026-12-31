Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_VEHICLES.md` first; they are the reason for this revision and win over the general notes. Approved drawing: `art/design/style-goal/wasteland/mobile_derrick.png`.

mobile derrick, squat, about as wide as long and as high, SIX very wide tyres, two rows of three close together, each axle end under a blue box-shaped mudguard.
Parts: in the middle a grey steel cylinder, slightly narrower at the top; on it a rusty brown octagonal collar with small round fittings; on top a low blue cap with a hub. Around the cylinder stand folded up: THREE equal smooth worn blue plates, slightly curved, on the left, on the right and at the back, leaning against the cylinder and sticking outwards at the bottom; at the front ONE very large pale, nearly white steel shield plate, higher than the cylinder is wide, with rounded, cut corners and a narrower neck at the bottom, leaning back. In the four corners between the plates big pale steel hinge blocks like fists. All stands on a low blue chassis.

Wear and cargo: each of the three blue plates patched in another way, one with a corrugated piece, one with a torn lower corner; the shield welded together from two plates with a crude seam and rust running down, but pale; mudguards bent, one of bare steel; steel rope and a tool bag tied to a hinge block.

The folded state of the drill rig: same cylinder, collar, cap, plates and shield. Write these parts as functions that `units/drillrig.py` can import.

### Second pass

Outline, proportions and parts of the first pass agree with the original: keep them and the colour of the blue (it equals Anaconda). Keep all drawings as they are. What is missing in ALL ten vehicles is the wear: at game size they look like new plastic toys, while the
approved drawing and `art/design/anaconda_tank/wasteland.jpg` look salvaged. Put your sprites beside Anaconda's at the same size after every change; at least two rounds; a stranger must take both for the same army.

- Big blue surfaces: 3 to 5 plates that differ clearly in shade (one faded grey-blue, one darker, one bare steel or primer), dark seams 2 HD pixels wide, bent or torn edges as geometry.
- Along ALL edges and where people climb, large irregular places worn down to brown-grey steel (5 to 14 HD pixels), rust running down from bolts, oil and dust in corners and on lower parts. No even speckles, no dots in rows, no noise pattern: that looks like camouflage.
- Blue still dominates the parts that are blue in `original.png`, about four fifths of them stay painted.
- Bare steel pale to mid grey with dirt, not brown and not smooth.

For this unit:
- Worst case of camouflage: the blue carries a fine mottled pattern everywhere. Remove it completely. Calm, matte plates, each with one or two large repairs (corrugated piece, riveted patch, torn corner) and worn edges.
- The white boxes on the platform look like cartons: heavy pale steel hinge blocks with bolts and dirt, as in the drawing. The shield: two plates with one crude weld seam and a few long rust streaks, no wood grain. The cylinder is steel, not wooden boards.

### Third pass: colours only

Geometry, plates and the way the paint is chipped are right: leave them. Beside Anaconda and the autocannon tank it still looks like a toy, because:
1. The wide wheels are cream white. Dark, dusty grey-brown rollers with deep dark grooves as in the drawing, hub discs mid steel grey with dirt; clearly darker than the sand.
2. The cylinder and the hinge blocks are nearly white and smooth: mid grey steel with grime at the bottom, rust under the bolts. Only the shield stays pale, but dirty.
3. The collar is clean orange: rusty dark brown.
4. The blue is lighter and flatter than on the other vehicles: same blue as `autocannon_tank` (`art/queue/blue.py`), plates of different shade, dust in the lower corners.

### Fourth pass: same finish as `oil_tanker`

Put your sprites and those of `bin/HD/oil_tanker.hds` side by side, enlarged 8 times: the tanker is painted, dirty steel, the derrick a smooth plastic model with outlines. Use materials, texture projection, wear and lighting of `units/oil_tanker.py` (import or copy) on the present geometry:

1. Every surface needs its own tone and dirt: at present blue plates, shield, cylinder and platform are flat colours without any structure. Chips as on the tanker (irregular, brown-grey steel inside, no white outline round them). No light lines along all plate edges.
2. The wide rollers are still pale beige: tyre colour of the tanker (dark grey-brown), dust only on the ridges; hub discs dark grey steel.
3. Shield and cylinder: steel tone of the tanker's tank top with scratches, oil and streaks; rust streaks thin and uneven, not wedges.
4. The shadow is a soft ellipse; all other vehicles have a real cast shadow of their shape (shadow catcher as in `units/oil_tanker.py`). Do the same.
5. The outer edges of the left and right plate end in a straight vertical line on the screen in N and S: check that nothing is cut off by the cell or a clipping plane.
6. Wheels, plates, hinge blocks and cargo do not cut into each other; the crate stands on the platform.

Proportions, parts and size stay (`art/prototype/size_check.py`: within 0.5 original pixel of now). Then compare again with the tanker; go on until both look like the work of the same hand.
