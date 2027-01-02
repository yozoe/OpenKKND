// What the automatic test (mac/test/run.mjs) needs from the running game: its state, units for a crowd and where the time goes.
// Nothing here does anything unless the test asks for it.
#include <algorithm>
#include <cstdio>
#include <emscripten/emscripten.h>
#include <string>
#include <vector>

#include "src/HdSprites.h"
#include "src/Trainer.h"
#include "src/kknd.h"
#include "src/Config.h"
#include "src/ScriptEvent.h"
#include "src/Sprite.h"
#include "src/Map.h"
#include "src/Pathfind.h"
#include "src/_unsorted_data.h"
#include "src/_unsorted_functions.h"
#include "src/Engine/Entity.h"
#include "src/Engine/Infrastructure/EntityRepository.h"

extern bool is_mission_running;
extern MapdScrlImageTile *dword_47CFC0;    // a tile without fog

// JSON. Positions are in pixels of the game's picture, like those of the mouse.
// The unit has its health bar and gets the next order
static bool is_selected(const Entity *entity) {
    if (!entity->drawjob || entity->drawjob->flags & 0x40000000 || !_47CAF0_tasks_evt39030[player_side]) return false;
    auto list = (_47CAF0_task_attachment1 *)_47CAF0_tasks_evt39030[player_side]->param;
    for (auto i = list ? list->next : nullptr; i && i != list; i = i->next) if (i->_8_script == entity->script) return true;
    return false;
}

// How many tiles of the map still have fog, also half of it
extern "C" EMSCRIPTEN_KEEPALIVE int test_fog() {
    if (!is_mission_running || !map_fog_of_war_scrl) return 0;
    int count = map_fog_of_war_scrl->num_x_tiles * map_fog_of_war_scrl->num_y_tiles;
    return count - (int)std::count(map_fog_of_war_scrl->tiles, map_fog_of_war_scrl->tiles + count, dword_47CFC0);
}

// Messages between scripts that can still be sent, of 1000; -1 between two levels, when the list does not exist
extern "C" EMSCRIPTEN_KEEPALIVE int test_free_events() {
    if (!is_mission_running) return -1;
    int n = 0;
    for (ScriptEvent *i = script_event_list_free_pool; i; i = i->next) ++n;
    return n;
}

