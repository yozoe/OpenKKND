Read `art/queue/WASTELAND.md` first; it is the reason for this revision and wins over the general notes.

Anaconda tank: overlapping blue plates of different size and age along both sides, bent lower edge with one torn skirt that shows wheels and track, octagonal turret patched with a
faded white road sign with a red border and a rack of spare track links, thick ribbed barrel of dark steel with a riveted clamp, at the back a tall crooked exhaust and a short one, tarpaulin roll with straps,
two or three jerry cans, a hanging chain; sandbags on the front left. The front deck in front of the turret must not be bare (the user asked for this before): seams, hatch, weld lines, vents.
Hull and turret are separate sprites: cargo on the hull has to stay clear of the turning turret and barrel in all directions. The turret bearing stays at the attachment points as measured by `check()`.
Tracks grey-brown steel, not orange.

### Second pass

The first pass with the new shape is done. Keep that geometry and correct:

1. Chipped paint on the turret roof is a ring of even small dots and looks artificial. Few irregular chips of different size along edges and corners instead, larger bare spots where crew climb, rust running down from bolts.
2. The barrel is a smooth clean grey tube: darker gunmetal, soot at the muzzle, rust at the rings, the riveted clamp of another metal and slightly crooked.
3. Wheels and tracks browner and dustier, mud in the tracks. Side plates differ in shade: one faded, one darker, one bare rusty steel.
4. The unit has to be visible at once on all grounds of `art/prototype/ground_check.py`, beside the old pack.
5. **Muzzle (the user asked for this in particular).** At present it is a flat black disc in front of a pipe with a paper-thin rim. Make it a real hollow gun:
   - a thick muzzle ring wider than the barrel as in `gameview.png`, wall about a quarter of the outer radius, with a bevelled front edge that catches the light, two or three dents and one chip;
   - a real bore: an open tube going at least two barrel diameters deep, inner wall visible and lit on the lower side, dark grey near the front and black only in the depth; no disc or plug at the opening;
   - soot around the opening that fades backwards over the last fifth of the barrel, uneven, a little brown rust behind it;
   - barrel round without visible facets (at least 40 sides, smooth shading) and centred on the bore in every direction.
   Barrel length and the place of the muzzle on the screen stay as they are, because the game puts the flash there.
6. **Root of the barrel.** The rear end of the pipe lies on the turret roof like a cut-off tube, its end face visible. Give the turret a gun mount (mantlet): a heavy angular steel block set into the front face
   from which the barrel comes out; nothing of the barrel lies on the roof.

Look at the muzzle enlarged 8 times in all 16 directions before the full render; from the front (S, SE, SW) one must look INTO the barrel, from the rear no opening is seen.

### Third pass

Muzzle, bore, soot, rust of the barrel and the gun mount are approved: leave them. Only make the notch in the muzzle ring half as deep, because from behind it looks as if a piece were cut out.

1. Turret (roof and sides), front deck, hull and rear are still one smooth bright blue plastic surface, while the side plates are worn: they look like two different vehicles. Give them the same kind
   of paint as the side plates and `gameview.png`: roof made of plates with dark seams and weld lines, large irregular worn areas down to brown steel along ALL edges, scratches, rust running down from bolts,
   dust in the corners, one plate of another faded blue. Bevelled edges chipped, not clean lines.
2. Reach the numbers in `art/queue/WASTELAND.md` (measured now: rgb 55 100 174, brightness 65 116 145, grain 6.5).
3. The recesses next to the turret are black holes: show dark steel with rivets.
4. Visible at once on all five grounds, roof and deck lighter than the sides.

### Fourth pass: running gear only

The user misses wheels. The approved drawing shows FIVE on each side; the sprites show about three and a half, too large, half hidden by the skirts. Turret, barrel, mantlet, deck, colours, plates and cargo are approved: leave them pixel for pixel as far as possible.

1. FIVE separate, evenly spaced, round road wheels on each side between front and rear of the track, all on the ground run, smaller than now, of two kinds in turn (spoked and solid disc as in the drawing), dark dusty steel with a lighter rim and a dark gap between them.
   Count them in E, SE, SW and W at game size enlarged 4 times: five must be seen.
2. The lower edge of the side plates higher and ragged, so that wheels and the lower run of the track are free; keep the torn skirt at the front as in the drawing, it may hide part of the first wheel at most.
3. Track: brown-grey steel pads with visible gaps, clearly a closed belt around the wheels at front and rear. In `original.png` the grey tracks stick out sideways and are seen from above in every direction: show a strip of the pads outside the plates, about 2 original pixels wide.
   The place on the ground and the width of the whole vehicle stay within 1 original pixel.
4. Moving frames: the pads move on, the wheels turn.

Only the hull sprites change; the turret sprites are taken over byte for byte from the present pack.
