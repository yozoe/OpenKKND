# High resolution art

`src/HdSprites.cpp` replaces original sprites and maps with true colour versions, 4 times larger, from
`HD/*.hds` and `HD/*.hdm` in the game directory. Sprites without a replacement keep their original look, and
without the files the game looks as before.

## Workflow for a new unit

1. **Reference**: enlarge the original sprites (all directions, a few animations) with
   `art/prototype/kknd_assets.py`.
2. **Drawing (Codex)**: have Codex draw a model sheet with its built-in image tool: front, left side
   and back view, equal height, same baseline, A-pose, even light, plain grey background, no weapon.
   A second drawing from the game's 50 degree camera helps with colours and equipment.
   Keep both in `art/design/<unit>/`. The team colour (blue) has to dominate. If the image tool
   refuses something, model that part by hand.
3. **Model (Blender)**: loft the body from the outlines of the sheet, project the drawing onto it as
   vertex colours and pose it with bones, see `art/prototype/rifleman.py`.
4. **Check** with `art/prototype/preview_rifleman.py` before rendering everything.
5. **Export and play**: render all frames, pack them and look at the unit in the game: idle, running,
   firing, another team colour.

Do not let an image generator draw individual animation frames: details change from frame to frame.
Codex runs without a window, in an empty directory containing only the reference picture:

```sh
/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex exec --ignore-user-config \
  --skip-git-repo-check -s workspace-write -C . -i original.png - < prompt.txt
```

### Keeping the drawings

Keep every drawing Codex makes, including rejected ones, with its prompt and reference picture:

- Units: in `art/design/<unit>/`, in the repository. The names without a number are the versions in use; rename an
  older drawing to `<name>-v1.png`, `-v2` and so on before making a new one.
- Maps: the pieces stay in `art/design/maps/<level>/work/`, only on this computer, because they take more than
  100 MB per level. The joined `map.jpg` is in the repository.

Codex works in a temporary folder: copy its results from there right away.

## Fire and explosions

The jet of the flamethrowers and the explosions (vehicles, buildings, shells and rockets, small ones, scattered ones) are gas simulations, rendered as a volume:

```sh
python3 art/queue/blender.py -b -P art/prototype/units/fire_sim.py -- jet draft   # or explosion, shell, building, small, scattered; without "draft" 4 minutes and more
python3 art/prototype/units/fire_pack.py jet                                       # needs numpy and Pillow
node mac/test/run.mjs fire                                                         # jets and explosions in the game, in slow motion
node mac/test/run.mjs explosions                                                   # shells hitting, a building destroyed
```

`fire_pack.py` scales the fire to the width of the original pictures (`EXPLOSIONS`: table in MOBD 22, width, colours, fading). The earth
thrown up by a shell is drawn there as well (`earth()`): a gas simulation has no clods. Render one kind at a time, Blender crashed
when two ran side by side with the memory full.

## Making many units: the queue

`art/queue/run.py` makes units without supervision. For each one, Codex follows `art/queue/BRIEF.md`: it draws, writes
`art/prototype/units/<unit>.py`, renders in Blender, packs `bin/HD/<unit>.hds` and compares it with the original in
`art/design/<unit>/check.jpg`.

```sh
caffeinate -i python3 art/queue/run.py --jobs 2      # all units that are not finished
python3 art/queue/run.py --status
```

To add units, extend `UNITS` in `run.py` and `pack_names` in `src/HdSprites.cpp`. Codex can write only to the folders of
the units. The queue stops when the Codex quota is used up; start it again to continue. To make a unit again, rename
its report in `art/prototype/out/queue/`. Afterwards look at every `check.jpg` and at the units in the game: the
report is Codex's own judgement.

## Walking robots

`art/prototype/trace_walk.py <unit> 24` measures the poses of a walk from the original sprites. A skeleton of simple shapes is fitted to all directions at once; `art/prototype/out/<unit>_trace.png` shows
it beside the original, the poses go to `art/design/<unit>/walk.json`. A new unit needs a class with its joints there. Directions 1 to 7 are mirrored pictures in the original, so in them the
other leg moves; only 0 and 8 to 15 are measured.

