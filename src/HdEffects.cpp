#include "src/HdEffects.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <map>
#include <string>
#include <vector>

#include "src/kknd.h"
#include "src/HdSprites.h"
#include "src/Map.h"
#include "src/Render.h"
#include "src/_unsorted_data.h"
#include "src/_unsorted_functions.h"
#include "src/Engine/Entity.h"
#include "src/Engine/Infrastructure/EntityRepository.h"

// How the engine of a vehicle smokes. Distances in original pixels.
struct Exhaust {
    int unit_id;
    float back, up, side;    // where it leaves the vehicle, seen from its middle
    float size;              // radius of a puff at the end of its life
    float per_second;
    int shade;               // brightness of the smoke
    float strength;
};
static const Exhaust exhausts[] = {
    { UNIT_STATS_SURV_DIRT_BIKE, 8, 3, 0, 5, 9, 176, .40f },
    { UNIT_STATS_SURV_4x4_PICKUP, 14, 4, 3, 7, 9, 150, .42f },
    { UNIT_STATS_SURV_ATV, 15, 5, 3, 7, 9, 130, .45f },
    { UNIT_STATS_SURV_ATV_FLAMETHROWER, 15, 5, 3, 7, 9, 130, .45f },
    { UNIT_STATS_SURV_ANACONDA_TANK, 18, 8, 4, 10, 10, 84, .55f },
    { UNIT_STATS_SURV_BARRAGE_CRAFT, 18, 8, 4, 10, 10, 84, .55f },
    { UNIT_STATS_SURV_AUTOCANNON_TANK, 18, 8, 4, 10, 10, 84, .55f },
    { UNIT_STATS_SURV_MOBILE_OUTPOST, 20, 10, 4, 11, 10, 84, .55f },
    { UNIT_STATS_SURV_MOBILE_DERRICK, 18, 9, 4, 9, 9, 100, .50f },
    { UNIT_STATS_SURV_TANKER, 18, 9, 4, 9, 9, 100, .50f },
    { UNIT_STATS_TANKER_CONVOY, 18, 9, 4, 9, 9, 100, .50f },
    // home-made engines of the Evolved: darker
    { UNIT_STATS_MUTE_BIKE_AND_SIDECAR, 9, 3, 0, 7, 10, 72, .50f },
    { UNIT_STATS_MONSTER_TRUCK, 16, 9, 4, 10, 11, 48, .60f },
    { UNIT_STATS_MUTE_MOBILE_DERRICK, 18, 9, 4, 10, 10, 60, .55f },
    { UNIT_STATS_MUTE_TANKER, -17, 7, -9, 8, 10, 60, .50f },    // pipe beside the windscreen
};

struct Puff {
    float x, y, vx, vy;    // in original pixels on the map
    float age, life, size, strength;
    unsigned int rgb;
    int shape;
};
struct Glow {              // sparks, flames and flashes: light that is added to the picture
    float x, y, vx, vy, gravity;
    float age, life, size, strength;
    unsigned int rgb;
};
struct Engine_ {
    int x, y;
    float dx, dy;          // direction of travel
    float still, due;
    int frame;
};
static std::vector<Puff> puffs;
static std::map<int, Engine_> engines;    // by entity id
static std::vector<Glow> glows;
static const size_t MAX_PUFFS = 260, MAX_GLOWS = 800;

// not the random numbers of the game: effects must not change what happens in it
static float random01() {
    static uint32_t state = 0x2545F491;
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return (state >> 8) / 16777216.f;
}

static const Exhaust *find_exhaust(int unit_id) {
    for (auto &e : exhausts) {
        if (e.unit_id == unit_id) return &e;
    }
    return nullptr;
}

