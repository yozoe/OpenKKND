# This run is a revision

The unit is finished and works in the game. Its script is `art/prototype/units/<unit>.py`. Improve the points below and
keep everything else: tables, directions, poses, size, position on the ground, silhouette. The earlier pack and picture
are kept, so overwrite `bin/HD/<unit>.hds` and `check.jpg`. A new drawing is allowed where the note for the unit asks
for one; rename the old drawing to `-v1` first.

## Goals

1. **Metal is too bright and clean.** The world is a dusty wasteland. Unpainted metal has to be mid grey to dark
   gunmetal instead of nearly white; highlights only on edges. The approved pickup (`art/design/pickup/`,
   `bin/HD/pickup.hds`) is the standard for brightness, paint and wear.
2. **Wear**, for vehicles: paint chipped to dark steel along edges, some rust at joints and bolts, dust on the lower
   parts and tracks, oil stains near engines and tanks, in shapes large enough to survive at game size (4 to 12 HD
   pixels). It belongs to the surface: the same marks in every direction and frame, no flicker. Not over the whole
   vehicle; the team colour stays dominant and clean enough to be recognised at once.
3. **Shadows**, for infantry: call `short_shadows()` from `common.py` right after `reset()`, in every render.
4. **Recognition**: keep the original's distribution of light, dark and coloured parts. Compare at game size.

Measure with `/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 <repo>/art/queue/tone.py <unit>`.
Targets for vehicles: "white" at most 3 %, ratio 0.90 to 1.15 (bomber up to 1.2). Infantry: "white" at most 6 %, ratio
0.85 to 1.15; yellow or red parts of the original, such as helmets, stay as vivid as they are. Reach them by changing
materials and colours, not by darkening the whole picture in `load()`; blue must not turn dull or black.
The numbers are a help, the picture decides: view old and new `check.jpg` side by side before finishing.

## Notes per unit

- swat: nearly all blue. The original is a dark navy, almost black figure with lighter blue only on sleeves and knees:
  give it a black helmet with visor, a black armour vest, black gloves, boots and holster, dark navy trousers and blue
  sleeves, shoulders and knee pads. A new turnaround drawing is welcome.
- saboteur: nearly all blue. The original has a large light grey vest, bare arms in skin colour and light blue
  trousers: show them clearly, with a small blue cap. A new turnaround drawing is welcome.
- flamer: tanks and flame thrower mid grey steel instead of white; dark blue trousers.
- rpg_launcher: the launcher grey green or steel grey instead of white, still the most visible part.
- technician, general, sapper, sniper: shadows, and metal parts where they are too bright. Leave the rest.
- atv: large plain blue surfaces; add panel lines, hatches and wear, dark hull parts like the original.
- atv_flamethrower: tank dull steel, darker lower hull.
- autocannon_tank: barrel and radar dish gunmetal instead of white.
- anaconda_tank: barrel gunmetal; wear on tracks and hull.
- barrage_craft: the hull is nearly white, the original is dark grey; launch tubes dark.
- oil_tanker: tank dull steel with oil stains.
- mobile_derrick: dish and platform grey instead of white, dirt at the bottom.
- drillrig: tower weathered grey and brown like the original instead of white concrete; ramp dark grey with red marks.
- mobile_outpost: hull mid grey, tracks brown and dusty instead of bright orange, centre cap grey instead of white.
- bomber: wings with panel lines and dark leading edges, less white; canopy darker.

In the report, give the line of `tone.py` before and after.
