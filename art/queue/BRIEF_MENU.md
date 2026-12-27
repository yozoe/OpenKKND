# Task: HD art for the menus inside a level

Make HD versions, with Chinese labels, of the menus that open during a level of KKnD Xtreme (1997). Work alone until the
pack is finished; nobody answers questions. Read first: `AGENTS.md`, the sections "Workflow" and "Menus" of
`art/README.md`, `art/prototype/menu.py` with `menu_labels.swift`, `art/prototype/kknd_assets.py`, `src/HdSprites.cpp`
(how sprites are found and drawn), and `src/Application/Scripts/GameMenu.cpp` and `src/Application/Scripts/Mission.cpp`
(which frames the menus use, where they are placed and which states buttons have).
The HD main menu is the style to follow: `art/design/main_menu/final/` with its drawings, prompts and previews.

## You may write only here

- `art/design/ingame_menu/` (your current directory): drawings, prompts, references, previews
- `art/prototype/units/ingame_menu.py`: cutting, labels, packing (import `menu.py` and others, never edit them)
- `art/prototype/out/ingame_menu_*`: intermediate files
- `bin/HD/ingame_menu.hds`: the pack; no other file in `bin/HD`

Other jobs run at the same time. Do not touch their files, do not use git, do not change the engine.

## What to replace

1. Everything in `MOBD_INGAME_MENU_CONTROLS` (0x1E) of `SPRITES.LVL`: the pause menu panel with all its buttons, the
   options (volume sliders, speed and so on), save and load dialogs, mission briefing background, confirmation
   questions, help, and all states of the buttons.
2. Everything in `MOBD_MISSION_OUTCOME_MODAL` (0x0F): the panel and texts shown when a mission is won or lost.

Not the sidebar, the cursors, the letters of the fonts, or the texts the game writes letter by letter.
`bin/HD/menu.hds` already holds some of these pictures for the load dialog of the main menu. Find out which, and how it
handles them (`dialog` in `menu.py`). A picture must not end up in both packs with a different look; pictures that
appear in the main menu as well have to look right there too. Name such cases in the report.

## Steps

1. List every frame: table, size, offset, what it shows, state, where it is used. Save `original.png` with all of them
   enlarged and each complete screen put together as the game draws it (positions from the code).
2. Draw with the built-in image tool: panels and plates WITHOUT text, as rusty riveted steel with pipes and gears like
   the main menu, the same slanted outline as the original so that nothing moves. Red plates for buttons, orange glowing
   ones for the highlighted state, darker for pressed. Save every prompt beside its drawing. Keep rejected drawings:
   rename them to `<name>-v1.png`, never overwrite or delete one.
3. Labels: never drawn by the image tool, always with the font code of `menu.py`. Same letter style and colours as the
   main menu. Translate naturally and consistently with `menu.py`, for example: Options 选项, Load Game 读取存档,
   Save Game 保存游戏, Mission Briefing 任务简报, Return to Game 返回游戏, Restart Mission 重新开始,
   Quit to Main Menu 返回主菜单, Yes 是, No 否, Mission Accomplished 任务完成, Mission Failed 任务失败.
4. Pack at scale 4 with the pack writer of `menu.py`. Keep size and position of every plate: the area that reacts to the
   mouse comes from the original and is not changed. Labels must be readable at game size.
5. Check with `check.jpg`, made from the finished pack: every screen put together, original next to HD, with one button
   highlighted, at most 1600 pixels wide, more files if needed. The text the game writes itself (save names, briefing)
   needs a calm dark area behind it. View it and fix what is wrong: seams, shifted plates, cut off or misspelt text,
   leftovers of English, states that look the same.

Python with numpy: `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13`. Blender is not needed.

## Done

Every frame of both groups is in the pack or named in the report with the reason. End with a report of at most 15
lines: screens and frames done, frames left out, pictures shared with the main menu, what is still weak. If something
cannot be solved, say so plainly. The last line is exactly `RESULT: OK` or `RESULT: FAILED`.