static void smoke(const Entity *entity, const Exhaust &e, float seconds, int frame) {
    const Sprite *sprite = entity->sprite;
    auto found = engines.find(entity->entity_id);
    if (found == engines.end()) {
        engines[entity->entity_id] = { sprite->x, sprite->y, 0, 0, 1, 0, frame };
        return;
    }
    Engine_ &engine = found->second;
    float dx = (sprite->x - engine.x) / 256.f, dy = (sprite->y - engine.y) / 256.f;
    float length = std::sqrt(dx * dx + dy * dy);
    engine.x = sprite->x;
    engine.y = sprite->y;
    engine.frame = frame;
    if (length > 40) return;    // put somewhere else
    if (length < .02f) {
        engine.still += seconds;
        if (engine.still > .15f) return;    // the game moves units in fewer steps than frames are drawn
    } else {
        if (engine.still > .5f) engine.due = -1;    // a little more when it starts
        engine.still = 0;
        engine.dx = engine.dx * .8f + dx / length * .2f;
        engine.dy = engine.dy * .8f + dy / length * .2f;
    }
    engine.due -= seconds * e.per_second;
    while (engine.due <= 0 && puffs.size() < MAX_PUFFS) {
        engine.due += 1;
        float l = std::max(.01f, std::sqrt(engine.dx * engine.dx + engine.dy * engine.dy));
        float fx = engine.dx / l, fy = engine.dy / l;
        Puff p;
        p.x = sprite->x / 256.f - fx * e.back - fy * e.side + random01() * 2 - 1;
        p.y = sprite->y / 256.f - fy * e.back * .8f + fx * e.side * .8f - e.up + random01() * 2 - 1;
        p.vx = -fx * 7 + 4 + random01() * 4 - 2;
        p.vy = -fy * 5 - 8 - random01() * 5;
        p.age = 0;
        p.life = .7f + random01() * .4f;
        p.size = e.size * .9f * (.8f + random01() * .4f);
        p.strength = e.strength * (.8f + random01() * .4f);
        // a neutral grey looks blue on the orange ground
        int shade = e.shade + (int)(random01() * 20) - 10;
        p.rgb = shade << 16 | shade * 92 / 100 << 8 | shade * 82 / 100;
        p.shape = (int)(random01() * 1000);
        puffs.push_back(p);
    }
}

// The flames of a flamethrower. In the game they are single sprites, each of which does damage; the picture is one jet
// from the nozzle to the flame that has come farthest.
struct Jet {
    float x, y;               // the nozzle, in original pixels on the map
    float length, from;       // as drawn; from: what has left the nozzle already, in pixels
    float angle, strength;
    int since;                // steps of the game since the last flame has left, not seconds: a slow computer must not tear the jet
    float smoke, clock;       // seconds until the next puff, and of burning
};
static void add_puff(float x, float y, float vx, float vy, float life, float size, unsigned int rgb, float strength);
static void add_glow(float x, float y, float vx, float vy, float gravity, float life, float size, unsigned int rgb, float strength);
static bool is_jet_ready = false;    // asked while drawing: files cannot be read inside the script of a flame
static std::map<int, Jet> jets;    // by the entity id of the shooter

void hd_start_flame(Sprite *sprite) {
    if (!sprite || !is_jet_ready || !hd_is_enabled()) return;
    if (sprite->drawjob) sprite->drawjob->flags |= 0x40000000u;      // not drawn
    float angle = std::atan2((float)sprite->y_speed, (float)sprite->x_speed);
    auto found = jets.find(sprite->field_84);
    if (found == jets.end()) found = jets.insert({ sprite->field_84, { 0, 0, 0, 0, angle, 1, 0, 0, random01() } }).first;
    Jet &jet = found->second;
    jet.x = sprite->x / 256.f;
    jet.y = sprite->y / 256.f;
    jet.since = 0;
    if (std::fabs(std::remainder(angle - jet.angle, 6.2831853f)) > .5f || jet.from > 6) {     // another target
        jet.length = jet.from = 0;
        jet.angle = angle;
    }
}

static void move_jets(float seconds) {
    if (!sprite_list) jets.clear();    // between two levels pictures are still drawn
    if (jets.empty()) return;
    struct Flames { float nearest, farthest, x, y; };
    std::map<int, Flames> flames;
    for (Sprite *s = sprite_list_sentinel.next; s && s != &sprite_list_sentinel; s = s->next) {
        if (s->mobd_id != MOBD_EXPLOSIONS || !s->drawjob || !(s->drawjob->flags & 0x40000000u)) continue;    // see hd_start_flame()
        auto jet = jets.find(s->field_84);
        if (jet == jets.end()) continue;
        float dx = s->x / 256.f - jet->second.x, dy = s->y / 256.f - jet->second.y, far = std::sqrt(dx * dx + dy * dy);
        auto found = flames.find(s->field_84);
        if (found == flames.end()) {
            flames[s->field_84] = { far, far, dx, dy };
            continue;
        }
        Flames &f = found->second;
        f.nearest = std::min(f.nearest, far);
        if (far > f.farthest) {
            f.farthest = far;
            f.x = dx;
            f.y = dy;
        }
    }
    for (auto i = jets.begin(); i != jets.end();) {
        Jet &jet = i->second;
        ++jet.since;          // there is a picture after every step
        jet.clock += seconds;
        auto found = flames.find(i->first);
        if (found != flames.end()) {
            const Flames &f = found->second;
            jet.strength = 1;
            // the fire billows round what it hits; flames that hit end, and the next ones are a little behind
            float length = f.farthest + 12;
            jet.length += (length - jet.length) * std::min(1.f, seconds * (length > jet.length ? 30 : 7));
            if (f.farthest > 8) jet.angle += std::remainder(std::atan2(f.y, f.x) - jet.angle, 6.2831853f) * std::min(1.f, seconds * 12);
            jet.from = jet.since > 10 ? std::max(jet.from, f.nearest) : 0;
            jet.smoke -= seconds;
            if (jet.smoke <= 0 && jet.length > 30) {
                jet.smoke = .07f;
                float at = jet.length * (.72f + random01() * .3f), shade = 34 + random01() * 26;
                add_puff(jet.x + std::cos(jet.angle) * at + random01() * 8 - 4, jet.y + std::sin(jet.angle) * at - 5 - random01() * 5,
                    std::cos(jet.angle) * 10, -14 - random01() * 12, .6f + random01() * .6f, 8 + random01() * 6,
                    (int)shade << 16 | (int)(shade * .9f) << 8 | (int)(shade * .82f), .42f);
            }
        } else {
            jet.strength -= seconds * 5;
            jet.from += seconds * 60;
        }
        if (jet.strength <= 0) i = jets.erase(i);
        else ++i;
    }
}

