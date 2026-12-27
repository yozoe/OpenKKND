# Task: HD design of the original sidebar

KKnD Xtreme (1997) gets HD art. The player looked at a sidebar in the style of other strategy games and decided against
it: the interface in a level keeps the layout and the way of working of the original, only the picture is made anew. Draw the
design for it. Work alone until finished; nobody answers questions.

Your current directory `art/design/sidebar/` is the only place you may write to. References in it:
- `ref-infantry.jpg`, `ref-buildings.jpg`: the original in a level (the units are already HD, the sidebar is not)
- `ref-icons.png`: every small picture of the original sidebar at double size, each bright and dark
- `ref-ingame-menu.jpg`: the pause menu, original and HD. Its rusty riveted steel is approved: use the same material

## Layout: fixed, take it from the references

The screen is 480 units high and, at 16:9, 854 wide. Measures in these units:
- One strip at the right edge, 32 wide, full height: 15 square slots of 32 x 32 below each other. No panel around it,
  nothing wider, no tabs, no bottom bar. From the top: resources (oil drop), minimap (globe), options (`O`),
  information (`?`), infantry, vehicles, buildings, towers, air strike; the rest are empty slots.
  A slot whose function is not available yet is an empty plate.
- Clicking a production slot opens a column of slots to its left, at the same height as that slot and downwards,
  one slot per unit. The open slot in the strip goes dark, as if pressed.
- A slot in production: dark picture, blue bar rising at its left edge, small number of queued units in a corner. A thin
  coloured line above the first slot of a column marks the building that produces.
- The amount of oil: a small dark box left of the first slot, for example `4950`.
- A name with price in a small dark box below the pointer, for example `步枪兵 $50`. The language is Chinese.
- The minimap appears only when switched on: directly left of the strip, 32 units below the top edge, about 128 units
  wide, over the battlefield. Originally it has no frame; give it a thin steel one.

What makes it HD: slots with real depth, worn edges, rivets, soft light; pictures that are recognisable at once at a
size of 32 units (about 72 pixels on a 1080p display). Therefore one large subject per slot, strong outline, few small
details. Blue is the team colour and dominates in units and buildings. The subject and the direction it faces follow the
original picture in `ref-icons.png`. No logos, icons or emblems of other games or of real armies.

## Deliver

Two versions, `a` (as close to the original as possible: warm brown metal plates) and `b` (same layout, but the darker steel,
red accents and rivets of the pause menu). For each, in `<a|b>/`:
1. `level_menu.png`: whole screen of a level at 16:9 with a production menu open: strip, infantry column folded out to the
   left with one unit in production (bar and number), oil box, name box; no minimap
2. `level_map.png`: the same screen with the minimap switched on and its slot pressed, no production menu open; the map
   shows terrain, unexplored black parts and small dots for units
3. `slots.png`: a sheet of large slots, 5 columns: resources, minimap, options, information, infantry group, vehicle group,
   building group, towers, air strike, empty; then rifleman, technician, pickup truck, tank, outpost; then for the
   rifleman the states bright, dark/pressed, in production with bar and number, plus one empty box for
   text and one minimap frame
4. the prompt beside each as `.txt`

Draw with the built-in image tool at the largest size it offers. In both level pictures the strip must really be 32/854 of the
width with square slots: check by measuring, and if the drawing gets it wrong, compose the picture from
the slots of `slots.png` over a battlefield. If Chinese characters come out wrong, put them in afterwards with
`labels()` of `art/prototype/menu.py` (Python: `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13`).
Keep rejected drawings: rename them to `<name>-v1.png`, never overwrite or delete one.

Finally `overview.jpg`, at most 1800 pixels wide: per version one row with `level_menu.png`, `level_map.png` and `slots.png`, marked A and B.
View it and correct what is wrong.

Do not use git, do not change anything else. End with a report of at most 10 lines. The last line is exactly
`RESULT: OK` or `RESULT: FAILED`.