extern "C" EMSCRIPTEN_KEEPALIVE const char *test_state() {
    static std::string json;
    char part[256];
    const char *screen = is_mission_running ? "level" : current_level_lvl ? "menu" : "other";    // other: video, loading
    // menus: only the middle of a picture with more lines is shown
    bool middle = Config::only_middle && render_height > 480;
    int width = render_width;
    if (middle) {
        int window_width = EM_ASM_INT({ return Module.canvas.width; });
        ImageArea area(window_width, EM_ASM_INT({ return Module.canvas.height; }), render_width, render_height);
        width = std::min(render_width, window_width * render_width / area.width);
    }
    snprintf(part, sizeof(part), "{\"screen\":\"%s\",\"page\":%d,\"level\":%d,\"side\":%d,\"cash\":%d,\"paused\":%s,\"hd\":%s,\"width\":%d,\"height\":%d",
        screen, netz_47C6C0_mapd_idx, (int)current_level_idx, (int)player_side, game_globals_per_player.cash[player_side],
        is_async_execution_supported ? "true" : "false", hd_is_enabled() ? "true" : "false", width, middle ? 480 : render_height);
    json = part;
    snprintf(part, sizeof(part), ",\"speed\":%d,\"instant\":%s,\"upgrades\":%s", trainer_speed, trainer_instant_production ? "true" : "false", trainer_all_upgrades ? "true" : "false");
    json += part;
    json += ",\"units\":[";
    if (is_mission_running && entityRepo) {
        bool first = true;
        for (Entity *e : entityRepo->FindAll()) {
            if (!e->sprite || e->destroyed) continue;
            snprintf(part, sizeof(part), "%s{\"id\":%d,\"unit\":%d,\"side\":%d,\"x\":%d,\"y\":%d,\"mapX\":%d,\"mapY\":%d,\"hp\":%d,\"building\":%s,\"enemy\":%s,\"rank\":%d,\"selected\":%s,\"bar\":%s}",
                first ? "" : ",", e->entity_id, (int)e->unit_id, (int)e->player_side,
                (e->sprite->x - _47C380_mapd.mapd_cplc_render_x) >> 8, (e->sprite->y - _47C380_mapd.mapd_cplc_render_y) >> 8,
                e->sprite->x >> 8, e->sprite->y >> 8, e->hitpoints, entity_402AC0_is_mode_402AB0(e) ? "true" : "false", is_enemy(player_side, e) ? "true" : "false",
                trainer_highest_level(e->unit_id) && e->state ? ((EntityBuildingState *)e->state)->num_upgrades : e->veterancy_level, is_selected(e) ? "true" : "false",
                e->drawjob && !(e->drawjob->flags & 0x40000000) ? "true" : "false");    // level of a building, rank of a unit
            json += part;
            first = false;
        }
    }
    snprintf(part, sizeof(part), "],\"viewX\":%d,\"viewY\":%d,\"mapWidth\":%d,\"mapHeight\":%d,\"oil\":[", _47C380_mapd.mapd_cplc_render_x >> 8, _47C380_mapd.mapd_cplc_render_y >> 8,
        is_mission_running ? map_get_width_global() >> 8 : 0, is_mission_running ? map_get_height_global() >> 8 : 0);
    json += part;
    if (is_mission_running && oilspot_sentinel.next) {
        for (OilDeposit *o = oilspot_sentinel.next; o != &oilspot_sentinel; o = o->next) {
            bool rig = o->drillrig && o->drillrig->entity_id == o->drillrig_entity_id && !o->drillrig->destroyed;
            snprintf(part, sizeof(part), "%s{\"x\":%d,\"y\":%d,\"left\":%d,\"rig\":%s}", o == oilspot_sentinel.next ? "" : ",",
                o->sprite->x >> 8, o->sprite->y >> 8, o->oil_left, rig ? "true" : "false");
            json += part;
        }
    }
    if (is_mission_running && _47CB58_minimap_sprite) {
        snprintf(part, sizeof(part), "],\"minimap\":{\"x\":%d,\"y\":%d,\"width\":%d,\"height\":%d,\"frameX\":%d,\"frameY\":%d,\"frameWidth\":%d,\"frameHeight\":%d,\"shown\":%s", _47CB58_minimap_sprite->x >> 8,
            _47CB58_minimap_sprite->y >> 8, minimap_width, minimap_height, dword_47CB68, dword_47CB6C,
            (render_width - 32) * minimap_width / (32 * map_get_width()), render_height * minimap_height / (32 * map_get_height()), _47CB58_minimap_sprite->pstru58 ? "true" : "false");
        json += part;
    } else {
        json += "],\"minimap\":{";
    }
    json += "},\"menus\":[";    // columns of the open production menus; the buttons are 32 wide, more than a column of them counts as one here
    if (is_mission_running) {
        bool first = true;
        for (int i = PRODUCTION_GROUP_INFANTRY; i <= PRODUCTION_GROUP_AIRCRAFT; ++i) {
            auto list = ProductionGroupAccessor((PRODUCTION_GROUP_ID)i);
            if (!_47C990_production.sidebar_open_mask[i]) continue;
            for (auto group = list->next; group && group != list; group = group->next) {
                if (!group->sidebar) continue;
                snprintf(part, sizeof(part), "%s{\"group\":%d,\"x\":%d}", first ? "" : ",", i, group->sidebar->x >> 8);
                json += part;
                first = false;
            }
        }
    }
    json += "]}";
    return json.c_str();
}

// ----- units for a crowd