static void draw_jets(float left, float top) {
    static const float LENGTH = 100;     // at which the picture has its own proportions
    for (auto &i : jets) {
        const Jet &jet = i.second;
        if (jet.length < 4 || jet.from >= jet.length) continue;
        float x = jet.x - left, y = jet.y - top, width = 37 * std::min(1.15f, std::sqrt(jet.length / LENGTH));
        if (x < -200 || y < -200 || x > render_width + 200 || y > render_height + 200) continue;
        float middle = (jet.from + jet.length) / 2, c = std::cos(jet.angle), s = std::sin(jet.angle);
        hd_draw_glow(x + c * middle, y + s * middle, (jet.length - jet.from) * .5f + 24, 0xFF7820, .2f * jet.strength);      // light on the ground
        hd_draw_jet(x, y, jet.length, width, jet.angle, (int)(jet.clock * 26) % HD_JET_FRAMES, jet.from / jet.length, jet.strength);
    }
}

void hd_burst_smoke(const Sprite *sprite) {
    if (!sprite || !hd_is_enabled()) return;
    for (int i = 0; i < 18; ++i) {
        float t = i / 17.f, shade = 56 + random01() * 22;       // along the cloud of the last picture: low at the left, rising to the right
        float up = t < .35f ? 12 - t * 20 : 5 + (t - .35f) * 58;
        add_puff(sprite->x / 256.f - 32 + t * 80 + random01() * 12 - 6, sprite->y / 256.f - up + random01() * 12 - 6, 3 + t * 5, -5 - t * 8 - random01() * 4,
            .8f + random01() * 1.3f, 19 + random01() * 11, (int)shade << 16 | (int)(shade * .92f) << 8 | (int)(shade * .85f), .3f);
        puffs.back().age = puffs.back().life * .12f;            // there at once
    }
    for (int i = 0; i < 5; ++i) add_glow(sprite->x / 256.f + random01() * 30 - 15, sprite->y / 256.f + random01() * 12 - 4, 0, 0, 0, .5f + random01(), 2 + random01() * 3, 0xFF6A1C, .6f);
}

struct Blast {
    int table, count;         // explosion in MOBD_EXPLOSIONS and its number of pictures
    float x, y, scale;        // in original pixels on the map
    bool mirrored;
    int step;                 // of the game, below 0: still to come
};
static std::vector<Blast> blasts;
static const int BLAST_STEPS = 6;     // for each picture

void hd_blow_up(const Entity *entity) {
    if (!entity || !entity->sprite || !hd_is_enabled() || blasts.size() > 200) return;
    const Sprite *sprite = entity->sprite;
    const DataMobdItem_stru0 *item = sprite->_54_inside_mobd_ptr4;
    if (!item || !item->sprt || !item->sprt->data) return;
    float left = sprite->x / 256.f - item->x_offset, top = sprite->y / 256.f - item->y_offset;
    float width = item->sprt->data->width, height = item->sprt->data->height;
    int small = width * height > 1800 ? 5 : 3;
    for (int i = 0; i < small; ++i) {
        blasts.push_back({ 220, 12, left + width * (.2f + .6f * (i + random01()) / small), top + height * (.25f + .5f * random01()), .7f + random01() * .5f,
            random01() < .5f, -3 - i * 24 / small - (int)(random01() * 4) });
    }
    // the fire is 128 wide and 115 high and stands 26 below the point of its sprite; it is high and dense when the wreck goes, 60 steps from now.
    // Mirrored it leans to the left, the explosion of the game to the right: together they hide all of it
    float scale = std::min(.95f, std::max(.42f, std::max(width * 1.3f / 128, height * 1.35f / 115)));
    blasts.push_back({ 0, 16, left + width / 2, top + height * .83f - 26 * scale, scale, true, -12 });
}

