### Reason for this revision: the Evolved soldiers become people of the wasteland

The user rejected the monsters (humps, tumours, horns on the body, claws, goblin faces, five eyes). New designs are approved: `art/design/style-goal/wasteland/<unit>.png`, large view at the left, front and rear
view from above at the right. Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_INFANTRY.md` too: everything about geometry, colour, relief, eyes, cloth, weapons, checks and `wasteland.jpg` holds here as well. Only this differs:

1. Those notes speak of the Survivors. Ignore "no bones, horns, fur": hide, bone and horn as MATERIAL of clothes, tools and ornaments belong to the Evolved, where the drawing shows them. Nothing grows out of a body.
2. The old model has a monster's body. Build a new one with human proportions, about 7 heads tall, normal head, hands and feet. `art/prototype/units/swat.py`, `flamer.py`, `technician.py`, `sapper.py` and `general.py` have approved
   human bodies that bend at all joints: start from the one that fits best, not from the old script; take over only tables, directions, frames, load values, scale and origin from the old script of this unit.
   The whole man keeps the height of the ORIGINAL sprite. A hunched monster was wider: compare the size with `original.png`, not with the old pack.
3. Much bare skin: arms and shins, often the feet. Skin is weathered red-brown to brown with dirt, lighter patches and scars, darker toward hands and feet; never orange, pink, yellow or green, and not one smooth colour. It must differ from sand:
   darker than sand in the light, with clear shadow sides. Muscles as in the drawing, no balloon arms.
4. Asymmetry at game size: one shoulder higher or thicker, one arm stronger, the eye on the sagged side closed and in shadow. No growths.
5. Blue cloth: same targets as for the Survivors (about rgb 45 72 138), clear on shoulders, back and thighs. The two sides are told apart by bare arms and shins, tattered long cloth, hide and bone, not by the blue.
6. NO sign on the cloth of the model, although the drawing shows a half sun: at game size it was read as a crescent or as a rising sun, both signs of real states and religions. Plain worn cloth with folds, stains and patches instead.
7. Torn cloth hangs in 4 to 6 long pieces of different length, moves with the legs and does not form a fringe of equal teeth.

### What the first three taught

The first passes of berserker, shotgunner and crazy_harry had the right bones and movement, and the right blue (level of `general` and `sapper`), but:

- Skin was pinkish and orange. Aim at dirty brown, about rgb 150 105 78 in the light and 80 52 38 in the shade, with a few darker stains; shins and forearms darker than the upper arms.
- The cloth ended in a straight hem, close to the body, so that the men looked like dressed columns. The hem flares, 4 to 6 pieces of clearly different length with dark brown ends reach 10 to 25 pixels below the shortest place, and the grey-brown patches of the drawing (8 to 14 pixels) are seen.
- Dark shorts under blue cloth must be seen as DARK GREY, or legs and garment run into one blue mass.
- Both hands exist and are closed round what they hold in every direction; no arm ends without a hand.
- Scarf: folds and an uneven edge, not a smooth white ring round the neck.
- Heads must not turn into another kind of headgear: long hair with a band looked like an Arab headcloth, a band round a bald head like a hat brim, chips on a yellow helmet like curly hair. Compare the head with the drawing at 4 times enlargement from the front, the side and behind.
