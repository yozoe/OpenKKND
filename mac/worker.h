#pragma once
#include <functional>

// Cooperative stand-in for std::thread: a worker runs on its own stack until it sleeps
// and is resumed from the frame loop once its time is up.
void worker_start(std::function<void()> body);

// Inside a worker this yields to the caller, elsewhere it sleeps and lets workers run.
void worker_sleep(int ms);