`art/prototype/robot.py` has what the models in `units/sentinel_droid.py`, `units/mech.py` and `units/gort.py` share: parts, paint, metal, energy shots, `check.jpg` and the list of pictures the pack lacks.
Large sheets are rendered in parts of a few rows, since denoising a whole walk at once takes 16 GB.

```sh
Blender -b -P art/prototype/units/<unit>.py -- <step>       # sentinel_droid: gun, body, pack; mech: preview, upper, legs, pack; gort: preview, body, pack
python3 art/prototype/units/<unit>.py check                 # needs numpy
```

## Rifleman

The rifleman is generated by `art/prototype/export_rifleman.py` (Blender 5.3.1):

```sh
for step in idle aim run pack; do
  Blender -b -P art/prototype/export_rifleman.py -- $step
done
```

This writes `bin/HD/rifleman.hds`. `soldier.py` is the first version, without a drawing; its poses are
still used. Death animations still use the original sprites.

## Checking vehicle clearances

Run `python3 art/queue/blender.py -b -P art/prototype/swing_check.py -- all` before rendering.
Replace `all` with a unit name or a comma-separated list for a shorter run. This builds the meshes
in memory. It does not render or pack them. Check both suspension positions and every track phase.
The 16 columns start with the gun facing forward and advance clockwise in steps of 22.5 degrees.
The minimum is a vertical gap in original pixels. Investigate gaps below 0.3, any BVH intersection
outside the bearing, and wrong draw order over more than six HD pixels. For cargo, check the
support under the whole object as well as the centre ray. A strap or another roll can carry the load.

For a new vehicle, add the mesh builder, the attachment transform from its render script and the
part labels. Labels are the source lines that add primitives to the merged meshes, numbered as in the first version of
the check. `swing_labels.json` holds the text of these lines, so they are found again when code moves; the check stops
when one was changed or is no longer unique. Correct the text there, or add it for a new unit. Compare the packed silhouette with the previous pack using the alpha threshold
from `size_check.py`, then run `node mac/test/run.mjs vehicles`.

## Pickup and dirt bike

```sh
python3 art/queue/blender.py -b -P art/prototype/units/pickup.py -- finish      # renders and packs
python3 art/queue/blender.py -b -P art/prototype/units/dirtbike.py -- finish
```

`preview` renders a few directions only, `check` compares the pack with the original. The gun of the pickup is a sprite of
its own that turns separately. The original borrows it from the Evolved monster truck; the pack holds both, the slim one for the pickup
(`#gun_28_...`, see `hd_gun_image()`) and the shared one, which the monster truck still uses.

`export_vehicles.py` and `vehicles.py` made the first version. Do not run the `pack` step of `export_vehicles.py`: it overwrites both
packs with the old models. The files stay because other units import `vehicles.py`.

## Level maps

Maps are seen from one side and do not move, so Codex paints them directly, without a model.
`repaint_map.py` cuts the original into overlapping pieces (30 for Survivors level 1) and has Codex
repaint them. Every second piece comes first; the others are painted around their finished neighbours,
so they fit together. Needs numpy, which Blender's Python has:

```sh
PY=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
$PY art/prototype/repaint_map.py paint surv_01    # about 10 minutes, keeps finished pieces
$PY art/prototype/repaint_map.py pack surv_01     # writes bin/HD/surv_01.hdm and map.jpg
```

To paint a piece again, rename its `result.png` to `result-v1.png` (then `-v2` and so on) in `art/design/maps/<level>/work/` and repeat both steps.
Packing corrects small shifts, brings the original's colours back and removes seams. It also finds out
which pixels of trees, bridges and signs are in front of units. `map.jpg` is the joined map at half size.

The other maps are made with `reuse_map.py`: the levels share most of their 32 x 32 tiles, so it copies what a finished map of the
same landscape already has, blends the borders and has Codex paint only the missing tiles, with the finished ground around them:

