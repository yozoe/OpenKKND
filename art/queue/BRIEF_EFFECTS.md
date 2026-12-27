## Your "unit" is a group of effects

The brief above applies where it fits; there is no unit, no walk, no team colour unless the original sprite has blue in it. The name decides
which pictures are yours. Together the three packs cover everything; never put a picture of another pack into yours.

- `explosions`: MOBD 0x16, only the fireballs: the large, the medium and the small explosions, about 75 pictures.
- `effects`: every other picture of MOBD 0x16 (hits and smoke puffs, jet of the flamethrower, burning and dying people, green splashes,
  electric arcs, muzzle flashes and shots, craters, blue rings), and all of 0x17 (burning oil), 0x33 (oil patch), 0x48 (acid), 0x14.
- `debris`: all of MOBD 0x45: small parts that fly off destroyed vehicles, beasts and buildings, turning in the air.

**Frames.** Walk through all frame tables of the MOBD, and find out in `src/Application/Scripts/{Schrap,Projectiles,Buildings,Scar,Aircraft}.cpp`
and `src/_unsorted_data.cpp` where each table is used. Every distinct picture has to be in exactly one pack. `original.png` shows them all at 6x
(pieces smaller than 20 pixels at 12x) with table and frame.

**Drawings.** One `sheet.png` that shows the look: for explosions four moments (flash, full fireball, fire turning into smoke, last smoke), for the
others the most important pictures. It is the reference for colour and structure. The frames themselves come from Blender, never from the
image tool, so that they follow each other smoothly.

**Look.** Realistic but readable from far away, matching the painted HD units: white-hot core, yellow to deep orange fire with curling, sharply
structured billows, dark brown-black smoke that takes over as the fire dies, some sparks and glowing fragments, a soft warm glow around the
fire during the first half. Not a flat yellow blob, not a cartoon, not blurred. Craters are scorched earth that fades softly into any ground,
with a raised rim. Oil is black with a rainbow sheen at the edges and slow bubbles. Dying people belong to the finished HD rifleman and berserker
in body and clothes; no gore beyond the original's.

**Method.** Procedural volumes or displaced, noise driven shells with emission, in Cycles or EEVEE, evolving over time with one fixed seed per
table; or simulated smoke, if it renders in time. Different tables of a similar explosion get different seeds. The original is played frame by
frame at its own speed: same number of pictures, same centre and extent as the original's picture in each frame (within about 10 %, softer edges
and thin smoke may reach further), same moment of brightest fire, same fading away. The first frame is small and very bright.

**Transparency.** Packs store premultiplied colour and alpha, and the engine draws `colour + background * (1 - alpha)`, limited to white. So:
smoke has a soft alpha; fire is mostly opaque; the glow is colour with an alpha of 8 of 255 and only brightens what is behind it
(the engine skips pixels with alpha 0, and `Pack.add` crops those below 7). `load()` in
`hdpack.py` multiplies colour by alpha, detects blue as team colour and raises contrast, which is wrong here: write your own loading function
in your script that returns the same array (B, G, R premultiplied, alpha, mask), with mask 0. Electric arcs and blue rings are NOT team colour.
In parts of a destroyed vehicle where the original has the blue team colour, set the mask as usual. No ground shadow for fire and smoke.

**Size.** The pack is loaded completely into memory: crop every picture tightly (a glow weaker than about 6 of 255 is not visible: leave it out), and stay
below 40 MB. Say the size in your report.

**Check.** `check.jpg`: every picture beside the original, by origin, on sand ground; the large explosion also on green grass and above a finished
HD vehicle. Also write `check.gif` for explosions, all tables playing at 15 pictures per second in original and HD side by side, and look at
several consecutive frames enlarged: no popping, no jumping centre, no hard cut edge, no dark fringe. `tone.py` does not apply.
