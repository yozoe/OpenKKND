Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_VEHICLES.md` first; they are the reason for this revision and win over the general notes. Approved drawing: `art/design/style-goal/wasteland/drillrig.png`.

drill rig, the same machine as `art/design/style-goal/wasteland/mobile_derrick.png` after it has unfolded on the oil well, stationary, no wheels, no platform. original.png: the fourth picture of the first row is the finished rig, the ones before show it unfolding, the fifth is damaged.
Parts: a SLIM, tall grey steel tower, slightly narrower at the top, with a small blue square plate on it; above it a rusty brown octagonal collar with small round lamps, switched off; on it a blue square cap; on top a thin dark drill rod in steps, tall. Pale steel supports up the sides of the tower. Foot: small, compact, star-shaped, of big pale steel hinge blocks like fists. From it THREE smooth worn blue plates lie on the ground like petals, bent slightly, to the left, to the right and to the back; towards the front lower LEFT the large pale steel shield of the derrick lies flat on the ground on two arms, long with rounded cut corners and narrow neck, with two dashed faded red lines: the tanker docks there. A bit of dark, oily soil around the foot.

Wear and cargo: tower from old boiler plates with patches and a ladder of welded bars, oil stains, one blue plate on the ground torn at the edge, one with a corrugated patch, the landing shield of two welded plates with worn red dashes, chain and hose at the foot, a few oil cans.

All tables of the present script: unfolding, working with the turning collar, destroyed. In the unfolding frames the same plates and the shield move from the folded state of `mobile_derrick` to the ground: import or copy that geometry, both must look like one machine; if `units/mobile_derrick.py` is still being revised, build the parts here first with the numbers of its sprites. The ground patch of the original stays, soft edge.

### Second pass

Outline, proportions and parts of the first pass agree with the original: keep them and the colour of the blue (it equals Anaconda). Keep all drawings as they are. What is missing in ALL ten vehicles is the wear: at game size they look like new plastic toys, while the
approved drawing and `art/design/anaconda_tank/wasteland.jpg` look salvaged. Put your sprites beside Anaconda's at the same size after every change; at least two rounds; a stranger must take both for the same army.

- Big blue surfaces: 3 to 5 plates that differ clearly in shade (one faded grey-blue, one darker, one bare steel or primer), dark seams 2 HD pixels wide, bent or torn edges as geometry.
- Along ALL edges and where people climb, large irregular places worn down to brown-grey steel (5 to 14 HD pixels), rust running down from bolts, oil and dust in corners and on lower parts. No even speckles, no dots in rows, no noise pattern: that looks like camouflage.
- Blue still dominates the parts that are blue in `original.png`, about four fifths of them stay painted.
- Bare steel pale to mid grey with dirt, not brown and not smooth.

For this unit:
- Plates on the ground as worn as in the drawing: torn edge, corrugated patch, bare places; tower of riveted boiler plates in different grey with oil stains, collar rusty brown.
- Same workmanship as `mobile_derrick`, whose second pass runs at the same time: agree with its script in shape and colour of shield, hinge blocks, plates, collar.