static void draw_blasts(float left, float top) {
    if (!sprite_list) blasts.clear();    // between two levels pictures are still drawn
    for (auto &b : blasts) {
        if (b.step < 0) continue;
        float x = b.x - left, y = b.y - top;
        if (x < -200 || y < -200 || x > render_width + 200 || y > render_height + 200) continue;
        DataMobdItem_stru0 **pictures = &currently_running_lvl_mobd[MOBD_EXPLOSIONS].items->_[b.table / 4 + 1];    // after the speed
        float age = b.step / (float)(b.count * BLAST_STEPS);
        if (b.table == 0) hd_draw_glow(x, y, 75 * b.scale, 0xFF7820, .18f * b.scale * std::max(0.f, 1 - age * 2));      // light on what is around it
        hd_draw_picture(pictures[std::min(b.step / BLAST_STEPS, b.count - 1)], x, y, b.scale, b.mirrored, 1);
    }
}

// Construction: dust, welding (Survivors) or hammering (Evolved), lamps and fires.
struct Building {
    int unit_id;
    const char *name;
    bool evolved;
};
static const Building buildings[] = {
    { UNIT_STATS_SURV_DRILL_RIG, "drillrig", false }, { UNIT_STATS_MUTE_DRILL_RIG, "mute_drillrig", true },
    { UNIT_STATS_SURV_POWER_STATION, "power_station", false }, { UNIT_STATS_MUTE_POWER_STATION, "mute_power_station", true },
    { UNIT_STATS_SURV_DETENTION_CENTER, "detention_center", false }, { UNIT_STATS_MUTE_HOLDING_PENS, "holding_pen", true },
    { UNIT_STATS_SURV_GUARD_TOWER, "guard_tower", false }, { UNIT_STATS_MUTE_MACHINEGUN_NEST, "machinegun_nest", true },
    { UNIT_STATS_SURV_CANNON_TOWER, "cannon_tower", false }, { UNIT_STATS_MUTE_GRAPESHOT_TOWER, "grapeshot_tower", true },
    { UNIT_STATS_SURV_MISSILE_BATTERY, "missile_battery", false }, { UNIT_STATS_MUTE_ROTARY_CANNON, "rotary_cannon", true },
    { UNIT_STATS_SURV_OUTPOST, "outpost", false }, { UNIT_STATS_MUTE_CLANHALL, "clanhall", true },
    { UNIT_STATS_SURV_MACHINE_SHOP, "machine_shop", false }, { UNIT_STATS_MUTE_BLACKSMITH, "blacksmith", true },
    { UNIT_STATS_MUTE_BEAST_ENCLOSURE, "beast_enclosure", true }, { UNIT_STATS_SURV_REPAIR_BAY, "repair_bay", false },
    { UNIT_STATS_MUTE_MENAGERIE, "menagerie", true }, { UNIT_STATS_SURV_RESEARCH_LAB, "research_lab", false },
    { UNIT_STATS_MUTE_ALCHEMY_HALL, "alchemy_hall", true },
};

static const Building *find_building(int unit_id) {
    for (auto &b : buildings) {
        if (b.unit_id == unit_id) return &b;
    }
    return nullptr;
}

struct Place {             // a line of HD/<building>.fx, in original pixels from the position of the sprite
    char kind;             // l(amp), f(ire), w(eld)
    float x, y;
    int stage;
};
static const std::vector<Place> &places(const char *building) {
    static std::map<std::string, std::vector<Place>> files;
    auto found = files.find(building);
    if (found != files.end()) return found->second;
    auto &result = files[building];
    if (FILE *file = fopen((std::string(game_data_installation_dir) + "/HD/" + building + ".fx").c_str(), "r")) {
        char kind[16];
        Place p;
        while (result.size() < 200 && fscanf(file, "%15s %f %f %d", kind, &p.x, &p.y, &p.stage) == 4) {
            p.kind = kind[0];
            result.push_back(p);
        }
        fclose(file);
    }
    return result;
}

struct Site {
    const void *image;     // changes with every stage
    int stage, frame;
    float time, dust, pause, work, due, fire;
    float x, y;            // where somebody works, from the position of the sprite
};
static std::map<int, Site> sites;

static void add_puff(float x, float y, float vx, float vy, float life, float size, unsigned int rgb, float strength) {
    if (puffs.size() < MAX_PUFFS) puffs.push_back({ x, y, vx, vy, 0, life, size, strength, rgb, (int)(random01() * 1000) });
}

static void add_glow(float x, float y, float vx, float vy, float gravity, float life, float size, unsigned int rgb, float strength) {
    if (glows.size() < MAX_GLOWS) glows.push_back({ x, y, vx, vy, gravity, 0, life, size, strength, rgb });
}

