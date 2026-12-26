# Builds the game as wasm32 with Emscripten (see mac/README.md).
# The code relies on 32-bit pointers, which macOS no longer runs natively.
ROOT  := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
EMSDK ?= $(HOME)/.cache/openkknd/emsdk
EMXX  := $(EMSDK)/upstream/emscripten/em++
OUT   ?= $(ROOT)/build-mac
OPT   ?= -O2

export EM_CONFIG    := $(EMSDK)/.emscripten
export EMSDK_PYTHON ?= $(firstword $(wildcard $(EMSDK)/python/*/bin/python3))

SRCS := $(filter-out %/OsToolsWindows.cpp %/malloc_hook.cpp,$(shell cd $(ROOT) && find src -name '*.cpp' | sort))
SRCS += mac/audio.cpp mac/platform.cpp mac/worker.cpp
OBJS := $(SRCS:%.cpp=$(OUT)/obj/%.o)

CXXFLAGS := -std=gnu++17 $(OPT) -g2 -sUSE_SDL=2 -I$(ROOT) -I$(ROOT)/src \
  -include $(ROOT)/mac/prefix.h -fms-extensions \
  -fno-strict-aliasing -fwrapv -fno-delete-null-pointer-checks \
  -Wno-everything -Wreturn-type -MMD -MP
# replaced in mac/platform.cpp and mac/audio.cpp
WRAPPED := fopen fclose SDL_OpenAudioDevice SDL_CloseAudioDevice SDL_PauseAudioDevice \
  SDL_QueueAudio SDL_GetQueuedAudioSize SDL_ClearQueuedAudio
LDFLAGS := $(OPT) -g2 -sUSE_SDL=2 -sASYNCIFY -sASYNCIFY_STACK_SIZE=65536 \
  -sALLOW_MEMORY_GROWTH -sINITIAL_MEMORY=128MB -sSTACK_SIZE=4MB \
  -sFORCE_FILESYSTEM -sEXPORTED_RUNTIME_METHODS=FS,ENV \
  -sENVIRONMENT=web -sEMULATE_FUNCTION_POINTER_CASTS \
  $(foreach f,$(WRAPPED),-Wl,--wrap=$(f))

.PHONY: all objs sdl clean
all: $(OUT)/openkknd.js $(OUT)/index.html
objs: $(OBJS)

$(OUT)/obj/%.o: $(ROOT)/%.cpp
	@mkdir -p $(dir $@)
	$(EMXX) $(CXXFLAGS) -c $< -o $@

$(OUT)/openkknd.js: $(OBJS) $(ROOT)/mac/Makefile
	$(EMXX) $(OBJS) $(LDFLAGS) -o $@

$(OUT)/index.html: $(ROOT)/mac/index.html
	cp $< $@

clean:
	rm -rf $(OUT)

-include $(OBJS:.o=.d)
