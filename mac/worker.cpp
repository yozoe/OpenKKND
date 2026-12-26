#include "mac/worker.h"

#include <emscripten/emscripten.h>
#include <emscripten/fiber.h>
#include <list>
#include <memory>

namespace {

const size_t kStackSize = 256 * 1024;
const size_t kAsyncifyStackSize = 64 * 1024;

struct Worker {
    std::function<void()> body;
    emscripten_fiber_t fiber;
    double wake_time = 0;
    bool finished = false;
    std::unique_ptr<char[]> stack{new char[kStackSize]};
    std::unique_ptr<char[]> asyncify_stack{new char[kAsyncifyStackSize]};
};

std::list<std::unique_ptr<Worker>> workers;
Worker *current = nullptr;
emscripten_fiber_t caller;
char caller_asyncify_stack[kAsyncifyStackSize];

void yield_to_caller() {
    Worker *self = current;
    current = nullptr;
    emscripten_fiber_swap(&self->fiber, &caller);
}

void entry(void *arg) {
    auto worker = (Worker *)arg;
    worker->body();
    worker->finished = true;
    yield_to_caller();  // never resumed: returning from a fiber would end the program
}

void run(Worker *worker) {
    // the caller may be the main stack or any script coroutine
    emscripten_fiber_init_from_current_context(&caller, caller_asyncify_stack, sizeof(caller_asyncify_stack));
    current = worker;
    emscripten_fiber_swap(&caller, &worker->fiber);
}

void run_due_workers() {
    for (auto it = workers.begin(); it != workers.end();) {
        Worker *worker = it->get();
        if (emscripten_get_now() >= worker->wake_time) run(worker);
        it = worker->finished ? workers.erase(it) : std::next(it);
    }
}

}  // namespace

void worker_start(std::function<void()> body) {
    auto worker = std::make_unique<Worker>();
    worker->body = std::move(body);
    emscripten_fiber_init(
        &worker->fiber, entry, worker.get(), worker->stack.get(), kStackSize,
        worker->asyncify_stack.get(), kAsyncifyStackSize);
    workers.push_back(std::move(worker));
}

void worker_sleep(int ms) {
    if (current) {
        current->wake_time = emscripten_get_now() + ms;
        yield_to_caller();
        return;
    }
    run_due_workers();
    emscripten_sleep(ms);
}