// Whether the original picture shows something there; its rows are runs of empty and painted pixels.
static bool is_painted(const MobdSprtImage *image, int x, int y) {
    const DrawHandlerData_Units *data = image->data;
    if (x < 0 || y < 0 || x >= data->width || y >= data->height) return false;
    if (image->flags & 1) x = data->width - 1 - x;
    const unsigned char *row = data->sprite_data;
    if (data->type != 2) return row[y * data->width + x] != 0;
    while (y--) row += *row;
    const unsigned char *end = row + *row;
    for (++row; row + 1 < end; ) {
        x -= *row++;
        if (x < 0) return false;
        int painted = *row++;
        if (x < painted) return true;
        x -= painted;
        row += painted;
    }
    return false;
}

static void sparks(float x, float y, int count, float up) {
    for (int i = 0; i < count; ++i) {
        unsigned int rgb = random01() < .4f ? 0xFFE09A : 0xFF9A3C;
        add_glow(x, y, random01() * 44 - 22, -random01() * up, 110, .25f + random01() * .4f, 1.3f + random01() * .8f, rgb, 1);
    }
}

void hd_burst_sparks(const Sprite *sprite) {
    if (!sprite || !hd_is_enabled()) return;
    for (int i = 0; i < 8; ++i) {
        float angle = random01() * 6.2832f, speed = 30 + random01() * 70;
        unsigned int rgb = random01() < .4f ? 0xFFE09A : 0xFF8A2C;
        add_glow(sprite->x / 256.f, sprite->y / 256.f - 6, std::cos(angle) * speed, std::sin(angle) * speed * .6f - 45, 130,
            .4f + random01() * .6f, 1.1f + random01() * .8f, rgb, 1);
    }
}

void hd_trail_spark(const Sprite *sprite) {
    if (!sprite || !hd_is_enabled()) return;
    // twice in a tick, so that the tail of a fast one has no gaps
    for (int i = 0; i < 2; ++i) {
        float back = i * .5f;
        float x = (sprite->x - sprite->x_speed * back) / 256.f, y = (sprite->y - sprite->y_speed * back) / 256.f;
        float z = (sprite->z_index - sprite->z_speed * back) / 512.f;
        add_glow(x, y - z, 0, 0, 0, .24f + random01() * .12f, 1.2f, random01() < .5f ? 0xFF7A1E : 0xFF9A3C, .55f);
    }
}

static void construct(const Entity *entity, const Building *building, float seconds, int frame) {
    const Sprite *sprite = entity->sprite;
    const DataMobdItem_stru0 *item = sprite->_54_inside_mobd_ptr4;
    auto found = sites.find(entity->entity_id);
    if (!item || !item->sprt || !item->sprt->data) return;
    float px = sprite->x / 256.f, py = sprite->y / 256.f;
    float width = item->sprt->data->width, height = item->sprt->data->height;
    float middle = px - item->x_offset + width / 2, base = py - item->y_offset + height * .78f;

    if (!entity_402AC0_is_mode_402AB0(const_cast<Entity *>(entity))) {
        if (found == sites.end()) return;
        if (found->second.time > 1) {    // finished: a ring of dust
            for (int i = 0; i < 60; ++i) {
                float a = random01() * 6.2832f, c = std::cos(a), s = std::sin(a);
                float out = .3f + random01() * .16f, speed = .5f + random01() * .8f;
                add_puff(middle + c * width * out, base + s * height * out * .5f, c * 26 * speed, s * 13 * speed - 3,
                    .7f + random01() * 1.1f, 8 + random01() * 14, random01() < .5f ? 0xD2B48A : 0xBE9E76, .3f + random01() * .3f);
            }
        }
        sites.erase(found);
        return;
    }
    if (found == sites.end()) {
        found = sites.insert({ entity->entity_id, Site() }).first;
        found->second.image = item->sprt;
        found->second.pause = .5f;
    }
    Site &site = found->second;
    site.frame = frame;
    site.time += seconds;
    if (site.image != item->sprt) {
        site.image = item->sprt;
        ++site.stage;
        site.work = 0;
        site.dust = -14;    // a new part: a cloud
    }

    for (site.dust -= seconds * (site.stage ? 9 : 20); site.dust <= 0; site.dust += 1) {
        float a = random01() * 6.2832f, c = std::cos(a), s = std::sin(a);
        add_puff(middle + c * width * .45f, base + s * height * .18f, c * 6 + 3, -5 - random01() * 6, 1.2f + random01(),
            10 + random01() * 8, random01() < .5f ? 0xD2B48A : 0xBE9E76, .7f);
    }

    auto &known = places(building->name);
    if (site.stage || site.time > 4) {
        if (site.work > 0) {
            site.work -= seconds;
            site.due -= seconds;
            float x = px + site.x, y = py + site.y;
            if (building->evolved) {
                if (site.due <= 0) {
                    site.due = .5f + random01() * .15f;
                    add_glow(x, y, 0, 0, 0, .16f, 13, 0xFFB050, 1);
                    sparks(x, y, 16, 66);
                }
            } else if (site.due <= 0) {
                site.due = .035f + random01() * .04f;
                float light = .45f + random01() * .55f;
                add_glow(x, y, 0, 0, 0, .07f, 26, 0x3C78FF, light * .8f);
                add_glow(x, y, 0, 0, 0, .07f, 9, 0xE0F0FF, light);
                sparks(x, y, 3, 34);
            }
        } else if ((site.pause -= seconds) <= 0) {
            site.pause = .25f + random01() * .7f;
            site.work = 1 + random01() * 1.6f;
            site.due = 0;
            int number = 0;
            for (auto &p : known) {
                if (p.kind != 'w' || p.stage != site.stage) continue;
                if (random01() * ++number < 1) {
                    site.x = p.x;
                    site.y = p.y;
                }
            }
            for (int i = 0; !number && i < 30; ++i) {
                int x = (int)(width * (.2f + random01() * .6f)), y = (int)(height * (.2f + random01() * .5f));
                site.x = (float)(x - item->x_offset);
                site.y = (float)(y - item->y_offset);
                if (is_painted(item->sprt, x, y)) break;
            }
        }
    }

    bool puff = (site.fire -= seconds) <= 0;
    if (puff) site.fire = .07f;
    int number = 0;
    for (auto &p : known) {
        if (p.stage != site.stage) continue;
        float x = px + p.x, y = py + p.y;
        if (p.kind == 'l' && std::fmod(site.time + .45f * number++, .9f) < .4f) {
            // drawn once: it has to outlive this frame, but not the next one
            add_glow(x, y, 0, 0, 0, seconds * 1.5f, 10, 0xFF9A10, 1.2f);
            add_glow(x, y, 0, 0, 0, seconds * 1.5f, 3, 0xFFD890, 1.8f);
        } else if (p.kind == 'f' && puff) {
            add_glow(x + random01() * 3 - 1.5f, y, random01() * 4, -14 - random01() * 8, 0, .35f, 3.4f, 0xFF7A18, .8f);
            add_glow(x, y - 1, 0, -8, 0, .25f, 2, 0xFFE080, .8f);
            if (random01() < .3f) add_puff(x, y - 5, 4, -14 - random01() * 6, 1.2f + random01() * .6f, 6, 0x38302A, .6f);
        }
    }
}

