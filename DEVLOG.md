# Development log

High resolution art, on branch `hd-assets` (called `mac-port` until 2026-12-26, based on `hd_resolution`). The browser
build is used to play and check it. Newest entry first.
Upstream's Linux porting notes are in [UPDATES.md](UPDATES.md). How to build and play:
[mac/README.md](mac/README.md). How the art is made: [art/README.md](art/README.md).

## Current state

| Area | State |
|---|---|
| Mac | Playable in a browser at about 60 fps, with sound, music and saves |
| HD units | Rifleman, dirt bike, pickup |
| HD maps | Survivors level 1 |
| Everything else | Original art, mixed freely with the HD art |

### Known gaps

- Windows and Linux builds have not been compiled since these changes.
- Death animations, explosions, wrecks, buildings, enemy units and the sidebar still use the original art.
- The rifleman has 5 idle directions, like the original, so he faces due east or west when standing diagonally.
- In other team colours, the rifleman's trousers stay greyish.
- The Evolved monster truck shares the pickup's gun and therefore gets the HD one on its old body; not looked at yet.
- Not tested: a full playthrough, building and oil, units passing under the bridge in level 1, HD vehicles firing seen
  close up, Safari.
- Multiplayer does not work in the Mac build.

### Next

- Evolved units of level 1, then death animations and explosions
- Verify the Windows build
- More maps

Not planned: a Mac version. The browser build is enough to play and check the art.

## 2026-12-26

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
