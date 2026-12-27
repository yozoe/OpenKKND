# Task: one HD unit, from drawing to finished pack

You make the HD sprites of ONE unit of KKnD Xtreme (1997). Unit, name and MOBD number are at the end. Work alone until
the pack is finished; nobody answers questions. Read first: `AGENTS.md`, `art/README.md`,
`art/prototype/{common,hdpack,kknd_assets}.py`, and the finished example closest to your unit:
infantry `rifleman.py` + `export_rifleman.py`, vehicles `vehicles.py` + `export_vehicles.py`.

## You may write only here

- `art/design/<unit>/`: drawings, prompts, reference (your current directory)
- `art/prototype/units/<unit>.py`: model, rendering and packing of this unit (import the shared files, never edit them)
- `art/prototype/out/<unit>_*`: renders
- `bin/HD/<unit>.hds`: the pack; no other file in `bin/HD`

Other units are being made at the same time. Do not touch their files, do not use git, do not change the engine.

## Steps

1. **Frames**: find the unit's entry in the `UnitStat` table in `src/_unsorted_data.cpp` (attack, move and idle lookup
   offsets) and its scripts in `src/` for further tables, such as a turret, which may be in another MOBD. Work out
   directions and frames per table from `SPRITES.LVL` with `kknd_assets.py`; do not assume the numbers of the example.
   Death animations, explosions, wrecks, shots and muzzle flashes that are separate sprites stay original.
2. **Reference**: write `original.png`, the original sprites enlarged with nearest neighbour, all directions, some frames.
   Look at it: silhouette, proportions and equipment of the HD unit must match it, so that players recognise the unit.
3. **Drawings**: with the built-in image tool, as in the examples in `art/design/{rifleman,pickup}/`. Infantry:
   `turnaround.png` (front, left side, back; A-pose; no weapon) and `gameview.png`. Vehicles: `sheet.png` (side, top,
   front, rear at one scale; no turret if that turns separately, draw it separately) and `gameview.png`. Plain light grey
   background, even light, no text. Cobalt blue is the team colour and has to dominate. Keep the original's balance of
   light and dark parts and its most visible equipment, so that the unit cannot be confused with another one. Save every prompt next to its
   drawing. Keep rejected drawings: rename them to `<name>-v1.png` and so on, never overwrite or delete one.
4. **Model** in Blender, by script, traced from the drawings, with their colours projected or matched. Never let the image
   tool draw animation frames. The camera, light, scale and helpers of `common.py` are fixed.
   Infantry may reuse the poses and bones of the rifleman, but needs its own body, equipment and weapon.
5. **Preview** a few directions at low cost and compare with `original.png` and `gameview.png`. Improve until size,
   ground contact, direction (N first, then clockwise, as in the examples) and team colour are right.
   A turret that turns separately is placed by the game: at the attachment point of each hull frame (`_AnimFrame_`
   field at +24, see `check()` in `art/prototype/units/anaconda_tank.py`). Its bearing on the HD hull has to project
   exactly there, within one original pixel, in ALL directions, and the turret has to sit on it. Otherwise it looks
   shifted sideways whenever the vehicle stands diagonally. Usually this means a hull as flat as the original's. Print
   the distance for every direction and look at the diagonal ones enlarged.
6. **Render and pack** all frames of all tables from step 1 into `bin/HD/<unit>.hds` with `hdpack.Pack`. If pictures are
   shared with other units on purpose, name those units with `also` and say so in your report.
7. **Check** with `art/design/<unit>/check.jpg`, made from the finished pack (not from the renders): for every direction
   the original at 4x next to the HD sprite, on a sand coloured ground, both placed by their origin; plus every animation
   frame for two directions. At most 1600 x 1600 pixels. View it and fix what is wrong: wrong direction, jumping position
   between frames, wrong size, cut off parts, missing team colour, holes.

## Look

- Brightness, paint and wear like the pickup (`art/design/pickup/`). Unpainted metal is mid grey to dark gunmetal, never
  nearly white; highlights only on edges. Paint is chipped along edges, with rust at joints, dust on lower parts and
  oil stains near engines, in shapes of 4 to 12 HD pixels that stay in the same place on the model in every frame.
- Infantry: call `short_shadows()` from `common.py` right after `reset()`, in every render.
- Keep the original's distribution of light, dark and coloured parts, so that units can be told apart at game size.
- Measure with `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 <repo>/art/queue/tone.py <unit>`.
  "white" at most 3 % for vehicles and beasts, 6 % for infantry; ratio 0.85 to 1.15. Reach this with materials, not by
  darkening the picture in `load()`. The numbers are a help, the picture decides.

### Evolved (also called Mutants)

They are mutated humans and tamed giant animals of the wasteland, the opposite of the military Survivors: scarred
greenish or tanned skin, bone, leather, fur, chitin, scrap metal and rope, crude home-made weapons and vehicles. Take
the real colours of skin, fur and shells from the original sprites. The team colour of the engine is still blue in the
files: blue where the original has the blue team colour (cloth, war paint, saddles, armour plates), natural colours
elsewhere. Do not paint a natural body blue to make it dominate; follow the share of blue in the original.

People of this side must be recognised as mutants at first sight, in the drawing and at game size. Look at
`art/design/characters/leader.jpg` and `priestess.jpg`, frames of the original videos: one half of the face melted and
swollen, one eye sunken or closed, thin wild hair or a bald lumpy skull, black leather armour with fur, bone and metal
ornaments. Take over the kind of deformity and dress, NOT the face of the actor: invent every face. A tanned muscular
man in torn clothes is wrong. Every person needs, besides the equipment of the original:

- a body that is not a normal human's: hunched back, one arm clearly larger and longer than the other, uneven
  shoulders, a big misshapen head, bony growths or spikes on shoulders, back or forearms; vary this from unit to unit;
- skin that is not a Survivor's: sickly grey-green to ochre, blotched, with swellings, scars and sores; no gore;
- fur, hide, bone, chitin and scrap instead of sewn clothes; feet wrapped or bare with claws;
- the share of blue of the original (war paint, rags, cloth), or the team cannot be told.

At game size a person is about 100 HD pixels high: put the difference into the silhouette (hunch, large arm, spikes, fur
collar) and into the colour of the skin, not only into the face. Height, ground contact, weapon and pose stay as in the original.
Riders and crews of vehicles and beasts are mutants too, and vehicles carry hides, bones, horns and scrap.

- Read `art/design/evolved/README.md`: what the official manual says about each unit (the bazooka man has extra eyes, the
  pyromaniac skin that does not burn). Show it where the original sprite does not contradict it.
- Beasts: for the drawing use side, top, front and rear views in a neutral standing pose, without rider or weapon when
  those are separate; build a simple skeleton and move the legs by script, so that the feet follow the walk frames of
  the original. Six or eight legs move in groups. Fur and shells need visible relief at game size.
- monster_truck: its gun (MOBD 0x2F, table 704) is already in `pickup.hds`, because the pickup borrows it. Leave that
  table out, and make a mount on the truck where it fits.

Run Blender ONLY like this. It waits until no other render is running:

    python3 <repo>/art/queue/blender.py -b -P art/prototype/units/<unit>.py -- <step>

Keep each render below about 5 minutes. A sheet wider than 8192 pixels should be split. Python with numpy:
`/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13`.

## Done

The pack covers every frame of every table from step 1, and `check.jpg` looks right. End with a report of at most 12
lines: tables with directions and frames, sprites in the pack, pictures shared with other units, what is still weak.
If something cannot be solved, say so plainly instead of claiming success. The last line is exactly `RESULT: OK` or
`RESULT: FAILED`.
