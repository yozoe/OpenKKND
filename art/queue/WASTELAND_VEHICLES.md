### Vehicles of the Survivors (2026-12-30)

The present HD models are wrong in shape: they were made after a drawing that had misread several of the original sprites. Do not repaint them, build the body NEW as geometry.

1. Two pictures decide. `original.png` in the folder of the unit (enlarge it without smoothing until single pixels show, all 16 directions): outline, proportions, parts, their places and which part has which colour.
   `art/design/style-goal/wasteland/<unit>.png`, approved by the user: how these parts look close up, plates, wear, cargo. Where they differ in proportions, `original.png` wins. The user looks at this more than at anything else:
   the sprite must be recognised at once as the unit of 1997.
2. Work order: a) write down length, width, height, wheels and gun in original pixels, measured in the views from the side, from the front and at 45 degrees; b) a plain grey block model with these numbers, laid half transparent over
   the original in N, E, S, SE, W and corrected until the outlines agree within about 1 original pixel (torn edges and cargo may stick out 1 to 2 more; the black shadow of the original is not part of the vehicle);
   c) only then plates, details, colours. Save the comparison of step b as `outline.jpg` in the folder of the unit.
3. Same army as `anaconda_tank` and `cannon_tower` (look at `wasteland.jpg` there and at the packs): large plates of different age, size and shade riveted over one another, some torn or bent edges, weld seams, rust from the bolts, cargo tied on.
   As real geometry where it changes the outline or throws a shadow, as paint otherwise.
4. Blue: rgb about 46 71 135 in `art/queue/blue.py`, like SWAT and Anaconda. It is clearly seen from above in all directions, also after all the wear: roof, bonnet, deck, rails, pods. The drawings of some units have a bit less blue than is good at game size; the blue parts of
   `original.png` stay mostly blue. Bare steel is pale to mid grey as in the original, not brown: rust sits at edges and bolts only, otherwise the vehicle vanishes on sand.
5. Hollow muzzles, exhausts and nozzles are real open tubes with a wall. Barrels are straight, round, and leave the middle of their mount. All wheels and tracks touch the ground; wheels are round and separate.
6. Moving: wheels or tracks turn between the frames as in the present script; body, wear and cargo stay still. Turret and hull are separate sprites with the attachment points as they are now: cargo must not touch the turning gun.
7. Unchanged: tables, frames, directions, origin, place on the ground, order of drawing. The cell of a sprite may become larger if the anchor moves with it.
8. The present script stays as a source for tables, `pack` and `check`; the earlier version is kept in `art/prototype/out/queue/`. New `gameview.png` and `sheet.png`: rename the present ones and their texts to `-v1` first, then copy the approved drawing to `gameview.png`.
   A new `sheet.png` (side, top, front, rear) from Codex' own image tool is welcome for projecting colours, but check it against `original.png` first; if the image tool refuses, build without it and do not try again.
9. Finish with `wasteland.jpg` (as described in `WASTELAND.md`), and a row with original, old pack and new pack at the same size in 8 directions. Blender only through `art/queue/blender.py`.
