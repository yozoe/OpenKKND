# Task: the HD sidebar, version B, as a finished pack

The player chose version **B** (`b/slots.png`). Make all pictures of the sidebar in that style and pack them. Read `AGENTS.md`,
`art/README.md` (section Menus), `art/prototype/menu.py` (`Pack`, `labels`, `engraved`, `text_key`, `read_image`,
`resize`) and `art/prototype/kknd_assets.py` first. Nobody answers questions.

You may write only to `art/design/sidebar/`, `art/prototype/units/sidebar.py`, `art/prototype/out/sidebar_*` and `bin/HD/sidebar.hds`.
Other jobs run at the same time: do not touch other files, no git, no change of the engine. Never overwrite or delete a
drawing (rename to `-vN`), save every prompt.

## What is needed

The originals are 32 x 32 pictures in `bin/LEVELS/640/SPRITES.LVL`, MOBD group 10. `ref-frames.png` shows every frame with its
offset in that group. They come in pairs: normal, pressed. Which lookup offset belongs to which unit is in the source:
`surv_basic_*`, `mute_default_*` in `src/_unsorted_data.cpp`, every `production_group_enable(` in `src/`, and for the slots of the strip
`_4704A8_per_sidebar_button_mobd_lookup_table_offsets` in `src/Sidebar.cpp` (row 0 Evolved or Survivors: check). A lookup is a list
of frame addresses: item 0 normal, item 1 pressed. Resolve them in the script, do not type them from the picture.

A picture is replaced by the content of its original (`Pack.add(frame, px, x, y)`), at 4 times the size: 128 x 128 for a slot, without
gaps, edge to edge. All slots use the SAME empty tile of version B, cut from `b/slots.png`; pressed is the same picture darker,
as there.

1. **Units and vehicles, both sides**: do not draw them again. Cut the subject from `art/design/<unit>/gameview.png` (plain
   background; keep no halo, make a small soft shadow of your own) and put it large on the tile. The function has to work for every unit whose
   `gameview.png` exists. Several Evolved infantry units are being redrawn right now, so the script will be run again later: automatic
   cutting, no hand work, and a unit without `gameview.png` keeps the original icon. The pickup, the vehicles and the towers face the way
   their drawing faces.
2. **Buildings and towers of both sides** (outpost, machine shop, power station, repair bay, research lab, clanhall, blacksmith, beast enclosure,
   menagerie, alchemy hall, Evolved power station; guard tower, cannon tower, missile battery, machinegun nest, grapeshot cannon,
   rotary cannon), aircraft, air strike (flames) and deconstruct if it has a picture: new drawings with the image tool, in the style of the building
   in `b/slots.png`, after the enlarged original icon AND the building's own large sprite in SPRITES.LVL (look it up through `UnitStat`), so that
   shape and colours match what stands on the map. Evolved buildings are of bone, hide, timber, stone and scrap. Several on one sheet
   with a plain background are fine.
3. **Slots of the strip**: globe, gear (options, replaces the letter O), infantry, vehicles, buildings, towers, aircraft; the Evolved have their own infantry,
   vehicles, buildings and towers: compose them from your drawings and from Evolved units (berserker, chieftan, dire_wolf, war_mastodon ... as far as
   finished). The empty slot too, normal and disabled (frame 1984), and the empty blocks of the strip: MOBD_INGAME_MENU_CONTROLS
   (find its number in `src/`), lookup 72, whatever its size is.
4. Progress bars (16 steps, 8 x 32), coloured bars (4, 32 x 8), digits 1 to 9 and infinity (8 x 8) as in version B, clearly readable.
5. Extra pictures without original, with `Pack.put(menu.text_key(name), px, x, y)`, x and y are the HD offset of its top left corner:
   - `#oil`: the oil box without number, 78 x 22 original pixels (312 x 88), drop at the left, dark field for up to 6 digits, x = y = 0
   - frame of the minimap in 6 original pixels thickness (24), rust with rivets, x = y = 0: corners `#map_nw #map_ne #map_sw #map_se` 24 x 24;
     edges `#map_n #map_s` 32 wide and 24 high, `#map_w #map_e` 24 wide and 32 high, which repeat without a visible seam and may overlap each other
   - digits `#0` ... `#9` for the oil box, 7 x 14 original pixels (28 x 56) each, one width for all, colour as in version B
Blue is the team colour: `Pack` stores a mask for blue so that other teams are recoloured, see how `hdpack.py` / `menu.Pack` find it
(for the menu pack no mask is made; the sidebar needs one, but only for units, vehicles, buildings and towers, not for the globe and the progress bars).

## Check

Run the script, then write `art/design/sidebar/check-pack.jpg` from the finished pack (at most 1800 wide): every frame, original at 4x next to the HD one,
with offset and unit name, and the strip of both sides with all menus open. View it: every icon must be recognisable at 32 to 64 pixels, no halo, no wrong unit.
Report in at most 10 lines: what is new, what kept the original icon, what is weak. Last line exactly `RESULT: OK` or `RESULT: FAILED`.
Python with numpy: `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B`.
