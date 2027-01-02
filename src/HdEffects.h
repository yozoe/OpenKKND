#pragma once

// Smoke and similar effects that the original does not have. They only change the picture. Call once in every frame, after
// the units and before the trees, the fog of war and the sidebar are drawn.
void hd_draw_effects();

struct EntityTurret;
struct Sprite;

// A vehicle or building has burst: a shower of fine sparks where the sprite is. Then once in every tick of a glowing
// fragment that flies: the tail behind it.
void hd_burst_sparks(const Sprite *sprite);
void hd_trail_spark(const Sprite *sprite);

// A flamethrower has sent out a flame, call when it has its speed. Together the flames of a shooter are shown as one jet.
void hd_start_flame(Sprite *sprite);

// The explosion of a vehicle or a tower is over: smoke goes on rising.
void hd_burst_smoke(const Sprite *sprite);

// A gun has fired: throws out empty cartridges, if it is one that does.
void hd_eject_casings(const EntityTurret *turret);
