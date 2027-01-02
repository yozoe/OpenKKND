#if defined(_WINDOWS)
#include <Windows.h>
#endif

#include <SDL2/SDL_syswm.h>

#include "src/Infrastructure/Input.h"
#include "src/Config.h"
#include "src/Trainer.h"

#include "src/Infrastructure/Window/SdlWindow.h"

#include "src/Infrastructure/KeyboardInputEnum.h"

using Infrastructure::SdlWindow;
using Infrastructure::MouseObserver;
using Infrastructure::KeyboardObserver;
using Infrastructure::WindowObserver;

// How far the mouse has moved with the right button down, in pixels of the window, since TakeMouseDrag() was called.
static bool mouse_right_button_down = false;
static int mouse_drag_x = 0, mouse_drag_y = 0;

/* kknd key mask to SDL scancode mapping */
std::map<int, int> kknd_key_mask_scancode_map =
{
    { INPUT_KEYBOARD_UP_MASK, SDL_SCANCODE_UP },                // VK_UP - up arrow
    { INPUT_KEYBOARD_DOWN_MASK, SDL_SCANCODE_DOWN },            // VK_DOWN - down arrow
    { INPUT_KEYBOARD_LEFT_MASK, SDL_SCANCODE_LEFT },            // VK_LEFT - left arrow
    { INPUT_KEYBOARD_RIGHT_MASK, SDL_SCANCODE_RIGHT },          // VK_RIGHT - right arrow
    { INPUT_KEYBOARD_CONTROL_MASK, SDL_SCANCODE_LCTRL },        // VK_CONTROL - ctrl key (special case also RCTRL)
    { INPUT_KEYBOARD_MENU_MASK, SDL_SCANCODE_LALT },            // VK_MENU - alt key (RALT not used in game)
    { INPUT_KEYBOARD_HOME_MASK, SDL_SCANCODE_HOME },            // VK_HOME - home key 
    { INPUT_KEYBOARD_END_MASK ,SDL_SCANCODE_END },              // VK_END - end key
    { INPUT_KEYBOARD_PAGEUP_MASK, SDL_SCANCODE_PAGEUP },        // VK_PRIOR - page up key
    { INPUT_KEYBOARD_PAGEDOWN_MASK, SDL_SCANCODE_PAGEDOWN },    // VK_NEXT - page down key
    { INPUT_KEYBOARD_SHIFT_MASK, SDL_SCANCODE_LSHIFT },         // VK_SHIFT - shift key (RSHIFT not used in game)
    { INPUT_KEYBOARD_RETURN_MASK, SDL_SCANCODE_RETURN },        // VK_RETURN  - enter key
    { INPUT_KEYBOARD_TAB_MASK, SDL_SCANCODE_TAB },              // VK_TAB - tab key
    { INPUT_KEYBOARD_ESCAPE_MASK, SDL_SCANCODE_ESCAPE },        // VK_ESCAPE - escape key
    { INPUT_KEYBOARD_A_MASK, SDL_SCANCODE_A },                  // 'A' key
    { INPUT_KEYBOARD_R_MASK, SDL_SCANCODE_R },                  // 'R' key
    { INPUT_KEYBOARD_F_MASK, SDL_SCANCODE_F },                  // 'F' key
    { INPUT_KEYBOARD_I_MASK, SDL_SCANCODE_I },                  // 'I' key
    { INPUT_KEYBOARD_H_MASK, SDL_SCANCODE_H },                  // 'H' key
    { INPUT_KEYBOARD_MINUS_MASK, SDL_SCANCODE_KP_MINUS },       // VK_OEM_MINUS - '-' minus key
    { INPUT_KEYBOARD_PLUS_MASK, SDL_SCANCODE_KP_PLUS },         // VK_OEM_PLUS - '+' plus key
    { INPUT_KEYBOARD_F1_MASK, SDL_SCANCODE_F1 },                // VK_F1 - F1 key
    { INPUT_KEYBOARD_F2_MASK, SDL_SCANCODE_F2 },                // VK_F2 - F2 key
    { INPUT_KEYBOARD_F3_MASK, SDL_SCANCODE_F3 },                // VK_F3 - F3 key
    { 0, 0 }
};

