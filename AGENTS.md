# Rules for agents

OpenKKND is KKnD Xtreme (1997), decompiled to C++17 and ported to SDL2. Branch `hd-assets` of this fork replaces
the original art with HD art. The browser build in `mac/` is there to play and check the result.

Read first: [DEVLOG.md](DEVLOG.md) for the current state and next steps, [art/README.md](art/README.md) before
touching art, [mac/README.md](mac/README.md) for the build, [UPDATES.md](UPDATES.md) for earlier crash fixes.

## Scope

- The goal of this branch is HD art. Change the engine only as far as the art needs it.
- Keep the browser build working, but do not extend it into a Mac version or a separate app.
- Art is replaced step by step. Anything without an HD version must keep its original look, and the game must still
  work without the files in `bin/HD/`.
- HD art changes only the picture: size, speed, collisions and AI of units stay as they are.

## Sessions

- For a separate batch of art (another unit, another map), suggest a new session, because a long history is read
  again at every step. The user decides; staying in the same session is fine. Follow-up changes stay where they are.
- After finishing a batch, write what the next one needs into the repository: state and next steps in `DEVLOG.md`,
  changes of the workflow in `art/README.md`.
- Keep command output short. Write long logs to a file and read only the part that matters.

## Build and check

```sh
make -f mac/Makefile -j8
python3 mac/serve.py        # http://localhost:8765/, has to keep running
node mac/test/run.mjs       # automatic test, see mac/README.md; run it after every change of the engine
```

- A change is done when it has been seen working in the game, not when it compiles. For art, check idle, moving,
  firing, a second team colour, what covers the unit, and that the game still runs at about 60 fps.
- How to get into a level quickly: see "Checking in the game" in [mac/README.md](mac/README.md).
- Say plainly which platforms and scenarios were checked and which remain untested.
- Escape skips a video, but quits the game in the main menu and leaves a black page. Reload to start again.

## macOS development and Windows playtesting

- Develop and preview with the macOS WebAssembly build. Verify native Windows behaviour separately with a
  32-bit (x86) build of the same revision. Report the two results separately and identify any local patches.
- For each commit that changes the game or its assets, record the Windows checks in `DEVLOG.md`. Include the
  scene, steps, expected result and anything still untested. Mark Windows checks as pending until run on Windows.
- On Windows, launch from the game data directory, click New Game, enter Survivors level 1, issue a move order
  and return to the main menu. Also exercise the changed feature. For menu changes, check button edges and
  pressed states. For HD loading changes, repeat with a separate data directory without `HD/` to check fallback.
- When reporting a failure, include the revision, build configuration, reproduction steps and crash location
  if known. Recheck the fix on both platforms.

## Code

- The game needs 32-bit pointers. Do not port it to arm64 or widen pointers stored in integers.
- Code only for the browser goes into `mac/` or behind `#ifdef __EMSCRIPTEN__`, so Windows and Linux are unaffected.
- Keep each file's line endings: some use CRLF, others LF. If `git diff --stat` shows far more lines than you
  changed, restore the line endings before going on.
- New source files must also be listed in `src/CMakeLists.txt`.
- Validate indices and optional pointers before accessing level or sprite data. In `hd_prepare_main_menu()`,
  a button frame can lack `ptr_10`. Skip the hitbox adjustment when the frame, `ptr_10` or `pstru0` is missing.
- A search that can find nothing returns null: check it before writing through it, as with `oilspot_list_407040_find_by_coordinates()`. In
  WebAssembly address 0 is ordinary memory, so reading or writing through null does not crash in the browser but does on Windows. A browser run
  is therefore no proof that a pointer is safe. `mac/test/run.mjs` fails when something was written near address 0; it cannot see reads.
- Closing a `File` deletes it. Set the pointer to null right away, on error paths too, so that it is not closed twice.
- Include the headers that declare the functions and types each file uses, such as `<cstdio>` for `fprintf`
  and `stderr`. Avoid relying on headers supplied implicitly by one toolchain.
- Match the exact case of paths under `bin/HD/`. Load HD data on demand and release unused buffers to keep
  memory use within the 32-bit address space.

## Art

- Units: Codex draws the design sheet, Blender builds and renders the model, then pack it and check it in the game.
  Never let an image generator draw individual animation frames.
