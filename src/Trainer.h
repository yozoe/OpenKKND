#pragma once

enum UNIT_ID : int;

// Cheats for testing, for the player's side only. The computer's sides stay as they are.
// F7: speed of the game, F8: instant production, F9: highest upgrades, F6: no fog (F5 would reload the page of the browser build). The debug page of the browser build has buttons for them.
extern int trainer_speed;                   // percent
extern bool trainer_instant_production;     // what the player orders, builds or researches is ready at once and costs next to nothing
extern bool trainer_all_upgrades;           // buildings have their highest level and units their highest rank, new ones as well

enum class TrainerKey { Speed, InstantProduction, AllUpgrades, RemoveFog };

void trainer_key(TrainerKey key);           // a key was pressed; does nothing outside a mission
void trainer_step();                        // before every step of a mission
int trainer_step_time(int milliseconds);    // how long a step takes at the chosen speed
int trainer_message_time(int steps);        // a message stays as long as at normal speed
int trainer_highest_level(UNIT_ID unit);    // of a building, 0 if it has no levels