/* character to SDL scancode mapping */
std::map<char, int> char_scancode_map =
{
    { '0', SDL_SCANCODE_0 },
    { '1', SDL_SCANCODE_1 },
    { '2', SDL_SCANCODE_2 },
    { '3', SDL_SCANCODE_3 },
    { '4', SDL_SCANCODE_4 },
    { '5', SDL_SCANCODE_5 },
    { '6', SDL_SCANCODE_6 },
    { '7', SDL_SCANCODE_7 },
    { '8', SDL_SCANCODE_8 },
    { '9', SDL_SCANCODE_9 }
};

#ifdef __EMSCRIPTEN__
// the page decides how large the canvas is; use every pixel of a Retina display
static const Uint32 HIGH_DPI = SDL_WINDOW_ALLOW_HIGHDPI;
#else
static const Uint32 HIGH_DPI = 0;
#endif

bool SdlWindow::Initialize() {
#if defined(_DEBUG) && defined(SDL_HINT_ALLOW_TOPMOST)
    // Older versions of SDL (2.0.10, no longer 2.32.10) keep a full screen window above all others: a debugger that stops
    // the game would be hidden behind it.
    SDL_SetHint(SDL_HINT_ALLOW_TOPMOST, "0");
#endif
    window = SDL_CreateWindow(
        config->title.c_str(),      // window title
        SDL_WINDOWPOS_UNDEFINED,    // initial x position
        SDL_WINDOWPOS_UNDEFINED,    // initial y position
        config->width,              // width, in pixels
        config->height,             // height, in pixels
        SDL_WINDOW_OPENGL | SDL_WINDOW_RESIZABLE | HIGH_DPI   // flags - see below
    );

    if (window == nullptr) {
        log->Info("SdlWindow::Initialize: %s", SDL_GetError());
        return false;
    }

    static const char *icons[] = {
        "assets/iconsurv.bmp",
        "assets/iconmute.bmp"
    };

    auto surface = SDL_LoadBMP(
        icons[SDL_GetTicks() / 10 % 2]
    );
    if (surface) {
        SDL_SetWindowIcon(window, surface);
        SDL_FreeSurface(surface);
    }

    // prevent cursor from leaving window (needed for window mode)
    SDL_SetWindowGrab(window, SDL_TRUE);

    return true;
}

void SdlWindow::SetWidth(int width) {
    SDL_SetWindowSize(window, width, GetHeight());
}

void SdlWindow::SetHeight(int height) {
    SDL_SetWindowSize(window, GetWidth(), height);
}

void SdlWindow::SetFullscreen() {
    if (_isFullscreen) return;
    // a borderless window as large as the display, in debug builds too
    if (SDL_SetWindowFullscreen(window, SDL_WINDOW_FULLSCREEN_DESKTOP) != 0) {
        log->Info("SdlWindow::SetFullscreen: %s", SDL_GetError());
        return;
    }
    _isFullscreen = true;
}

void *SdlWindow::GetHwnd() const {
#if defined(_WINDOWS)
    SDL_SysWMinfo info;
    SDL_VERSION(&info.version);

    if (SDL_GetWindowWMInfo(window, &info)) {
        return info.info.win.window;
    }
#endif
    return nullptr;
}

void SdlWindow::SetWindowed() {
    if (_isFullscreen) {
        SDL_SetWindowFullscreen(window, 0);
        SDL_SetWindowSize(window, config->width, config->height);
        SDL_SetWindowGrab(window, SDL_TRUE);
        _isFullscreen = false;
    }
}

void SdlWindow::ToggleFullscreen() {
    if (_isFullscreen) {
        SetWindowed();
    } else {
        SetFullscreen();
    }
}

int SdlWindow::GetWidth() const {
    int w, h;
    SDL_GetWindowSize(window, &w, &h);
    return w;
}

int SdlWindow::GetHeight() const {
    int w, h;
    SDL_GetWindowSize(window, &w, &h);
    return h;
}

void SdlWindow::PeekMessageSingle() {
    SDL_Event e;
    if (SDL_PollEvent(&e) != 0) {
        MessageProcessor(e);
    }
}

