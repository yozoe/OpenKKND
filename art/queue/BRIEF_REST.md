## Your "unit" is one of the leftovers

The brief above applies where it fits. The name of your unit decides which of the sections below is yours; the others are made by somebody else.

For every pack: key each picture as `hdpack.Pack` does (hash, size, mirrored flag). Before packing, read all other `bin/HD/*.hds` and make sure that none of
your keys exists there. Packs store premultiplied colour and alpha. `load()` in `hdpack.py` takes blue for the team colour and raises contrast; where that
is wrong, write your own loading function that returns the same array (B, G, R premultiplied, alpha, mask). Set the mask only where the original uses the
16 colours of the team ramp AND the game recolours the sprite. Place every picture by the origin of its original frame, within half an original pixel.
Skip `tone.py`. `original.png` shows all originals of your unit at 8x with table and frame, `check.jpg` original and HD side by side, read back from the pack.

### cursors: MOBD 0x11, all 124 pictures

Mouse pointers and markers drawn over the battlefield and the menus: arrow, arrow with question mark, selection corners, wrench (repair), target rings (attack), arrows for
moving and entering, prohibition signs, X marks, scroll arrows, hatched squares, and small bars with five cells. Find out in `src/Cursor.cpp` and elsewhere in `src/` what each
frame table is for, and list it in the report.

- Draw them as sharp vector shapes by script (signed distance fields with 4x supersampling); no Blender needed. One `sheet.png` from the image tool first, as the
  reference for the style: worn light steel with a dark outline, slight bevel, small and restrained, matching the finished menus (`art/design/main_menu/final/`).
- Function first: same outline, same size, same position, same colour meaning (white neutral, red forbidden or attack, blue filled) and same steps of each animation. A
  player must recognise each one at once on sand, grass, asphalt and on dark menus: always a dark outline of about 2 to 3 HD pixels around light shapes.
- The tip of the arrow is the point that clicks. It must be at exactly the same place as in the original.
- The hatched squares lie side by side on the map: they must cover exactly their original square without gap or overlap and without a visible joint, as an even,
  half transparent tint with fine diagonal lines instead of a chess board of pixels.
- Thin lines stay at least 3 HD pixels wide, or they flicker at 1080p, where 4 HD pixels become about 2.

### projectiles: missiles, rockets, arrow, shells, bombs

Exactly these frame tables of `SPRITES.LVL`, about 130 pictures: MOBD 0x02 tables 0x184 to 0x238 (rocket of the barrage craft), 0x04 0x6fc to 0x704 (acid of the giant beetle), 0x05
0x444 to 0x4f8 (arrow of the berserker), 0x10 0x444 to 0x538 (missile of the missile crab, also used by the barrage craft), 0x26 0x484 to 0x538 (shell of the war mastodon), 0x3C 0x484 to 0x578 (rocket of
the bazooka, the RPG launcher and the missile battery), 0x3F 0x4c4 to 0x4dc (bomb of the sapper), 0x4D 0x284 (shell of the Anaconda and the cannon tower), 0x53 0x184 to
0x1b0 (bomb of the bomber on its parachute). See `dmg_*` in `src/_unsorted_data.cpp` and `src/Application/Scripts/Projectiles.cpp` for their use.

- They are only 6 to 20 original pixels long and move fast, so the silhouette counts: a clear head, body and fins, a light upper edge and a dark lower edge, no fine
  texture. Slightly slimmer than the original is fine, never larger. Model each one once in Blender and render all directions with the camera and the light of `common.py`.
- The flame at the tail of rockets that some frames have: white-hot core, orange rim, a faint glow, in the same frames and of the same length as in the original.
- The direction of every frame has to match the original exactly. No ground shadow, except where the original has one.
- One `sheet.png` with all nine as the reference. The Evolved ones are home-made from scrap, bone, wood and rope, the Survivors' ones are military.

### dire_wolf_death: MOBD 0x13, tables 0x4c4 to 0x4d4 and 0x530 to 0x544

Eleven pictures in which the dire wolf and its rider fall. Use the finished model in `art/prototype/units/dire_wolf.py` (import it, do not change it or its pack) with the same
body, rider, colours and light, so that the change from the walking wolf is not visible. Pose the skeleton to follow the original frame by frame: stumble, roll over, lie still.
No blood beyond the original's red pixels. Copy nothing by hand: rendered from the model.

### sidebar_extra: MOBD 0x0A, the pictures of tables 0x4, 0x244 and 0x250 that are in no pack yet

The two icons are the berserker, normal and not available. Make them exactly as `art/prototype/units/sidebar.py` makes the other infantry icons (import its functions; frame, light,
crop and darkening alike), from the finished `berserker` drawing. Find out what the plain light blue square of table 0x4 is for; if the game never shows it, or it is only a placeholder, leave it
out and say so.

### screens: loading screen, briefing frames, pictures before a mission

No `.hds`: you write `bin/HD/wait.hdm`, `bin/HD/briefing_1.hdm`, `bin/HD/briefing_2.hdm` and `bin/HD/mission_pictures.hdm`. `pack_background()` in `art/prototype/menu.py` shows the
format; it reads only `SUPER.LVL`, so write your own version in `art/prototype/units/screens.py` that takes the level file and the number of the map. Read `load_packs()` and `hd_draw_map()` in
`src/HdSprites.cpp`: a map is recognised by its size in tiles without margins and its fingerprint. The engine will be told these four names; you cannot see them in the game.
The space beside the 4:3 picture on wide displays is part of the pack, as in `art/prototype/units/menu_wide.py`.

- `wait` (`WAIT.LVL` map 0, 640 x 992): two screens above each other, the loading screen and the first screen with the copyright lines. Use the logo of the finished main menu
  (`art/design/main_menu/final/`) on the same dark background, 正在载入 instead of LOADING. Keep the copyright lines in English, word for word, set in sharp type. Rows between the two screens
  must look like empty background. Margin 10 tiles on each side.
- `briefing_1` and `briefing_2` (`FMV.LVL` maps 0 and 1, 672 x 512): frames of the briefing, Evolved and Survivors. Repaint them with the image tool in the style of the finished menus. The game plays
  videos and writes text into the openings: at (38, 31) 320 x 240, at (240, 313) 160 x 128, and text from (400, 40) in 25 columns and 28 rows of 8 pixels. These
  areas keep their exact place and their plain dark colour; the frame must not reach into them. Only the upper 480 rows and the left 640 columns are visible in 4:3. Margin 10 tiles.
- `mission_pictures` (`SUPER.LVL` map 13, 640 x 2880): six sepia battle pictures of 640 x 480 above each other. Repaint each with the image tool: same composition, camera, light and sepia colour, but
  with the vehicles and beasts in the design of our finished HD units (`art/design/<unit>/gameview.png`: monster truck, wasp, anaconda tank, missile crab, dire wolf and others, whichever fits). Continue each one to the left
  and right. Margin 4 tiles on each side, or the file gets too large. No text.
- Keep every drawing with its prompt in `art/design/screens/`. `check.jpg`: every screen beside its original, at 4:3 and at 16:9.
