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
- New maps (`make_map.py`): what belongs together in the original stays together. Every drill rig placed in a level needs an oil deposit of its own
  under it, and nothing may stand on blocked ground. The script stops when a rig has no oil. Leave the level in the test as well, not only enter it.
- A new map must not look too much like one that is there. Before making it, compare its landscape, layout and main pieces with all Kaos Mode maps
  and choose something different: another landscape than the last new map, no arrangement of cliffs, bases and oil taken over from another map.
  `make_map.py` compares the obstacles and stops when they are too similar. Look at the previews side by side as well.
- Ruins of landmarks have to be recognised at first glance without being whole. They are broken, never bent or warped. Landmarks the original has are not painted again.
- Landmark maps are made one at a time; the user approves each before the next. Every draft of a map shown to the user has the starting bases of all six sides on it,
  in their team colours and at their real size, and all oil and bunkers. The user chose the form of `art/design/maps/landmarks/tokyo-troops.jpg`
  for all drafts: the whole map from `troops.py`, a ring in the team colour around each base, oil as black dots (contested: yellow ring), bunkers as light blue squares.
- Real landmarks on maps: decades after a nuclear war none is standing whole. Model: the Statue of Liberty of Survivors level 11, one or two giant broken
  pieces half buried, a few fragments, bare soil. A map only holds landmarks that are neighbours in reality, in the right direction from each other.
- Every ruin looks weathered and corroded by decades of rain and dust: peeled paint, dark water stains, rust, cracks, bare concrete or brick, soil at its foot. Muted, dark colours, only a little
  lighter than the ordinary ruined houses. The outline stays, it is still recognised at first glance. Have Codex paint this as `<name>-weathered.png`, darkening alone is not enough.
- Wood rots faster than stone and concrete, so everything wooden is far more ruined: a part of the building has really snapped off, fallen down and lies shattered beside it as a heap of black
  beams, column stumps and tiles. What is broken off obeys gravity, nothing hangs in the air. The part that stands keeps the landmark recognisable.
- Damage is irregular: never the same hole in every tier, storey or window. One roof has lost its tiles, the next is nearly whole, a third has a broken eave. Original colours stay (yellow tiles of the palace).
- Everything on a map belongs to its time, the city of about 2010 to 2025: no trams, vintage cars, wooden huts, plank roofs, market stalls or old petrol pumps. Real monuments stay.
  The exception is North Korea, which keeps old houses, cars, trams and huts (`old` in `MAPS`).
- A drawing whose style, colour, period or decay does not fit is corrected as soon as it is noticed, landmarks and ordinary houses included, also on maps that are finished.
- Every building, wreck and bridge is looked at enlarged with `art/prototype/look.py` before a map is shown: foot, shadow, border to the ground, cut edges, neighbours. Beijing and Pyongyang are the model for all later maps.
- Every ruin and every wreck leans a little and sits slightly sunk in the ground, one side deeper than the other. Nothing stands upright on the surface as if put down there.
- No new map has only one kind of ground, but the kinds have to belong together as in the original: sand and red earth go with dry olive grass, bright meadow only with grey-brown earth.
  Never bright meadow beside sand. Decide from the real place where it has grass (rivers, parks, islands), is paved (squares, monuments, high-rises) or sandy (open ground far from water),
  with irregular borders. Kinds of ground must run into each other as in nature: grass ends in single tufts, paving in broken slabs with sand over them, a road under sand.
  No haze, no straight cut, no half transparent edge; look at every border enlarged before showing a map. Never a rectangle of the old ground around a house, a tree or a road.
- A bridge has to blend in: its ends meet the road at the same height, its surface has the colour of the road, the ends are worn and lie under dust and rubble, rocks of the bank touch it but never lie on the
  road, and no water shows beside its ends.
- City maps have wrecks of everyday life beside the roads: cars, lorries, a bus, billboards, shops, a petrol station (`art/design/scenery/common/`). Each drawing once per map, clear of bases, oil and passages.
- Before the draft of a new landmark map, look at the real place on Google Maps (satellite and photos): where the landmarks, the coast or river and the main roads lie and which way they face.
  It is a reference only; nothing of it is copied into the picture. For maps already approved, tell the user about large differences instead of changing them.
- Proportions come from the satellite picture: measure length to width, what lies on an axis and how large the parts are against each other. The view from above shortens north to south to about 0.7.
  Where bases, oil or passages do not allow it, say so to the user. When unsure about anything of a real place, look at Google Maps first, never guess.
  This holds for every map: measure, compare with the map in a table (position, direction, size, river, bridges, squares), then correct what is wrong. Maps that are finished are proofread in the same way.
- Open sea is wasted room: no more of it than the coast and an island before it need, about a sixth of the map at most. The coast stays where it is in reality, only narrower.
- The same drawing of a landmark, a wall or any other striking piece appears only once on a map; scaling it does not make it a new one. Walls follow the real line of the
  wall, with corner towers and gaps, in pieces of different shape. Only small ordinary houses may repeat, never the same one side by side.
- Scenery has to make sense: ordinary buildings of that country, ruined as well, beside a road. Maps of big cities need wrecks of high-rises, open country has none.
- In Kaos Mode the same faction is the same side: three Survivors against three Evolved. The three bases of a side stand together, never one alone among enemies.
- Games are not always three against three: each side has one to three players at positions drawn by lot. Every draw has to be fair, from 1 against 1 to 1 against 3:
  no enemy next door at the start, nobody between two enemies, enough oil for everybody.
- Oil has to be fair for bases and sides: every base has two deposits for its rigs and two more nearby, both sides get about the same number, and at least three
  deposits lie between the sides, about equally far from both. No oil and no bunker behind a building.
- Bases, oil and bunkers of a new map are measured against the original maps. Details: "Maps with landmarks" in [art/README.md](art/README.md).
- Keep every drawing Codex makes, including rejected ones, with its prompt, in `art/design/<unit>/` (map pieces in
  `art/design/maps/<level>/work/`). Never overwrite or delete one: rename the older version to `<name>-v1.png` first.
- Blue is the team colour in the drawings and has to dominate; the engine recolours it for other teams.

## Files and commits

- `bin/` is ignored by Git, but the HD packs belong in the repository: add them with `git add -f bin/HD/<file>`.
- Do not modify the original game files in `bin/LEVELS` and `bin/FMV`.
- Do not commit `build-mac/`, `art/prototype/out/` or `art/design/maps/*/work/`.
- Ask before committing or pushing, and list the files and the message first.
- Documentation, comments and commit messages are in English.
- After a larger change, update `DEVLOG.md`.