void SdlWindow::PeekMessageAll() {
    SDL_Event e;
    while (SDL_PollEvent(&e) != 0) {
        MessageProcessor(e);
    }
}

void SdlWindow::WaitMessage() {
}

void SdlWindow::NofifyCharUp(int key, bool ctrlStatus, bool altStatus) {
    for (auto observer : keyboardObservers) {
        observer->OnCharUp(
            key,
            GetScancodePressed(SDL_SCANCODE_LCTRL) || GetScancodePressed(SDL_SCANCODE_RCTRL),
            GetScancodePressed(SDL_SCANCODE_LALT) || GetScancodePressed(SDL_SCANCODE_RALT)
        );
    }
}

void SdlWindow::NofifySpecialKeyUp(int key, bool ctrlStatus, bool altStatus) {
    for (auto observer : keyboardObservers) {
        observer->OnSpecialKeyUp(
            key,
            GetScancodePressed(SDL_SCANCODE_LCTRL) || GetScancodePressed(SDL_SCANCODE_RCTRL),
            GetScancodePressed(SDL_SCANCODE_LALT) || GetScancodePressed(SDL_SCANCODE_RALT)
        );
    }
}

void SdlWindow::MessageProcessor(SDL_Event &e) {
    switch (e.type) {
        case SDL_QUIT: {
            for (auto observer : windowObservers) {
                observer->OnClose();
            }
            break;
        }

        case SDL_WINDOWEVENT: {
            if (e.window.event == SDL_WINDOWEVENT_MAXIMIZED) {
                SetFullscreen();
            }
            break;
        }

        case SDL_MOUSEMOTION: {
            for (auto observer : mouseObservers) {
                observer->OnMouseMove(
                    e.motion.x, e.motion.y,
                    e.motion.xrel, e.motion.yrel,
                    e.motion.state & SDL_BUTTON_LMASK,
                    e.motion.state & SDL_BUTTON_RMASK
                );
            }
            // A leap is no movement of the hand: the mouse was put somewhere else, see TakeMouseDrag().
            if (mouse_right_button_down && abs(e.motion.xrel) < GetWidth() / 4 && abs(e.motion.yrel) < GetHeight() / 4) {
                mouse_drag_x += e.motion.xrel;
                mouse_drag_y += e.motion.yrel;
            }
            break;
        }

        case SDL_MOUSEWHEEL: {
            input_add_wheel(e.wheel.y);
            break;
        }

        case SDL_MOUSEBUTTONDOWN:
        case SDL_MOUSEBUTTONUP: {
            int x = e.button.x;
            int y = e.button.y;
            int numClicks = e.button.clicks;
            bool pressed = e.button.state == SDL_PRESSED;

            if (e.button.button == SDL_BUTTON_LEFT) {
                for (auto observer : mouseObservers) {
                    observer->OnMouseLeftButton(x, y, pressed);
                }
            } else if (e.button.button == SDL_BUTTON_RIGHT) {
                for (auto observer : mouseObservers) {
                    observer->OnMouseRightButton(x, y, pressed);
                }
                mouse_right_button_down = pressed;
                if (pressed) mouse_drag_x = mouse_drag_y = 0;
            }
            break;
        }

        case SDL_KEYUP: {
            int key = -1;

            bool ctrlStatus = GetScancodePressed(SDL_SCANCODE_LCTRL) || GetScancodePressed(SDL_SCANCODE_RCTRL);
            bool altStatus = GetScancodePressed(SDL_SCANCODE_LALT) || GetScancodePressed(SDL_SCANCODE_RALT);

            auto scan = e.key.keysym.scancode;
            if (scan >= SDL_SCANCODE_1 && scan <= SDL_SCANCODE_9) {
                key = '1' + scan - SDL_SCANCODE_1;
                NofifyCharUp(key, ctrlStatus, altStatus);
            } else if (scan == SDL_SCANCODE_0) {
                key = '0';
                NofifyCharUp(key, ctrlStatus, altStatus);
            } else if (scan >= SDL_SCANCODE_A && scan <= SDL_SCANCODE_Z) {
                key = 'A' + scan - SDL_SCANCODE_A;
                NofifyCharUp(key, ctrlStatus, altStatus);
            } else if (scan == SDL_SCANCODE_ESCAPE) {
                //key = VK_ESCAPE  (convert into platform-independed KKND_INPUT_ESCAPE)
                NofifySpecialKeyUp(INPUT_KEYBOARD_ESCAPE_MASK, ctrlStatus, altStatus);
            } else if (scan == SDL_SCANCODE_RETURN) {
                if (altStatus) {
                    ToggleFullscreen();
                } else {
                    NofifySpecialKeyUp(INPUT_KEYBOARD_RETURN_MASK, ctrlStatus, altStatus);
                }
            } else if (scan == SDL_SCANCODE_BACKSPACE) {
                NofifyCharUp(8, ctrlStatus, altStatus);            // VK_BACK
            } else if (scan == SDL_SCANCODE_DELETE) {
                NofifyCharUp(46, ctrlStatus, altStatus);           // VK_DELETE
            } else if (scan == SDL_SCANCODE_SPACE) {
                NofifyCharUp(32, ctrlStatus, altStatus);           // VK_SPACE
            } else if (scan == SDL_SCANCODE_LEFT) {
                NofifyCharUp(37, ctrlStatus, altStatus);           // VK_LEFT
            } else if (scan == SDL_SCANCODE_RIGHT) {
                NofifyCharUp(39, ctrlStatus, altStatus);           // VK_RIGHT
            } else if (scan == SDL_SCANCODE_HOME) {
                NofifyCharUp(36, ctrlStatus, altStatus);           // VK_HOME
            } else if (scan == SDL_SCANCODE_END) {
                NofifyCharUp(35, ctrlStatus, altStatus);           // VK_END
            } else if (scan == SDL_SCANCODE_INSERT) {
                NofifyCharUp(45, ctrlStatus, altStatus);           // VK_INSERT
            } else if (scan == SDL_SCANCODE_F6) {
                trainer_key(TrainerKey::RemoveFog);
            } else if (scan == SDL_SCANCODE_F7) {
                trainer_key(TrainerKey::Speed);
            } else if (scan == SDL_SCANCODE_F8) {
                trainer_key(TrainerKey::InstantProduction);
            } else if (scan == SDL_SCANCODE_F9) {
                trainer_key(TrainerKey::AllUpgrades);
            } else {
                // even more required ...
                // check 0041AC50 input_get_string (convert into platform-independed enum)
            }

            break;
        }
    }
}