struct NewUnit {
    int unit, side, x, y;
};
static std::vector<NewUnit> new_units;

// Position in pixels of the map. The unit appears with the next step of the game.
extern "C" EMSCRIPTEN_KEEPALIVE void test_spawn(int unit, int side, int x, int y) {
    new_units.push_back({ unit, side, x, y });
}

// Moves the view, in pixels of the map, and takes away the fog: to look at a whole map.
extern "C" EMSCRIPTEN_KEEPALIVE void test_look(int x, int y) {
    if (!is_mission_running || !map_fog_of_war_scrl) return;
    map_remove_fog();
    _47C380_mapd.mapd_cplc_render_x = x << 8;
    _47C380_mapd.mapd_cplc_render_y = y << 8;
}

// What stands in the way, a character for each tile of 32 x 32 pixels, rows after one another: . nothing, # ground, B building
// or vehicle, o the edge of a building, where units pass but nothing can be built, i infantry.
extern "C" EMSCRIPTEN_KEEPALIVE const char *test_tiles() {
    static std::string tiles;
    tiles.clear();
    if (!is_mission_running) return "";
    for (int y = 0; y < map_get_height(); ++y) for (int x = 0; x < map_get_width(); ++x) {
        auto tile = boxd_get_tile(x, y);
        tiles += tile->IsVehicleOrBuilding() ? 'B' : tile->IsImpassibleTerrain() ? '#' : tile->flags2 & 0x40 ? 'o' : tile->IsAnySlotOccupied() ? 'i' : '.';
    }
    return tiles.c_str();
}

// ----- for mac/debug.js; everything happens with the next step of the game

struct Change {
    enum Kind { OIL, NEW_OIL, KILL } kind;
    int x, y, amount;
};
static std::vector<Change> changes;

// Sets what is left in a deposit, by its place in the list of test_state()
extern "C" EMSCRIPTEN_KEEPALIVE void test_set_oil(int number, int amount) {
    changes.push_back({ Change::OIL, number, 0, amount });
}

// A new deposit, in pixels of the map
extern "C" EMSCRIPTEN_KEEPALIVE void test_add_oil(int x, int y, int amount) {
    changes.push_back({ Change::NEW_OIL, x, y, amount });
}

// Destroys a unit or building, to see how it explodes
extern "C" EMSCRIPTEN_KEEPALIVE void test_kill(int id) {
    changes.push_back({ Change::KILL, id, 0, 32000 });
}

// Hits it once, to see the damaged picture of a building
extern "C" EMSCRIPTEN_KEEPALIVE void test_hurt(int id, int damage) {
    changes.push_back({ Change::KILL, id, 0, damage });
}

extern "C" EMSCRIPTEN_KEEPALIVE void test_add_cash(int amount) {
    if (is_mission_running) game_globals_per_player.cash[player_side] += amount;
}

// Shows it in the colour of another side. Only the player can finish a building that test_spawn() has placed
extern "C" EMSCRIPTEN_KEEPALIVE void test_colour(int id, int side) {
    if (!is_mission_running || !entityRepo || side < 0 || side > 6) return;
    auto *palette = per_player_sprite_palettes[player_sprite_color_by_player_side[side]];
    for (Entity *e : entityRepo->FindAll()) {
        if (e->entity_id != id || !e->sprite || !e->sprite->drawjob) continue;
        e->sprite->drawjob->job_details.palette = palette;
        if (e->turret && e->turret->turret_sprite) e->turret->turret_sprite->drawjob->job_details.palette = palette;
    }
}

extern "C" EMSCRIPTEN_KEEPALIVE void test_show_original(int original) {
    hd_show_original(original != 0);
}

