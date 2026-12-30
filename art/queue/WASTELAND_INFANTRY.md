### What the first four wasteland units taught

`art/prototype/units/swat.py`, `flamer.py`, `technician.py` and their packs are finished and approved: look at how they get folds, seams and faded blues, use what fits, and keep the new man recognisably different from them.

Mistakes that must not come back:

- Eyes: no light rims, no white dots, no two pale discs side by side (goggles, lamps), nothing that looks like cartoon eyes. The face lies in the shadow of the headgear or brow.
- Shoulder pieces, packs and pots are solid, closed, thick on both sides and rest on the body: no ball, no floating or see-through part, no hole from any direction.
- Cloth is not one smooth bright blue: jacket, sleeves, trousers and pack are different faded blues with dark folds, seams and belts between them. But the whole man must not become dark either: he is found at once on sand, red earth, grass and dark ground.
- Skin weathered brown and dirty, neither orange nor pink. Bandages dirty beige, darker than sand, never white. Boots dark brown and black. Metal dark and matt, no bright reflections. Leather dark.
- The hem moves with the legs and never cuts through them. Rags have different lengths and dark ends.
- The weapon keeps its length, its muzzle stays where it is now, and both hands touch it where the drawing shows it. Tubes are hollow at their open ends.
- The rags of the drawing are large shapes at game size: 4 to 7 clear strips instead of a fringe of hairs.

A body with a living pose: the soldier will also get a death animation later, built from the same script. Build him from parts that bend at hips, waist, neck, shoulders, elbows and knees, keep the weapon and the headgear separate objects,
and put every step behind `if __name__ == '__main__'`, so that another script can import the model without starting a render.

`check` must work without files that only exist here (old packs, temporary pictures): compare with them only if they exist.

Look at all sprites of the finished pack enlarged 4 times, every direction, standing, walking and firing, for holes, floating parts and limbs cutting through cloth. Report honestly what does not match the drawing.
