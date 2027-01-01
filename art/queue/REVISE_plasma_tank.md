Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_VEHICLES.md` first; they are the reason for this revision and win over the general notes, this note wins over both. Approved drawing: `art/design/style-goal/wasteland/plasma_tank.png`.
`original.png` and `reference.png` decide sizes and proportions. `art/design/plasma_tank/notes.md` has tables and attachment points.

Plasma Tank: a secret weapon of the old army that lay sealed in a bunker for decades, used by whoever finds it. More advanced than anything else in the game, but corroded and repaired by hand. Worn army steel, not scrap: no sandbags, baggage or tarpaulin.

Hull, one sprite, stocky: measure it, about 1.15 times as long as wide, shorter than in the drawing.
- Two thick side pods, each a little less than a third of the width, with bevelled, rounded ends and flat facets, not smooth balloons. They stick out in front of and behind the body, so that the hull has the shape of an H from above, as in `original.png`. Low tracks below them.
- Body between them, blue up to its ends. Front: sloping plate with a glowing cyan window of old thick cracked glass. Rear: a thin cyan line over the width of the body and one small cyan light at the rear end of each pod. These lights are in the original and have to be seen at game size.
- One pod with a welded plate of bare rusty steel, one with an open place showing cables, one end dented.

Gun, second sprite, turns by itself. The user rejected the former barrel: it looked like a cannon for shells. Gun A of the drawing was chosen:
- Two straight parallel rails of light grey steel with a narrow slot between them, three clamps, two blunt prongs at the tip. No tube, no bore, no muzzle. In the slot a glowing cyan core over the whole length, a brighter point between the prongs.
- At game size the core has to be seen in ALL 16 directions: make the slot open towards the top as well, 3 to 4 HD pixels wide in the sprite, and the point at the tip 5 to 6 HD pixels with a soft halo. Dim as of a weapon at rest: no beam, no lamp.
- Length and thickness of the whole gun as in `original.png`, NOT as in the drawing, where it is too long. Light grey stays its main colour. Heat discolouration (straw, brown, violet) at the last fifth only, soot, one crude clamp.
- Open fork at the root, two curved pipes at the sides that enter it with a small cyan ring, three thick pipes bent over the back of the small faceted blue turret, one cable.

Glow is colour of the surface itself and in the additive halo, mask byte 0: it stays cyan for every side. Blue armour is in the mask.
Paint: the drawing is a little too clean. Plates differ clearly in shade, few LARGE places flaked to steel at edges and pod ends, dust on the lower quarter. No even speckles, no dense net of scratches.

Unchanged: tables, 16 directions, anchor, place on the ground, bearing of the turret (check each direction against the attachment points within one pixel), shots and star byte for byte as they are.
There is no earlier queue copy of this unit: the former script and pack are in `art/prototype/out/queue/plasma_tank-v1.*`. Neighbours at the same scale: `anaconda_tank`, `autocannon_tank`. Finish with `outline.jpg`, `wasteland.jpg` and `check.jpg`. The pack is not larger than 1.5 times the former one.

### Second pass

Hull, pods, lengths, places and attachment points of the first pass agree with the original: keep them. Look at `check.jpg` beside the approved drawing and correct:

- Energy core: now a flat cyan line of even width and full brightness from the turret to the tip, like a strip of tape on top of a grey block. It lies INSIDE the slot: dark walls on both sides, hidden under the clamps and under the closed rear part of the fork, a little uneven, darker near the root and brighter towards the tip,
  faint cyan light on the inner edges of the rails. Still seen in all 16 directions at game size, but dimmer than the front window.
- Gun: the block below the slot is too high and heavy. Two slim separate rails with air between them, the two prongs at the tip clearly apart with the point of light between them, not a ball on top. Rails bare steel with soot and heat colours at the last fifth, clamps of different width, one crude.
- Turret: a smooth square box of one even blue without any wear. Faceted as in the original and the drawing: sloping front and sides, chamfered edges, 3 to 4 plates of different shade, seams, worn edges, one hatch, cable along one side.
- Body between the pods: same, plates and worn edges instead of one flat blue.
- Rust: short orange dashes in rows along every seam. Take nearly all of them away. Instead 4 to 6 LARGE irregular places worn to brown-grey steel at the ends and upper edges of the pods, dust on the lower quarter.
- Pods: bevelled plates with visible steps between the sections, one clearly faded, one darker. Blue as `anaconda_tank`, a little darker and less violet than now.
- Front window: old thick glass, darker at the rim, uneven light, fine cracks; not an even bright surface.

At least two rounds beside the drawing and `anaconda_tank` at three times game size.