static double oil_clock = 0;    // stands still while the game does

MobdSprtImage *hd_oil_image(int x, int y, int oil_left, bool has_rig, const MobdSprtImage *original) {
    if (!hd_is_enabled()) return nullptr;
    static const int NORMAL = 50000, LOW = 5000;    // LOW: when the game begins to warn, see entity_mode_4446B0_oiltanker_load_oil()
    static const int FRAMES = 16, FRAMES_PER_SECOND = 8;
    char state = oil_left <= 0 ? 'e' : oil_left <= LOW ? 'l' : oil_left <= NORMAL ? 'n' : 'r';
    // neighbours do not bubble in step
    int frame = state == 'e' ? 0 : ((int)(oil_clock * FRAMES_PER_SECOND) + (x / 32 * 7 + y / 32 * 5)) & (FRAMES - 1);
    char name[16];
    snprintf(name, sizeof(name), "#oil_%c%d%02d", state, has_rig && state != 'e' ? 1 : 0, frame);
    return hd_text_image(name, original);
}

// Sprites are used again after a while: a death counts only as long as its sprite plays the animation it started with.
struct Death {
    int unit, direction;
    DataMobdItem_stru0 **animation;
};
static std::map<const Sprite *, Death> deaths;

void hd_begin_death(const Sprite *sprite, int unit, int direction) {
    // units that look like another one
    if (unit == UNIT_STATS_SURV_EL_PRESIDENTE) unit = UNIT_STATS_SURV_GENERAL;
    if (unit == UNIT_STATS_SURV_SCOUT) unit = UNIT_STATS_SURV_RIFLEMAN;
    if (unit == UNIT_STATS_MUTE_KING_ZOG) unit = UNIT_STATS_MUTE_WARLORD;
    if (hd_is_enabled() && sprite->_inside_mobd_item) deaths[sprite] = { unit, direction, sprite->_inside_mobd_item };
}

MobdSprtImage *hd_death_image(const Sprite *sprite, const MobdSprtImage *original) {
    static const int FRAMES = 12, TICKS = 3;       // for each picture; the last one stays
    auto found = deaths.find(sprite);
    if (found == deaths.end() || !original) return nullptr;
    const Death &d = found->second;
    if (sprite->mobd_id != MOBD_EXPLOSIONS || sprite->_inside_mobd_item != d.animation || sprite->_60_mobd_anim_speed <= 0) {
        deaths.erase(found);
        return nullptr;
    }
    // the time since the beginning, from the place in the original animation
    int64_t shown = sprite->_inside_mobd_item_2 - d.animation - 1;
    int64_t time = shown * 0x80000000ll + (0x7FFFFFFFll - std::max(0, sprite->_64_mobd_anim_related));
    int frame = (int)std::min<int64_t>(FRAMES - 1, std::max<int64_t>(0, time / sprite->_60_mobd_anim_speed / TICKS));
    char name[16];
    snprintf(name, sizeof(name), "#die_%02d%d%02d", d.unit, d.direction, frame);
    return hd_text_image(name, original);
}