- Maps: Codex repaints them directly in pieces with `art/prototype/repaint_map.py`, without Blender.
- Blue is the team colour in the drawings and has to dominate; the engine recolours it for other teams.
- Keep every drawing Codex makes, including rejected ones, with its prompt, in `art/design/<unit>/` (map pieces in
  `art/design/maps/<level>/work/`). Never overwrite or delete one: rename the older version to `<name>-v1.png` first.

### New maps: steps

1. Compare landscape, layout and main pieces with all Kaos Mode maps and choose something different: another landscape than the last new map, no arrangement of cliffs, bases and oil
   taken over from another map. `make_map.py` compares the obstacles and stops when they are too similar. Look at the previews side by side as well.
2. Look at the real place first, the 3D view of Google Earth is enough: where the landmarks, the coast or river and the main roads lie, which way they face, how large they are. Never guess.
   It is a reference only; nothing of it is copied into the picture.
3. Measure, compare with the map in a table (position, direction, size, river, bridges, squares), then correct what is wrong. The view from above shortens north to south to about 0.7.
   Where bases, oil or passages do not allow the real proportions, say so to the user.
4. Look at every building, wreck, bridge and border of two grounds enlarged with `art/prototype/look.py`. Beijing and Pyongyang are the model for all later maps. Four things are checked for each one:
   - proportion: size against the real building, the neighbours, vehicles and units;
   - joints: every building with the ground (foot, shadow, cut edges), ordinary houses and high-rises as carefully as landmarks, bridge with road and bank, road with road, one kind of ground with the next;
   - ruin: about three quarters of a landmark gone, at least half of a house, no two alike in how they broke;
   - place: would it stand there in reality, beside a road, clear of water, bases, oil and passages.
   Look at all sheets again after the last change; what was seen in an earlier version does not count.
5. Have Codex review the draft (whole map and enlarged parts): what looks pasted on, proportions, terrain, borders, overlaps, fairness. Check each finding, correct what is true, and tell the user which ones were not followed and why.
6. Show the draft to the user, one map at a time; the user approves each before it is built into the game and before the next is begun. A draft is the whole map from `troops.py` as in `art/design/maps/landmarks/tokyo-troops.jpg`:
   the starting bases of all six sides in their team colours and at their real size, a ring in the team colour around each, oil as black dots (contested: yellow ring), bunkers as light blue squares.
7. In the game, leave the level in the test as well, not only enter it.

Maps that are finished are proofread in the same way. A drawing whose style, colour, period or decay does not fit is corrected as soon as it is noticed. Tell the user before changing the layout of an approved map.

### New maps: the place

- The terrain has to fit the real place: no cliffs, mountains, rivers or woods where there are none. The middle of a city on a plain is flat. Take out what the original map used as a base brings along.
- High-rises only where the real place has them: big modern cities need wrecks of them, open country has none, and neither has the old city round the palace in Beijing.
- A map only holds landmarks that are neighbours in reality, in the right direction from each other. Landmarks the original has are not painted again.
- Ordinary buildings are those of that country, ruined as well, beside a road. Look at the surroundings of every landmark in the 3D view too, not only at the landmark: how many storeys the houses have,
  what roofs, where woods or parks lie without any house. In Beijing round the palace and south of the square: one-storey grey lane houses only.
- Everything belongs to its time, the city of about 2010 to 2025: no trams, vintage cars, wooden huts, plank roofs, market stalls or old petrol pumps. Real monuments stay.
  The exception is North Korea, which keeps old houses, cars, trams and huts (`old` in `MAPS`).
- City maps have wrecks of everyday life beside the roads: cars, lorries, a bus, billboards, shops, a petrol station (`art/design/scenery/common/`). Each drawing once per map, clear of bases, oil and passages,
  and only where it would be in reality: a petrol station or a shop on an ordinary road among houses, never beside a famous square, palace or museum.
- The same drawing of a landmark, a wall or any other striking piece appears only once on a map; scaling it does not make it a new one. Walls follow the real line of the
  wall, with gaps, in pieces of different shape. A corner tower stands on the corner itself, joined to both walls and in line with them. Only small ordinary houses may repeat, never the same one side by side.
- What belongs together in the original stays together.
- Open sea is wasted room: no more of it than the coast and an island before it need, about a sixth of the map at most. The coast stays where it is in reality, only narrower.

### New maps: ruins

- Decades after a nuclear war no landmark is standing whole, but each is recognised at first glance. They are broken, never bent or warped. Model for a giant one: the Statue of Liberty of Survivors level 11,
  one or two broken pieces half buried, a few fragments, bare soil.
