# Task: second round of the HD sidebar

Read `BRIEF.md` in this directory (`art/design/sidebar/`, the only place you may write to); everything in it still holds except
the changes below, which the player asked for after seeing `overview.jpg`. Change both versions `a` and `b`, keep their look and
reuse the finished slots.

1. The information slot (`?`) is gone.
2. The options slot shows a gear wheel instead of the letter `O`: one bold steel gear, recognisable at 32 units, bright and pressed.
3. The slot of the resources (oil drop) is gone. The amount of oil is always visible instead: a dark box with a thin steel frame,
   directly left of the strip at the top edge of the screen, about 80 x 20 units, a small oil drop at its left and the number
   right-aligned; room for 6 digits. The minimap stays where it is, below it, without touching it.
4. The strip now begins at the top edge with: minimap, options (gear), infantry, vehicles, buildings, towers, air strike; then empty
   slots down to the bottom, still 15 slots of 32 x 32 units. A production column opens beside its own slot, so the infantry
   column now begins at the third slot.

Deliver again per version: `level_menu.png`, `level_map.png`, `slots.png` (without `?` and `O`, with the gear bright and pressed
and the oil box with a number), the prompts as `.txt`, and `overview.jpg` for both. First rename the present files to
`<name>-round1.png`, `.txt`, `.jpg`; never overwrite or delete a drawing. Compose the level pictures from the slots, as before, and
measure: 15 square slots, strip 32/854 of the width.

View the overview and correct what is wrong. No git. Report in at most 8 lines, last line exactly `RESULT: OK` or `RESULT: FAILED`.
