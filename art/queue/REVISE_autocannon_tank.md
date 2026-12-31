Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_VEHICLES.md` first; they are the reason for this revision and win over the general notes. Approved drawing: `art/design/style-goal/wasteland/autocannon_tank.png`.

autocannon tank: low tracked carrier with one huge rotary gun lying openly on top. No turret housing, no cabin, no single barrel, no drum. Measured in `original.png`, width over both tracks = 100:
- body 125 long, low; tracks only 100 long, so that the blue body sticks out in front and behind; blue deck, two dark engine grilles in front of the mount, dark nose with small blue plates, two dark road wheels stand out.
- Gun (separate sprite, turns): 160 long, 19 thick along its WHOLE length, one straight line; front 40 percent SIX slim parallel bare steel barrels in a round bundle with two dark rings and hollow muzzles; behind it the blue receiver just as thick, flat dark box on top above the mount; the last 20 a dark blue round end piece, 13 thick. It lies high above the deck on a strong fork and a turning ring and is balanced in the middle.
- Dish (part of the gun sprite): 33 in diameter, pale steel, upright, beside the receiver on the vehicle's own right side, hollow side with hub forward, domed side backwards.
Proportions as in `art/design/style-goal/wasteland/autocannon_tank-proportions.png`, NOT as in the drawing, where the hull is too long and the barrels too thin; the drawing is right for parts, plates and wear. The user looks at the gun: neither thin nor short and fat.
Firing frames: muzzle flash at the new muzzle, the bundle turns a little from frame to frame.

Wear and cargo: cloth wound round the receiver at one place, cartridge belt from a flat box, dent and riveted patch on the dish, one piece of corrugated iron on a track guard, tarpaulin roll at the rear edge of the body.

### Second pass

Outline, proportions and parts of the first pass agree with the original: keep them and the colour of the blue (it equals Anaconda). Keep all drawings as they are. What is missing in ALL ten vehicles is the wear: at game size they look like new plastic toys, while the
approved drawing and `art/design/anaconda_tank/wasteland.jpg` look salvaged. Put your sprites beside Anaconda's at the same size after every change; at least two rounds; a stranger must take both for the same army.

- Big blue surfaces: 3 to 5 plates that differ clearly in shade (one faded grey-blue, one darker, one bare steel or primer), dark seams 2 HD pixels wide, bent or torn edges as geometry.
- Along ALL edges and where people climb, large irregular places worn down to brown-grey steel (5 to 14 HD pixels), rust running down from bolts, oil and dust in corners and on lower parts. No even speckles, no dots in rows, no noise pattern: that looks like camouflage.
- Blue still dominates the parts that are blue in `original.png`, about four fifths of them stay painted.
- Bare steel pale to mid grey with dirt, not brown and not smooth.

For this unit:
- Deck: patched plates and a worn hatch, clear blue nose with chipped edge. Tracks are light grey and clean: darker, dusty steel with mud and brown pads in between. Receiver: dents, one riveted patch, soot at the barrels. Length and thickness of the gun are right, do not touch them.

### Third pass: muzzle flash only

The user: the flash looks fake. It is a flat orange cone with facets, hard edges and a POINTED root that does not touch the barrels, and it lights nothing. Everything else is approved: hull sprites, standing gun and firing frames 0 and 3 stay byte for byte as they are.

Replace `flame()` in the firing frames 1 (big) and 2 (small), all 16 directions, by a flash as in a photograph of a heavy rotary gun:

1. It begins INSIDE the muzzles and is as wide as the bundle there: white, almost overexposed core that fills the mouths of the one or two barrels just firing (another barrel in frame 2 than in frame 1).
2. From it a main jet and 3 to 5 short, uneven tongues at different angles (10 to 35 degrees), ragged, never symmetrical, no outline and no facets. Colour from the inside: white, pale yellow, thin orange, transparent dark red at the tips. Edge soft over 3 to 6 HD pixels, tips torn into wisps.
   Frame 2 is no smaller copy: jet broken off, two or three glowing scraps that have moved forward, a bit of grey-brown smoke, transparent.
3. A few sparks (1 to 2 HD pixels, short streaks) flying forward, at other places in each direction.
4. Glow: a soft warm halo round the muzzle, additive. The game blends premultiplied (colour + ground * (1 - alpha)), so light is colour with LOW alpha; keep the bright core at high alpha, halo alpha near 0. Check in `hdpack.py` and `src/HdSprites.cpp` that such pixels survive; mask byte 0 in the whole flash.
5. Light on the vehicle: the front third of the barrels, rings and the near edge of the dish are lit warm orange-yellow in frame 1, weaker in frame 2.
6. Shortened with the camera like the present one; towards the viewer (S, SE, SW) round and star-like, away from him partly hidden by the barrels. Length as in the original: about 26 original pixels in frame 1 and 15 in frame 2 at the side; the root stays at the muzzle.
   The cell must be large enough: nothing cut off.

A 2D composition with numpy over the rendered gun, with several layers of noise fixed per direction, is better than a mesh. Look at real photographs' structure, not at cartoon flashes. The flashes in `bin/HD/effects.hds` and `explosions.hds` are the same world: colours must suit them.
Compare original, old and new enlarged on sand, dark earth and green in 8 directions as `flash.jpg` in the folder of the unit, and improve at least three times: does it still look like a sticker? Then start again.