- Every ruin looks weathered and corroded by decades of rain and dust: peeled paint, dark water stains, rust, cracks, bare concrete or brick, soil at its foot. Muted, dark colours, only a little
  lighter than the ordinary ruined houses; original colours stay (yellow tiles of the palace). Have Codex paint this as `<name>-weathered.png`, darkening alone is not enough.
- Wood rots faster than stone and concrete, so everything wooden is far more ruined: a part of the building has really snapped off, fallen down and lies shattered beside it as a heap of black
  beams, column stumps and tiles. What is broken off obeys gravity, nothing hangs in the air. The part that stands keeps the landmark recognisable.
- Ordinary houses are ruined most of all; the user has stressed this many times. At least half of every house is gone: no complete roof, no wall unbroken over its whole length, no row of windows and doors in good
  order, the outline jagged. Small holes in an otherwise whole house look fake. Write this into every prompt, and send back a sheet on which any house looks whole; it does not get onto a map.
- Two landmarks on a map never look like one drawing in two sizes: each keeps the shape of the real building (a wide hall is no pavilion, a corner tower no small palace), and each collapses in another way, at another
  side. No wall, ridge or railing runs unbroken over its whole length.
- About three quarters of a landmark are gone, and only one narrow part of it still stands: the part that people know it by. Decide before drawing which part stands and at which side, write down for all landmarks of the
  map what stands and what fell where, and only then order the drawings. Recipe for the prompt: "Drawing a ruin" in [art/README.md](art/README.md).
- When a reviewer (Codex) wants landmarks more complete, the rule of the user comes first: too whole looks fake. Tell the user when one is hard to recognise and let the user decide.
- Damage is irregular: never the same hole in every tier, storey or window. One roof has lost its tiles, the next is nearly whole, a third has a broken eave.

### New maps: buildings and ground

- Nothing may look like a picture pasted on the map. Every ruin and wreck leans a little (a broad, low building hardly) and sits slightly sunk in the ground, one side deeper than the other. Soil and rubble cover its
  foot, steps and terraces unevenly, no straight edge of the drawing shows, broken stone lies around it. The shadow is as long as the walls are high and falls the same way as all others. A drawing is large enough to be as sharp as
  its neighbours. `ruins.slump` does this for tall ruins, `ruins.settle` (`broad` in `MAPS`) for those that cover a large area.
- No new map has only one kind of ground, but the kinds have to belong together as in the original: sand and red earth go with dry olive grass, bright meadow only with grey-brown earth, never with sand.
  Decide from the real place where it has grass (rivers, parks, islands), is paved (squares, monuments, high-rises) or sandy (open ground far from water).
- Kinds of ground run into each other as in nature, with irregular borders: grass ends in single tufts, paving in broken slabs with sand over them, a road under sand.
  No haze, no straight cut, no half transparent edge, never a rectangle of the old ground around a house, a tree or a road.
- Paving lies only where the real place has a square or a forecourt, and large enough to run out in broken slabs. No small patch of paving under or beside a single ruin: its straight edges give it away.
- A bridge has to blend in: its ends meet the road at the same height, its surface has the colour of the road, the ends are worn and lie under dust and rubble, rocks of the bank touch it but never lie on the
  road, and no water shows beside its ends.

### New maps: bases and oil

- In Kaos Mode the same faction is the same side: three Survivors against three Evolved. The three bases of a side stand together, never one alone among enemies.
- Games are not always three against three: each side has one to three players at positions drawn by lot. Every draw has to be fair, from 1 against 1 to 1 against 3:
  no enemy next door at the start, nobody between two enemies, enough oil for everybody.
- Oil has to be fair for bases and sides: every base has two deposits for its rigs and two more nearby, both sides get about the same number, and at least three
  deposits lie between the sides, about equally far from both. No oil and no bunker behind a building.
- Every drill rig placed in a level needs an oil deposit of its own under it (the script stops when a rig has none), and nothing may stand on blocked ground.
- Bases, oil and bunkers are measured against the original maps. Details: "Maps with landmarks" in [art/README.md](art/README.md).

## Files and commits

- `bin/` is ignored by Git, but the HD packs belong in the repository: add them with `git add -f bin/HD/<file>`.
- Do not modify the original game files in `bin/LEVELS` and `bin/FMV`.
- Do not commit `build-mac/`, `art/prototype/out/` or `art/design/maps/*/work/`.
- Ask before committing or pushing, and list the files and the message first.
- Documentation, comments and commit messages are in English.
- After a larger change, update `DEVLOG.md`.
