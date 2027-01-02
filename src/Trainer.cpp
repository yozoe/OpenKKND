#include "src/Trainer.h"

#include <algorithm>
#include <vector>

#include "src/kknd.h"
#include "src/Map.h"
#include "src/ScriptEvent.h"
#include "src/Sprite.h"
#include "src/_unsorted_data.h"
#include "src/_unsorted_functions.h"
#include "src/Engine/Entity.h"
#include "src/Engine/Infrastructure/EntityRepository.h"

extern bool is_mission_running;

int trainer_speed = 100;
bool trainer_instant_production = false;
bool trainer_all_upgrades = false;

void trainer_key(TrainerKey key) {
    if (!is_mission_running) return;
    const char *text = nullptr;
    switch (key) {
    case TrainerKey::Speed:
        trainer_speed = trainer_speed < 100 ? 100 : trainer_speed < 800 ? trainer_speed * 2 : 100;
        text = trainer_speed == 100 ? "Trainer: normal speed" : trainer_speed == 200 ? "Trainer: double speed" : trainer_speed == 400 ? "Trainer: speed times four" : "Trainer: speed times eight";
        break;
    case TrainerKey::InstantProduction:
        trainer_instant_production = !trainer_instant_production;
        text = trainer_instant_production ? "Trainer: instant production on" : "Trainer: instant production off";
        break;
    case TrainerKey::AllUpgrades:
        trainer_all_upgrades = !trainer_all_upgrades;
        text = trainer_all_upgrades ? "Trainer: highest upgrades on" : "Trainer: highest upgrades off";
        break;
    case TrainerKey::RemoveFog:
        map_remove_fog();
        text = "Trainer: fog removed";
        break;
    }
    show_message_ex(nullptr, text);    // translated by words_zh.txt
}

int trainer_message_time(int steps) {
    return steps * std::max(trainer_speed, 100) / 100;
}

int trainer_step_time(int milliseconds) {
    return is_mission_running && trainer_speed != 100 ? std::max(milliseconds * 100 / trainer_speed, 1) : milliseconds;
}

static void finish_orders() {
    static int pause;    // several units of one order need a moment to leave the door
    if (pause > 0) --pause;
    bool units = pause == 0;
    int *cash = (int *)&game_globals_per_player + player_side;
    for (stru38 *group = stru38_list_sentinel.next; group != &stru38_list_sentinel; group = group->next) {
        for (stru37 *order = group->pstru37; order != (stru37 *)&group->pstru37; order = order->next) {
            if (order->_18_pcash != cash || *order->_14_pcost <= 0) continue;
            bool unit = order->_20_pcost_plus1, research = !unit && order->_28_production_task;
            if (!(trainer_instant_production || trainer_all_upgrades && research) || unit && !units) continue;
            // the queue takes the last barrel itself and then does all that belongs to it
            if (unit) pause = 20;
            *order->_14_pcost = 1;
            order->field_1C = 256;
            *cash = std::max(*cash, 0) + 1;
        }
    }
}

// A button of the sidebar looks at its order only every 6 steps. If the order is done in between, a further click raises
// the number on the button, but nothing is in the queue any more: put it there.
static void repeat_lost_orders() {
    static std::vector<ProductionOption *> before;
    static int wait;
    if (++wait % 12) return;
    std::vector<ProductionOption *> lost;
    for (int id : { PRODUCTION_GROUP_INFANTRY, PRODUCTION_GROUP_VEHICLES }) {
        ProductionGroup *first = ProductionGroupAccessor((PRODUCTION_GROUP_ID)id);
        for (ProductionGroup *group = first->next; group && group != first; group = group->next) {
            for (ProductionOption *o = group->prev_option; o != (ProductionOption *)&group->next_option; o = o->prev) {
                if (o->field_18 <= 0) continue;
                bool waiting = false;
                for (stru38 *q = stru38_list_sentinel.next; q != &stru38_list_sentinel; q = q->next) {
                    for (stru37 *order = q->pstru37; order != (stru37 *)&q->pstru37; order = order->next) waiting |= order->_14_pcost == &o->_14_pcost;
                }
                if (!waiting) lost.push_back(o);
            }
        }
    }
    for (ProductionOption *o : lost) {
        if (std::find(before.begin(), before.end(), o) == before.end() || _44CDC0_sidebar_is_units_limit()) continue;
        o->_14_pcost = o->cost;
        stru37_list_427E90_enqueue_infantry((int *)&game_globals_per_player + player_side, &o->_14_pcost, (o->cost << 8) / o->production_time_x60, game_cursor_script, o, o->field_2C);
    }
    before = lost;
}

int trainer_highest_level(UNIT_ID unit) {    // as in _441630_get_current_level_field14__get_max_upgrade_level(), without the limit of the level
    switch ((int)unit) {
    case UNIT_STATS_SURV_OUTPOST: case UNIT_STATS_MUTE_CLANHALL: case UNIT_STATS_SURV_MACHINE_SHOP:
    case UNIT_STATS_SURV_POWER_STATION: case UNIT_STATS_MUTE_POWER_STATION: return 5;
    case UNIT_STATS_MUTE_BEAST_ENCLOSURE: return 4;
    case UNIT_STATS_MUTE_BLACKSMITH: return 3;
    default: return 0;
    }
}

static void upgrade_all() {
    static int wait;
    if (++wait % 10) return;
    auto entities = entityRepo->FindAll();
    for (Entity *e : entities)    // a running research would raise a building above its highest level
        if (e->player_side == player_side && !e->destroyed && e->state && (e->unit_id == UNIT_STATS_SURV_RESEARCH_LAB || e->unit_id == UNIT_STATS_MUTE_ALCHEMY_HALL)
            && ((EntityBuildingState *)e->state)->field_8__0_for_repstation > 0) return;
    for (Entity *e : entities) {
        if (e->player_side != player_side || e->destroyed || !e->script || !e->script->event_handler || !e->sprite) continue;
        int highest = trainer_highest_level(e->unit_id);
        if (highest) {
            auto building = (EntityBuildingState *)e->state;
            if (entity_402AC0_is_mode_402AB0(e) || !building || !building->pstru14) continue;
            bool makes = e->unit_id != UNIT_STATS_SURV_POWER_STATION && e->unit_id != UNIT_STATS_MUTE_POWER_STATION;
            if (makes && !building->production_group) continue;
            if (building->num_upgrades < highest) e->script->event_handler(e->script, e->script, EVT_MSG_UPGRADE_COMPLETE, nullptr);
        } else if (e->stats && e->stats->hitpoints > 0 && e->veterancy_level < 2 && ((int)e->unit_id <= UNIT_STATS_MUTE_CLANHALL_WAGON || (int)e->unit_id >= UNIT_STATS_GORT)) {
            e->script->event_handler(e->script, e->script, MSG_RECEIVE_EXPERIENCE, (void *)((2 - e->veterancy_level) * e->stats->hitpoints - e->experience));
        }
    }
}

void trainer_step() {
    if (is_async_execution_supported) return;    // the game is paused
    if (trainer_all_upgrades) upgrade_all();
    if (trainer_instant_production || trainer_all_upgrades) finish_orders();
    if (trainer_instant_production) repeat_lost_orders();
}
