# Task: design sheets for a new interface, laid out like a classic 1990s strategy game

The player wants the interface of KKnD Xtreme (1997) redone in the layout known from the Red Alert generation of
strategy games, now that the picture is wide. Only design pictures are wanted now; the player picks one of three before
anything is built. Work alone until finished; nobody answers questions.

Your current directory `art/design/interface/` is the only place you may write to. Look first at the references in it:
`ref-level.jpg` (a level as it is now, with a narrow strip of small buttons at the right edge), `ref-main-menu.jpg`
(the main menu, already widened) and `ref-ingame-menu.jpg` (the pause menu, original and HD). The look of the last two, rusty
riveted steel with pipes, gears and red plates, is approved and stays the material of all three designs. The world is a
wasteland after a nuclear war; it has nothing to do with any army of the real world.

Take over the principle of the layout only. Everything is drawn anew: no logos, emblems, icons, names, portraits or
pictures of other games, no stars, hammers or flags.

## What the interface has to hold

Level: a sidebar at the right edge, full height, 150 to 180 of 854 pixels wide, the rest is the battlefield:
- minimap at the top, square, with a bezel; without a radar building it is covered by a closed steel shutter
- the amount of oil resources, for example `5000`
- a row of tabs: 建筑 (buildings), 防御 (towers), 步兵 (infantry), 车辆 (vehicles), 空袭 (air strike)
- below it a grid of build icons, 2 or 3 columns, with scroll arrows; each icon is a small picture of the unit with its
  price; states: available, in production with a clock-like dark sweep, ready, not affordable, number queued
- three small buttons at the bottom: options, help, minimap

Main menu, 16:9: logo KKND XTREME, and the buttons 新游戏, 读取存档, 选择任务, 多人游戏, 新增任务, 混战模式, 退出游戏 as a
column in a steel panel at the right edge, the way this generation of games did it; the large left part shows a scene
of the wasteland war, dark enough for the logo.

## The three designs

`a`, `b` and `c`, clearly different from each other in layout and mood, not only in details: for example a heavy
industrial one with minimap and two columns, a slimmer one that leaves more battlefield with three columns of small
icons, and one built from scrap and warning lights with a radar screen. Decide yourself, but each must be buildable from
flat pictures: panels that can be extended downwards for other display heights, plates with states, icons.

For each design, in `<a|b|c>/`:
1. `level.png`: the whole screen in a level at 16:9, battlefield in the style of `ref-level.jpg`, the sidebar complete
   with icons in different states
2. `main_menu.png`: the whole main menu at 16:9, one button highlighted
3. the prompt beside each as `.txt`

Draw with the built-in image tool, at the largest size it offers. Text in these pictures may be drawn by it, but if
Chinese characters come out wrong, put them in afterwards with the font code of `art/prototype/menu.py`
(`labels()`, Python: `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13`). No wrong characters in
the final pictures. Keep rejected drawings: rename them to `<name>-v1.png`, never overwrite or delete one.

Finally `overview.jpg`, at most 1800 pixels wide: the six pictures in two columns (level, main menu) and three rows,
each row marked A, B or C. View it and correct what is wrong.

Do not use git, do not change anything else. End with a report of at most 12 lines: idea, advantage and disadvantage of
each design. The last line is exactly `RESULT: OK` or `RESULT: FAILED`.