// Guns that throw out empty cartridges. Distances in original pixels.
struct Breech {
    int unit_id;
    float up, along, side;    // where they leave the gun, seen from the point it turns on: height, towards the muzzle, to its right
    float ground;             // height of that point above the ground
    float length;             // of a cartridge
    int count;                // for each shot
};
static const Breech breeches[] = {
    { UNIT_STATS_SURV_AUTOCANNON_TANK, 3, 2, 4, 20, 3.8f, 2 },
    { UNIT_STATS_SURV_ATV, 2, 0, 2, 13, 2.8f, 1 },
    { UNIT_STATS_SURV_4x4_PICKUP, 12, 0, 2, 6, 2.8f, 1 },
    { UNIT_STATS_SURV_GUARD_TOWER, 22, 0, 3, 20, 2.8f, 1 },
    { UNIT_STATS_MONSTER_TRUCK, 16, 0, 2, 10, 2.8f, 1 },
    { UNIT_STATS_MUTE_BIKE_AND_SIDECAR, 9, 0, 2, 5, 2.8f, 1 },
    { UNIT_STATS_MUTE_MACHINEGUN_NEST, 27, 0, 3, 18, 2.8f, 1 },
    { UNIT_STATS_MUTE_ROTARY_CANNON, 14, -2, 8, 4, 3.8f, 1 },
};

struct Casing {
    float x, y, z, vx, vy, vz;    // a place on the ground and the height above it
    float angle, spin;
    float age, life, length;
    int bounces;
};
static std::vector<Casing> casings;
static const size_t MAX_CASINGS = 240;

void hd_eject_casings(const EntityTurret *turret) {
    if (!hd_is_enabled() || !turret->entity || !turret->entity->sprite || !turret->entity->stru60.ptr_0) return;
    for (auto &b : breeches) {
        if (b.unit_id != turret->entity->unit_id) continue;
        float a = turret->mobd_lookup_id * 6.2831853f / 256, fx = std::sin(a), fy = -std::cos(a);    // clockwise from north
        float rx = -fy, ry = fx;
        const Sprite *sprite = turret->entity->sprite;
        float x = (sprite->x + turret->entity->stru60.ptr_0->x_offset) / 256.f, y = (sprite->y + turret->entity->stru60.ptr_0->y_offset) / 256.f;
        // battles out of sight must not use up the limit
        float left = x - _47C380_mapd.mapd_cplc_render_x / 256.f, top = y - _47C380_mapd.mapd_cplc_render_y / 256.f;
        if (left < -120 || top < -120 || left > render_width + 120 || top > render_height + 120) return;
        for (int i = 0; i < b.count && casings.size() < MAX_CASINGS; ++i) {
            Casing c;
            c.x = x + fx * b.along + rx * b.side;
            c.y = y + (fy * b.along + ry * b.side) * .7f + b.ground;    // the ground is seen at an angle
            c.z = b.ground + b.up;
            float speed = 26 + random01() * 20, back = random01() * 18 - 2;
            c.vx = rx * speed - fx * back;
            c.vy = (ry * speed - fy * back) * .7f;
            c.vz = 34 + random01() * 26;
            c.angle = random01();
            c.spin = (random01() < .5f ? -1 : 1) * (1.5f + random01() * 2);
            c.age = -i * .05f;
            c.life = 2 + random01() * .8f;
            c.length = b.length;
            c.bounces = 0;
            casings.push_back(c);
        }
        return;
    }
}

static void move_casings(float seconds) {
    static const float GRAVITY = 190;
    for (auto &c : casings) {
        c.age += seconds;
        if (c.age < 0 || c.bounces > 2) continue;
        c.x += c.vx * seconds;
        c.y += c.vy * seconds;
        c.z += c.vz * seconds;
        c.vz -= GRAVITY * seconds;
        c.angle += c.spin * seconds;
        if (c.z <= 0 && c.vz < 0) {
            c.z = 0;
            c.vz *= -.36f;
            c.vx *= .5f;
            c.vy *= .5f;
            c.spin *= .5f;
            if (++c.bounces > 2 || c.vz < 7) c.bounces = 3;    // lies still
        }
    }
    casings.erase(std::remove_if(casings.begin(), casings.end(), [](const Casing &c) { return c.age >= c.life; }), casings.end());
}

