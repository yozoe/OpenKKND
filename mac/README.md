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

The first click changes to full screen, Escape leaves it. http://localhost:8765/?window=1 always stays in the window.

- `platform.cpp`: fetches game files the first time they are opened, sends saves back
- `audio.cpp`: mixes the game's audio devices into the one the browser allows
- `state.cpp`: for the automatic test: which screen is shown, where the units are, new units, time spent in parts of the game
- `worker.cpp`: cooperative replacement for the background music thread

Multiplayer does not work.

## Automatic test

```sh
node mac/test/run.mjs                   # everything, 60 to 90 seconds
node mac/test/run.mjs menus survivors   # some scenarios; --list shows all
```

Needs Node 22 and Google Chrome. It starts Chrome without a window and with an empty profile, plays the scenarios in
`mac/test/scenarios.mjs` with real mouse and key events, and fails on crashes, on wrong results and on menus that look different from
`mac/test/reference/`. Pictures, the game's log and how long each step took are in `build-mac/test/`. Your own saves are not touched.

- `resolution` and `resolution54` play with a large resolution in `config.txt`: the menus still have to fill the window.
- `shots`, `wolves`: every kind of shot with the pointers, and dying dire wolves. Only when named.
- `screens`, `screensfixed` (with a resolution in `config.txt`) and `briefing` save pictures of the picture before a new mission and of a briefing. Only when named.
- `infantry`, `infantry2`: six reworked Survivors, the nine Evolved soldiers standing, walking and firing. Only when named, look at the pictures.
- `drag`: the map follows the mouse exactly while the right button is down. `tight`, `tightevolved`, `tightoriginal`: vehicles ordered to one spot, then two of them blow up. Only when named, look at the pictures.
- `ranges`, `rangesevolved`, `rangesneutral`, `rangesoriginal`: buildings with the tiles they block painted over them, red blocked, yellow only closed for building, purple ground. `around18a`, `around18b` to `around22b`: soldiers walk around every ruin of a landmark map; some are shot near enemy towers and do not count. Only when named.
- `vehicles`, `vehicles2`: the Survivors' vehicles, the beasts and vehicles of the Evolved, standing, moving and firing. `casings`, `towercasings`: guns that throw out cartridges, vehicles and towers. Only when named, look at the pictures.
- `survivorbuildings1` to `survivorbuildings3`, `evolvedbuildings1` to `evolvedbuildings3`: the buildings of each side being made, finished, damaged and destroyed, in two colours. `bomber`: bombers of two sides. `repair`: a tank in the repair bay. `gallery`: titles and drawings of the gallery. `icons`, `icons2`: all production menus of the Survivors, in blue and in another colour. `evolvedicons`, `evolvedicons2`: the same for the Evolved. Only when named, look at the pictures.
- `deaths`, `deaths2`, `deaths3` (the Evolved), `deaths4` (dire wolf) and `deathsoriginal` (without `HD/`): soldiers fall in two team colours and are taken away. Only when named, look at the pictures.
- `crowd` runs only when named: it fills the screen with up to 200 units and shows how long each part of the game takes.
- `buildings` runs only when named too: five buildings while they are made. Look at its pictures.
- `tanker` and `mutetanker` run only when named too: a tanker at the drill rig and at the power station. Look at their pictures.
- `recruit`, `muterecruit` (soldiers leave the base) and `sidecar` (Evolved bikes) run only when named too. Look at their pictures.
- `lists` and `listsoriginal` choose starting money and colour from their lists, with and without `HD/`. Only when named.
- `oilbasin` and `huntervalley` start a map of `make_map.py` without readable music, check that every drill rig stands on oil and leave the level. Only when named.
- `surv02` to `surv25` and `mute01` to `mute25` (Evolved) save pictures of a whole campaign level like `map04`; `test_set_level()` leads there from the first briefing. Only when named.
- `map17` and `computer17` are `map16` and `computer` for Hunter Valley; `map18`, `computer18`, `fallencapital` and `fallencapitaloriginal` (without `HD/`) are
  for Fallen Capital, `gate` sends a soldier around its main ruin.
- Every scenario fails at its end when something was written below address 1024, which means through a null pointer. That crashes on Windows, but not here.
- `saveload` saves in Survivors level 1 and loads it again; `missinglevel` starts with a saved game of a level that is not installed.
  Neither touches your own saves. Only when named.
- `cliffs` and `computer` check the map of `make_map.py`: a soldier has to get around a cliff, and what the other sides do in a minute.
- `map04`, `map08`, `map10` and `map11` save pictures of a whole Kaos Mode map, without fog and with soldiers everywhere; `maplist`
  saves the menu where a map is chosen. Only when named, the pictures have to be looked at.
- `seams` (no black lines around units at 1080p) and `flamethrower` (points a tower loses) run only when named too.
- `battle` runs only when named too: two armies on one screen, then other sizes of the window. Look at its pictures.
- After a wanted change of a menu: look at the new picture in `build-mac/test/`, then run the scenario with `--update`.
- Nothing waits for a fixed time where the state of the game can be asked, so a busy machine makes the test slower, not wrong. The
  frame rate is only reported: without a window it says little about playing.
- Not covered: fights and explosions, other maps, towers, sound, saving and loading, whether a unit or building *looks* right in a level
  (the pictures are there to look at), Windows.

## Checking in the game

For agents that control the browser. Positions are in the game's 640x480 picture; scale them to the canvas. That holds for a 4:3
window (1280x960, for example). In a wider one the picture is wider too, and menus are in the middle of it.

1. Load the page, click the canvas and wait until the first video plays.
2. Press Escape, wait 3 seconds, press Escape again: the main menu appears. One Escape too many quits the game.
3. Survivors level 1: New Game (332, 255), wait, Survivors (235, 210), wait, Escape to skip the video.
   Kaos mode, for other team colours and maps without HD art: (332, 405), wait, (130, 433).
4. In a level: menu (624, 80), quit to the main menu (325, 236), confirm (290, 196).

Leave about 4 seconds between menu clicks. Take a screenshot before relying on a position.

### Debug panel

`http://localhost:8765/debug/` is a page of its own, apart from the game: its saved games go to a folder `debug`, and the game's page has neither the panel nor its
options. A panel beside the game: enter any level as either side without videos and menus, put units, buildings and
oil deposits on the map with a click, destroy something, remove the fog, get money, and switch to the original art to compare.
`debug/?OPENKKND_LEVEL=47` goes straight into a level, by its place in `levels[]`; `OPENKKND_FACTION=1` plays the Evolved in Kaos Mode.
It has buttons for the trainer as well (`修改器`), which every build has on F6 (fog), F7, F8 and F9 (see [README.md](../README.md#trainer), code in `src/Trainer.cpp`); the page also offers half speed.
1× is 62.5 steps a second. Tests: `trainer` (buttons), `mutetrainer` (keys), `campaigntrainer`.
The debug page skips the opening video. The page is `mac/debug/`, its functions are in `mac/state.cpp`. Only the browser build has it. Tests: `debugpanel`, `debugevolved`, `debugintro`, `debugapart`, `oilstates`.