```sh
$PY art/prototype/reuse_map.py plan mlti_06     # preview in art/prototype/out/maps/, about a minute, paints nothing
$PY art/prototype/reuse_map.py make mlti_06     # keeps finished pieces, writes the pack and map.jpg
```

Look at plain ground and water afterwards. If thin lines stand at the borders of tiles, `$PY art/prototype/clean_joints.py mlti_05` exchanges those tiles
for clean ones of the same colour. With `shade` after the name it also exchanges tiles with a dark spot, which shows when it repeats.
For lines beside a crack or stones there is no other tile: `$PY art/prototype/repair_edges.py mute_21` gives the map repaired copies. Run it once, after `clean_joints.py`;
`repair_edges.py water mute_21` removes slivers of rock floating in open water. `repair_edges.py look mute_21` changes nothing and only saves the picture.

`LIBRARY` in that script is the order in which maps are made; add a new one at the end of its line. Make maps of one landscape one after
the other, not at the same time.

A pack holds only the pieces painted for its map and refers to the other packs for the rest; the engine blends them when the level starts.
Never repaint, rename or remove a pack that others refer to. A map made as a whole with `repaint_map.py` needs `reuse_map.py convert <level>` before
others can use it. The engine finds packs named like the levels (`surv_`, `mute_`, `mlti_` and a number) by itself. Maps are recognised by their original
tiles; a level without a pack keeps its original ground. As soon as any HD pack is loaded, the border of
the explored area is drawn soft instead of dithered, on every map.

### Oil deposits

A deposit looks rich above 50000, normal down to 5000, nearly empty below, where the game also warns, and dry at 0. Under a drill rig the oil shows beside it. Codex painted the
four states once (`art/design/oil_patch/sheet.png`), `art/prototype/units/oil_patch.py` computes the animation and writes `bin/HD/oil_patch.hds`. `hd_oil_image()` chooses the picture.

### A new map

`art/prototype/make_map.py mlti_17` builds `bin/LEVELS/640/MLTI_17.LVL` and `bin/HD/mlti_17.hdm` from landscape of finished maps, canyon or meadow. An entry of
`MAPS` names a base file of the same landscape and places the pieces in cells of 64 x 64 pixels; bases, oil and bunkers are in pixels and move to the
nearest free ground. The script writes a plan to `art/prototype/out/maps/` and stops when a rig has no oil or the map is too much like another one.

For one more map: add the entry, a line in `levels[]` and in `off_46C358[]` (`src/_unsorted_data.cpp`, size also in the header), the Chinese name in `menu.py` and the number in
`map_previews.py`. Run these two scripts and tests like `map17`, `huntervalley`, `computer17` and `maplist`. Both files of the map belong into Git (`git add -f`).

### Maps with landmarks

Drafts are in `art/design/maps/landmarks/`: `plan.py` holds the layouts, checks them and draws `plans.html` (older versions: `plans-v*.html`). After the
user has approved the picture of a map, `landmark_map.py mlti_18` turns it into a level: run `one.py` and `mock.py` for its plan first, add an entry to `MAPS` there and list
the map like any other new one ("A new map"). `plan.py` stops nothing, it prints what is wrong with a map or `ok`.

