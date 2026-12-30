Read `art/queue/WASTELAND.md` first; it is the reason for this revision and wins over the general notes. Approved drawing: `art/design/style-goal/wasteland/cannon_tower.png`.
Cannon tower: tapering tower patched together from blue steel plates of different sizes and a sheet of blue corrugated iron with a torn lower edge; a heavy rusty I-beam on a block of concrete props up one corner; ladder of bent
reinforcing steel, armoured hatch of an old vehicle as the door, black cables hanging from a hook, sandbags, broken concrete with steel in it and rubble unevenly round the foot; soil fades out into the ground, no
hard edge of a round or square base plate. On top a steel ring and an old rounded tank turret of bare dirty steel, open at the front, with two big bent blue plates at its sides, a hatch and a rolled tarpaulin at the back.
Two hollow barrels of slightly different length.

`art/prototype/units/anaconda_tank.py` and `bin/HD/anaconda_tank.hds` are the finished and approved example of this style. Mistakes of the tank that must not come back:

- Muzzles are hollow tubes with a thick rim, a visible depth and soot, no flat black discs (see `barrel()`).
- The barrels leave the turret at the middle of its front, inside the opening as in the drawing, and never rise above its roof. Compare a side view with the drawing. The two muzzles stay at the points where the shells start.
- The turret sits on its ring in all directions, without a gap and without a visible offset when it turns.
- Paint: calm plates with dark seams, chips and rust at the edges, a few rust runs. No net of dark cracks, no camouflage, no blotches all over. Bags are canvas, the girder and ladder rust brown, concrete grey: not blue.
- The side plates of the turret carry the team colour that is seen from above; both have to be clearly blue.

The area on the ground stays as it is; girder and rubble must not reach over neighbouring cells more than the present base does. The states of the building in the pack (under construction, damaged, destroyed, turret alone) all have to show
the new design; list in the report which sprites there are and that each was looked at. Redraw `icon.png` only if the pack or menu uses it; otherwise leave it and say so.

### Second pass

The tower body has the right parts, but the building still looks like clean plastic (grain 2.8) and the head does not follow the drawing. The claim "OK" was rejected. Put the drawing beside the sprite and correct:

1. **Turret.** It is now a flat slab covered by two blue boards lying on the roof. In the drawing it is a ROUNDED old tank turret of dirty brown-grey steel, high as a dome cut flat at the top, wider at its middle than at the ring; the
   steel roof with a round raised hatch is open to view. The two blue plates are separate, bent, thick shields standing at the left and right SIDE, leaning outwards, higher at the front, with a visible gap and shadow between
   them and the steel, rusty jagged edges, the right one larger than the left one. Front: a dark open recess with a steel frame in which both guns lie. At the back a sagging canvas roll with two straps, dark khaki, not the colour of sand.
   Both shields show their blue from above, about a third of the turret seen from above.
2. **Guns.** Bronze breech rings in the recess, dark steel barrels with a few rust rings, one clearly shorter; not polished chrome. Keep the hollow muzzles.
3. **Tower body.** Each blue plate has its own shade (faded, darker, greyish), overlaps its neighbour with a visible dark step, has weld seams, bolts, chipped edges down to rust and brown runs below bolts and the ring. Corrugated
   sheet lighter and duller blue, with rust along the torn lower edge and a hole. One bare steel plate. Dark dirt from the ground up to a fifth of the height.
4. **Girder**: a real I-beam with two flanges and web, rust orange-brown, clearly standing off from the tower and leaning on its concrete block; now a dark flat strip. **Ladder** thicker, uneven, standing off with a shadow.
   Cable loops black and thick enough to be seen. Door with frame, hinges and wheel. Sandbags as single rounded bags with dark gaps, five to seven of them, rubble with sharp edges.
5. **Soil** round the foot: coarse square pixels now. Fine grains and small stones that thin out softly; the ground of the other buildings is the model.
6. Project colours from the drawing onto the plates (as `skirts()` of `anaconda_tank.py` and `enamel()` do) instead of flat colours.