void SdlWindow::AddObserver(std::shared_ptr<WindowObserver> observer) {
    windowObservers.push_back(observer);
}

void SdlWindow::AddObserver(std::shared_ptr<MouseObserver> observer) {
    mouseObservers.push_back(observer);
}

void SdlWindow::AddObserver(std::shared_ptr<KeyboardObserver> observer) {
    keyboardObservers.push_back(observer);
}

// The window can be larger than the image the game draws, which is then enlarged, with black bars around it.
static int ToImage(int position, int areaStart, int areaSize, int imageSize) {
    position = (int)((long long)(position - areaStart) * imageSize / areaSize);
    return position < 0 ? 0 : position >= imageSize ? imageSize - 1 : position;
}

int SdlWindow::GetMouseX() const {
    int x, y;
    SDL_GetMouseState(&x, &y);
    if (!Config::vga_stretch) return x;
    ImageArea area(GetWidth(), GetHeight(), config->width, config->height);
    return ToImage(x, area.x, area.width, config->width);
}

int SdlWindow::GetMouseY() const {
    int x, y;
    SDL_GetMouseState(&x, &y);
    if (!Config::vga_stretch) return y;
    ImageArea area(GetWidth(), GetHeight(), config->width, config->height);
    return ToImage(y, area.y, area.height, config->height);
}

void SdlWindow::GetMousePosExact(int *x_x256, int *y_x256) const {
    int x, y;
    SDL_GetMouseState(&x, &y);
    *x_x256 = x * 256;
    *y_x256 = y * 256;
    if (!Config::vga_stretch) return;
    ImageArea area(GetWidth(), GetHeight(), config->width, config->height);
    *x_x256 = ToImage(x * 256, area.x * 256, area.width * 256, config->width * 256);
    *y_x256 = ToImage(y * 256, area.y * 256, area.height * 256, config->height * 256);
}

