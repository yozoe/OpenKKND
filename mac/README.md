# macOS build (WebAssembly)

macOS cannot run 32-bit programs and the engine depends on 32-bit pointers, so the
game is compiled to wasm32 with Emscripten and currently runs in a browser.

Needs `make` (Xcode command line tools) and Emscripten 7.0.5, by default in
`~/.cache/openkknd/emsdk` (override with `EMSDK=...`).

```sh
make -f mac/Makefile -j8
python3 mac/serve.py
```

Then open http://localhost:8765/. The server has to keep running while you play;
double-clicking `mac/play.command` in Finder starts it and opens the game. Game files are read from `bin/`, or from
`OPENKKND_DATA_DIR` if it is set. Saves are written to
`~/Library/Application Support/OpenKKND` (override with `OPENKKND_SAVE_DIR`); the
original game files are never modified.

- `platform.cpp`: fetches game files the first time they are opened, sends saves back
- `audio.cpp`: mixes the game's audio devices into the one the browser allows
- `worker.cpp`: cooperative replacement for the background music thread

Multiplayer does not work.