`landmark_map.py` takes ground, roads, houses and trees from the finished maps `mlti_13` and `mlti_01`, by reference like `make_map.py`. Only tiles changed by a ruin, its shadow or a
square are stored in the pack. A ruin blocks the cells under its foot; what is higher covers units behind it. Houses, cars and signs are
smaller than a cell: `stand()` blocks the half cells (32 pixels, the step of the engine's ways) in which they stand and opens
those in which hardly anything is painted, so that no invisible wall is left around them. A tip one half cell high at the left end of a ruin catches units; it is made two high. `landmark_map.py <map> feet` does only that on a
finished level, in 40 seconds. Afterwards run `around18a` to `around22b`: soldiers walk around every ruin. Start from the level of the last commit when a drawing has moved. Keep the lower left of every power station open, tankers unload there; run the tests `tankers18` to `tankers22`. The script measures the finished level against the limits of
`plan.py` and writes `<map>_plan.png` (red: blocked, black: oil) to `art/prototype/out/maps/`. The paving of a square is a drawing, `square.png` in the scenery folder.

Rules, those marked (c) are checked by `plan.py`:

- **Ruins.** No monument and no building is intact. Of a landmark only the one or two most typical parts are left, as giant pieces stuck in the ground, toppled or half
  buried, with clean breaks, few fragments and much bare soil, no carpet of rubble. The original game shows how: `art/design/scenery/usa/original-liberty.png`
  (Survivors level 11) and `art/design/scenery/towers/original.png` (level 9). Give the first to Codex as the model for every landmark.
- **Recognisable at first glance, but not whole.** Keep the most characteristic part of the building, large and readable, and tear the rest away, about half of it or more. For
  Tiananmen that is the red wall with its arches and a corner of the double-eaved roof; one arch alone was not enough, two bare columns do not say Great Hall of the People.
- **Tilted is not ruined.** An example of what was rejected: `art/design/scenery/beijing/too-complete.png`, a whole roof that merely leans.
- **Broken, not deformed.** Whatever is left keeps the shape, proportions and lines of the real building. Parts are missing, snapped, fallen or buried, never bent or warped.
- **Sunk in at a tilt.** Every piece leans as a rigid whole and is partly buried, one side deeper than the other, with earth heaped along its foot. `slump()` in `ruins.py` does this; `settle()` for buildings that cover a large area (`broad` in `MAPS`)
  when the picture is put together; the drawing itself stands upright. What makes the building recognisable has to stay above the ground.
- **One main landmark** (`hero` in `plan.py`, `hero.png` in the drawing folder) is much larger than everything else on the map, with nothing small beside or in front of it.
  Size: the whole group about 15 cells wide, its largest piece at most 9, because a 640 pixel wide screen shows 10; gateways at least 2 cells, a tank is one cell long. The original's
  Statue of Liberty is 8 cells wide. Minor landmarks are 5 to 6 cells. `troops.py` puts units of the real size on the picture and the starting
  bases of all six sides, all oil and the bunkers, which every draft for the user has to show.
- **The original's own landmarks** are used as they are and not painted anew: the Statue of Liberty (Survivors level 11) and the leaning spire that looks like the Chrysler
  Building (Survivors level 9). The original has no others; the portico on `MLTI_01` is just a museum.
- **Sides.** In Kaos Mode the same faction is the same side (Survivors: starting positions 1, 3 and 6 of the base file `MLTI_13`, Evolved: 2, 4 and 5).
  `alone()` in `plan.py` rejects a map where a base has two enemies nearer than its nearest ally, or that ally more than half as far again as its nearest enemy.
  The order of `base` in a plan decides the faction.
- **No copies.** The same drawing of a landmark, a wall or any other striking piece appears once on a map; scaling or mirroring does not make it a new one. Have Codex
  draw every piece of a wall with an outline of its own and lay them along the real line of the wall, with corner towers and gaps for units. `sensible()` in `plan.py` reports
  a landmark or wall piece that appears twice. Small ordinary houses may repeat, but never the same one side by side.
- **Islands.** An island with oil needs a bridge to each side, or it belongs to one of them. The base file `MLTI_13` has 35 deposits, all in use: one for an island is moved
  there, not added.
- **Any number of players.** Each side has one to three players and the starting positions are drawn by lot, 49 draws in all. `draws()` in `plan.py` goes through them:
  enemies at least 20 steps apart, the second nearest enemy at least 30, in a duel no side has more than 2.5 times the oil of the other, and in at most 5% of the cases a
  base with allies is cut off from them.
- **What a deposit holds.** 50000 near a base, 100000 for those the sides fight over, as many for either side, and 200000 for one in the middle, at most 5 steps nearer to
  one side. `landmark_map.py` writes it (`landmark_map.py mlti_18 oil` changes only this) and `check_reserves()` compares the sides. Levels of the original keep theirs.
- **Oil.** Steps are walking distance. Every base: two deposits within 9 steps, the third within 12, the fourth within 15; within 16 steps no base has more than
  three more than another. The numbers nearer to each side differ by at most 3. At least three deposits lie in the middle (at most 7 steps nearer to one side), leaning
  to neither. `uneven()` in `plan.py` checks this in the draft and `landmark_map.py` in the finished level. `behind()` keeps oil and bunkers from standing behind
  buildings; `mock.py` names those that do, and none may be left.
- **Weathered.** Drawings of ruins are painted twice: `<name>.png` for the shape, then `<name>-weathered.png` by Codex from it (same outline, peeled, stained, rusty). `mock.py` takes the weathered one if
  there is one; `fade()` in `ruins.py` only mutes it a little. The prompts are beside the pictures.
- **Ordinary houses.** Those of the original are too bright and clean. `AGED` in `landmark_map.py` names for each piece of the original the drawing that replaces it in the HD picture; place and passability
  stay. The drawings are in `scenery/houses/` (`small`, `towers`, `rubble`), of today. `old` in `MAPS` names other sheets, as for Pyongyang (`houses`, `towers`, `huts` in `scenery/pyongyang/`).
  Shops and wrecks of today are in `scenery/common/`, the old ones in `scenery/pyongyang/`. `dusty()` greys the red bricks at their feet.
- **Sheets.** Two rows on plain green. `cut_out()` cuts in the gaps between the drawings, not in equal fields, so each needs a clear gap round it. No green paint on the drawings, it would be keyed out.
- **Places that must not move.** `keep` in `MAPS` is a `places.json` with the bases, oil and bunkers of the approved map. The script stops when something new stands on one of them.
- **Ground.** `ground` of a map in `MAPS`: ellipses of `grass` (dry, olive, for sandy maps), `meadow`, `earth` and `paving` in cells, `banks` is how far the grass reaches from the river. `ground.py` paints them over
  the sand: grass ends in the tufts of its texture (`tufts()`), paving in broken slabs partly under sand (`slabs()`), the end of a road gets a box in `ends`, where it breaks up under sand; in cells with houses, trees and roads it replaces only the sand between them and keeps their shadows. The textures repeat every six cells, so equal tiles are stored once, but
  every border costs new tiles: Taedong River takes 64 MB, the largest pack of a map. Few large areas are cheaper than many small ones. `sand=True` renews the sand of the whole map as one weave, without the seams between the cells of the original. The paving is `paving.png` in the scenery folder.
  The tiles in the original look use only colours that the ground of the original maps uses; other entries of the palette belong to units and show up as blue dots.
  The original never mixes bright meadow with red or orange sand: it has orange desert with olive plateaus, red earth with rivers and cities, and meadow with grey-brown earth (60 maps looked at).
- **River and bridges.** `river.py` cuts water and rocks from `mlti_05` and puts the drawings of `bridges.png` over them: the deck takes the colour of the road, the ends are worn off under dust
  and rubble, no rock lies on a road. A bridge has to be longer than the water is wide, or water shows at its ends.
  Pyongyang has old bridges of its own; modern ones for all other cities are in `scenery/common/bridges.png` (`sheet="common/bridges"` of the map). `DECKS` in `river.py` holds the height of the white line of each drawing: a new sheet
  needs its own, or the lines of road and bridge do not meet. Both ends lie on land, also the foot of the southern
  side: make the bank straight enough there. The drafts of `mock.py` show the real bridge too, no placeholder.
- **Broken ditch at crossings.** The original drawing of a crossing has a piece of a ditch below it, which leads nowhere. `mend` lists these crossings, road and sand go over it.
- **Coast of sand.** `beach=True` of a map paints wet sand, shallow water and foam instead of the rocks of a river, for a sea or a desert coast. `free` lists cells beside a road or a bank where a bunker
  may stand all the same.
- **Shipwrecks** (`scenery/common/ships.png`) lie in open sea of harbour cities, each once per map. About a fifth of the hull is cut off at the water line and the rest fades into the colour
  of the water there (`ships` of the map, `ruins.sink`); with the whole hull visible they seem to float.
- **Small wrecks.** `props` of a map: sheet, columns, number, foot, width and lean. Sizes in cells: car 1.2, lorry and bus 2, billboard 1.9, shop 3. What has no room is left out and named in the output.
- **Bridges that run north to south.** `crossings` in `MAPS`: (number on the sheet `common/bridges-ns.png`, x of the road, y of the middle, length), only for maps with a flat bank (`beach`). The length has to reach
  the bank on both sides of the road, also where the river runs at a slant. Fallen quay walls (`paris/quays`) go into `ships`, on northern banks only, where one sees their face.
- **Draft of a finished map.** `mock.py <plan>`, then `draft_map.py mlti_21`: runs `landmark_map.py` up to the point where the level is written and draws `<plan>-troops.jpg` and `-troops-close.jpg`; the level and the pack
  of the game stay as they are. `look.py mlti_21 <folder> draft` enlarges the draft. `woods` in `MAPS` places clumps of trees; a fourth value in `broad` is the height of a tall part, for its slanting shadow. `settled` covers the foot of every ordinary house and high-rise with soil and stones. `worn` in `ground` puts patches of sand into the middle of the paving as well.
- **Options for single drawings** in `MAPS`: `instead={(x, y): (sheet, number, wide, lean)}` puts another drawing in the place of an old house, so that none appears twice; `dull={sheet: (colour left,
  brightness left)}` tones down a sheet that came out too pale; `shallow` limits how deep the soil covers the foot, as a share of the width, for low ruins. A sheet whose name ends in `/more` has three columns.
- **Look without `HD/` too.** The level has its own small picture of the map, for the game without HD files. Run the `...original` test of the map after every build and look at its picture.
- **Checking a map enlarged.** `look.py mlti_18 <folder>` writes `<map>-look-N.png`, twelve objects a sheet, each enlarged with its surroundings, after `landmark_map.py` has run. Look at every one:
  foot sunk in and covered with soil, no straight cut edge, no light fringe or stripes from the green background, nothing hidden behind or touching a neighbour, borders of the ground in tufts and broken
  slabs, no seam in the sand, no drawing twice except small houses, period and decay as in [AGENTS.md](../AGENTS.md). Afterwards run `map_previews.py` and the tests of the map.
- **Walls.** Pieces that run left to right and pieces that run away from the viewer are separate drawings (`beijing/walls`, `beijing/walls-side`). The latter have the same width at top and bottom, because
  the game has no vanishing point; a sheet whose name ends in `-side` blocks the ground along its whole length. Pieces that meet have the same height and size of bricks. Leave gaps for units.
- **Drawing a ruin.** What worked for Beijing after many rejected versions; the prompts beside `palace.png`, `temple-of-heaven.png` and `monument.png` in `art/design/scenery/beijing/` are the examples to copy.
  1. One drawing for each landmark, at least 1100 pixels wide, never several on one sheet: they come out small, alike and too whole.
  2. Make a table for the whole map first: what each is known by, which part stands, where the rest fell. Beijing: Tiananmen, red wall with gates left, right half a slope of rubble; palace, wide hall
     on three terraces, only the right end stands; corner tower, burnt open timber frame; Temple of Heaven, scraps of three round roofs at the rear, the blue cone fallen in front; monument, stump
     with the shaft in three pieces to the right; Great Hall and museum, open shells seen into from above.
  3. Prompt: name the real building and what it is known by; say what is wrong with the older version; then go through it part by part (left, middle, right, roof, terrace, foot) with numbers: "three quarters gone",
     "at most five short pieces of balustrade", "two columns stand alone". Words like "ruined" or "damaged" alone always give a whole house with holes.
  4. Always add: the lower edge ragged, rubble and soil run out unevenly; what has fallen lies on something; broken, never bent; vertical things stay vertical; light from the upper left; flat pure green, no shadow.
  5. Editing the older drawing keeps view and size. When its shape itself is wrong, have it painted new and attach the old one only for style and light.
  6. Look at the drawing before it goes onto the map. Send it back when a roof, wall, ridge or railing runs through unbroken, the outline is symmetrical, it looks like a neighbour, or the colours have a green or grey cast.
- **Setting a ruin into the ground.** Width from the measurement of the real place. `broad` in `MAPS` (sides, length of the shadow, height of the foot in cells) and the same values in `BIG` of `mock.py`: name a side only for a
  building with steps or a terrace along that side; on a narrow one such as the monument the soil then covers the shaft. Try a single ruin on a piece of ground with `ruins.slump` first, that takes seconds, a whole map minutes.
- **Trying a layout.** `landmark_map.py <map> layout` shows bases, oil and steps in seconds, with what the last whole run measured. A whole run takes about two minutes.
- **One map at a time.** Finish one, show it to the user, and start the next only after it is approved.
- **Green background.** Codex paints the pieces on plain green, so that they can be cut out.
- **Layout** as in the original city maps `MLTI_01`, `MLTI_13` and Survivors level 11: straight main roads through the whole map, side roads in T-junctions, broken asphalt;
  buildings loose along the roads and never in rows, one tight block, much open ground; the minor landmarks small, within the blocks. `settle_town()` places the buildings.
- **Real places.** All landmarks of a map are within 15 km of each other in reality and lie in the same direction from each other as there (c); coordinates are in `REAL`.
  Landscape and buildings belong to the place: no railway on Miyajima, the Sugarloaf at the bay in the east. The Great Wall is not on the map of Beijing's centre.
- **Big modern cities** (`city=True`) have at least five wrecks of high-rises along the streets, the old city of Beijing has none, open country and villages none (c). There are none where reality has none: within `low`, a
  circle around Tiananmen, only low houses stand (c).
- **Ordinary buildings** are those of the country and stand beside a road, not on it and not on water or something else (c).
- **Bases** have free ground around them, a way to every other base that is two cells wide, and at least 18 steps to the next one (c). Vary their places from map to map.
- **Supplies.** Every base gets the same: two deposits for its rigs, two of its own outside (three on maps of the ruins) and a bunker about 9 steps away. Five more
  deposits lie at places worth fighting for, with the other bunkers beside them. Share of the land, oil within 10 and 16 steps and the way to a bunker have to stay
  within `LIMITS`, which come from the 15 original maps (c).
- **New.** At most 30% of the obstacles in common with any other map, drafts included (c).

Drawings are in `art/design/scenery/<place>/`: `landmarks.png` is the version in use, `-v1` was too complete, `-v2` too much rubble. `concept.png` are ordinary buildings,
still too complete as well.

## Menus

The background is a map (the first in `SUPER.LVL`), the buttons are sprites (`MOBD_79` in `SUPSPR.LVL`). Codex drew
three directions from `art/design/main_menu/original.png`; `a-remaster` was chosen. From that drawing it made the
background without buttons and two blank plates, in `final/`. `menu.py` cuts out the plates, writes the labels in Chinese
and makes `bin/HD/menu.hdm` and `menu.hds`:

```sh
$PY art/prototype/menu.py            # optionally a folder for previews of the backgrounds
```

To change a label, edit `BUTTONS` in `menu.py`. Text is drawn with a font, never by the image generator, so that it is
always spelled correctly; the font (Lantinghei SC Heavy) comes with macOS. The original label only changes its brightness
under the mouse, so the highlighted label brings its own orange plate. `hd_prepare_main_menu` widens the area that
reacts to the mouse to the new plates.

The screens behind it work the same way. Codex repainted each background from the original screen and the main menu as
a style sample (`final/<screen>/background/`), without any text and with the exact layout. In `menu.py`:

- `SCREENS`: backgrounds with their titles, packed as `bin/HD/menu_<screen>.hdm`
- `LABELS`: buttons (`MOBD_45`), on slanted plates from `final/small_buttons/`
- `MISSION_NAMES`: the names in the mission lists (`MOBD_46`)
- `VALUES`: texts the game writes letter by letter. `hd_text_image` finds the picture by the original English text, so
  the text in the code has to stay as it is. Only the values in Kaos Mode use it.
- `dialog`: the list for loading a game. Its original plates are also used in the levels, so these labels bring the
  plate and the background around it.

- `drop_down_list`: panel and bars of the map list in Kaos Mode. The game asks for them by the names `#list`,
  `#list current` and `#list row`; their size must match `choose_from_menu_list` in `MainMenu.cpp`.

The italic letters (`LETTERS`) and the bar behind the selected line are also used in the levels.

## Gallery and texts

After a Kaos Mode map is finished, rerun `map_previews.py` (its picture in the menu). After a unit is finished or its drawings change, rerun `gallery.py`; after changing a text in
`art/design/briefing_text/`, rerun `glyphs.py` (both in `art/prototype/`, with Blender's Python). Words and messages are in
`words_zh.txt` as `English=Chinese`; the left side has to match the text in the source exactly.

## Bobbing of vehicles

In the original many vehicles stand one pixel higher in every second driving picture. If the HD pictures are all aligned to the same height, the unit slides instead. `art/prototype/bob.py` compares both and raises the
HD pictures where that is missing; the four units it lists call it after packing. Check a new vehicle while it drives, not only standing.

## Adding a pack

`hdpack.py` writes the files. To add a unit, write another pack and list its name in `pack_names` in `src/HdSprites.cpp`.

## Construction effects

`bin/HD/<building>.fx` is a text file with one line for each place, `<lamp|fire|weld> <x> <y> <stage>`: original pixels from the position of the
sprite, stages counted from 0. The rest is in `src/HdEffects.cpp`; the scaffolds are rendered into the construction pictures of the pack.

## Death of a soldier

A soldier with a pack `<unit>_death.hds` falls in his own look, all others use the shared death of their side. After the living unit is finished: give Codex `art/queue/BRIEF_DEATH.md` with a paragraph about this soldier (how he is hit,
how he falls, how he lies, what must stay recognisable). It writes `art/prototype/units/<unit>_death.py`, the pack through `art/prototype/death_pack.py` and all pictures in `art/design/<unit>/death.jpg`. Add the pack to `pack_names` in
`src/HdSprites.cpp` and look at it with the test `deaths`. No two soldiers fall in the same way.

## Wasteland look

A new drawing must look like the original unit. Enlarge the original sprites (`art/design/<unit>/original.png`) until single pixels show, list every part, its place, colour and size, and give Codex that picture and list.
Do not work from the older HD drawing: several of them misread the sprite. Wasteland is wear on the original parts, not other parts. Compare the result with the enlarged sprites part by part. Then put it beside the finished units (`anaconda_tank.png`, `cannon_tower.png`): it must have the same
amount of patched plates, torn edges, rust and cargo, or it looks like another army.

Rules and target numbers: `art/queue/WASTELAND.md`; approved drawings: `art/design/style-goal/wasteland/`. Per unit: write `art/queue/REVISE_<unit>.md`, run `python3 art/queue/run.py --revise <unit>`, look at every sprite
enlarged, add a "Second pass" to the note where needed. For infantry point the note to `art/queue/WASTELAND_INFANTRY.md` as well, for the infantry of the Evolved to `art/queue/WASTELAND_EVOLVED.md` and for their beasts and vehicles to `WASTELAND_EVOLVED_UNITS.md` (both are attached by `run.py`): they are people deformed by radiation, not monsters. For buildings to `art/queue/WASTELAND_BUILDINGS.md`, for those of the Evolved `run.py` adds `WASTELAND_EVOLVED_BUILDINGS.md`. Two passes are normal; the word OK in the report of Codex is no proof. Then check with

- `<Blender's python> art/prototype/ground_check.py out.png old.hds:0,2 new.hds:0,2`: sprites at game size on five real grounds (`4+36` puts a turret on a hull),
- `<Blender's python> art/queue/blue.py bin/HD/<unit>.hds`: colour, brightness and grain of the team colour,
- `node mac/test/run.mjs deaths deaths2 deaths3 deaths4 deathsoriginal`: dying soldiers, with and without `HD/`,
- `node mac/test/run.mjs wasteland infantry infantry2 vehicles vehicles2`: pictures of standing, walking and firing in the game, in `build-mac/test/`.