// Whether something that stands nearer hides a cartridge: effects are drawn after all units.
static bool is_hidden(const Casing &c) {
    auto shows = [&c](const DataMobdItem_stru0 *item, float x, float y) {
        return item && item->sprt && item->sprt->data
            && is_painted(item->sprt, (int)std::floor(c.x - x + item->x_offset), (int)std::floor(c.y - c.z - y + item->y_offset));
    };
    for (auto entity : entityRepo->FindAll()) {
        const Sprite *sprite = entity->sprite;
        if (!sprite || entity->destroyed) continue;
        float x = sprite->x / 256.f, y = sprite->y / 256.f;
        if (y < c.y + 1.5f || y > c.y + 120 || x < c.x - 120 || x > c.x + 120) continue;
        if (shows(sprite->_54_inside_mobd_ptr4, x, y)) return true;
        if (entity->turret && entity->turret->turret_sprite && entity->stru60.ptr_0
            && shows(entity->turret->turret_sprite->_54_inside_mobd_ptr4, x + entity->stru60.ptr_0->x_offset / 256.f, y + entity->stru60.ptr_0->y_offset / 256.f)) return true;
    }
    return false;
}

static void draw_casings(float left, float top) {
    for (auto &c : casings) {
        float x = c.x - left, y = c.y - top;
        if (c.age < 0 || x < -20 || y < -20 || x > render_width + 20 || y > render_height + 60) continue;
        if (is_hidden(c)) continue;
        float strength = std::min(1.f, (c.life - c.age) * 2.5f);
        hd_draw_casing(x + 1 + c.z * .4f, y + 1 + c.z * .15f, c.length, c.angle, 0, strength * .45f / (1 + c.z * .06f));
        hd_draw_casing(x, y - c.z, c.length, c.angle, 0xF0BE58, strength);
    }
}

void hd_draw_effects() {
    static auto last = std::chrono::steady_clock::now();
    static int frame = 0;
    auto now = std::chrono::steady_clock::now();
    float seconds = std::min(.05f, std::chrono::duration<float>(now - last).count());
    last = now;
    if (!hd_is_enabled()) return;
    if (!is_jet_ready) is_jet_ready = hd_has_jet();

    ++frame;
    float left = _47C380_mapd.mapd_cplc_render_x / 256.f, top = _47C380_mapd.mapd_cplc_render_y / 256.f;
    if (!hd_is_dimmed()) {    // else the game is stopped by its menu
        oil_clock += seconds;
        for (auto entity : entityRepo->FindAll()) {
            if (!entity->sprite || entity->destroyed) continue;
            float x = entity->sprite->x / 256.f - left, y = entity->sprite->y / 256.f - top;
            if (x < -120 || y < -120 || x > render_width + 120 || y > render_height + 120) continue;
            if (auto building = find_building(entity->unit_id)) {
                construct(entity, building, seconds, frame);
                continue;
            }
            if (auto e = find_exhaust(entity->unit_id)) smoke(entity, *e, seconds, frame);
        }
        for (auto i = engines.begin(); i != engines.end();) {
            if (i->second.frame != frame) i = engines.erase(i);
            else ++i;
        }
        for (auto &p : puffs) {
            p.age += seconds;
            p.x += p.vx * seconds;
            p.y += p.vy * seconds;
            p.vx += (5 - p.vx) * seconds;    // the wind takes over
        }
        puffs.erase(std::remove_if(puffs.begin(), puffs.end(), [](const Puff &p) { return p.age >= p.life; }), puffs.end());
        move_casings(seconds);
        move_jets(seconds);
        for (auto &b : blasts) ++b.step;    // there is a picture after every step
        blasts.erase(std::remove_if(blasts.begin(), blasts.end(), [](const Blast &b) { return b.step >= b.count * BLAST_STEPS; }), blasts.end());
        for (auto i = sites.begin(); i != sites.end();) {
            if (i->second.frame != frame) i = sites.erase(i);
            else ++i;
        }
        for (auto &g : glows) {
            g.age += seconds;
            g.x += g.vx * seconds;
            g.y += g.vy * seconds;
            g.vy += g.gravity * seconds;
        }
        glows.erase(std::remove_if(glows.begin(), glows.end(), [](const Glow &g) { return g.age >= g.life; }), glows.end());
    }

    draw_casings(left, top);
    draw_jets(left, top);
    draw_blasts(left, top);
    for (auto &p : puffs) {
        float t = p.age / p.life;
        float size = p.size * (.35f + .65f * std::sqrt(t));
        hd_draw_puff(p.x - left, p.y - top, size, p.shape, p.rgb, p.strength * std::min(1.f, t * 8) * (1 - t));
    }
    for (auto &g : glows) {
        float t = g.age / g.life;
        hd_draw_glow(g.x - left, g.y - top, g.size, g.rgb, g.strength * (1 - t * t));
    }
}
