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
```

- A change is done when it has been seen working in the game, not when it compiles. For art, check idle, moving,
  firing, a second team colour, what covers the unit, and that the game still runs at about 60 fps.
- How to get into a level quickly: see "Checking in the game" in [mac/README.md](mac/README.md).
- Say plainly what was not checked. Windows and Linux builds cannot be compiled on this Mac.
- Escape skips a video, but quits the game in the main menu and leaves a black page. Reload to start again.

## Code

- The game needs 32-bit pointers. Do not port it to arm64 or widen pointers stored in integers.
- Code only for the browser goes into `mac/` or behind `#ifdef __EMSCRIPTEN__`, so Windows and Linux are unaffected.
- Keep each file's line endings: some use CRLF, others LF. If `git diff --stat` shows far more lines than you
  changed, restore the line endings before going on.
- New source files must also be listed in `src/CMakeLists.txt`.

## Art

- Units: Codex draws the design sheet, Blender builds and renders the model, then pack it and check it in the game.
  Never let an image generator draw individual animation frames.
- Maps: Codex repaints them directly in pieces with `art/prototype/repaint_map.py`, without Blender.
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
