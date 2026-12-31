Read `art/queue/WASTELAND.md` and `art/queue/WASTELAND_VEHICLES.md` first; they are the reason for this revision and win over the general notes. Approved drawing: `art/design/style-goal/wasteland/dirtbike.png`.

dirt bike with rider, really a chopper: short and compact, a very FAT big dark rear wheel under a wide dark mudguard with one rusty orange stripe along the side, a small, narrow front wheel close in front of the engine, two thirds of the rear one, handlebar at the height of the chest, dark frame, blue engine and small blue tank, side stand or foot pegs sticking out.
Rider: sits deep and upright, leaning slightly forward, BOTH arms bare, tanned skin, wide apart; sleeveless worn blue vest, blue headscarf, dark trousers and boots.

Wear and cargo: rear mudguard beaten out of two different sheets with rivets and a torn edge, orange stripe half worn off; tank dented and patched, fork wrapped with cloth and wire, headlamp behind mesh, exhaust with clamp; rider like the approved rifleman (`art/design/style-goal/wasteland/rifleman.png`): torn, patched vest, dirty bandage on one forearm, one knee pad cut from a tyre, canvas pouches; a small blanket roll and a canteen tied beside the seat.

Total size of bike and rider as in `original.png`. Three pictures per direction as in `export_vehicles.py`: `ride` (table 1024: both hands on the bar, rifle on the back), `aim` (tables 960/0 and 896: rifle in both hands pointing forward over the bar, none on the back) and `fire` (960/1: the same with flash and kick).
The rider is the new rifleman: head, headscarf, skin and wear like `art/prototype/units/rifleman_unit.py`. Bright, clearly blue vest and headscarf, because the bike shows little blue; arms bare and brown.
The present sprites come from `art/prototype/export_vehicles.py` and `vehicles.py`; do NOT change them. Write the new one as `art/prototype/units/dirtbike.py` with steps `preview`, `render`, `pack`, `check`; tables, cell and anchor as there; the origin is above the ground.

### Second pass

Outline, proportions and parts of the first pass agree with the original: keep them and the colour of the blue (it equals Anaconda). Keep all drawings as they are. What is missing in ALL ten vehicles is the wear: at game size they look like new plastic toys, while the
approved drawing and `art/design/anaconda_tank/wasteland.jpg` look salvaged. Put your sprites beside Anaconda's at the same size after every change; at least two rounds; a stranger must take both for the same army.

- Big blue surfaces: 3 to 5 plates that differ clearly in shade (one faded grey-blue, one darker, one bare steel or primer), dark seams 2 HD pixels wide, bent or torn edges as geometry.
- Along ALL edges and where people climb, large irregular places worn down to brown-grey steel (5 to 14 HD pixels), rust running down from bolts, oil and dust in corners and on lower parts. No even speckles, no dots in rows, no noise pattern: that looks like camouflage.
- Blue still dominates the parts that are blue in `original.png`, about four fifths of them stay painted.
- Bare steel pale to mid grey with dirt, not brown and not smooth.

For this unit:
- Head and scarf are one blue lump: smaller head, face and neck in skin colour, scarf with a clear edge and two short ends. Blue vest with dark belt, bare brown arms standing out from it, dark trousers.
- Orange stripe thinner and darker (rust orange, half worn), only along the side of the mudguard; the mudguard itself dark, worn steel.
- Front wheel and fork clearly seen; the whole must read as a rider on a motorbike in all 16 directions at game size.
