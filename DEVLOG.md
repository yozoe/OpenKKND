# Development log

High resolution art, on branch `hd-assets` (called `mac-port` until 2026-12-26, based on `hd_resolution`). The browser
build is used to play and check it. Newest entry first.
Upstream's Linux porting notes are in [UPDATES.md](UPDATES.md). How to build and play:
[mac/README.md](mac/README.md). How the art is made: [art/README.md](art/README.md).

## Current state

| Area | State |
|---|---|
| Mac | Playable in a browser at about 60 fps, with sound, music and saves |
| HD units | All units of both sides with deaths and wrecks. The four robots from the tech bunkers |
| HD buildings, effects | All 21 buildings, construction, explosions, debris, exhaust, shots |
| HD maps | 15 of 15 Kaos Mode maps and seven new ones, Oil Basin, Hunter Valley, Fallen Capital, Taedong River, Dubai Coast, Tokyo Bay and Banks of the Seine; all 50 campaign levels, Survivors and Evolved 1 to 25 |
| Menus | All menus, sidebar, briefings, mission pictures and pointers: HD, in Chinese. Multiplayer is replaced by a gallery |
| Still original | Videos; the small font stays as it is, see "Art that is still original" |

### Known gaps

- Two crashes on Windows x86 are fixed but not checked there yet. See [Oil Basin on Windows](#oil-basin-on-windows). Linux remains unverified.
- Most of the Windows checks below are still pending.
- The rifleman has 5 idle directions, like the original, so he faces due east or west when standing diagonally.
- In other team colours, the rifleman's trousers stay greyish.
- Not tested: a full playthrough, building and oil, units passing under the bridge in level 1, HD vehicles firing seen
  close up, Safari.
- The bar behind the selected mission is missing the first time the mission list is opened. The original art does the
  same, so it is not caused by the HD files.

### Windows checks

A first game was played on Windows with `4045c0d` (build configuration and `config.txt` not known): it starts and plays. Found: no full screen at the
start, black lines around moving units and debris, flamethrowers far too strong. See "First game on Windows" below for the fixes, which are not checked on
Windows yet. The scenes of this table have not been gone through one by one. Use a 32-bit (x86) build, started from the game data directory.

| Scene | Steps | Expected | State |
|---|---|---|---|
| Main menu | Start the game, skip the videos, move over the buttons, press and hold one | No crash; Chinese labels, orange plate under the mouse; the left edge of a plate reacts too | Pending |
| Screens behind it | Open and cancel New Game, Load Game, Play Mission, New Missions, Kaos Mode, Multiplayer | HD background and Chinese labels, back to the main menu | Pending |
| Level | New Game, Survivors level 1, order a unit to move, return to the main menu | HD ground and units, no crash, the menu still looks right | Pending |
| Save | Save in the level, load the game from the main menu | The list is readable and the level continues | Pending |
| Kaos Mode, map list | Open it with the button and with the name; select by mouse and by keyboard; close with Escape and with a click outside; start a game | The picture below the settings shows the map of the row under the mouse or of the arrow keys, after closing the chosen one; only a selection changes the map, buttons behind the list do not react, the selected map loads | Pending |
| Survivor units | Kaos Mode; move, fire and let units of several teams fight | HD units in the colour of their team, turrets turn, no crash or lack of memory (the packs take 180 MB) | Pending |
| Displays | Full screen (`vga_fullscreen=1`, no resolution set) on 16:9 and others; Alt+Enter; resize the window | Nothing distorted, the cursor hits what it points at, scrolling at all four edges | Pending |
| Menus in a level | Open every entry of the pause menu, save and load, drag the sliders, win and lose a level | HD menus at full brightness over a darkened level | Pending |
| Gallery | Main menu, 画廊; click a title, turn pages in both directions, go back twice | Drawings change, no crash; without `HD/` the original multiplayer menu | Pending |
| HD sidebar | Open all menus of both sides, options, minimap, build something, use an air strike, save and load | HD icons, oil always visible, menus below the minimap; without `HD/` the original strip | Pending |
| Production menus | Open infantry, vehicles and buildings, build something, show and hide the minimap, close one | Menus side by side, below the minimap while it is shown, never on top of each other | Pending |
| Chinese texts | Read a briefing video, the briefing in the pause menu, one of an added mission, tooltips, a message | Complete Chinese lines inside their frames | Pending |
| Without HD | Repeat the above with a copy of the data directory without `HD/` | Original art and English texts, no crash | Pending |

### Next

- Buildings and explosions (being made), then death animations of the infantry and walls
- Verify the Windows build
- More maps

Not planned: a Mac version. The browser build is enough to play and check the art.

## 2027-01-01

### Dragging on the minimap, double click on a unit

- The view follows the mouse while the left button is held down on the minimap, also when the mouse leaves it. Before, in every version, only the press counted. Nothing is sent to the minimap while the game rests (menu, end of a mission): its script does not run then, and the messages would use up the pool of 1000.
- On Windows the view was seen jumping about while dragging. Since the minimap is smaller, one pixel of it is up to 28 pixels of the map, and the mouse was rounded to pixels of the game's picture. Now `input_get_exact_mouse_pos()` keeps the fractions of an enlarged picture, and the view glides to the place a quarter of the way per step; a click still jumps there at once. The release of the button no longer moves the view.
- Two clicks within half a second on an own unit select all own units of its kind on the screen. The place of the second click counts, so that it works on walking units as well. Buildings are left out, and a mobile outpost or clan hall wagon still unfolds with the second click. The command takes the units found by the click, not those in the same place one step later, so that the health bars and the units that obey are the same. `cursor_recently_clicked()` and `cursor_select_kind_on_screen()` in `src/Cursor.cpp`, command `stru209_TYPE_SELECT_UNIT_KIND`.
- Browser build: the 12 default tests, `minimap` with its variants, now with dragging, and the new test `doubleclick` (riflemen on their way, tanks, sappers, tankers of which one is lost, a crowd crossing the edge of the screen, two slow clicks) pass. `minimaptall` also holds the button while the game is won. The difference of one step at the edge of the screen was measured, but no test run has hit it, with or without the fix.
- Windows checks, pending: hold the left button on the minimap of a large map and move it slowly and fast (expected: the view glides, no leaps, also when the button is released or the mouse leaves the window); move it in all directions, also out of it; double click a soldier, a tank and a tanker, then give a move order; double click a mobile outpost; drag a frame as before.

### Fuller explosions of towers and vehicles

- Towers and vehicles seemed to vanish. The game takes a wreck away one second after its explosion began; by then the fire had risen to the right and the body stood there uncovered. And with more than about ten explosions at once, further units had none at all.
- `hd_blow_up()` in `src/HdEffects.cpp` adds small blasts all over the unit and a large one scaled to its size, leaning to the other side than the explosion of the game. They are pictures from `explosions.hds`, only drawn (`hd_draw_picture()`), without sprites and without the random numbers of the game.
- With HD art there may be 40 explosions and 120 fragments at once (10 and 30 in the original, still so without `HD/`), and towers throw fragments like vehicles. In the game: `art/design/vehicle_explosion/game-wrecks.jpg`.
- Browser build: the 12 default tests, `fire`, `battle` (160 units, 63 fps), `explosions`, `saveload`, `vehicles`, `towercasings`, `deaths` and the new scenes `wrecks` and `wrecksoriginal` (six towers and six vehicles at once, with and without `HD/`) pass.
- Windows checks, pending: destroy each kind of tower and several vehicles, singly and many at once (fire covers the whole unit until it is gone, every unit explodes, no slowdown); leave the level while something burns; repeat without `HD/`: original explosions.

### New explosions: shells, buildings, small and scattered ones

- The other four explosions have the look of the vehicle explosion now: table 276 (shells and rockets), 0 (buildings, aircraft bomb), 220 (blasts in a building, sapper's bomb), 72 (at random around large explosions). Drawings by Codex, approved: `art/design/shell_explosion/`, `building_explosion/`, `small_explosion/`, `scattered_explosion/`. In the game: `art/design/building_explosion/game.jpg`.
- Made with `fire_sim.py` and `fire_pack.py`, see "Fire and explosions" in `art/README.md`. The fire is as wide as in the original pictures, only thin smoke reaches further. The earth thrown up by a shell is drawn in `fire_pack.py`. `explosions.hds` grew from 37.7 to 47.7 MB. The engine is unchanged.
- Still in the old look, perhaps later: small flames (496), muzzle flashes, bullet hits, smoke of rockets (412), acid.
- Browser build: the 12 default tests, `saveload`, `fire`, `battle` (160 units, 63 fps) and the new scene `explosions` (shells at buildings, a clan hall destroyed, half speed) pass. Sapper and air strike were not looked at.
- Windows checks, pending: let tanks, missile crabs and mastodons fire at a building (a short flash, then earth and grey smoke where the shell hits); destroy a small and a large building (small blasts, then one large one with black smoke); a sapper's bomb; an air strike; repeat without `HD/`: original explosions.

### Minimap without gliding, forced attacks with fire, new drawings for fire and explosions

- While dragging on the minimap the middle of the white frame is always at the mouse, except where the edge of the map stops it. The view no longer glides, which the user still found floating.
  It was also off by the sidebar and by the border of the minimap: the view had been centred including them. On the largest maps the view moves in steps of a pixel of the screen, up to 28 pixels of the map.
- Force attack (Alt and a click) on an own unit did nothing with flamethrowers: flames flew through every own unit, in the original code too. A flame now hits the own unit it was ordered to attack, and still passes the others.
  The condition is in `_41B070_stru7_handler()` in `src/kknd.cpp` and applies to everything that hits by touching.
- New fire, drawn by Codex (`art/design/flame_jet/`, `art/design/vehicle_explosion/`, both approved) and made as a gas simulation in Blender: `art/prototype/units/fire_sim.py`, then `fire_pack.py`. In the game: `art/design/vehicle_explosion/game.jpg`.
  - Flamethrowers: the flames of the game are single small sprites. They still do the damage, but with `bin/HD/flame_jet.hds` they are not drawn; `src/HdEffects.cpp` shows one jet from the nozzle to the farthest of them, turned in the direction of fire, with smoke and light on the ground. Also for the flamer and the Pyromaniac. `Picture` in `src/Infrastructure/Renderer/Renderer.h` can now be turned.
  - Vehicles and towers: 13 new pictures in `explosions.hds`, a leaning burst that turns into black smoke, somewhat larger than before; afterwards smoke and embers stay for about two seconds (`hd_burst_smoke()`). The other explosions (buildings, shells, air strikes) are unchanged.
  - Files must not be read inside the script of a sprite, and effects are also drawn between two levels, when there is no list of sprites.
- Browser build: new test `forceattack` (ATV Flamethrower, flamer, Anaconda Tank against an own tanker with a soldier in between), `minimap` with its variants, now measuring the frame against the mouse, `doubleclick`, `tankerpointer`, `flamethrower`, `saveload`, the 12 default tests and the new scene `fire` (jets in eight directions, explosions) pass, 62 fps in the army tests.
- Windows checks, pending: fire with an ATV Flamethrower, a flamer and a Pyromaniac in several directions at near and far targets (one jet from the nozzle, turns with the gun, ends at the target); blow up vehicles and towers; leave the level while something burns; repeat without `HD/`: original flames and explosions.
- Windows checks, pending: drag on the minimap of a large and a small map, slowly, fast, to the edges and out of it (the frame stays round the pointer, no floating); Alt and a click with an ATV Flamethrower and a flamer on an own vehicle, soldier and building (health goes down), others beside it unhurt; attack an enemy behind own units as before.

### Tanker: pointer and bobbing, shorter glide of the minimap

- With a tanker selected nothing happened over other units: the pointer kept its last shape and a click did nothing. Now the square pointer appears and the click selects the unit, as with every other vehicle. Drill rig, power station and repair bay work as before. `cursor_group_orders()` in `src/Cursor.cpp`.
- Both tankers, the mobile derrick of the Evolved and the bike with sidecar slid without bobbing: their two driving pictures had been aligned to the same height. `art/prototype/bob.py` raises the second one by one original pixel, as in the original.
- The user found the view floating while dragging on the minimap. It now goes half of the way per step instead of a quarter, so it lags about one step behind the mouse.
- Browser build: new test `tankerpointer`, `tanker`, `mutetanker`, `sidecar`, `minimap` with its variants, `doubleclick` and the 12 default tests pass.
- Windows checks, pending: select a tanker, move over soldiers, vehicles and buildings (square pointer), click one (selected); send it to a drill rig and back to the power station; watch all four vehicles drive (they bob, no gaps below); drag on the minimap of a large map (follows at once, no leaps).

### F6 removes the fog

- New key of the trainer, in every build: the fog goes from the whole map and the minimap, for the rest of the mission and in games saved afterwards. F5 was free as well, but reloads the page in a browser. `map_remove_fog()` in `src/Map.cpp`, also behind the button of the debug page. The message is in `words_zh.txt`; `glyphs.py` was run again.
- Browser build: tests `trainer`, `mutetrainer`, `debugpanel` and the 12 default tests pass.
- Windows checks, pending: Kaos Mode, open the minimap, press F6. Expected: a message, the whole map and minimap visible; move units, save and load, start another mission: fog is there again. Press F6 in the main menu: nothing happens.

### Smaller minimap on large maps

- The original minimap has 2 pixels for every tile, on a map of 100 x 100 tiles almost half the height of the screen. With the HD sidebar it now covers at most 116 x 116 pixels (the same area for long maps, no side over 200): a third of the former area on Fallen Capital. Small maps keep their size, and without `HD/` nothing changes. `minimap_set_size()` in `src/Map.cpp`; terrain, fog, units, the frame of the view and clicks use the same conversion.
- The production menus start higher while the minimap is open, because they begin below it.
- Browser build: the 12 default tests, `saveload`, `icons` and the new tests `minimap`, `minimaptall`, `minimapwide`, `minimapsmall` and `minimaporiginal` pass.
- Windows checks, pending: Fallen Capital, outpost of level 2, open the minimap, click into its corners and its middle, explore, save and load. Expected: a small minimap, the view jumps to the place clicked, explored ground appears; repeat without `HD/`: the original size.

### Wasteland look for the walking robots

- New models of Gort, Mech and Sentinel Droid after drawings approved by the user; with them every unit and building has the wasteland look. Notes: `art/queue/REVISE_{gort,mech,sentinel_droid}.md`; original, drawing and model: `art/design/style-goal/wasteland/models-robots.jpg`.
- Gort is built completely new (drawing `gort-b.png`, chosen from two), because the user found the former one ugly. Poses, walk, attack and beam are the former ones. Mech and droid are energy weapons now: rails with a cyan core, a lens instead of a muzzle.
- `gort.hds` is 88 MB. GitHub refuses files over 100 MB: keep it below 90 MB.
- Browser build: the 12 default tests and the scenes `gort`, `mech` and `sentineldroid` (standing, walking, fighting, two team colours) pass, 62 fps.
- Windows checks, pending: Kaos Mode with bunkers on, open bunkers until each robot has come out, move it in all directions, attack infantry, a vehicle and a building. Expected: no gaps at the joints, cyan light in every team colour, no lack of memory with all robots in one game.

### Wasteland look for the tech bunker, the hut and the Plasma Tank

- New models after drawings approved by the user. Notes: `art/queue/REVISE_{tech_bunker,hut,plasma_tank}.md`; original, drawing and model side by side: `art/design/style-goal/wasteland/models-neutral.jpg`. Tables, places, directions and attachment points are
  unchanged, shots and star of the tank are byte for byte the same.
- Plasma Tank: the barrel looked like a cannon for shells. It is now two rails with a glowing cyan core between them (drawing `plasma_tank-gun-a.png`, chosen from two), which stays cyan in every team colour. Hull short with protruding pods as in the original.
- Tech bunker: old cracked concrete, scratched steel gate, flaked radiation sign. Hut: sewn hide, thin ribs as in the original, new ruins and fire.
- `art/queue/run.py` knows `plasma_tank`.
- Browser build: the 12 default tests and the scenes `plasmatank`, `buildings` and `rangesneutral` pass, 62 fps. The bunker rising and opening was checked frame by frame only, not seen in the game; neither were the destroyed huts.
- Windows checks, pending: Kaos Mode with bunkers on, wait until a bunker rises by itself (takes long, a faster game speed helps), drive a unit to it and watch it open, sign blinking, no jump; let a Plasma Tank drive, turn and fire in all directions, in blue and in another colour; a campaign level with huts, destroy one.

## 2026-12-31

### What buildings and ruins block

- Buildings of both sides: looked at with the tiles they block painted over them, with and without HD art. Blocked tiles and boxes for shots are those of the original and the pictures fill them in the same way; nothing changed. In front and
  at the right a building also has tiles where units pass and only building is forbidden.
- Landmark maps (`mlti_18` to `mlti_22`): cars, signs and small houses were blocked in whole cells of 64 px, two to three times their size, so units went around an invisible wall. `stand()` now also opens half cells of 32 px in which
  hardly anything is painted, about 360 on each map, and closes what stood open: pieces of the palace wall, the fallen top of the Eiffel Tower, the right end of the Louvre, the far end of the Burj Khalifa. Water, trees and rocks stay as they were.
- The engine follows walls and gets caught at a tip one tile high at the left end of a ruin, something the original maps never have. `stand()` makes such tips two tiles high. Found by the new scenes `around18a` to `around22b`, in which
  soldiers walk around every ruin of a map from all sides.
- Repainted original maps have the blocked tiles of the original; three were looked at (`mlti_13`, `surv_06`, `mute_03`) and fit. Oil Basin and Hunter Valley consist of original cells and were not looked at again.
- Browser build: new scenes `ranges`, `rangesevolved`, `rangesneutral`, `rangesoriginal`, `truck18`, `around..`.
- Windows checks, pending: Fallen Capital, drive a tank close past the wrecked tanker south of the square, the cars and the houses: it passes within half a vehicle and never through them. Banks of the Seine: nobody walks through the
  fallen top of the Eiffel Tower. Send a group around Tiananmen and the Louvre: nobody stays behind. The same without `HD/`. Leave each level again.

### Pointers, menus, dragging, crowds and sparks after a game on Windows

Found by the user while playing `c4eeaea` on Windows:

- Pointers: same shapes, sizes and hot spots, now in the rusty steel and worn red of `art/design/cursors/sheet.png`.
- Production menus: when one of several open menus closes, or its building is lost, the others move up and leave no gap (`sidebar_place_production_menus()`).
- Dragging the map with the right button: it stuttered because the pointer was put back to the middle in every frame, which lost fractions of a pixel, drifted by rounding and left stale messages behind. `SdlWindow::TakeMouseDrag()`
  now adds up the real way of the mouse; the pointer is only moved when it comes near the edge of the window.
- Vehicles standing close: they overlap as much as in the original. Ordered to one spot, 18 vehicles stand at the same places within a few pixels with and without HD art, 28 to 34 px apart, while a vehicle is 45 to 60 px long. The
  original tells them apart by nearly black outlines. HD vehicles, beasts and robots now get a soft dark rim when they are read (`add_rim()` in `src/HdSprites.cpp`, `rimmed_names`); the packs are unchanged. Spacing is not.
- Collision of the guns, read from the original data and not changed: the rotary cannon takes 2x2 tiles (64x64 px) like every tower, but units pass the lower two; its box for shots is 64x49 px, others have 24 to 43 px in width. Its picture is 64 px wide as well.
  The autocannon tank has 36x36 px, the Anaconda 38x36.
- Exploding vehicles: fireballs, fragments and sparks were HD already, but copied the original pixel for pixel: round dots and white sheet metal. Fragments are now burnt and rusty, sparks have a small hot core with a glow and draw a
  tail, and each burst throws fine sparks (`hd_burst_sparks()`, `hd_trail_spark()`).
- Browser build: new scenes `drag`, `tight`, `tightevolved`, `tightoriginal`; `icons` and its relatives also close menus and lose a factory.
- Windows checks, pending: (1) all pointers over ground, units, enemies and edges; (2) open infantry, vehicles, buildings and towers, close one in the middle, destroy a factory: no gap; (3) hold the right button and drag slowly, fast and
  far, in a window and in full screen: even movement, no jump, nothing moves while the mouse rests; (4) send many vehicles to one spot: a dark rim separates them; (5) blow up vehicles of both sides: rusty fragments, sparks with tails, no slowdown.

### Sidebar icons of the Evolved in the wasteland look

- All 26 unit and building buttons of the Evolved, their category buttons and the wasp show the approved wasteland drawings, made by `art/prototype/units/sidebar.py` like those of the Survivors, which are
  byte for byte the same as before. The lilac ground of these sheets needs its own cut-out (`EVOLVED`, `GAPS`, `FLAT_GAPS`); the bone legs of the machinegun nest are too like it and are marked by hand (`NEST_LEGS`).
- Browser build: new scenes `evolvedicons` and `evolvedicons2` open all menus in blue and in another colour; they, `icons` and all default tests pass.
- Windows checks, pending: Kaos Mode as the Evolved, build clan hall, blacksmith, beast enclosure and alchemy hall, open every menu, in blue and in another colour. Expected: icons match the units on the map, darker while a menu is open.

### Wasteland look for the buildings of the Evolved

- New models after drawings approved by the user for all ten: clan hall, blacksmith, power station, beast enclosure, machinegun nest, grapeshot tower, rotary cannon, alchemy hall, menagerie, holding pen. Rules: `art/queue/WASTELAND_EVOLVED_BUILDINGS.md`,
  own notes in `REVISE_<unit>.md`. Drawing and model side by side: `art/design/style-goal/wasteland/models-evolved-buildings.jpg`.
- The unfolding clan hall begins with the new wagon; the scorpion in the beast enclosure is the new one.
- The stepped dark block on the rotary cannon is the last construction stage, as in the original. The barrels come when it is finished.
- New test scenes, only when named: `evolvedbuildings1` to `evolvedbuildings3` (made, finished, damaged, destroyed, in two colours).
  `towercasings` now waits until the rotary cannon is really finished; before, it never fired there.
- Browser build: these scenes, `evolved`, `muterebuild`, `casings`, `towercasings`, `battle` with 160 units at 62 to 63 fps and all default tests pass. Sprite count and hashes agree with the packs before. The rotary cannon was seen firing, flash and cartridges come from the gun.
- Windows checks, pending: Kaos Mode as the Evolved, unfold the wagon, build each of the ten (the holding pen is only in the campaign), let them be damaged and destroyed, own and enemy colour; send a tanker to the power station, heal a beast in the menagerie, let the three towers
  fire in several directions. Expected: the red arrow points to the power station, turrets sit on their foot, saw blades, winch, smoke and scorpion move without a jump. Repeat without `HD/`: original pictures.

### Wasteland look for the beasts and vehicles of the Evolved

- New models after drawings approved by the user for all twelve: dire wolf, bike with sidecar, monster truck, giant scorpion, war mastodon, giant beetle, missile crab, oil tanker, mobile derrick, drill rig, clanhall wagon, wasp.
  Rules: `art/queue/WASTELAND_EVOLVED_UNITS.md`, own notes in `REVISE_<unit>.md`. Drawing and model side by side: `art/design/style-goal/wasteland/models-evolved-2.jpg` (turning guns are not on it).
- The fall of the dire wolf (`dire_wolf_death.hds`) was rendered anew from the new model.
- The monster truck has a gun of its own: its pack now contains the 16 pictures of table 704, which win over those in `pickup.hds` because it is loaded later. `pickup.hds` is unchanged.
- The smoke of the Evolved tanker leaves the pipe beside the windscreen (`exhausts` in `src/HdEffects.cpp`).
- New test scenes, only when named: `vehicles2` (standing, moving, firing in two colours; without the wasp, which bombs its own side there) and `deaths4` (dire wolf).
- Browser build: both scenes, `vehicles`, `sidecar`, `mutetanker`, `casings`, `battle` with 160 units at 62 to 63 fps and all default tests pass. Sprite count and hashes agree with the packs before.
- Known, not caused by the art: while a tanker of either side is selected, a left click on another own unit sends the tanker there instead of selecting that unit. The cause has not been looked for. In the tests the tanker is therefore ordered last.
- Windows checks, pending: Kaos Mode as the Evolved, build all twelve, move and fire with them in several directions, unfold the clanhall wagon and the mobile derrick, send a tanker to the rig, order an air strike, let a dire wolf die, own and enemy colour.
  Expected: gunner, launchers and turret sit in their mounts and turn freely, cartridges come from the guns, tanker smoke from the pipe. Repeat without `HD/`: original pictures.

### Wasteland look and deaths for the Evolved infantry

- New models after drawings approved by the user for all nine: berserker, shotgunner, pyromaniac, rioter, bazooka, Crazy Harry, vandal, mekanik, chieftan (King Zog uses the same). They are people deformed by radiation, uneven left and
  right, not the green monsters of before. Rules: `art/queue/WASTELAND_EVOLVED.md`, own notes in `REVISE_<unit>.md`, drawings in `art/design/style-goal/wasteland/`.
- The half sun of the drawings is not on the models: at game size it was read as a crescent or a rising sun.
- Each has a death of its own, `bin/HD/<unit>_death.hds`; `hd_begin_death()` gives King Zog the one of the chieftan.
- New test scenes, only when named: `infantry2` (standing, walking, firing) and `deaths3` (falling, in two colours).
- Browser build: both scenes, `deaths`, `deathsoriginal`, `battle` with 160 units at 63 fps and all default tests pass. Sprite count and hashes agree with the packs before; the outlines differ by 30 HD pixels at most. Drawing, old model, new model and fall side by side:
  `art/design/style-goal/wasteland/models-evolved.jpg`. The sidebar icons of
  the Evolved still have the older look.
- Windows checks, pending: Kaos Mode as the Evolved, build all nine soldiers, move and fire with them, let them die in own and enemy colour. Expected: weapon falls beside the body, the body lies still and is then taken away.
  Repeat without `HD/`: original pictures and the original death.

## 2026-12-30

### Wasteland look for the bomber and eight Survivors buildings

- New models after drawings approved by the user: bomber, outpost, machine shop, power station, guard tower, missile battery, research lab, repair bay, detention center. Rules: `art/queue/WASTELAND_BUILDINGS.md`, own notes
  in `REVISE_<unit>.md`. Original, drawing and model side by side: `art/design/style-goal/wasteland/models-1.png` to `models-3.png`.
- New test scenes, only when named: `survivorbuildings1` to `survivorbuildings3` (made, finished, damaged, destroyed, in two colours) and `bomber`. Only the player can finish a building placed with `_test_spawn()`,
  so `_test_colour()` shows the lower row in an enemy colour; the fans of the machine shop are a sprite of their own and keep the player's. `_test_hurt()` damages without destroying.
- Towers and the detention center do not change their picture when damaged: only buildings that run `entity_mode_403650_building()` do. The original behaves the same, so this stays. Their packs contain the damaged picture.
- Browser build: construction, finished, damaged, destroyed, soldier leaving the outpost, tanker at the power station, guard tower firing, missile battery firing, bomber in flight; 62 to 63 fps, also in `battle` with 160 units.
  All default tests pass.
- Found in the review: the first picture of the unfolding outpost was the parked vehicle; it now has its tracks half way out like the original. Sprite count, hashes and places of all nine packs agree with the packs before.
- Test `repair`: a damaged tank drives into the repair bay, the arm moves and the tank gains hit points.
- Gallery: shows the wasteland drawings where a unit has one, and nine more Survivors buildings; 51 pictures, titles 14 instead of 16 pixels high. The Evolved buildings are not in it yet. `gallery.hdg` has 75 MB; GitHub refuses
  files above 100 MB, so 15 more pictures at most without compressing it. Test `gallery`. Windows check, pending: open 画廊, click titles in the first and the last row, turn pages, go back.
- Windows checks, pending: Kaos Mode, build each of the eight and let them be damaged and destroyed, own and enemy colour; send a tanker to the power station, repair a vehicle in the repair bay, order an air strike.
  Expected: no jump between the stages, flag, radar, fans, light rings and repair arm move, shadow under the bomber. Repeat without `HD/`: original pictures.

### Sidebar icons of the Survivors in the wasteland look

- All 25 unit and building buttons of the Survivors and their five category buttons show the approved wasteland drawings. `art/prototype/units/sidebar.py` cuts the large view out of `art/design/style-goal/wasteland/<unit>.png`
  (`SPLIT`: where it ends), removes light soil round buildings and gives the blue the strength of the finished models. A unit without such a drawing keeps its icon: the Evolved buttons are byte for byte the same.
- Browser build: test `icons` opens all menus, `icons2` the same in another team colour; all default tests pass.
- Windows checks, pending: Kaos Mode as Survivors, build outpost, machine shop and research lab, open every menu, in blue and in another colour. Expected: icons match the units on the map, darker while a menu is open.

### Cartridges

- Machine guns throw out empty cartridges: autocannon tank, ATV, pickup, guard tower, monster truck, sidecar bike, machine gun nest, rotary cannon. The table `breeches` in `src/HdEffects.cpp` says where
  they leave the gun, how long they are and how many come with each shot. They fly to the right of the gun, bounce, lie for about two seconds and fade. At most 240 at a time, none for guns out of sight; guns, hulls and buildings in front hide them.
- `hd_eject_casings()` is called where a turret fires: `EntityTowerAttachment_handler_447FA0()` for towers, `tower_attachment_handler_448C40()` for vehicles. Picture only: own random numbers, no effect on the game.
- Seen in the browser build with `casings` and `towercasings`; `battle` with 160 units stays at 62 to 63 fps. Infantry has none.
- Windows checks, pending: let each of the eight fire to the left and to the right. Expected: cartridges come from the gun, not from its muzzle, and lie on the ground; they stand still while the menu is open.
  Repeat without `HD/`: there must be none.

### Muzzle flash of the autocannon tank

- The flat orange cone was replaced by broken tongues of fire with a white core, sparks, some smoke and light on the barrels; only the 32 firing pictures changed. Original, before and after: `art/design/autocannon_tank/flash.jpg`.
- Browser build: seen firing to both sides, 62 fps; all default tests, `vehicles`, `tanker`, `infantry`, `deaths`, `casings` and `towercasings` pass. Windows pending: fire in several directions, on sand and on grass.

### Survivor vehicle clearances

- `art/prototype/swing_check.py` builds the meshes without rendering. Test 16 relative gun headings
  for each hull view, including suspension travel. Compare the nearest surfaces along the camera rays
  wherever the hull reaches above the lowest moving part. The draw-order threshold is six HD pixels.
- Before correction, the autocannon dish arm cut through the tied roll at 67.5, 90 and 112.5 degrees.
  Vertical separation needed was 0.64, 0.24 and 0.90 original pixels. Compressed the roll against the
  deck. Recessed the running gear on both tanks and the mobile outpost. Reseated the Anaconda rolls.
- Cut wheel wells on the pickup and tanker. Lifted the ATV apron and its rail locally during suspension
  travel. Adjusted the bike frame, forks, rider and rifle. The flamethrower ATV and barrage craft kept
  their packs. The mobile derrick was checked separately while its model was being revised elsewhere.
- The geometry check uses the launcher foot 5.7 below the tube axes on the barrage craft and the top
  of the collar on the Anaconda. Minimum vertical gaps in original pixels, rounded to two decimals,
  were pickup 0.97, ATV 4.51, flamethrower ATV 0.81, autocannon barrels 10.20, barrage craft 2.25
  and Anaconda 0.45. No reported draw-order error exceeded six HD pixels.
- Final mesh run took 36.73 seconds. Inspected the 16 headings and compared all 401 packed entries
  for the seven changed vehicles with their pre-edit bounds at alpha > 215. Width and height changed
  by at most 0.25 and 0.50 original pixels respectively. This measures change from the previous HD
  packs. The 1997 sprites already differed from those packs.
- Browser build: `vehicles` passes, 8 moved, 62 fps. It used to fail now and then, because a vehicle that the base had built got into the list; corrected.
- Windows x86 pending. Start from the data directory, enter Survivors 1, move and return to the menu.
  In Kaos Mode inspect the seven changed vehicles standing and driving, then fire across the rear deck
  at another team. Check the moving wheels, the bike rider, and the autocannon dish over the roll.
  Expect no visible clipping, correct team colours, and unchanged attachment points.

## 2026-12-27

### The Survivors get a wasteland look (2026-12-29)

The user found all 67 drawings and models compared (`art/design/compare/`) too bright, and the Survivors too clean in shape, not only in colour. New style, approved: salvaged, patched, asymmetric equipment.
Drawings: `art/design/style-goal/wasteland/` (SWAT, flamer, technician, Anaconda Tank, cannon tower). Rules for the models: `art/queue/WASTELAND.md`, started with `run.py --revise`, own notes in `REVISE_<unit>.md`.

- Finished first: flamer (hood, dark gas mask, two different tanks, torn coat, bent shoulder plate) and Anaconda Tank (patched plates, cargo, hollow muzzle, gun mount). `bin/HD/{flamer,anaconda_tank}.hds`.
- The gun of the tank sat with its axis at the height of the roof (reported by the user). It now leaves the middle of the turret front, 15 % thinner; `AXIS` and `BORE` in `anaconda_tank.py`.
- New tools: `art/prototype/ground_check.py` shows packs at game size on five real grounds, `art/queue/blue.py` measures the team colour. The numbers only warn: a first tank reached them with a pattern of cracks.
- Checked in the browser: standing, walking, firing, blue and green teams, all default tests, 62.5 fps. Test for the pictures: `wasteland`. The tank has no muzzle flash in the original, only the shell.
- Also finished: SWAT, technician and cannon tower (`bin/HD/{swat,technician,cannon_tower}.hds`, `cannon_tower.fx`), two passes each and the paint corrected by hand.
- Flamer, SWAT and technician have a death of their own, with new poses (the user found the original ones ugly): 8 directions, 12 pictures, `bin/HD/<unit>_death.hds`. The Evolved still share the old one of their side.
  The engine puts the pictures over the original animation (`hd_begin_death()`, `hd_death_image()` in `src/HdEffects.cpp`), so the time until the dead are removed is unchanged. A new pack only has to be listed in `pack_names`.
- Seen in the browser (`deaths`, `deathsoriginal`): falling and lying in two team colours, the old animation for a soldier without a pack and without `HD/`, all dead removed; all default tests, 62.5 fps. Not every direction was seen in the game.
- Second batch (2026-12-30): rifleman, sapper, rocket soldier, sniper, saboteur and general, with drawings approved by the user, two passes each, a correction of colour and a death each. All infantry of the Survivors is done.
  Scout and El Presidente show the pictures of rifleman and general, also when they die (`hd_begin_death()`).
  The new rifleman is `art/prototype/units/rifleman_unit.py`; `art/prototype/rifleman.py` stays as it is, because the rider of the motorcycle and other units use it.
- Seen in the browser (`infantry`, `deaths2`): standing, walking, firing and dying, blue and green; all default tests, 62.5 fps. Soldiers with only four idle pictures turn a little when they die facing a diagonal; not noticeable in the game.
- Vehicles (2026-12-30): ten drawings approved and modelled: dirtbike, pickup, atv, atv_flamethrower, autocannon_tank, barrage_craft, oil_tanker, mobile_derrick, drillrig, mobile_outpost.
  Drawings and all rejected versions in `art/design/style-goal/wasteland/`, next to the originals in `vehicles.png`. The user wants units to look like the original: compare every part with the enlarged sprite before drawing.
  The Anaconda tank got five visible road wheels on each side. Brief for the queue: `art/queue/WASTELAND_VEHICLES.md`; sizes: `art/prototype/size_check.py`.
  The pickup has a gun of its own; in the original it shares the picture with the monster truck. `hd_gun_image()` finds it as `#gun_<unit>_<hash>`, the monster truck keeps the shared one.
  Autocannon tank: parts and wear from `autocannon_tank.png`, proportions from `autocannon_tank-proportions.png` (width 100: hull 125 long, tracks 100 long, gun 160 long and 19 thick all along).
  A drawing with these proportions was refused by the safety check of the image generator and was not tried again.
- Next: drawings for the bomber and the buildings of the Survivors, then the gallery of the main menu again (`art/prototype/gallery.py`, it still shows older drawings). Later perhaps a death of their own for the Evolved.
- Windows, pending, second batch: the six standing, walking, firing and dying in two team colours, facing different ways; a sniper and a saboteur in shadow and on grass must be found at once; El Presidente dies like the general. Without `HD/`: the old look.
- Windows, pending: all five standing, walking and firing in two team colours, building a cannon tower and its turret turning; flamer, SWAT and technician die facing different ways,
  expected: a smooth fall, weapon or hat beside them, gone after a second; one of them at the lower edge of the screen, his feet out of sight,
  expected: he falls too and does not vanish at once; then without `HD/`: the old deaths.

### Freeze after the last building of a kind was destroyed (2026-12-29)

- The list of the player's buildings by kind (`src/Engine/BuildingLimits.cpp`) went on starting with an entry that had been given back. The next building of a kind not in the list
  then froze the browser build and would probably crash on Windows. The start of the list moves on now.
- With that the menu of buildings goes away with the last building of all, as the code always meant it to. The next outpost or clanhall has to make a new one (`src/kknd.cpp`); a flag prevented it.
- Seen in the browser, both sides (tests `rebuild`, `muterebuild`): base destroyed, another building put up and destroyed, new base, construction from the menu.
  Windows, pending: Kaos Mode, unfold the base, lose it while another kind of building stands, build something of a third kind; lose all buildings but keep a mobile outpost, unfold it and build a power station.
  Expected: no freeze, no crash, the menu of buildings is complete.
- `art/prototype/compare_page.py` writes `art/design/compare/index.html`: the drawings of all 67 units and buildings next to the finished models. Rerun it after a model changes.

### Fallen Capital, the first landmark map

- "Fallen Capital" (北京中轴线), `MLTI_18.LVL`, number 47 of the level table, made by `landmark_map.py` from the draft the user approved: Tiananmen 15 cells wide, tilted and half sunk, the
  Forbidden City north of it, no high-rises around the square. The drawings are in `art/design/scenery/beijing/`, the paving of the square is new (`square.png`).
- It used the last spare copy of `MLTI_10` in `levels[]`. The entry after it is a campaign level, so the next Kaos Mode map needs more room in that table first; look at everything
  that counts from it, such as the saved games.
- Checked in the browser (`map18`, `fallencapital`, `gate`, `computer18`, `maplist`, `fallencapitaloriginal`): whole map without seams, ruins cover units behind them, a soldier walks around the gate,
  every rig on oil, other sides act, 63 fps, back to the main menu, the original look without `HD/`. All bases are within the limits of `plan.py`. Not checked: a whole game, the
  Evolved. Windows: pending, last map of the list, play some minutes, walk behind Tiananmen, go back to the main menu; repeat without `HD/`.
- All drafts of the first countries are approved (Beijing, playable; Tokyo, Moscow, Pyongyang). All but Moscow are playable now; Moscow has to be corrected to the standard first. After Pyongyang the user wants a carefully designed draft of Dubai (2026-12-27): Burj Khalifa broken into pieces, the skeleton of the Burj Al Arab, half buried in the desert; no landmark of it is in the original. New York was dropped, the original's Statue of Liberty stands for the USA; its drawings stay as
  an archive. Moscow's ruins are painted but not reviewed, Pyongyang's main ruin is missing and its other ruins were painted before the rule against bent shapes.
- Beijing was corrected and approved by the user on 2026-12-28 (draft `beijing-troops.jpg`); the playable map `mlti_18` is the new one. Measured on Google Earth: Great Hall and National
  Museum 7.5 cells wide with their fronts towards the square, the memorial hall south of the monument (new), the gate 10 cells instead of 15, the square longer to the south. No cliff and no high-rises any more,
  low courtyard houses instead. Palace and Temple of Heaven are painted again, larger and sharper. `ruins.settle` sets broad buildings into the ground. Places are fixed in
  `places.json` (`keep`), the preview of the menu is new. Checked on macOS (browser): `map18 fallencapital fallencapitaloriginal gate palace computer18`, 62 fps. `computer18` failed once under load, because the test read
  the state before the units of the player were there; the test waits for them now. Windows: pending. Kaos Mode, Fallen Capital: look at gate, palace, monument and Temple of Heaven, walk round them, scroll to all four edges,
  back to the main menu; once more without `HD/`. How the ruins are drawn: "Drawing a ruin" in `art/README.md`.
  After checking the surroundings in Google Earth 3D: all storeyed houses were replaced by collapsed one-storey lane houses (`beijing/hutong`, `beijing/courtyards`), beside the gate and round the Temple of Heaven stand only dead cypresses (`beijing/grove`; `parks` in `MAPS` keeps houses out). The Great Hall, the National Museum, the mausoleum, the petrol station and the underground entrance looked too whole and were repainted (`-v1` is the older drawing). The draft is not approved yet and not built into the game.
  Repainted because they looked too whole, too alike or pasted on: Tiananmen, palace hall, corner tower, Temple of Heaven, monument (`beijing/monument`, a drawing of its own now). The paving round the
  Temple of Heaven and in the lanes was taken out, it ended in straight edges. Codex still answers FAIL, because it wants the landmarks more complete; not followed, the user wants them far more ruined.
- The sides stand together since the second version: in Kaos Mode the same faction is the same side, and the two southern bases were each alone among enemies (nearest ally 54 steps,
  nearest enemy 20). They changed places: Survivors in the west, Evolved in the east, nearest ally 20 steps, nearest enemy 38. `plan.py` checks this and the oil for every map (`alone()`,
  `uneven()`). Oil of the finished map: 16 deposits nearer to the Survivors, 18 to the Evolved, none behind a building. All tests of the list above repeated.
- Games with fewer players: `draws()` in `plan.py` goes through all 49 draws of starting positions, from 1 against 1 to 3 against 3. Fallen Capital passes as it is. In Tokyo the
  north-western base moved by one cell and one deposit by 1.5 cells after the approval, because it had 8 deposits against 27 in one of the duels (now 10 to 25).
- Pyongyang (draft approved by the user on 2026-12-27, not a playable map yet): the Ryugyong Hotel 15 cells wide (`hero.png`), the other landmarks and two kinds of apartment blocks from
  `landmarks-2.png`. All checks of `plan.py` pass. The island with the stadium has a bridge to each bank and one
  contested deposit, 19 steps from the nearest Survivors and 17 from the nearest Evolved; a single bridge would have given it to one side.
- Moscow (draft approved by the user on 2026-12-27, not a playable map yet): Saint Basil's 15 cells wide, Spasskaya tower, GUM and the high-rise from `landmarks-3.png`, the Bolshoi and four different
  pieces of the Kremlin wall from `landmarks-4.png` (the user refused one piece repeated five times).
  All checks of `plan.py` pass, nothing is hidden behind buildings.
- Tokyo (first draft, 2026-12-27; replaced by the second one, see "Tokyo Bay"): same rules, the third Evolved base moved to the river west of the southern bridge, the contested oil moved to the middle between the sides.

### Oil deposits by what is left, debug panel

- Four looks of a deposit, animated: rich, normal, nearly empty, dry; see "Oil deposits" in `art/README.md`. The original hides an empty deposit, with HD art a dry stain stays.
- Fallen Capital had one deposit of 500000 beside an Evolved base, left over from the base file. Now 200000 for one in the middle, 100000 for two on either side of it, 50000 for the rest.
  Computer players take oil without using it up in single player games, as in the original.
- Debug page of the browser build, apart from the game and with saved games of its own: `http://localhost:8765/debug/`, see `mac/README.md`.
- Checked in the browser: all four states free and beside rigs of both sides, 62 fps, tankers of both sides, the original look without `HD/`, both maps of the panel test. Not checked: a deposit that
  runs dry by pumping alone, saving and loading with one. Windows: pending. Start Fallen Capital, look at the deposits in the middle and beside a rig, play until one
  is empty: it has to become a dry stain. Repeat without `HD/`: the original puddle, which disappears.

### Taedong River, a fourth new map

- "Taedong River" (平壤大同江), `MLTI_19.LVL`, the last entry of the level table (68), so that saved games keep their level. River with five bridges, May Day Stadium on its island with the
  richest deposit, Ryugyong Hotel, Arch of Triumph, Grand People's Study House, Juche Tower. First map with several kinds of ground (sand, dry olive grass, paving; a version with bright meadow did not fit the original), weathered ruins, cars, billboards and shops.
- Fallen Capital was polished to the same standard: broken grey paving, dry grass, modern wrecks, billboard, petrol station and underground entrance beside the roads. The wooden halls have half collapsed, each roof
  damaged in its own way. Ordinary houses of both maps are new weathered drawings, modern ones in Beijing, old ones and rotten wooden huts in Pyongyang. A ruined wall with gaps runs round the palace, its proportions measured on Google Maps
  (1 : 1.24, foreshortened); the corner tower became smaller and moved to its northeast corner. In reality Tiananmen is nearer to the wall. The test `palace` walks through the gap in the south.
  Bases, oil and bunkers did not move. Both maps are the
  model for later ones; the drawings for Tokyo and Moscow are older and have to be corrected first.
- Windows: pending for both maps. Start each in Kaos Mode with and without `HD/`, drive round the new wrecks, over the bridges (Taedong River) and past Tiananmen; units must not get stuck and nothing may flicker.
- Checked in the browser (`taedong`, `taedongoriginal`, `map19`, `bridge19`, `computer19`, `maplist`): the whole map, 62.5 fps, every rig on oil, a soldier walks over a bridge to the island, other sides
  move and build, back to the main menu, playable without `HD/`. Not checked: a whole game, vehicles on the bridges, playing it as the Evolved.
- Compared with satellite pictures (2026-12-27): landmarks lie on the right bank and in the right direction. Different in reality: the Potong river separates the hotel from the city; Rungra is a
  long narrow island, the stadium at its northern end; the river comes from the east; most main roads are slanted. The approved layout stays.
- Proofread against satellite pictures (2026-12-28, one cell is about 160 m): stadium, arch, Study House and Juche Tower are within about 1.5 cells of their real places, the hotel is about 2 cells too
  far south. The line from the Study House over the river to the tower has the real slope, and the river has about the real width. Corrected: stadium larger (7.9 cells), arch smaller (5.2), the squares of the
  Study House and of the tower reach the river. The Okryu Bridge north of the Study House was added with a road on both sides
  (about 1.6 cells too far north, because a bunker stands in the way); the block of flats moved one cell north for it. The ways between the bases changed by one cell at most. Test: `okryu19`.
  Different from reality, kept as approved: the bridge at the upper edge does not exist.
- Both maps (Fallen Capital and Taedong River) were approved by the user on 2026-12-28 and are the standard for the next ones.
- "Dubai Coast" (迪拜海岸), `MLTI_20.LVL`, entry 69 of the level table. The user approved the draft `art/design/maps/landmarks/dubai-troops.jpg` with the Dubai Frame on 2026-12-28. Plan `dubai` in `plan.py`, drawings in `art/design/scenery/dubai/`. Measured on Google Maps:
  directions between Burj Khalifa, Burj Al Arab, Dubai Frame and Museum of the Future are off by at most 20 degrees; museum and frame lie farther from the tower than in reality, because the ruins are
  far larger than true to scale. The hotel stands on its island with a causeway.
  The sea was narrowed to 16% of the map at the wish of the user (`dubai-troops-v1.jpg` is the wide one).
  On the island lie a helicopter, a pool, a car and palms (`dubai/island.png`) and one tech bunker; its counterpart for the other side is in the southeast corner (`prize` of the plan).
  Shipwrecks in the sea: `common/ships.png`. Left out: Dubai Canal, The Palm (17 km from the frame).
  The coast is a beach (`beach=True`), the rocks of rivers did not fit there. The oil stays where the draft has it (`wells="plan"`).
  Tests: `dubai`, `dubaioriginal`, `causeway`, `map20`, `computer20`.
- "Tokyo Bay" (东京湾), `MLTI_21.LVL`, entry 70 of the level table, from the second draft (2026-12-28, `tokyo-troops.jpg`, the first one is `tokyo-troops-v1.jpg`): weathered drawings, ordinary houses of today, bridges of `common/bridges.png`, shipwrecks. Compared with Google Maps:
  the Rainbow Bridge lay east-southeast of Tokyo Tower instead of south-southeast and was moved to the western shore of the bay; Tokyo Skytree on the eastern bank was missing; the bay is smaller, the
  block of high-rises stands on the reclaimed land in the east. Water 11%, all 49 draws fine. The northeastern base has 9 open cells towards one side, the original maps have at least 10: river, border and Skytree leave no more.
  Tests: `tokyo`, `tokyooriginal`, `bridge21`, `bay21`, `map21`, `computer21`.
- Review of all four city maps (2026-12-28): the original drawing of a crossing leaves a piece of a ditch below it, it is painted over now (`mend`); the sea of Dubai had a light stripe and dark specks. Places of
  bases, oil and bunkers did not change. Checked in the browser: the whole maps, about 62 fps, soldiers walk over the bridges, the other sides act, back to the menu, playable without `HD/`.
  Not checked: whole games, vehicles on the bridges.
- Windows: pending. Kaos Mode, last three maps of the list: look at the river, move tanks over every bridge, play some minutes, return to the main menu (Kaos Mode has no saved games); repeat without `HD/`.

### Debug page of its own

- `http://localhost:8765/debug/`: no videos, saved games in a folder `debug`; the page of the game has neither the panel nor its options (`debugapart`).
  `debugevolved` failed once with "both async and sync fetching of the wasm failed" while five tests ran at once and passed three times after; the cause is not known.

### Review of the earlier maps for weathering, tilt, ground, bridges and wrecks

| Map | Ruins | Ground | Bridges | Wrecks |
|---|---|---|---|---|
| Fallen Capital | Weathered, tilted, wood collapsed | Sand, dry grass, paving | None | Modern cars, bus, lorries, billboard, petrol station |
| Tokyo | Weathered drawings (2026-12-28) | Dry grass in the parks and along the river, paving, sand | `common/bridges.png` | Added |
| Moscow (draft) | Too bright, red walls | Sand only | Grey slabs: use `bridges.png` | None: add |
| Oil Basin | No ruins | Desert with plateaus and a dune, fits | None | A few wrecks possible |
| Hunter Valley | No ruins | Meadow with bare earth, fits | None | A few wrecks possible |

### Dubai, notes for the draft

Positions from OpenStreetMap and Google Maps, looked up 2026-12-27, distance and bearing from Burj Khalifa:

| Place | Distance | Bearing |
|---|---|---|
| Museum of the Future | 2.6 km | 17° |
| Dubai Frame | 5.0 km | 31° |
| Burj Al Arab, 280 m off the coast, bridge to the southeast | 10.9 km | 235° |
| Mouth of the water canal | 4.3 km | 270° |

- Coast and Sheikh Zayed Road run parallel from northeast to southwest (about 37°), the sea is in the northwest, 3.5 km from Burj Khalifa, the desert in the southeast.
- Burj Al Arab and Dubai Frame are 15.6 km apart, more than the 15 km allowed on one map. The draft of 2026-12-28 has the frame all the same (`far=16` in the plan); the user decides.
- Broken pieces that are recognised: Burj Khalifa's three wings with their steps and the fallen spire; the curved frame of Burj Al Arab with torn sail and its helipad;
  two thirds of the ring of the museum with its hole.
- First idea for the layout, not used: tower in the middle at (33, 20), dry lake south of it, canal from east to west as the contested line, three bases north and three south.

### HD maps for the rest of the campaign

- Survivors levels 16 to 25 and Evolved levels 1 to 25, made with `reuse_map.py` one after another in the order of `LIBRARY`; the levels of the ruins afterwards with
  `clean_joints.py <level> shade`. All 50 campaign levels have an HD map now.
- Evolved level 18: its front layer is 40 tiles wide and the ground 44, and the front layer is empty. `repaint_map.py` reads every layer with its own size now. The engine
  does not find an HD version of the empty layer and draws nothing, as before.
- Thin grey lines on soil and yellow ones on water stood at the borders of tiles that `clean_joints.py` cannot exchange, as they show a crack or some stones. They come from
  pieces that were painted beside a road or a shore. New script `repair_edges.py`: the map gets repaired copies of such tiles as small pictures of its own. Run for all 14
  campaign levels of the ruins, Survivors 4, 9, 11 and 13 included, each pack grew by 1 to 2 MB; 10 to 27 weak marks per map are left. In water, tiles still differ a little
  in brightness.
- Test: `surv16` to `surv25` and `mute01` to `mute25`. The number of a level is its place in `levels[]`, not its number in the campaign: Evolved 1 to 15 are 15 to 29,
  Survivors 16 to 25 are 48 to 57, Evolved 16 to 25 are 58 to 67. With wrong numbers the test opened smaller maps and put its soldiers beside them, where the computer
  player hung in an endless loop (`script_409770_ai`): a unit that is destroyed twice is taken off a list twice. It happened only that way, so the engine is unchanged.
  `wholeMap()` compares the size of the map now, `test_state()` has `mapWidth` and `mapHeight`.
- Checked in the browser: the test of each of the 35 levels passed at 62 to 63 fps, the four older levels of the ruins again after the repair, then the ten normal tests.
  The overview of every map was looked at, and pictures from the game of levels of all three landscapes.
- Browser: at the start every map pack was fetched as a whole and stayed in memory, about 900 MB with the new levels, as reading its header opened it. Now only the first 64 bytes
  are fetched (`host_open_start()` in `mac/platform.cpp`, `do_GET()` in `mac/serve.py`), whole packs when their level is loaded, and they are removed when closed. In the test
  `campaign`: 81 headers and 4 whole maps, 41 MB, none left in memory; it fails when this changes. Windows always read only the headers; its code is unchanged.
- Proofread again on 2026-12-28 (39 maps of this commit, beside the original): layout, roads, cliffs and buildings agree. Slivers of rock a few pixels high floated in the water, where the top of a
  rock reached into the tile above. `repair_edges.py water <level>` puts water of the same map there: 83 spots in 11 maps (Survivors 4, 9, 11, 13, 19, 23, Evolved 1, 5, 13, 21, 25); rocks,
  shores and reflections stay. Evolved 10 and 24 and Survivors 17 only have ponds and were left alone.
  Checked on macOS (browser): the 11 levels in the automatic test. Windows: pending, look at the shores of Survivors 9 and 23.
- The other 11 maps (Survivors 1, 2, 3, 5 to 8, 10, 12, 14, 15) proofread beside the original on 2026-12-29: layout, roads, cliffs and buildings agree, and tile borders jump no more than in the
  original. Two repairs by hand, with a function of its own in place of
  `slivers()` of `repair_edges.py`: a line of mud in the stream of Survivors 10, tile (70, 34), and the smeared stripe above a rock at the shore of Survivors 9, tile (59, 26). All 50 maps are proofread.
  Windows: pending, look at both places.
- Not tested: whole games in these levels, vehicles on the bridges.
- Windows: pending. Start each new level from the campaign, look at the ground, trees and cliffs in front of units, water and bridges, scroll to all four edges and return to
  the main menu. Expected: HD ground everywhere, no crash. Repeat one level without `HD/`: the original ground.

### HD maps for Survivors levels 10 and 12

- Made with `reuse_map.py`, landscape `meadow`: 40 and 32 pieces painted, packs 10 and 11 MB. Checked in the browser (`surv10`, `surv12`): overview of both maps and pictures of the game, about 62 fps.
  Not checked: playing them to their end. Windows: pending. Start each level, look at the whole map, move units past trees and cliffs and over the wooden bridge of level 10, return to the main menu;
  repeat without `HD/`.
- Share of tiles the remaining levels find in finished maps (2026-12-28, before levels 10 and 12 were finished):
  - `canyon`: Survivors 22 99%, 18 96%, 24 93%; Evolved 15 100%, 20 98%, 9 and 23 96%, 11 and 19 95%, 6 91%, 12 85%, 4 73%, 2 72%.
  - `ruins`: Survivors 23 98%, 19 91%, 21 70%; Evolved 21 99%, 13 95%, 25 92%, 17 73%, 8 72%, 5 68%, 1 65%.
  - `meadow`: Survivors 20 90%, 16 85%, 17 and 25 76%; Evolved 14 87%, 22 84%, 16 82%, 24 81%, 10 70%, 3 52%, 7 47%.

### HD maps for Survivors levels 9, 11 and 13

- Made with `reuse_map.py`, landscape `ruins`, in this order: 38, 48 and 23 pieces painted, packs 15, 18 and 8 MB. Afterwards `clean_joints.py <level> shade` for each: the sand had
  dark spots and thin grey lines that repeated. Do the same for later maps of this landscape, but only when no other map is being made.
- Checked in the browser (`surv09`, `surv11`, `surv13`): overview of the maps and pictures of the game, the ruined skyscraper, the Statue of Liberty, the houses in the water, about 62 fps. A few faint short
  lines are left on the water of level 11. Not checked: playing them to their end, vehicles on the bridges. Windows: pending. Start each level, look at the whole map, move units past the
  ruins and over the bridges of levels 9 and 13, return to the main menu; repeat without `HD/`.

### HD maps for Survivors levels 14 and 15

- Made with `reuse_map.py`, landscape `canyon`, 15 before 14: 20 and 16 pieces painted, packs 3 and 5 MB. Checked in the browser (`surv14`, `surv15`): overview of both maps and pictures of the game,
  units behind trees, 62 fps. The blue puddle in the southwest of level 14 is in the original. A few very faint short lines are left on the sand of level 14; `clean_joints.py` finds nothing to exchange.
  Not checked: playing them to their end. Windows: pending. Start each level, look at the whole map, move units past the trees and over the bridge of level 14, return to the main menu; repeat without `HD/`.

### HD map for Survivors level 8

- Made with `reuse_map.py`, 14 pieces painted, landscape `canyon`, pack 3 MB. Checked in the browser (`surv08`): the whole map, no seams in the overview and the pictures looked at, units behind trees, 62.5 fps.
  Not checked: playing it to its end. Windows: pending. Start the level, look at the whole map, move units past the trees and cliffs, return to the main menu; repeat without `HD/`.

### HD map for Survivors level 7

- Made with `reuse_map.py`, 62 pieces painted. Checked in the browser (`surv07`): the whole map, no seams in the overview and the pictures looked at, the road as in the original, 62.8 fps.
  Not checked: playing it to its end. Windows: pending, as for levels 2 to 5.

### HD map for Survivors level 6

- Made with `reuse_map.py`, 86% from finished meadow maps, 48 pieces painted. Checked in the browser (`surv06`): the whole map without seams in the pictures looked at, 62.5 fps.
  Not checked: playing it to its end. Windows: pending, as for levels 2 to 5.

### HD maps for Survivors levels 2 to 5

- Made with `reuse_map.py`; level 3 has the ground of level 2. In level 4 dark spots repeated on plain ground: `clean_joints.py surv_04 shade` exchanges such tiles too.
- Checked in the browser (`surv02` to `surv05`): the whole maps without fog, no seams in the pictures looked at, units, buildings and oil in place, 63 fps. Not checked: playing a level to its end. A faint
  line is left beside a road in level 4. Windows: pending, saved games or winning level 1 lead there; look at the ground, water and what covers units, repeat without `HD/`.

### Lists for money and colour

- In Kaos Mode the starting money and the colour are chosen from a list like the map, by the button or the value next to it, instead of stepping to the next one. The money is
  sorted; 15 colours scroll. A change of how the menu works at the user's request, like the list of maps.
- Checked in the browser with and without `HD/` (`lists`, `listsoriginal`): both values arrive in the level, Escape changes nothing. Windows: pending, same steps.

### Hunter Valley, a second new map

- "Hunter Valley" (猎人谷), `MLTI_17.LVL`, number 46 of the level table, also a spare copy of `MLTI_10` before. The idea comes from The Hunters of StarCraft: every base in a bay
  at the edge, an open middle. A first version was canyon; the user asked for another landscape, so it is meadow now, the first new map of it: long
  ridges and hills of `mlti_15` between the bases, the hollow of `mlti_12` in the middle. Two free deposits at each base, five in the hollow.
- `make_map.py` makes several maps now (`MAPS`), of the landscapes canyon and meadow. It compares the obstacles with all other Kaos Mode maps and stops above
  30%. Hunter Valley has at most 23% in common (with Oil Basin); the most alike of the original maps, 10 and 14, have 32%.
- The list shows the new maps whose files are there, up to the first that is missing.
- Checked in the browser as the Survivors: whole map without seams, 63 fps, all bases and deposits can be reached, nothing on blocked ground, every rig on oil, other sides move and
  build, back to the main menu without music files. Not checked: a whole game, the Evolved. Windows: pending, choose it at the end of the list, play some
  minutes, go back to the main menu; repeat without `HD/`.

### Oil Basin on Windows

**Fixed in the code, to be checked on Windows.** In Kaos Mode, choose Oil Basin (中央油田) at the bottom of the map list and press Start.
The Windows game crashed while initialising level 45 (`bin/LEVELS/640/MLTI_16.LVL`).

Tested `653389a` with the Windows x86 executable built from `5d06599` (MinGW, `-m32 -O2 -DNDEBUG`, SDL 2.32.10).
The two revisions have identical engine source and HD packs. The later commit added the level file.
The initial report was in full screen. GDB reproduced the crash in an 800×600 window with HD enabled.

**Startup crash.** GDB stopped on `SIGSEGV` in `script_list_update → UNIT_Handler_DrillRig → Entity::ExecMode →
entity_mode_408260_drillrig`. In [kknd.cpp](src/kknd.cpp#L3136-L3138), `oilspot_list_407040_find_by_coordinates`
found no visible deposit on the rig's tile. The next instruction wrote the rig pointer to offset 16 of a null
deposit (`EAX = 0`).

The generator in [make_map.py](art/prototype/make_map.py) places rigs and oil independently. The earlier search
in `oilspot_list_407090_find_by_sprite_coordinates` only considers deposits with Manhattan distance strictly
below 81,920 internal units (320 pixels). The table compares the stored CPLC positions of rigs (96 and 129)
and their nearest deposits (123), before the engine snaps sprites to tiles.

| Level | Rigs | Deposits | Nearest oil, pixels | Rigs outside search range |
|---|---:|---:|---:|---:|
| Source map `MLTI_14.LVL` | 12 | 29 | 2–28 | 0 |
| Oil Basin at `653389a` | 12 | 29 | 192–565 | 7 |
| Local diagnostic copy | 12 | 29 | 0 | 0 |

**Separate crash on leaving the level.** In a local copy, two outer deposits per base were moved onto the
12 preplaced rigs. All 11 central deposits stayed in place. This run reached gameplay, then GDB caught a
second `SIGSEGV` in `on_level_finished → sound_free_sounds → sound_cleanup`
([Sound.cpp](src/Sound.cpp#L1300)). The cause of this second crash is unknown. The test used empty music and
video placeholders. No level or executable changes are included in this report.

**Fixes**

- `make_map.py` moves the oil under a rig together with the rig and stops when a rig has no oil of its own. All 12 rigs of the new
  `MLTI_16.LVL` stand on oil; six outer deposits, one for each base, and the 11 in the middle stay free.
- `entity_mode_408260_drillrig` no longer writes through a missing deposit: it logs "drill rig ... has no oil" and the rig is destroyed.
- Second crash: `_439C10_sound_thread` closed a music file that it could not read, as the empty placeholders, and kept the pointer.
  `File::close` deletes the object, so `sound_cleanup` closed it again when the level ended. The pointer is cleared now. The cause fits the report and was
  found by reading the code; it has not been reproduced on Windows. It has nothing to do with the map.
- The browser did not show the first crash, as address 0 is ordinary memory in WebAssembly. `mac/test/run.mjs` now fails after any scenario that wrote below
  address 1024. The scenario `oilbasin` starts the map without readable music, looks for rigs without oil and goes back to the main menu.

**To check on Windows**

- Start Oil Basin, play a few minutes, watch tankers bring oil, go back to the main menu. Repeat as the Evolved and without `HD/`.
- With unreadable music files: enter any Kaos map and leave it.

**Armies at the start.** The human player gets 18 fighting units and a mobile outpost, but no base. Every computer side gets a base with six defence towers, two rigs
and two tankers, but no army. `MLTI_14`, the source of the map, gives the same, so this is how the original game works and no fault of the new map.

## 2026-12-26

### Gallery instead of multiplayer

- The user does not need multiplayer. With HD files its button in the main menu says 画廊 (gallery) and its first screen
  lists the finished units by side and kind. A click on a title shows its design drawings, two of the old buttons turn the
  pages, Back returns to the list and from there to the main menu. The network code
  stays, it is only not reachable. Without `HD/gallery.hdg` the original multiplayer menu is there.
- `art/prototype/gallery.py` makes the pages (1.5 MB each) from `art/design/<unit>/`. Rerun it after new units.
  `hd_show_gallery()` writes a page into the loaded background of that screen, so it costs nothing per frame.
- Checked in the browser at 4:3: titles, a picture, turning pages, back to the list, back to the main menu, another
  screen after it; 62 fps. At 16:9: titles and pictures.

### Everything in Chinese

- Briefings (pause menu, added missions, subtitles of the videos), names and prices in tooltips, all messages of the
  level. Texts: `art/design/briefing_text/`, joined and drawn by `art/prototype/glyphs.py` into `bin/HD/briefings.txt` and
  `menu_glyphs.hds`. Rerun it after changing a text. `hd_word()` translates a word, `hd_text_box()` shows it.
- Still English: the speech in the videos, the credits, network errors, warnings of the computer player for developers.
- Seen in the game: briefing in the pause menu and at the end of the first Survivor video, scrolling briefing of an added
  mission, tooltips of the strip, buildings and infantry, name of a unit in a message frame, first Evolved video (texts
  inside the picture of a video stay English). Not seen: most messages, errors when saving.
- Without `HD/` (second server with `OPENKKND_DATA_DIR`): multiplayer menu, scrolling briefing and tooltips original.

### Several production menus at a time

- Infantry, vehicles, buildings, towers and aircraft stay open side by side; a click on the button closes its own menu
  only. While the minimap is shown, it stays at the right and the menus start below it; a menu that is too long there
  continues in the column to its left. See `production_row`, `production_column` and
  `sidebar_place_production_menus` in `src/Sidebar.cpp`. Works with and without HD files.
- Asked for by the user, an exception to the scope in `AGENTS.md`.
- Checked in the browser: three menus, producing with all of them open, minimap on and off, closing the middle one, too
  long menus (with a temporary limit of three rows); 62 fps. Not checked: several outposts, towers and aircraft, saving
  and loading while menus are open.

### Evolved units look like mutants

- The first nine Evolved infantry units looked like tanned humans. `art/queue/BRIEF.md` now describes mutants after the
  characters in the videos (`art/design/characters/`), and `art/queue/REVISE_MUTANTS.md` has them made again.

### More maps, started

- There are 65 levels with about 5% distinct tiles, so `art/prototype/reuse_map.py` reuses painted ones. A trial with level 1 as the only
  source filled 80% of No Future (`mlti_06`) and 68% of Survivors level 2 without visible seams.
- The user wants the 15 Kaos Mode maps first. Three landscapes: canyon like level 1 (`mlti_` 02, 04, 06, 08, 10, 11, 14), ruins on red soil (01, 05,
  13), meadow (03, 07, 09, 12, 15). About 560 pieces in all. First `mlti_06`, 24 pieces.
- No Future (`mlti_06`) is finished (24 pieces). Seen in the browser build: cliffs, ground, fog, scrolling at 62 fps, a soldier covered by
  a rock pillar. Joints between reused tiles are slightly blurred when enlarged. Accepted by the user; `art/queue/maps.sh` makes the other 14
  after the buildings and explosions.
- `mlti_04`, `08`, `10` and `11` are finished too. Compared with the originals tile by tile (nothing misplaced), and seen as a whole in the
  browser build: no seams, soldiers behind pillars and cliffs are covered, 62 fps. Windows: pending, same steps as for No Future.
- The Kaos Mode menu shows a picture of the map. `art/prototype/map_previews.py` makes `bin/HD/map_previews.hdg` for all 15 maps, with the
  original art where there is no HD map yet: rerun it after more maps are finished. Without the file the menu is as before.
- Maps share their tiles now (`.hdm` version 3): a pack holds only what was painted for this map and refers to other packs for the rest.
  `load_tiles()` in `src/HdSprites.cpp` puts the map together when a level starts and blends the joints. No Future: 42 MB before, 5 MB now;
  about 200 MB expected for all levels (estimated from 40 of them, about 15,000 different tiles). Only one level stays in memory. No limit of 32 maps any more. The names of all levels are known to the engine.
- `reuse_map.py pack` repeats a map without painting, `convert` turns a complete pack (version 1) into version 3. A pack that others refer to
  must not be repainted.
- Seen in the browser build: No Future and level 1 one after the other, longest pause while loading 1.0 s. Windows: pending, same steps.
- 21 buildings, about 310 pictures, are made with `art/queue/run.py buildings` and `art/queue/BRIEF_BUILDING.md`. Their names are already in
  `src/HdSprites.cpp`. Not included: walls, explosions.
- Check in the game: construction, preview, damage, animated parts, tower heads in all directions, units beside the building.
- Windows checks for this and the map: start Kaos Mode on No Future, scroll over the map, walk a unit behind a pillar, build one building
  of each side; repeat without `HD/`. Pending.

### Menus with a resolution in config.txt

- The user saw on Windows that the battlefield fills the screen but the main menu does not. Reproduced with a resolution of more than 480 lines in
  `config.txt`: menus, videos and briefings are 480 lines high and stayed small in the middle. Now `ImageArea` (`src/Config.h`) enlarges the middle
  until it fills the window, except during a mission (`Config::only_middle`). Whether the user has such a `config.txt` is not known.
- Checked in the browser: 1920x1080 and 1280x1024, main menu, Kaos Mode, a level and back. Not looked at: videos and briefings with such a resolution.
- Windows: pending. Same steps, with and without a resolution in `config.txt`, mouse on all buttons, a video and a briefing.

### Art that is still original

Compared by the hash of every sprite in `SPRITES.LVL` with the packs: 5615 sprites, 1350 without an HD version.

- Robots from the tech bunkers, which are on every Kaos Mode map: GORT (399 pictures), Mech (180), Sentinel Droid (196), Plasma Tank (51).
- Cursors and markers in `MOBD_CURSORS` (123).
- Shots: barrage craft (16), missile crab (32), bazooka (32), berserker's arrow (16), war mastodon (16), beetle's acid (3), sapper's bomb (6),
  Anaconda shell (1), bomber's bomb with parachute (8).
- Dire wolf: 11 pictures of its death. Sidebar: 3 (berserker's icon among them).
- Screens: loading, briefing frames, the picture before a new mission. Maps: none left. Videos: all.
- Walls have no art and no handler: the game does not use them.
- The small font (`MOBD_FONT_27`, letters of 8 x 8 pixels) stays original. It wrote the tooltips, messages and oil count in the levels, which
  are HD text in Chinese now. It is only left for a text without a translation and for the line where the player types in a level, which was mostly for
  multiplayer. If such a text turns up, translate it instead of painting the font.
- Plasma Tank, 2026-12-29: finished, `art/prototype/units/plasma_tank.py`, `bin/HD/plasma_tank.hds`, all 51 pictures: hull, turret, plasma shot and the small star. The hull is shifted by up to a pixel per
  direction, so that the turret always sits on its bearing. Seen in the browser (test `plasmatank`): standing, moving, turning, firing, two team colours, 62.6 fps; the ten normal tests pass.
  The ring where its shot hits belongs to the effects and was HD already; it has no picture of its death. Not seen in the game: the small star.
  Windows, pending: in Kaos Mode take a tech bunker until it gives a Plasma Tank, move it in all directions, attack a vehicle and a building, leave to the main menu; repeat without `HD/`.
  Expected: the turret stays on the hull while turning, cyan shots, team colour right, no crash.
- Sentinel Droid, Mech and GORT, 2026-12-29: finished, `art/prototype/units/{sentinel_droid,mech,gort}.py` with `robot.py`, `bin/HD/{sentinel_droid,mech,gort}.hds` (33, 24 and 88 MB), all 196, 180 and
  399 pictures. The poses of the walks were measured from the original sprites (`trace_walk.py`, see "Walking robots" in `art/README.md`). Every direction of standing and turret, all frames of the walk in three
  directions and part of the beam were compared with the original in `check.jpg`.
  Seen in the browser (tests `sentineldroid`, `mech`, `gort`): standing, walking, turning, firing, two team colours, 62.6 to 62.8 fps; the ten normal tests pass. The game has no picture of their death.
  Not seen: a robot coming out of a tech bunker, all other team colours.
  Windows, pending: Kaos Mode with bunkers on, open tech bunkers until each robot has come out, move it in all directions, attack infantry, a vehicle and a building, leave to the main menu; repeat without `HD/`.
  Expected: feet and turret move as in the original, the upper body of the Mech stays on its legs, team colour right (the rings of GORT stay blue for every side, as in the original), no crash, no lack of memory with all four on the map.
- Tech bunkers in Kaos Mode, read in the code (`Detenshn.cpp`): the switch in the menu decides whether they exist. One can be opened once, by the first unit near it, 28800 to 54000 steps after the start; it gives with
  equal chance one of the four robots, a tanker or 5000 resources.
- Order chosen by the user: robots last. `python3 art/queue/run.py rest` with `art/queue/BRIEF_REST.md` makes the others: `cursors`, `projectiles`,
  `dire_wolf_death`, `sidebar_extra` and `screens` (first screen, briefing frames, mission pictures). All five are finished; left are robots and
  the pages of the removed multiplayer mode.
- Seen in the browser: pointers (arrow, attack, move order), missiles and dying dire wolves in two team colours (`shots`, `wolves`), briefing of the
  Survivors, one mission picture, the first screen (held longer for the picture; it is shown for a single frame). Seen only in `check.jpg`: the other
  pointers, sapper's bomb, bomber's parachute bomb, berserker's arrow, beetle's acid, the Evolved briefing, five mission pictures, the berserker icons.
  Windows: all pending.
- The half of `WAIT.LVL` with "loading" is never shown by this engine, only the half with the copyright lines, at the start.
- All 15 Kaos Mode maps are finished and were looked at as a whole in the browser (`map01` to `map15`; No Future earlier): no seams, 62 fps. In the ruins
  landscape short grey or yellow lines stood at the borders of some plain tiles; `art/prototype/clean_joints.py` removed them in mlti_01, 05 and 13,
  a few faint ones are left in the water of mlti_05. Next are the campaign maps; `reuse_map.py` for a large map needs up to 16 GB, so run it alone.
- A new Kaos Mode map, "Oil Basin" (中央油田), made by `art/prototype/make_map.py`: most of the oil in the middle, a broken ring of cliffs
  around it, three sides above and three below. Only the idea is taken from classic maps of other games. It is `MLTI_16.LVL`, number 45 of the level
  table, which was a spare copy of `MLTI_10`. The file is in Git like the levels of the game (`git add -f`, as `bin/` is ignored).
  Without it the list shows the 15 maps of the game.
  Seen in the browser: whole map without seams, 62 fps; a soldier walks around a cliff; the other sides build and move during the first minute.
  A full game and the Evolved side remain untested. Kaos Mode has no saved games. See the
  [Windows crash report](#oil-basin-on-windows). The 15-map fallback without the file still needs a Windows check.
- A saved game of a level that is not installed is refused, the list stays open; before, the game ended. Checked in the browser, together with
  saving and loading in Survivors level 1. Windows: pending, save and load once in Survivors level 1.
- The list of maps shows 8 rows and scrolls: wheel, arrow keys, or the bar at its right. With 16 rows it nearly left the screen. Checked in the browser
  with all three. Windows: pending, the same, and that the wheel turns the right way. The wheel is new in `SdlWindow.cpp`; only this list uses it.
- Idea of the user: maps made after real places the user will supply, with the same script. A level file: `MAPD` has two layers of
  32 x 32 tiles (ground, and what covers units); `BOXD` has cells of 64 x 64 pixels with rectangles in 1/256 pixel, type 6 blocked, 7 obstructed;
  `CPLC` is a list of about 190 places (kind, x, y): kinds 77 to 84 and 7, 8, 39, 72, 75 are interface, the others buildings, oil (123) and units of six sides.
  The palettes of the canyon maps are the same except for a few entries. River, roads and houses exist only in the ruins landscape.
- The first screen and the picture before a new mission were at the left edge of wide displays; they and the text are in the middle now, also with a resolution in `config.txt`.
  Windows: pending, New Missions, choose one, OK.

### Automatic test

- `mac/test/run.mjs` plays six scenarios in Chrome without a window, see `mac/README.md`. It was tried on deliberately broken copies: a wrong
  menu picture, a missing HD map, units that move while the menu is open and a crash during construction were all found.
- Ideas for later: fights and explosions, saving and loading, every map once, towers.

### Tankers at the drill rig

- The ramp of the Survivors' drill rig pointed 17 degrees too far down, so a tanker stood askew on it. Tankers always stop at 45 degrees (down left);
  the ramp does now too. The other three stops (Evolved rig, both power stations) were right. Seen in the browser with `tanker` and `mutetanker` of the test.
- Windows: pending. Let a tanker load at the rig: it stands straight on the ramp.

### First game on Windows

- Black lines: on maps with their original art, the ground behind a unit is cut out and drawn separately. At 1080p a pixel of the display can fall
  between the two, and graphics cards round differently. The browser did not show it; with parts drawn 0.6 pixels smaller it had about 140 lines in each
  picture. The parts overlap by one pixel now (`move_surface()`), and the same imitation shows none.
- Flamethrowers: a flame has to end at its first hit. A refactoring had replaced that condition by a plain `script_sleep()`, so each flame did its damage in
  every tick on its way through. A Rotary Cannon (2500 points) lost about 2000 in one burst, now about 290. Affects the Flamer too. All other waiting
  conditions were compared with the first version of the engine; this was the only wrong one.
- Full screen: debug builds went another way, which changed the window behind the back of SDL. All builds use `SDL_WINDOW_FULLSCREEN_DESKTOP` now. This is the
  likely cause, not a proven one: `vga_fullscreen=0` in `config.txt` has the same effect. The console shows the size of the display, of the picture
  and whether full screen is on.
- Test: `seams` (black lines, 1080p) and `flamethrower`; all normal scenarios pass.
- Windows: pending. Start without `config.txt`: full screen at once, the main menu fills a 16:9 display. Move and fight on a map without HD ground: no black
  lines. An ATV Flamethrower needs many bursts for a tower.

### Soldiers walk out of the base

- New soldiers glided out of the base without moving their legs, with the original art too. Not a fault of the HD packs: an earlier refactoring of the
  engine had replaced `sprite_4273B0_load_mobd_item_sound()`, which keeps the step when the direction changes, by one that begins the walk again in every tick.
- Six places in `Infantry.cpp` were affected (leaving a base or a repair bay, approaching a target or a building). They use `entity_continue_move_mobd()` now.
- Seen in the browser with `recruit` and `muterecruit`, both sides. The other four places were not looked at one by one.
- Windows: pending. Make a rifleman and a berserker: their legs move all the way out of the building.

### Bike & Sidecar, version 3

- Driver and gunner looked stacked: two blue backs, and the gunner stood on a plate in the air. The gunner is in a tub now that belongs to the bike,
  and the driver wears a brown vest. The gunner's layer is always drawn in front, so it holds only what looks out of the tub.
- Seen in the browser (`sidecar`): standing, moving, firing, a second team colour, 62 fps. The older check picture is `check-v2.jpg`.
- Windows: pending. Drive one around in a circle and let it fight: gunner and tub stay together in every direction.

### Explosions, effects, last buildings

- New packs: `explosions`, `effects` (muzzle flashes, flames, craters, oil, lightning), `debris`, `hut`, `tech_bunker`. All 21 buildings are made.
- Seen in the browser (`battle` in the test, two armies that really fight, about 160 units, 62 to 63 fps): explosions, muzzle flashes, craters, oil, debris.
  Not seen in the game yet: lightning, flamethrowers, tech bunker (it needs a map that has one; made by the test it stops the game, also with
  the original art).
- Outpost, clan hall, machine shop and blacksmith have scaffolds, cranes and lamps while they are made; seen in all stages, with the hut (`buildings`
  in the test).
- The earlier check of the sprites on the graphics card with "two armies" had used an allied side that hardly fought; this one replaces it.
- Windows: pending. Let two armies fight: explosions and craters are smooth, no black or white edges.

### Full screen at the start

- Windows and Linux start in full screen now; `vga_fullscreen=0` in `config.txt` keeps a window, Alt+Enter changes it while playing.
- Browser: the first click changes to full screen, because browsers do not allow it earlier. Escape leaves it, the next click returns.
  `?window=1` in the address turns it off; the automatic test uses that.
- Checked in Chrome, headless and in a real window (`fullscreen` in the test).
- Windows: pending. Start without `config.txt`: full screen, picture not distorted, mouse reaches all borders, Alt+Enter to a window and back,
  Alt+Tab to another program and back. Again with `vga_fullscreen=0`: a window.

### Sprites drawn by the graphics card

`node mac/test/run.mjs crowd` puts 20 to 200 more units on the screen and prints the time of every part. Browser build, 1280x960, Apple M6 with
other work running, so only rough. Frames per second, standing units:

| more units | before | without the browser's wait | and sprites on the graphics card |
| --- | --- | --- | --- |
| 0 | 63 | 63 | 63 |
| 50 | 47 | 63 | 63 |
| 100 | 35 | 49 | 63 |
| 200 | 25 | 29 | 63 (the limit of the game) |

- A picture with 200 units: 33 ms before, 2.8 ms now. Scripts, movement and path finding take less than 1 ms for each step.
- Browser only: a sleep of 0 ms took at least 4 ms. `__wrap_emscripten_sleep()` in `mac/platform.cpp` sends itself a message instead.
- All platforms: `src/HdSprites.cpp` no longer puts the picture together in memory. It makes a list of pictures (sprites, things of the map in front
  of units, fog, smoke, light), and `SdlRenderer::DrawPictures()` draws them between the ground and the 8 bit surface. Every sprite and team colour
  is a texture that stays on the graphics card, at most about 160 MB, the longest unused go first. Original art below a sprite goes into the list before it.
- The game keeps its speed when it is late: `render_should_render()` leaves out up to three pictures.
- Checked in the browser: all scenarios of the test; two armies with another team colour, original map with HD units, fog, darkened menu, dust,
  windows of 640x480, 1280x960 and 1920x1080.
- Windows: pending. Kaos Mode with many units of both sides: colours, fog, units behind cliffs, open and close the menu, change the size of the
  window, switch to another program and back in full screen; the same without `HD/`. Expected: as before, only faster.
- Not measured: long ways around obstacles, the computer player with a large army.

### Exhaust smoke

- `src/HdEffects.cpp` lets vehicles with an engine leave smoke behind while they move: light for bikes and trucks, dark for tanks, darkest for
  the Evolved. Beasts and aircraft have none. It is drawn above the units and below trees, fog and sidebar, uses its own random
  numbers and does not touch the game's data. Without `HD/` it is off.
- Kept faint on purpose, as the user asked. Seen in the browser build: dirt bike, pickup, ATV, autocannon tank, monster truck. Not seen: other
  vehicles of the Evolved, under trees, with many vehicles.
- Windows checks: move those vehicles, open the menu while they drive (smoke stands still), repeat without `HD/`. Pending.

### Construction effects

- Design, approved: `art/design/construction/sequence.png`. The game (`construct()` in `src/HdEffects.cpp`) adds dust, welding for the
  Survivors, hammering with sparks for the Evolved, lamps, fires and a ring of dust at the end, while a building is under construction.
- Scaffolds, poles and cranes are part of the pictures in the packs (section "Under construction" in `art/queue/BRIEF_BUILDING.md`).
  `bin/HD/<unit>.fx` says where the lamps, fires and joints are; without it the game picks visible spots for the work and shows no lamps.
- outpost, clanhall, machine_shop and blacksmith were made before that section; `run.py --revise` with `REVISE_BUILDING.md` adds the
  scaffolds. It is queued after the explosions, log `art/prototype/out/queue/scaffolds.txt`.
- Seen in the browser build: machine shop, power station and beast enclosure (with scaffolds and fire) being built, the ring of dust, the effects standing still in the menu, lamps and fire
  with a temporary `.fx` file. Cost: below 1 ms for each frame on average. 47-62 fps, but the machine was busy with rendering: measure again when it is idle.
- Not seen: scaffolds of the other buildings, towers, two buildings at once, a building destroyed while under construction, loading a saved game during construction.
- Windows checks: build one building of each side, open the menu meanwhile, repeat without `HD/`. Pending.

### Explosions, queued

- Packs `explosions`, `effects` and `debris` (MOBD 0x16, 0x17, 0x33, 0x48, 0x14, 0x45), made after the buildings with `art/queue/run.py fire` and
  `art/queue/BRIEF_EFFECTS.md`. `hd_draw_sprite()` now limits added light to white, which glowing pixels need. Not yet seen in the game.
- Still original afterwards: the death animations of the infantry, which are in the files of each unit, and walls.
- Windows checks: destroy a vehicle and a building, fire a flamethrower and a rocket; no dark spots in bright fire. Pending.

### Evolved checked against the manual

- `art/design/evolved/README.md` collects what the official sources say. The dire wolf had four legs instead of six and a human rider, the sidecar two
  human riders, the monster truck too bright and clean paint: `art/queue/REVISE_<unit>.md` has them made again.
- `art/queue/REVISE_MUTANTS.md` gives the remaining six infantry units a deformity of their own, because the first three looked alike.
- All 21 Evolved units are finished. The dire wolf has six legs, the sidecar two mutant riders, the monster truck darker, rusty paint.
- Seen in the game, in blue: all of them standing, most of them moving or firing at tanks (infantry, sidecar, monster truck), 62-63 fps; the
  starting units also in red. Not seen: the beasts, the wasp and Crazy Harry firing, units behind objects, Windows.
- The gallery has 42 pictures now (64 MB). The infantry icons in the sidebar show only the upper body, so that they are larger.

### HD sidebar

- The user chose proposal B of `art/design/sidebar/` (dark slots with rivets). `art/prototype/units/sidebar.py` packs
  `bin/HD/sidebar.hds`: unit icons are cut from `art/design/<unit>/gameview.png`, buildings, towers and categories are new
  drawings. Run it again after a unit has been redrawn; a unit without drawing keeps its original icon.
- Engine, only if the pack exists (`is_hd_sidebar` in `src/Sidebar.cpp`): no oil and help buttons, the other buttons two
  places higher, a gear for the options, the oil always visible beside the strip, a frame around the minimap. The help
  button still exists but is hidden, because other code sends messages to it.
- The air strike button had fixed coordinates for 640 pixels; it now follows the right edge.
- Checked in the browser at 4:3: both sides with their menus open, production, minimap on and off, options, 58 to 63 fps
  while other jobs were running; the original strip without the pack. Not checked: air strike, towers, loading a
  saved game with an air strike, Windows. At 16:9: the strip and three menus.

### Picture fits every display

- Full screen used to stretch 640x480 over the whole display, a third too wide on 16:9. Without a resolution in
  `config.txt`, the picture is now 480 lines high and as wide as the shape of the display allows (640 to 1280), see
  `Config::fit_display`. Any window enlarges it without distortion and with black bars (`ImageArea` in `Config.h`),
  which the mouse position follows.
- Menus and videos stay 4:3 in the middle. Units keep their size; a wide display shows more of the map.
- The page of the browser build now uses the whole window. The resolution is chosen when the game starts; resizing
  later only enlarges or shrinks the picture.
- Made at the user's request, like the map list an exception to the scope in `AGENTS.md`.
- Checked in the browser: 16:9 (video, menus, map list, Kaos Mode, menu in the level), 21:9 (HD map of level 1,
  selecting and moving a unit) and 5:4 (menus), resizing during a level; 62 fps in all of them. Not checked: Windows,
  Alt+Enter, 32:9.
- Fog of war on wide displays: checked in level 1 at 4:3 and 21:9. The explored area at the start has the same size,
  because it depends on the sight of the units; a wide display only shows more of the dark part. Fog and ground stay
  aligned while scrolling. Not checked: explored ground at the left edge of the map, the minimap, 32:9.
- The soft border of the fog is now used on every map, not only on those with HD ground. Without the HD packs the
  original dotted border stays. Checked in Kaos Mode with a unit uncovering the map and the menu open, 62 fps, and
  without `HD/`.

### Menu backgrounds for wide displays

- The main menu and the five screens behind it have 10 more tiles on each side, drawn by Codex from
  `art/queue/BRIEF_MENU_WIDE.md` and joined by `art/prototype/units/menu_wide.py`. The middle is unchanged.
- `.hdm` files of version 2 have a margin after the header: tiles the original does not have (`HdMap::margin`).
- Checked in the browser at 16:9, 21:9 and 4:3. Not opened there: multiplayer and new missions; 32:9; Windows.

### Turret of the Anaconda tank

- The HD hull was higher than the original, so its bearing was 3 pixels away from where the game puts the turret. It
  showed on diagonal directions. The hull is flatter now; `art/queue/BRIEF.md` asks for this check for every turret.
- The other Survivor vehicles with turrets were compared with their originals in all 16 directions and are fine.

### Second version of the Survivor units

- All 18 units of the queue were revised with `art/queue/REVISE.md`: duller and worn metal, shorter shadows, SWAT and
  saboteur easier to recognise. `art/queue/tone.py` compares them with the originals: brightness 0.86 to 1.13 times the
  original, at most 5.1 % nearly white pixels. All check pictures were viewed; most of the units have not been looked at
  again in the game since.
- The 21 Evolved units are being made (`art/queue/run.py evolved`).

### Menus inside a level

- Made by Codex from `art/queue/BRIEF_MENU.md`: pause menu, options, save and load, briefing, questions and mission
  result, with Chinese labels. Pack `bin/HD/ingame_menu.hds`, script `art/prototype/units/ingame_menu.py`.
- The volume titles and the two questions are written by the game; `render_menu_text()` in `GameMenu.cpp` shows a
  picture from the pack instead. Briefings are still in English.
- An open menu darkens the level. The menu packs now keep their full brightness (`HdPack::menu`).
- Parts inside a larger one are no longer uploaded twice (`hd_end_frame`): about 50 instead of 40 fps with a menu open,
  measured while two renders were running.
- Checked in the browser: pause menu, options, save list, briefing, both questions, quitting to the main menu.
  Not checked: the load list, saving a game, dragging the sliders, the mission result, multiplayer menu, Windows.

### All Survivor units in HD

- 18 more units, made by Codex and Blender without supervision: `art/queue/run.py` runs one Codex job per unit with
  `art/queue/BRIEF.md`. About 8 minutes per unit, 72 minutes for the last 17 with two jobs at once. All succeeded at
  the first attempt.
- Checked: the comparison with the original of every unit (`art/design/<unit>/check.jpg`), and in the browser a
  temporary build that starts Kaos Mode with all 18 units twice, in two team colours: moving, turning turrets, firing,
  the bomber in flight, 62 fps.
- Not checked: deploying the drill rig and the mobile outpost, throwing and sabotage animations in the game, wrecks
  next to HD units, Windows.
- Weak points: the metal is brighter and cleaner than in the original, and shadows of infantry are longer. The SWAT
  and the saboteur are almost entirely blue and hard to tell apart from a distance.

### Pointer checks for the main menu

- `hd_prepare_main_menu` skips a button frame without a mouse box (`ptr_10` or `pstru0` missing), where it could have
  crashed. The box is then not widened, everything else works the same.
- Checked in the browser build only: the main menu, the left edge of a button, and opening New Game. The case with a
  missing box did not come up there.

### Drop-down list for the map in Kaos Mode

- The map button, or the name next to it, opens a list of all maps instead of stepping to the next one. A click or
  Return selects, a click outside or Escape closes the list without a change; the arrow keys work too.
- This changes how the game works, not only its art. It is an exception to the scope in `AGENTS.md`, made at the
  user's request. The code is `choose_from_menu_list` in `MainMenu.cpp`; colour and starting RUs could use it as well.
- Without the HD files the list has the original letters on a plain panel.
- Checked: selecting by mouse and keyboard, closing without a change, opening it more than 20 times, buttons behind it
  do not react, the selected map is the one that loads, 62 fps with the list open, and the look without the HD files.
  Not checked: the same button when hosting a network game.

### HD screens behind the main menu, in Chinese

- Codex repainted five backgrounds without text. They match the original layout, so nothing had to be moved.
- Titles are written into the backgrounds; buttons and mission names are sprites.
- The game writes the values in Kaos Mode letter by letter. `hd_text_image` now swaps a whole known text for one
  picture; numbers and names typed by the player use a new HD version of the italic letters, also inside levels.
- Checked: all six screens, highlighting, changing values, typing a name, starting a Kaos game and a mission from the
  list, saving, loading from the main menu, and the original look without the HD files. About 63 fps in the menus.

### HD main menu in Chinese

- Codex drew three directions (faithful remaster, wasteland scene, war room console). The remaster was chosen.
- The existing replacements for maps and sprites were enough; the engine only needed a wider click area.
- The frame was moved down 13 original pixels to where the game expects the buttons.
- Checked: hover, all buttons, coming back from every screen, the load dialog, starting level 1 and returning to
  the menu. A frame takes about 3.4 ms, like in a level.

### HD map for Survivors level 1

- Codex repainted the map in 30 overlapping pieces, which `repaint_map.py` aligns, colour corrects and joins.
  Unlike units, maps skip Blender: they are seen from one fixed side, and direct painting looked better in a trial.
- The ground is drawn by the GPU as textures underneath the 8-bit picture. Replaced pixels of that picture are
  transparent, so units, cursor and menus still cover the ground correctly.
- Units are hidden behind trees again, and the fog of war has a soft border on HD maps.
- Maps are recognised by a fingerprint of their original tiles. Levels without a pack look as before.

Problems solved:

- Shadows were too dark where rectangles overlapped and were drawn twice: the parts no longer overlap.
- Seams and thin stripes between painted pieces: fixed when packing.
- The first soft fog made unexplored areas transparent and dropped to 28 fps: an overflow, back to about 62 fps.

### Page did not open

The game was fine; the local server had been stopped by the desktop app that started it. It has to keep running while
playing. `mac/play.command` was added to start it independently of that app; it works from a
shell, but double-clicking it in Finder is not confirmed yet.

### Commits

- `ba918b6` Add Mac browser build and HD sprite/map rendering
- `443f01a` Add HD art for rifleman, dirt bike, pickup and Survivors level 1

Before committing, the original CRLF line endings of four source files were restored; without that, `Render.cpp`
showed more than 8000 changed lines instead of about 25.

## 2026-12-25

### HD dirt bike and pickup

- Modelled in Blender from Codex drawings, 16 directions each, like the originals.
- The pickup's gun is a separate sprite and turns on its own. The bike's rider reuses the rifleman's body.

### Rifleman, version 3

- New workflow, now the standard for units: Codex draws a model sheet, Blender builds and poses the model from it,
  then the frames are packed and checked in the game.
- Codex does not draw individual animation frames, because details would change from frame to frame.
- The image tool refused to draw the gun, so it was modelled by hand.

### HD sprites in the engine

- `HdSprites.cpp` replaces sprites with true colour versions, 4 times larger, from `bin/HD/*.hds`. Size, speed and
  collisions of units are unchanged, and sprites without a replacement keep their original look.
- Health bars, cursor, sidebar and menus cover HD units correctly; menu dimming and team colours work.
- The picture now fills the window and uses the full resolution of Retina displays.
- The first HD rifleman had 88 frames: idle, running and firing.

### Mac port

- macOS cannot run 32-bit programs, and the engine depends on 32-bit pointers: the compiler reports 1449 conversions
  between pointers and integers, and level files are patched with addresses after loading. The game is therefore
  compiled to 32-bit WebAssembly instead of native arm64.
- Coroutines use Emscripten fibers, because WebAssembly cannot switch stacks itself.
- The music thread became a cooperative worker, because this build has no threads.
- x87 assembly is limited to x86, and conversions of function pointers were made explicit.
- Saves are kept outside the repository, in `~/Library/Application Support/OpenKKND`.
- Removed `GameWIndowObserver.cpp`, which differed from `GameWindowObserver.cpp` only in case and collided on macOS.
- Checked in level 1: selecting, moving, firing, music, and saving, reloading the page and loading.

### Art direction

- Counted the original art: about 3900 distinct frames (units, buildings, effects, interface) and 65 maps.
- Made samples of the rifleman and a piece of level 1, and settled on a realistic wasteland look that keeps the
  original outlines and team colours, so old and new art can be mixed.

### Review of the other landmark maps against the rules of Beijing (2026-12-28)

Looked at enlarged with `look.py` (Moscow: only the draft). Sizes and fairness were not measured again.
Tokyo is corrected and built into the game (approved 2026-12-28): all landmarks, houses, high-rises and shops redrawn, sizes measured, every joint looked at enlarged.
Tests `tokyo`, `tokyooriginal`, `bridge21`, `bay21`, `map21` (62.7 fps) and `computer21` pass in the browser, and its pictures were looked at.
Windows, pending: start Tokyo Bay in Kaos Mode, cross both bridges with a tank, walk along the bay, stand behind Tokyo Tower, the Skytree and the parliament, leave to the main menu; repeat without `HD/`.
Expected: units cross on the road only, ruins cover what stands behind them, no crash. Known: base 2 (cyan) has 10 of the wanted 10 to 24 parts of free land, just at the limit.
Dubai is corrected and built into the game (approved 2026-12-28): all landmarks, houses, high-rises and wrecks redrawn, every joint, crossing, border and ship looked at enlarged. Google Earth has no 3D
buildings there, only the flat picture, so heights come from published figures. High-rises stand only along Sheikh Zayed Road and round the Burj Khalifa. The Museum of the Future and the office tower
changed places, as in reality; a steel trawler replaces the wooden dhow.
Old houses left traces in Beijing, Tokyo and Dubai: where a new drawing is smaller than the old house, the old cells still blocked units, without anything to see there, and without `HD/` pieces of the old
houses floated above the ruins. `landmark_map.py` clears both now ("cells of old houses are free now" in its output: Beijing 73, Tokyo 141, Dubai 108); the three maps were built again.
Browser: the HD pictures of the three maps are the same as before that repair, pixel by pixel, no base, oil or unit moved, and no new cell is blocked. All 16 tests of the three maps and `surv09`, `surv10` pass,
62.6 to 62.8 fps. Known: base 2 of Tokyo is reckoned with 9 parts of free land now, limit 10, as the others reach more of it; nothing was moved for that.
Windows, pending: start Beijing, Tokyo Bay and Dubai Coast in Kaos Mode; in Dubai cross the bridge to the Burj Al Arab with a tank, walk along the coast and behind the Burj Khalifa, the Frame and the museum;
walk close behind small ruins in all three; leave to the main menu; repeat without `HD/`. Expected: no invisible obstacles, no pieces of houses in the air, no crash.
Paris (`mlti_22`, plan `paris`) is approved and built into the game (2026-12-29): "Banks of the Seine" (塞纳河畔), `MLTI_22.LVL`, entry 71 of the level table. Eiffel Tower, Arc de Triomphe, Louvre,
Invalides and Notre-Dame on its island, placed after the 3D view of Google Earth; houses of Haussmann's time, high-rises only in the southwest and south. New:
bridges that run north to south (`crossings` in `MAPS`, `River.crossing()`, sheet `common/bridges-ns.png`). Fallen stone quays on the
northern banks (`paris/quays`, in `ships`). Codex reviewed three times; what was true is corrected, the last three places were only looked at by Claude. Not followed: shadows,
trees and how deep cars sit (as on all maps). Measured against reality: Invalides 4.3 cells high, Notre-Dame 3.9, Arc 3.1; the Louvre lies 23 degrees too far north, because
the river needs the room, and distances from west to east are shortened. Its places are kept in
`art/design/maps/mlti_22/places.json`. Tests `seine`, `seineoriginal`, `bridge22`, `island22`, `sign22`, `map22` (62.6 fps) and `computer22` pass in the browser, as do the ten normal ones, `plasmatank`,
`maplist`, `taedong`, `okryu19` and `map19`; the pictures of Paris were looked at.
Windows, pending: start Banks of the Seine in Kaos Mode, cross all four bridges with a tank, drive under the sign in the northwest, walk along the banks, stand behind the Eiffel Tower, the Louvre and Notre-Dame, leave to the main menu; repeat without `HD/`.
Expected: units cross on the road only, ruins cover what stands behind them, the list of maps shows all 22 with their previews, no crash.

Units drove through ordinary houses and small wrecks on the five landmark maps, 2026-12-29 (reported by the user): 127 of 277 ruins, houses and wrecks blocked nothing. The clearing of old cells (above) had
freed the cells of every house without blocking the new drawing, and a car between two cells filled neither to 30%. `stand()` in `landmark_map.py` blocks them by half cells now; 2 fragments below one
cell in size are still open. Only the five `.LVL` files changed, no picture; no base, oil or bunker moved, all can still be reached, also by large units, and the ways are about 1% longer.
Power stations keep the place free to which the engine sends their tankers (`DOCKS`): a first version had closed one on Dubai Coast. On Taedong River a van stood on such a place since the map was made, so that
side never got oil; the station at 1223, 528 is one cell further north now, and the van blocks only itself (`unblock`). Limits and reserves are still measured in whole cells without the half ones (`whole()`).
Tests `tankers18` to `tankers22`: every tanker keeps driving. Windows, pending: watch the tankers of all sides on the five maps for some minutes. Expected: none stands still for good.
Tests `wreck18`, `bus21`, `bus22` (a tank is sent straight at a car and at two buses) failed on the old levels and pass now, as do `house18`, `sign18` and 22 others of the five maps in the browser.
Not checked: the other maps, where obstacles are those of the original. Windows, pending: on each of the five maps send a tank and infantry straight at cars, signs and small houses. Expected: they go around.

Trainer for testing, 2026-12-29 (asked for by the user, who tests on Windows): F7 speed, F8 instant production, F9 highest upgrades, in `src/Trainer.cpp`, with buttons on the debug page. Messages stay
as long at high speed as at normal speed. Checked in the browser only; it is not compiled for Windows yet. Tests `trainer`, `mutetrainer` (No Future, both sides) and `campaigntrainer`; 8x reaches about 500 steps a second.
Windows, pending: build x86, start No Future in Kaos Mode, press F7 three times (message, everything faster), once more (normal); F8, unfold the base, order a building, three soldiers, a vehicle and research
(ready at once, oil hardly changes); F9 (levels and ranks rise, more units in the menus); switch both off, order a soldier (normal time and price); quit to the main menu, whose speed is normal. Expected: no crash.
Not tested by themselves: vehicles and research with F8.

Kaos Mode menu, 2026-12-29: the plate of the colour button was the wide one since it opens a list and covered the value beside it; it is the narrow one again, as in the original
(`script_main_menu_kaos_color()`). Tests `lists`, `listsoriginal` and `maplist` pass. Windows, pending: open Kaos Mode, the plate ends before the box with the colour; choose another colour by the button and by its name.

Moscow is not corrected. Pyongyang is corrected and built into the game (approved 2026-12-29): all landmarks, houses, huts, shops and
high-rises redrawn, flat banks instead of cliffs, the arch moved 2 cells south as measured on Google Earth (satellite picture only, no 3D buildings), one oil well and two bunkers moved for it in
`art/design/maps/mlti_19/places.json`. Tests `taedong`, `taedongoriginal`, `bridge19`, `okryu19`, `map19` (62.6 fps) and `computer19` pass in the browser, and its pictures were looked at.
Windows, pending: start Taedong River in Kaos Mode, cross all six bridges with a tank, walk along the flat banks, stand behind the hotel and the arch, leave to the main menu; repeat without `HD/`.
Expected: units cross on the road only, ruins cover what stands behind them, no crash.
Anaconda Tank, 2026-12-29: the front deck was bare; plates, hatch, louvres, bolts and nose grilles of the design sheet added (`front_deck()`), pack rendered again. Windows, pending: look at it from all sides, blue and another team colour.
The findings below are those of the old map.

- Pyongyang: houses and huts pass. Arch and study house too whole, high-rises too; cliffs along the Taedong although the banks are flat, their rocks cover the bridges;
  the road stub at (40,28) and the paving beside the arch (24,14.5) end in straight cuts.
- Moscow: colours too bright, dome of Saint Basil's whole, wooden huts, bridges are bare slabs, the square is a blurred rectangle, no grass and no wrecks.
