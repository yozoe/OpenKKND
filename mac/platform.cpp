// Browser glue for the wasm32 build.
#include <cstdio>
#include <emscripten/emscripten.h>
#include <map>
#include <string>

// Copies one game file from the host into the in-memory file system. Returns 1 on success.
EM_ASYNC_JS(int, host_load_file, (const char *path), {
    const name = UTF8ToString(path);
    try {
        const response = await fetch('data' + name);
        if (!response.ok) return 0;
        const bytes = new Uint8Array(await response.arrayBuffer());
        FS.mkdirTree(name.substring(0, name.lastIndexOf('/')) || '/');
        FS.writeFile(name, bytes);
        return 1;
    } catch (e) {
        console.error('cannot load ' + name + ': ' + e);
        return 0;
    }
});

// Only the first bytes of a game file. The maps are large and all their headers are read at the start.
EM_ASYNC_JS(int, host_load_start, (const char *path, int size), {
    const name = UTF8ToString(path);
    try {
        const response = await fetch('data' + name, { headers: { Range: 'bytes=0-' + (size - 1) } });
        if (!response.ok) return 0;
        const bytes = new Uint8Array(await response.arrayBuffer());
        FS.mkdirTree(name.substring(0, name.lastIndexOf('/')) || '/');
        FS.writeFile(name, bytes.slice(0, size));    // a server without ranges sends everything
        return 1;
    } catch (e) {
        console.error('cannot load ' + name + ': ' + e);
        return 0;
    }
});

// Hands a file the game has written (saves, progress) to the host, which keeps it on disk.
EM_ASYNC_JS(int, host_save_file, (const char *path), {
    const name = UTF8ToString(path);
    try {
        const response = await fetch('data' + name, { method: 'PUT', body: FS.readFile(name) });
        if (response.ok) return 1;
        console.error('cannot save ' + name + ': HTTP ' + response.status);
    } catch (e) {
        console.error('cannot save ' + name + ': ' + e);
    }
    return 0;
});

static std::map<FILE *, std::string> written_files;
static std::map<FILE *, std::string> map_files;     // HD maps, removed from the in-memory file system when they are closed

static bool is_hd_map(const std::string &path) {
    return path.size() > 4 && path.compare(path.size() - 4, 4, ".hdm") == 0;
}

extern "C" FILE *__real_fopen(const char *path, const char *mode);

// Linked with --wrap=fopen: files are fetched the first time the game opens them for reading.
extern "C" FILE *__wrap_fopen(const char *path, const char *mode) {
    FILE *file = __real_fopen(path, mode);
    if (!file && mode[0] == 'r' && path[0] == '/' && host_load_file(path)) {
        file = __real_fopen(path, mode);
    }
    if (file && mode[0] == 'w') written_files[file] = path;
    if (file && mode[0] == 'r' && is_hd_map(path)) map_files[file] = path;
    return file;
}

FILE *host_open_start(const char *path, int size) {
    return host_load_start(path, size) ? fopen(path, "rb") : nullptr;
}

extern "C" int __real_fclose(FILE *file);

extern "C" int __wrap_fclose(FILE *file) {
    std::string path;
    auto written = written_files.find(file);
    if (written != written_files.end()) {
        path = written->second;
        written_files.erase(written);
    }
    std::string map_path;
    auto map = map_files.find(file);
    if (map != map_files.end()) {
        map_path = map->second;
        map_files.erase(map);
    }
    int result = __real_fclose(file);
    if (!map_path.empty()) remove(map_path.c_str());
    if (result == 0 && !path.empty() && !host_save_file(path.c_str())) return EOF;
    return result;
}

// Linked with --wrap=emscripten_sleep. The browser makes a sleep of 0 ms at least 4 ms long. The game and SDL only want to
// give the browser a chance to do its work, which a message does without waiting.
EM_ASYNC_JS(void, host_yield, (), {
    const channel = Module.yieldChannel ??= new MessageChannel();
    await new Promise(done => {
        channel.port1.onmessage = done;
        channel.port2.postMessage(0);
    });
});

extern "C" void __real_emscripten_sleep(unsigned int ms);

extern "C" void __wrap_emscripten_sleep(unsigned int ms) {
    if (ms) __real_emscripten_sleep(ms);
    else host_yield();
}