static void make_changes() {
    for (auto &c : changes) {
        if (c.kind == Change::OIL) {
            OilDeposit *o = oilspot_sentinel.next;
            for (int i = 0; i < c.x && o != &oilspot_sentinel; ++i) o = o->next;
            if (o == &oilspot_sentinel) continue;
            if (c.amount > 0) o->oil_left = c.amount;
            else oilspot_subtract_oil(o, o->oil_left);
        } else if (c.kind == Change::NEW_OIL) {
            OilDeposit *o = oilspot_list_free_pool;    // as when a saved game is loaded
            if (!o) continue;
            Sprite *sprite = sprite_create_scripted(MOBD_OIL_PATCH, 0, UNIT_Handler_OilPatch, SCRIPT_COROUTINE, 0);
            if (!sprite) continue;
            oilspot_list_free_pool = o->next;
            sprite->x = c.x << 8;
            sprite->y = c.y << 8;
            sprite->script->param = o;
            o->sprite = sprite;
            o->oil_left = c.amount;
            o->drillrig = nullptr;
            o->drillrig_entity_id = 0;
            o->next = oilspot_sentinel.next;
            o->prev = &oilspot_sentinel;
            oilspot_sentinel.next->prev = o;
            oilspot_sentinel.next = o;
        } else {
            static Sprite shot;
            shot.field_8C_infantry_damage = shot.field_8E_vehicle_damage = shot.field_90_building_damage = c.amount;
            for (Entity *e : entityRepo->FindAll()) {
                if (e->entity_id != c.x || e->destroyed || !e->script || !e->script->event_handler) continue;
                e->script->event_handler(e->script, nullptr, CMD_APPLY_DAMAGE, &shot);
                break;
            }
        }
    }
    changes.clear();
}

// ----- the trainer (src/Trainer.cpp) for the buttons of the debug page

extern "C" EMSCRIPTEN_KEEPALIVE void test_set_speed(int percent) { trainer_speed = std::min(std::max(percent, 25), 800); }
extern "C" EMSCRIPTEN_KEEPALIVE void test_instant_production(int on) { trainer_instant_production = on != 0; }
extern "C" EMSCRIPTEN_KEEPALIVE void test_all_upgrades(int on) { trainer_all_upgrades = on != 0; }

// ----- where the time goes. The functions are linked with --wrap, see the Makefile.

enum { SCRIPTS, MOVES, ANIMATION, TURRETS, INPUT, MAP, PUMP, DRAW, SPRITES, EFFECTS, GROUND, UPLOAD, PARTS };
static const char *const names[PARTS] = { "scripts", "moves", "animation", "turrets", "input", "map", "pump", "draw", "sprites", "effects", "ground", "upload" };
static bool measuring;
static double spent[PARTS];
static int steps, frames, drawn;

struct Timer {
    int part;
    double start;    // 0 if it began before the measurement
    explicit Timer(int part) : part(part), start(measuring ? emscripten_get_now() : 0) {}
    ~Timer() {
        if (measuring && start > 0) spent[part] += emscripten_get_now() - start;
    }
};

extern "C" EMSCRIPTEN_KEEPALIVE void test_measure() {
    for (double &t : spent) t = 0;
    steps = frames = drawn = 0;
    measuring = true;
}

// JSON: milliseconds for each step of the game since test_measure(), for "draw" and its parts for each picture that was drawn.
// The game leaves out pictures when it is late.
extern "C" EMSCRIPTEN_KEEPALIVE const char *test_times() {
    static std::string json;
    char part[64];
    measuring = false;
    snprintf(part, sizeof(part), "{\"steps\":%d,\"drawn\":%.0f", steps, frames ? (double)drawn / frames : 0);
    json = part;
    for (int i = 0; i < PARTS; ++i) {
        snprintf(part, sizeof(part), ",\"%s\":%.3f", names[i], spent[i] / std::max(i < DRAW ? steps : frames, 1));
        json += part;
    }
    json += "}";
    return json.c_str();
}

