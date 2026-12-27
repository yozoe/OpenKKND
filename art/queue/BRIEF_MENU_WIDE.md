# Task: continue the menu backgrounds to the left and right

The menus of this game are 4:3 pictures; on wide displays there are black bars beside them. Draw what belongs beside
them. Work alone until everything is finished; nobody answers questions. Read first: `AGENTS.md`, the sections
"Workflow" and "Menus" of `art/README.md`, and `background()` and `screen()` in `art/prototype/menu.py`, which return
the finished 4:3 backgrounds as 1920 x 2560 x 3 arrays. The drawings are in `art/design/main_menu/final/`; look at
every `preview.jpg` and `prompt.txt`.

Six screens: `menu` (from `background()`), `multiplayer`, `new_game`, `load_missions`, `new_missions`, `kaos_mode`
(from `screen(name, SCREENS[name][1])`).

## You may write only here

- `art/design/main_menu/wide/` (your current directory): drawings, prompts, references, previews
- `art/prototype/units/menu_wide.py`: the script (import `menu.py`, never edit it)
- `art/prototype/out/menu_wide_*`: intermediate files

Other jobs run at the same time. Do not touch their files, do not use git, do not change the engine or `bin/HD`.

## What it has to look like

- The finished picture is 5120 x 1920. Its middle 2560 x 1920 is the existing background, unchanged except for a blend
  of at most 100 pixels at the joints. Buttons, logo, titles and panels keep their place.
- Each side is 1280 x 1920. Displays show a different part of it: 16:9 only the inner 428 pixels, 21:9 about 960,
  32:9 everything. The picture must look finished at each of these widths, so no single object that would be cut
  badly, and nothing that looks like a button, a panel with a function, a face or text.
- The same scene goes on: what touches the edge of the middle (pipes, cables, plates, the red stripe behind XTREME,
  rust, light) continues at the same height, thickness, colour, sharpness and scale. No visible seam, no mirrored or
  repeated copy of the middle, no frame around it.
- Calmer and somewhat darker towards the outside, so the middle stays the centre of attention.

## Steps

1. For every screen make a reference with the middle and empty sides, and draw the sides with the built-in image tool.
   Its results do not match the middle exactly: use only the sides, align them to the edge of the middle (position,
   scale, brightness, colour) and blend. Draw a side again if things do not line up at the joint.
2. Save each used drawing as `<screen>.png` (or `<screen>-left.png` and `<screen>-right.png`) and its prompt beside it
   as `.txt`. Keep rejected drawings: rename them to `<name>-v1.png`, never overwrite or delete one.
3. `menu_wide.py` has a function `widen(name, middle)`: from the 1920 x 2560 x 3 float array to the finished
   1920 x 5120 x 3 float array (0 to 255), built from the saved drawings. Run directly it writes the previews.
4. Previews, `<screen>.jpg`, 1600 pixels wide: the whole width, and below it the part seen on 21:9 (4480 pixels) and
   16:9 (3416 pixels), taken from the middle. Also `joints.jpg` with both joints of every screen at full size, 700
   pixels wide and the full height scaled as needed. View all of them and fix what is wrong.

Python with numpy: `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13`. Blender is not needed.

## Done

End with a report of at most 12 lines: which screens are finished, what is still weak. If something cannot be solved,
say so plainly. The last line is exactly `RESULT: OK` or `RESULT: FAILED`.
