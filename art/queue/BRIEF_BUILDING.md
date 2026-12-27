## Your unit is a building

The brief above applies, with these differences. `drillrig` and `mute_drillrig` (`art/prototype/units/`, `art/design/`) are finished
buildings: read their scripts first and use them as the example instead of a vehicle.

**Frames.** A building has no 16 directions, but several kinds of pictures. Find all of them: every sprite of the MOBD entry must be
in the pack. List them in the script by table and frame, and look at each one enlarged before you model anything:

- the finished building on a patch of dirt, and the damaged one (cracks, soot, holes; same model, same position);
- construction stages, which show parts of the same model; the outpost and the clanhall unfold from their vehicle;
- the preview while the player chooses a place: every second pixel is empty in the original. In HD it is the finished building,
  greyish where the original is, without dirt, evenly half transparent (alpha about 50 %), not a pattern of dots;
- small animated parts drawn over the building (flag, radar dish, fan, fire, an animal in its yard). They are placed by
  the game over the building: render them with the same camera and origin, only that part, so that no jump or double part is visible.
  If the original's part contains a rectangle of background, take exactly that background from your finished building;
- towers: a base and a head that turns. The head has 16 directions, partly stored as fewer pictures plus mirrored ones, and frames
  while firing, with the muzzle flash where the original has one. The head has to sit on the base in ALL directions: see step 5;
- wrecks, remains and fires that are in this MOBD belong to it too.

**Reference.** `original.png` shows every distinct sprite at 6x with its table and frame number.

**Drawings.** `gameview.png`: the finished building from the game's direction, exactly the original's layout (which part is where, how
high, where the ramp leads). `sheet.png`: front, side, rear and top at one scale. For a tower draw the head separately. The small
drawing of this building in `art/design/sidebar/pack0.png` or `pack1.png`, if there is one, is already used as its icon in the game:
keep to its design where the original allows. Drawings of damage or construction are not needed, they come from the model.

**Model.** Same outline, ground contact and origin as the original, within one original pixel: units walk around it and drive up its ramp.
A building is large on the screen, so it needs real detail at 4x: panels, bolts, beams, planks, bricks, cables, vents, bone and hide
with relief, dirt at the base. Not large smooth areas of one colour. Red markings on ramps stay red and stay where they are.
Survivors: concrete and worn painted steel of an army that lives in the ruins. Evolved: bones, hides, clay, planks, scrap and rope.
Neutral buildings (`tech_bunker`, `hut`) have no team colour if the original has none.

**Ground.** The patch of dirt around the building fades out softly to nothing, in the colour of the original's, irregular, no hard edge, so
that it fits orange sand, red soil and green grass.

**Check.** `check.jpg` shows ALL distinct sprites, original beside HD, and besides them the finished building with its animated parts laid
over it by their origins, once in blue and once recoloured to red as the engine does it. For a tower: the head on the base in all 16
directions. Compare the bounding box of every sprite with the original's and print those that differ by more than 2 original
pixels (shadows and dirt excluded); explain or fix them.

Shadows: to the lower right as in the finished buildings, short, so that they do not cover units standing beside the building.

## Under construction

The construction stages show that people are working on the building. `art/design/construction/sequence.png` is the approved design; take the
materials from `survivors.png` and `evolved.png` there. Model it as separate objects and render them together with the stage, so that they are
part of the stage's picture. The finished building, the damaged one, the preview and all animated parts stay without them.

- First stage: nothing added. Middle stages: scaffolds around the parts that are being built, and one crane or hoist if there is room for it.
  Last stage before the finished building: one small scaffold left. With only two stages, use the last two of these. If the building unfolds
  from a vehicle, only the stages after the unfolding count.
- Survivors: tubes of yellow painted STEEL with grey clamps and steel platforms, not bamboo or wood; a small yellow crane arm with a hook;
  one or two short poles with an amber warning lamp. Evolved: crooked trunks and bones tied with rope, a rope hoist with a stone, one or two
  poles with an iron fire basket, WITHOUT flames. Keep the poles about 1.2 times as high as a soldier (a soldier is about 25 original pixels high).
- No loose material on the ground, and nothing more than 6 original pixels outside the outline of the finished building: units walk there.
  Tubes at least 1 original pixel thick, or they flicker. The building must stay recognisable: cover at most a third of it.
- Towers (`guard_tower`, `cannon_tower`, `missile_battery`, `machinegun_nest`, `grapeshot_tower`, `rotary_cannon`), and neutral buildings: no scaffold, no
  poles, only the file described next. Neutral buildings are never built: skip this section completely.

The game adds the moving parts: flames, blinking lamps, welding, sparks and dust. It has to know where. Write `bin/HD/<unit>.fx`, a text file with
one line for each place, `<kind> <x> <y> <stage>`: kind `lamp` (middle of the amber glass), `fire` (top of the basket) or `weld` (a joint being welded,
or for the Evolved a stone being hammered: two to four for each stage from the second on, on visible parts of the building at different heights);
x and y in ORIGINAL pixels from the point where the game places the sprite (the origin used in the pack: x to the right, y down; up is
negative); stage counted from 0 in the order in which the construction pictures appear. Compute the places by projecting points of the
model, never by hand. You may write this file in addition to those listed above. Draw small coloured crosses at these places in the
construction stages of `check.jpg`.

If vehicles stop at the building (ramp, pad), compare the direction and the end of that part with the original, enlarged: a vehicle stands on it in a
fixed direction, tankers at 45 degrees down left.
