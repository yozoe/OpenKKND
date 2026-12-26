// SDL's Emscripten backend can only open one output device, while the game opens ten.
// These --wrap replacements hand out virtual devices and mix them into the single real one.
#include <SDL2/SDL.h>
#include <algorithm>

extern "C" SDL_AudioDeviceID __real_SDL_OpenAudioDevice(
    const char *, int, const SDL_AudioSpec *, SDL_AudioSpec *, int);
extern "C" void __real_SDL_PauseAudioDevice(SDL_AudioDeviceID, int);

namespace {

const int kMaxDevices = 32;
const int kFrequency = 44100;
const int kFrameBytes = 2 * sizeof(Sint16);

struct VirtualDevice {
    SDL_AudioStream *stream = nullptr;
    bool paused = true;
    int source_frame_bytes = 0;
    int source_frequency = 0;
};

VirtualDevice devices[kMaxDevices];
SDL_AudioDeviceID real_device = 0;

VirtualDevice *find(SDL_AudioDeviceID id) {
    // ids start at 2 because SDL reserves 1 for the legacy API
    if (id < 2 || id >= 2 + kMaxDevices || !devices[id - 2].stream) return nullptr;
    return &devices[id - 2];
}

void SDLCALL mix(void *, Uint8 *out, int bytes) {
    SDL_memset(out, 0, bytes);
    Sint16 chunk[2048];
    for (auto &device : devices) {
        if (!device.stream || device.paused) continue;
        for (int done = 0; done < bytes;) {
            int got = SDL_AudioStreamGet(device.stream, chunk, std::min<int>(sizeof(chunk), bytes - done));
            if (got <= 0) break;
            SDL_MixAudioFormat(out + done, (Uint8 *)chunk, AUDIO_S16SYS, got, SDL_MIX_MAXVOLUME);
            done += got;
        }
    }
}

bool open_real_device() {
    if (real_device) return true;
    SDL_AudioSpec spec;
    SDL_zero(spec);
    spec.freq = kFrequency;
    spec.format = AUDIO_S16SYS;
    spec.channels = 2;
    spec.samples = 2048;
    spec.callback = mix;
    real_device = __real_SDL_OpenAudioDevice(nullptr, 0, &spec, nullptr, 0);
    if (real_device) __real_SDL_PauseAudioDevice(real_device, 0);
    return real_device != 0;
}

}  // namespace

extern "C" {

SDL_AudioDeviceID __wrap_SDL_OpenAudioDevice(
    const char *, int, const SDL_AudioSpec *desired, SDL_AudioSpec *obtained, int
) {
    if (!open_real_device()) return 0;
    for (int i = 0; i < kMaxDevices; i++) {
        if (devices[i].stream) continue;
        VirtualDevice device;
        device.stream = SDL_NewAudioStream(
            desired->format, desired->channels, desired->freq, AUDIO_S16SYS, 2, kFrequency);
        if (!device.stream) return 0;
        device.source_frame_bytes = desired->channels * SDL_AUDIO_BITSIZE(desired->format) / 8;
        device.source_frequency = desired->freq;
        devices[i] = device;
        if (obtained) *obtained = *desired;
        return i + 2;
    }
    SDL_SetError("Too many audio devices");
    return 0;
}

void __wrap_SDL_CloseAudioDevice(SDL_AudioDeviceID id) {
    if (auto device = find(id)) {
        SDL_FreeAudioStream(device->stream);
        *device = VirtualDevice();
    }
}

void __wrap_SDL_PauseAudioDevice(SDL_AudioDeviceID id, int pause_on) {
    if (auto device = find(id)) {
        device->paused = pause_on != 0;
    }
}

int __wrap_SDL_QueueAudio(SDL_AudioDeviceID id, const void *data, Uint32 bytes) {
    auto device = find(id);
    if (!device) return SDL_SetError("Invalid audio device");
    return SDL_AudioStreamPut(device->stream, data, bytes - bytes % device->source_frame_bytes);
}

Uint32 __wrap_SDL_GetQueuedAudioSize(SDL_AudioDeviceID id) {
    auto device = find(id);
    if (!device) return 0;
    Uint64 frames = SDL_AudioStreamAvailable(device->stream) / kFrameBytes;
    return (Uint32)(frames * device->source_frequency / kFrequency) * device->source_frame_bytes;
}

void __wrap_SDL_ClearQueuedAudio(SDL_AudioDeviceID id) {
    if (auto device = find(id)) SDL_AudioStreamClear(device->stream);
}

}  // extern "C"