void SdlWindow::SetMousePos(int x, int y) {
    if (Config::vga_stretch) {
        ImageArea area(GetWidth(), GetHeight(), config->width, config->height);
        // rounded up, so that GetMouseX() and GetMouseY() give the same position back
        x = area.x + (x * area.width + config->width - 1) / config->width;
        y = area.y + (y * area.height + config->height - 1) / config->height;
    }
    unsigned short cw = 0;
#ifdef _MSC_VER
    __asm { fnstcw cw }
    __asm { fnclex }
#elif defined(__i386__) || defined(__x86_64__)
    __asm__ __volatile__ ("fnstcw %0" : "=m" (cw) : : "memory");
    __asm__ __volatile__ ("fnclex" : : : "memory");
#endif
    unsigned short safe_cw = (cw & 0xFFC0) | 0x003F;
#ifdef _MSC_VER
    __asm { fldcw safe_cw }
    SDL_WarpMouseInWindow(window, x, y);
    __asm { fldcw cw }
#elif defined(__i386__) || defined(__x86_64__)
    __asm__ __volatile__ ("fldcw %0" : : "m" (safe_cw) : "memory");
    SDL_WarpMouseInWindow(window, x, y);
    __asm__ __volatile__ ("fldcw %0" : : "m" (cw) : "memory");
#else
    SDL_WarpMouseInWindow(window, x, y);
#endif
}

void SdlWindow::TakeMouseDrag(int *dx_x256, int *dy_x256) {
    int width = GetWidth(), height = GetHeight();
    if (Config::vga_stretch) {
        ImageArea area(width, height, config->width, config->height);
        *dx_x256 = mouse_drag_x * 256 * config->width / area.width;
        *dy_x256 = mouse_drag_y * 256 * config->height / area.height;
    } else {
        *dx_x256 = mouse_drag_x * 256;
        *dy_x256 = mouse_drag_y * 256;
    }
    mouse_drag_x = mouse_drag_y = 0;
#ifndef __EMSCRIPTEN__    // a page cannot move the mouse
    // Back to the middle before it reaches the edge of the screen. Not every time: movements would get lost.
    int x, y;
    SDL_GetMouseState(&x, &y);
    if (x < width / 8 || x > width - width / 8 || y < height / 8 || y > height - height / 8)
        SetMousePos(config->width / 2, config->height / 2);
#endif
}

bool SdlWindow::GetMousePressed(int button) const {
    return SDL_GetRelativeMouseState(nullptr, nullptr) & SDL_BUTTON(button);
}

bool SdlWindow::GetIsActive() const {
    int activeFlags = SDL_WINDOW_SHOWN | SDL_WINDOW_INPUT_FOCUS | SDL_WINDOW_MOUSE_FOCUS;
    return (SDL_GetWindowFlags(window) & activeFlags) == activeFlags;
}

bool SdlWindow::GetScancodePressed(int scancode) const {
    auto state = SDL_GetKeyboardState(nullptr);
    return state[scancode] != 0;
}

bool SdlWindow::GetIsKKNDKeyPressed(int kknd_key_mask) const {
    // special case CTRL
    if (kknd_key_mask == INPUT_KEYBOARD_CONTROL_MASK) {
        return GetScancodePressed(SDL_SCANCODE_LCTRL) || GetScancodePressed(SDL_SCANCODE_RCTRL);
    }

    return GetScancodePressed(kknd_key_mask_scancode_map[kknd_key_mask]);
}

bool SdlWindow::GetIsCharKeyPressed(char character) const {
    if (character >= 'a' && character <= 'z') {
        return GetScancodePressed(character - 'a' + SDL_SCANCODE_A);
    }
    if (character >= 'A' && character <= 'Z') {
        return GetScancodePressed(character - 'A' + SDL_SCANCODE_A);
    }
    return GetScancodePressed(char_scancode_map[character]);
}