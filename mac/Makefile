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
SRCS += mac/audio.cpp mac/platform.cpp mac/state.cpp mac/worker.cpp
OBJS := $(SRCS:%.cpp=$(OUT)/obj/%.o)

CXXFLAGS := -std=gnu++17 $(OPT) -g2 -sUSE_SDL=2 -I$(ROOT) -I$(ROOT)/src \
  -include $(ROOT)/mac/prefix.h -fms-extensions \
  -fno-strict-aliasing -fwrapv -fno-delete-null-pointer-checks \
  -Wno-everything -Wreturn-type -MMD -MP
# replaced in mac/platform.cpp and mac/audio.cpp
WRAPPED := fopen fclose emscripten_sleep SDL_OpenAudioDevice SDL_CloseAudioDevice SDL_PauseAudioDevice \
  SDL_QueueAudio SDL_GetQueuedAudioSize SDL_ClearQueuedAudio
# measured by mac/state.cpp for the automatic test
WRAPPED += _Z18script_list_updatev _Z28sprite_list_update_positionsv _Z25draw_list_update_and_drawv \
  _Z14hd_draw_spritePK21DrawHandlerData_UnitsbPKhiiiiii _Z15hd_draw_effectsv _Z14hd_draw_groundv _Z12hd_end_framev \
  _Z27sprite_list_init_mobd_itemsv _Z25_44C4B0_mess_with_turretsv _Z20input_update_keyboardv _Z17_4393F0_call_mapdv _Z16TimedMessagePumpv
LDFLAGS := $(OPT) -g2 -sUSE_SDL=2 -sASYNCIFY -sASYNCIFY_STACK_SIZE=65536 \
  -sALLOW_MEMORY_GROWTH -sINITIAL_MEMORY=128MB -sSTACK_SIZE=4MB \
  -sFORCE_FILESYSTEM -sEXPORTED_RUNTIME_METHODS=FS,ENV,UTF8ToString \
  -sENVIRONMENT=web -sEMULATE_FUNCTION_POINTER_CASTS \
  $(foreach f,$(WRAPPED),-Wl,--wrap=$(f))

.PHONY: all objs sdl clean
all: $(OUT)/openkknd.js $(OUT)/index.html $(OUT)/debug/index.html $(OUT)/debug/debug.js
objs: $(OBJS)

$(OUT)/obj/%.o: $(ROOT)/%.cpp
	@mkdir -p $(dir $@)
	$(EMXX) $(CXXFLAGS) -c $< -o $@

$(OUT)/openkknd.js: $(OBJS) $(ROOT)/mac/Makefile
	$(EMXX) $(OBJS) $(LDFLAGS) -o $@

$(OUT)/%: $(ROOT)/mac/%
	@mkdir -p $(dir $@)
	cp $< $@

clean:
	rm -rf $(OUT)

-include $(OBJS:.o=.d)
