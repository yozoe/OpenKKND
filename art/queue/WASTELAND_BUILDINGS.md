### Buildings of the Survivors (2026-12-30)

Wins over "Keep everything else exactly as it is" in the general notes for buildings: the finished and damaged building, its animated parts, construction stages and preview are all made again in the new design.

1. Two pictures decide. `original.png` in the folder of the building (enlarge without smoothing until single pixels show): outline, proportions, parts and their places, which part has which colour, all states.
   `art/design/style-goal/wasteland/<unit>.png`, approved by the user: how these parts look close up, plates, wear, cargo. Where they differ in proportions or in the place of a part, `original.png` wins. It must be recognised at once as the building of 1997.
2. Work order: a) write down the sizes and places of all large parts in original pixels; b) plain grey block model, laid half transparent over the finished building of the original and corrected until outline and inner edges agree within about
   1 original pixel (small torn edges and cargo may stick out 2 more, never into the ramp, pad or door); save this as `outline.jpg`; c) only then plates, details, colours.
3. Same army as `cannon_tower`, `drillrig` and `mobile_outpost` (packs in `bin/HD/`, `wasteland.jpg` in their folders): large plates of different age, size and shade, riveted or welded over one another, some torn or bent edges, rust runs from bolts,
   chipped concrete with a bit of reinforcing steel, sandbags, cable loops. As geometry where it changes the outline or throws a shadow, as paint otherwise. Put your building beside these three at the same scale after every change.
4. Wear is what was missing in every first attempt so far: at game size the models looked like new plastic toys. Therefore from the start: big blue surfaces of 3 to 5 plates that differ clearly in shade (one faded grey-blue, one darker), dark seams
   2 HD pixels wide; along the edges and where people climb large irregular places worn down to steel (5 to 14 HD pixels); dirt from the ground up to a fifth of the height. No even speckles, no rows of dots, no net of dark cracks, no noise: that looks like camouflage.
   Blue rgb about 46 71 135 in `blue.py`; the parts that are blue in `original.png` stay about four fifths painted and are clearly seen from above. Only they are in the mask of the team colour: concrete, bags, steel, rust, glass and red paint are not.
5. Concrete is light to mid grey as in the original, not brown, so that the building stands out from sand. No surface is smooth and of one colour.
6. ALL states show the new design: finished, damaged, every construction stage, preview, every animated part. Damaged: the same model with holes, broken edges, soot and bent bars at the places where the original shows them, not a darker copy.
   Construction: same parts at the same places as in the original stages; scaffolds, warning lamps and `bin/HD/<unit>.fx` as described under "Under construction", computed again from the new model.
7. Animated parts lie on the building without jump, gap or double part; check each frame composed on the finished AND on the damaged building.
8. Unchanged: tables, frames, origin, place on the ground, preview alpha, order of drawing, attachment points, places where vehicles stop and leave. The patch of soil keeps its size and its soft edge.
9. The present script is the source for tables, `pack` and `check`; the earlier version is kept in `art/prototype/out/queue/`. Rename the present `gameview.png`, `sheet.png` and their texts to `-v1` first, then copy the approved drawing to `gameview.png`.
   A new `sheet.png` for projecting colours is welcome, but check it against `original.png`; if the image tool refuses, build without it: do not try again and do not reword the request.
10. Before the full render at least two rounds of comparison: drawing, original and model at the same scale side by side. Finish with `wasteland.jpg` as described in `WASTELAND.md` (here: drawing, finished, damaged, and old and new pack at game size on sand, red earth,
    grass and dark ground) and `states.jpg` (every state, original beside new, animated parts composed). Look at both yourself before writing the report. Pack not larger than 1.3 times the present one. Blender only through `art/queue/blender.py`.