extern "C" {    // the names are those the compiler gives to the functions of the game
void __real__Z18script_list_updatev();
void __wrap__Z18script_list_updatev() {
    for (auto &u : new_units) spawn_unit((UNIT_ID)u.unit, u.x << 8, u.y << 8, (PLAYER_SIDE)u.side);
    new_units.clear();
    if (!changes.empty() && is_mission_running) make_changes();
    if (measuring) ++steps;
    Timer timer(SCRIPTS);
    __real__Z18script_list_updatev();
}

void __real__Z28sprite_list_update_positionsv();
void __wrap__Z28sprite_list_update_positionsv() {
    Timer timer(MOVES);
    __real__Z28sprite_list_update_positionsv();
}

bool __real__Z25draw_list_update_and_drawv();
bool __wrap__Z25draw_list_update_and_drawv() {
    Timer timer(DRAW);
    bool done = __real__Z25draw_list_update_and_drawv();
    frames += measuring && done;
    return done;
}

bool __real__Z14hd_draw_spritePK21DrawHandlerData_UnitsbPKhiiiiii(const DrawHandlerData_Units *, bool, const unsigned char *, int, int, int, int, int, int);
bool __wrap__Z14hd_draw_spritePK21DrawHandlerData_UnitsbPKhiiiiii(
    const DrawHandlerData_Units *data, bool mirrored, const unsigned char *palette, int a, int b, int c, int d, int e, int f
) {
    Timer timer(SPRITES);
    drawn += measuring;
    return __real__Z14hd_draw_spritePK21DrawHandlerData_UnitsbPKhiiiiii(data, mirrored, palette, a, b, c, d, e, f);
}

void __real__Z15hd_draw_effectsv();
void __wrap__Z15hd_draw_effectsv() {
    Timer timer(EFFECTS);
    __real__Z15hd_draw_effectsv();
}

void __real__Z14hd_draw_groundv();
void __wrap__Z14hd_draw_groundv() {
    Timer timer(GROUND);
    __real__Z14hd_draw_groundv();
}

void __real__Z12hd_end_framev();
void __wrap__Z12hd_end_framev() {
    Timer timer(UPLOAD);
    __real__Z12hd_end_framev();
}

void __real__Z27sprite_list_init_mobd_itemsv();
void __wrap__Z27sprite_list_init_mobd_itemsv() {
    Timer timer(ANIMATION);
    __real__Z27sprite_list_init_mobd_itemsv();
}

void __real__Z25_44C4B0_mess_with_turretsv();
void __wrap__Z25_44C4B0_mess_with_turretsv() {
    Timer timer(TURRETS);
    __real__Z25_44C4B0_mess_with_turretsv();
}

void __real__Z20input_update_keyboardv();
void __wrap__Z20input_update_keyboardv() {
    Timer timer(INPUT);
    __real__Z20input_update_keyboardv();
}

void __real__Z17_4393F0_call_mapdv();
void __wrap__Z17_4393F0_call_mapdv() {
    Timer timer(MAP);
    __real__Z17_4393F0_call_mapdv();
}

void __real__Z16TimedMessagePumpv();
void __wrap__Z16TimedMessagePumpv() {
    Timer timer(PUMP);
    __real__Z16TimedMessagePumpv();
}
}

// Offsets below 1024 that are not zero. The linker puts nothing there, so somebody wrote through a null pointer.
extern "C" EMSCRIPTEN_KEEPALIVE const char *test_low_memory() {
    static char text[256];
    int length = 0;
    text[0] = 0;
    for (int i = 0; i < 1024 && length < 200; i += 4) {
        volatile const unsigned *word = reinterpret_cast<volatile const unsigned *>(i);
        if (*word) length += snprintf(text + length, sizeof(text) - length, "%d ", i);
    }
    return text;
}

// While the briefing of a new campaign is shown: go to another level instead, 0 is Survivors level 1
extern "C" EMSCRIPTEN_KEEPALIVE void test_set_level(int level) {
    current_level_idx = (LEVEL_ID)level;
}
