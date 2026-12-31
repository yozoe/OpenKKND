Approved drawing: `art/design/style-goal/wasteland/mute_mobile_derrick.png`. Read `WASTELAND_EVOLVED_UNITS.md` first.

Unarmed. Tables 704 (idle, 16 x 1), 832 (driving, 16 x 2). It is the folded state of `mute_drillrig`: write tower, kettle, ramp and trunks as functions that `units/mute_drillrig.py` can import.

- Flat wedge-shaped GREY steel platform with a worn blue rim on EIGHT small wheels, four on each side.
- Slim tower of thick brown trunks close together, with big bone joints and rope; on it a high barrel-shaped BLUE kettle with a dome of bare silver steel, wider than the tower.
- At ONE end, the same as in the original, the ramp folded up: two pale steel planks side by side with a square gap at the top and a faded red arrow, held by blue hoses, its top at the bottom of the kettle.
- Two thick trunks folded up at the sides. Wood split and grey-brown, darker than sand; steel mid grey with dirt, not white.

### Second pass

Shape and proportions are right: keep them. Change only materials, see "What the first four taught":
1. Platform nearly white: worn mid grey steel, darker in the middle with oil stains, no regular spots.
2. Trunks darker, clearly different from sand, their sawn ends not bright. Dome of the kettle dull silver with grime at its edge.
3. Kettle and rim: rust streaks and rubbed edges, large. Ramp planks may stay pale, but dirty; the arrow faded, worn through in places.
Keep the functions importable, `units/mute_drillrig.py` uses them.
