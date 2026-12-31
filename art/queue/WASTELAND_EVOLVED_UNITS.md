### Beasts and vehicles of the Evolved (2026-12-31)

The present HD models look like clean toys and several misread the original. Build the body NEW as geometry after the drawing approved by the user, `art/design/style-goal/wasteland/<unit>.png`. This note and the note of the unit win over the general notes
above and over everything an older report or drawing says (no monsters, no bone spikes, no crossed bones, no green skin).

Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_VEHICLES.md` first. Points 1, 2 and 5 to 9 of the second file hold here word for word: measure `original.png`, block model laid over the original until the outlines agree within about 1 original pixel
(`outline.jpg`), only then details; where drawing and `original.png` differ in proportions, `original.png` wins; same tables, frames, directions, origin, attachment points and muzzle; the present script is the source for tables, movement, `pack` and `check`.

1. Style: same people as the infantry (`bin/HD/berserker.hds`, `bazooka.hds`, `mekanik.hds`; look at `wasteland.jpg` in their folders): wood, hide, rope, old tyres and patched sheet. Put your sprites beside them and beside `oil_tanker.hds`
   (finish of painted steel, wear, lighting, real cast shadow: import or copy materials and shadow from `art/prototype/units/oil_tanker.py`) at the same size after every change. A stranger must take all for the same game.
2. Blue: rgb about 45 72 138 (each within 12), `art/queue/blue.py`, brightness 10 / 50 / 90 % about 32 / 78 / 125, seen at once from above in every direction. The mask covers all blue. Grain 9 to 12 for cloth and fur, 5.5 to 8 for shell and painted plates.
3. Wear in few LARGE shapes (5 to 14 HD pixels) along edges, joints and where men climb: brown-grey steel, bare shell, dust below. No fine mottled pattern, no even speckles, no rows of dots, no white outline round chips, no net of cracks: at game size that looks like camouflage.
   Shell and fur are matt: no gloss, no white highlights.
4. Beasts: correct anatomy, legs with their own joints. Take the phases of the steps from the walking frames of `original.png`. Feet stand on the ground, do not slide or sink, and no leg passes through another leg, the body, cloth or load in any frame.
   Every leg can be followed against the shadow: lighter upper edge, darker underside.
5. People on them: human anatomy, sunburnt red-brown skin (about rgb 150 105 78 in the light), torn worn blue cloth. Hands hold what they should hold, no arm without a hand. No blue faces.
6. Parts that turn on their own (gun, turret) keep attachment point, tables and place of the muzzle. Nothing on the body touches them at any of the 16 relative headings: check with the method of `art/prototype/swing_check.py`.
7. No emblems, letters, skulls or spikes anywhere. The red arrow of derrick and drill rig belongs to the original and stays.
8. At least two rounds of comparison (4 times enlarged, and at game size on sand, red earth, grass and paving with `art/prototype/ground_check.py`). Finish with `wasteland.jpg`: drawing, 4 directions enlarged 4 times, below them original, old and new pack at game size in 8 directions.
   The report says plainly what is still weaker than the drawing.

### What the first four taught

Shape, proportions and blue of the first four were right at once. Their faults were in the materials:

- Bare steel was nearly white: mid grey with grime (rgb about 125 120 112 in the light, 70 66 60 in the shade), only planks and barrels that are pale in the original a little lighter.
- Wood had the colour of sand: weathered dark grey-brown (about 105 80 58 in the light, 45 34 26 in the shade).
- Fur was made of hard, broad spikes like feathers: many thin strands lying close to the body, all pointing backward, the outline only slightly tufted.
- Painted sheet had the grain of wood: calm plates that differ in shade, wear at the edges.
