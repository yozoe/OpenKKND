Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_VEHICLES.md` first; they are the reason for this revision and win over the general notes. Approved drawing: `art/design/style-goal/wasteland/pickup.png`.

4x4 pickup, a long, heavy muscle-car pickup with a wide flat body on open wheels, blue almost everywhere.
Parts from back to front: long, wide, flat bed with worn blue floor and low blue walls; low blue cab with sloping windscreen, not higher than a car; on BOTH sides one thick pale steel exhaust pipe that rises slanted from the side in front of the rear wheel up beyond the roof behind the cab; blue bonnet with a big pale steel engine box (supercharger) sticking out in the middle; front with a row of small vertical steel prongs like a rake, across the whole width. A machine gun on a post in the front part of the bed, slim, dark steel (in the game it is a separate moving part, not seen in original.png).

Wear and cargo: bonnet, doors and bed walls of different plates, one door in rust and primer, half of the windscreen covered by wire mesh, one bed wall mended with corrugated iron, tarpaulin and a jerry can in the bed behind the gun, front prongs uneven, one exhaust pipe wrapped with a clamp.

The body is NOT low: its lower edge is at the height of the wheel hubs, a quarter of the total height is air, four rough open wheels (the user asked for this). No monster truck: total size as in `original.png`.
The gun is a separate sprite of the Evolved monster truck (table 704 of 0x2F) that this pack also carries: copy its 16 sprites unchanged from the present `bin/HD/pickup.hds`. Leave its place in the bed free of cargo.
The present sprites come from `art/prototype/export_vehicles.py` and `vehicles.py`; do NOT change them, other scripts import them. Write the new one as `art/prototype/units/pickup.py` with steps `preview`, `render`, `pack`, `check`; tables (1024 two frames, 896, `also` 768), cell and anchor as there.

### Second pass

Outline, proportions and parts of the first pass agree with the original: keep them and the colour of the blue (it equals Anaconda). Keep all drawings as they are. What is missing in ALL ten vehicles is the wear: at game size they look like new plastic toys, while the
approved drawing and `art/design/anaconda_tank/wasteland.jpg` look salvaged. Put your sprites beside Anaconda's at the same size after every change; at least two rounds; a stranger must take both for the same army.

- Big blue surfaces: 3 to 5 plates that differ clearly in shade (one faded grey-blue, one darker, one bare steel or primer), dark seams 2 HD pixels wide, bent or torn edges as geometry.
- Along ALL edges and where people climb, large irregular places worn down to brown-grey steel (5 to 14 HD pixels), rust running down from bolts, oil and dust in corners and on lower parts. No even speckles, no dots in rows, no noise pattern: that looks like camouflage.
- Blue still dominates the parts that are blue in `original.png`, about four fifths of them stay painted.
- Bare steel pale to mid grey with dirt, not brown and not smooth.

For this unit:
- Rust and white primer door, corrugated wall, torn wheel arches of the drawing have to be seen at game size; they have nearly vanished. Bonnet of three different plates.
- The body is still low: a little more air below (lower edge at the height of the hubs), wheels a little bigger, without making the whole vehicle larger.
- Own gun. The shared gun of the monster truck is too big and stands too high. The engine gets a hook: for the pickup it looks for pictures named by the text `#gun_28_%08x%d` % (hash, mirrored), where hash and mirrored are those of the original picture `add()` would replace
  (table 704 of 0x2F, 16 directions). Store them as texts are stored, see `art/prototype/death_pack.py` (original size 32 x 1, hash of the text filled up with zeros to 32 bytes, not mirrored), x and y relative to the top left of the original picture as in `Pack.add`.
  Build it as in the drawing: slim dark steel machine gun with thin barrel, box and simple post, about 65 % of the present size, standing in the front part of the bed, gun just above the cab roof, turning around its post, no shadow. Tarpaulin and can must not touch it in any direction.
  Keep the 16 old pictures in the pack unchanged as well: the monster truck uses them.
